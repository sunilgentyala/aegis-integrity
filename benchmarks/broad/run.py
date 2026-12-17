"""Run AEGIS on the built documents and report missed fakes and false alarms.

    python benchmarks/broad/run.py --split dev
    python benchmarks/broad/run.py --split heldout --final   # once, after fixes
    python benchmarks/broad/run.py --pdfs FOLDER             # published PDFs as they are
"""

from __future__ import annotations

import argparse
import json
import random
import time
from collections import Counter, defaultdict
from pathlib import Path

from common import HERE, OUT, load_cached, store

from aegis import __version__
from aegis.core.document import DocumentParser
from aegis.detectors.citation import CitationIntegrityDetector

FLAGGED = {"MISMATCH", "HALLUCINATED"}
BOOTSTRAP = 2000


class CachedDetector(CitationIntegrityDetector):
    """The released detector, with definitive HTTP answers kept on disk."""

    def _paced_get(self, session, url, **kwargs):
        cached = load_cached(url, kwargs.get("params"))
        if cached:
            return cached
        response = super()._paced_get(session, url, **kwargs)
        store(url, kwargs.get("params"), response)
        return response


def words(text: str) -> set[str]:
    cleaned = "".join(c if c.isalnum() else " " for c in text.lower())
    return {w for w in cleaned.split() if len(w) > 2}


def match(expected: list[dict], raws: list[str], verdicts: list) -> dict[str, tuple]:
    """Pair each intended reference with at most one parsed entry.

    An entry holding several references was not read as any of them.
    """
    titles = [words(ref["title"]) for ref in expected]
    merged = {j for j, text in enumerate(raws)
              if sum(len(t & words(text)) >= 0.9 * len(t) for t in titles) > 1}
    scores = []
    for i, ref in enumerate(expected):
        title, family = words(ref["title"]), words(ref["family"])
        for j, text in enumerate(raws):
            if j in merged:
                continue
            raw = words(text)
            share = len(title & raw) / max(1, len(title))
            if share >= 0.7 and family <= raw:
                # Prefer the entry with the least unrelated text.
                scores.append((share, -len(raw), i, j))
    paired, used = {}, set()
    for _, _, i, j in sorted(scores, reverse=True):
        if expected[i]["id"] not in paired and j not in used:
            paired[expected[i]["id"]] = (verdicts[j], raws[j])
            used.add(j)
    return paired


def outcome(verdict) -> str:
    if verdict is None:
        return "not read"
    if verdict.verdict in FLAGGED:
        return "flagged"
    return "passed" if verdict.verdict == "VALID" else "unconfirmed"


def evaluate(split: str) -> tuple[list[dict], list[dict]]:
    target = OUT / split
    truth = json.loads((target / "truth.json").read_text(encoding="utf-8"))
    parser, detector = DocumentParser(), CachedDetector()
    rows, documents = [], []
    started = time.monotonic()
    for n, doc in enumerate(truth, 1):
        parsed = parser.parse(target / doc["file"])
        verdicts = detector.verify_references(parsed.references)
        paired = match(doc["references"], [p.raw for p in parsed.references], verdicts)
        documents.append({"file": doc["file"], "style": doc["style"],
                          "format": doc["format"], "expected": len(doc["references"]),
                          "parsed": len(parsed.references), "matched": len(paired)})
        for ref in doc["references"]:
            verdict, read_as = paired.get(ref["id"], (None, None))
            rows.append({
                "paper": doc["paper"], "file": doc["file"], "style": doc["style"],
                "format": doc["format"], "kind": ref["kind"],
                "with_doi": ref["with_doi"], "visible": ref["visible"],
                "outcome": outcome(verdict),
                "verdict": verdict.verdict if verdict else None,
                "issues": verdict.issues if verdict else [],
                "text": ref["text"],
                "read_as": read_as,
            })
        print(f"{n}/{len(truth)} {doc['file']} parsed {len(parsed.references)}"
              f"/{len(doc['references'])} ({time.monotonic() - started:.0f}s)", flush=True)
    return rows, documents


def interval(rows: list[dict], wanted: str) -> str:
    """Share with a 95% interval, resampling whole source papers."""
    by_paper = defaultdict(list)
    for row in rows:
        by_paper[row["paper"]].append(row["outcome"] == wanted)
    groups = list(by_paper.values())
    if not groups:
        return "n/a"
    share = sum(map(sum, groups)) / sum(map(len, groups))
    rng = random.Random(1)
    samples = []
    for _ in range(BOOTSTRAP):
        pick = [rng.choice(groups) for _ in groups]
        samples.append(sum(map(sum, pick)) / sum(map(len, pick)))
    samples.sort()
    low, high = samples[int(0.025 * BOOTSTRAP)], samples[int(0.975 * BOOTSTRAP)]
    return f"{share:.0%} ({low:.0%} to {high:.0%})"


def table(title: str, rows: list[dict], key, columns: dict[str, str]) -> list[str]:
    lines = [f"### {title}", "",
             "| Group | n | " + " | ".join(columns) + " |",
             "|---|---|" + "---|" * len(columns)]
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    for name in sorted(groups):
        cells = [interval(groups[name], wanted) for wanted in columns.values()]
        lines.append(f"| {name} | {len(groups[name])} | " + " | ".join(cells) + " |")
    return lines + [""]


def report(split: str, rows: list[dict], documents: list[dict]) -> str:
    scored = [r for r in rows if r["visible"]]
    fakes = [r for r in scored if r["kind"] != "genuine"]
    genuine = [r for r in scored if r["kind"] == "genuine"]
    fake_cols = {"Caught": "flagged", "Passed as VALID": "passed",
                 "Not confirmed": "unconfirmed", "Not read": "not read"}
    real_cols = {"False alarm": "flagged", "Confirmed": "passed",
                 "Not confirmed": "unconfirmed", "Not read": "not read"}
    lines = [f"# Broad citation test: {split} set, AEGIS {__version__}", "",
             f"{len(documents)} documents, {len({r['paper'] for r in rows})} source "
             f"papers, {len(rows)} rendered references ({len(rows) - len(scored)} "
             "left out because the style does not print the altered part).", "",
             "Intervals are 95%, resampling source papers. The same references "
             "appear in every style and format, so n is not a count of independent "
             "references.", "", "## Altered references (misses)", ""]
    lines += table("All", fakes, lambda r: "all", fake_cols)
    lines += table("By alteration", fakes, lambda r: r["kind"], fake_cols)
    lines += table("By alteration and DOI", fakes,
                   lambda r: f"{r['kind']}, {'DOI' if r['with_doi'] else 'no DOI'}", fake_cols)
    lines += table("By style", fakes, lambda r: r["style"], fake_cols)
    lines += table("By format", fakes, lambda r: r["format"], fake_cols)
    lines += ["## Unaltered references (false alarms)", ""]
    lines += table("All", genuine, lambda r: "all", real_cols)
    lines += table("By style", genuine, lambda r: r["style"], real_cols)
    lines += table("By format", genuine, lambda r: r["format"], real_cols)
    lines += table("By DOI", genuine,
                   lambda r: "DOI" if r["with_doi"] else "no DOI", real_cols)
    lines += ["## Reading the list", "", "| Style | Format | References | "
              "Entries parsed | Matched |", "|---|---|---|---|---|"]
    totals = defaultdict(Counter)
    for d in documents:
        totals[d["style"], d["format"]].update(
            expected=d["expected"], parsed=d["parsed"], matched=d["matched"])
    for (style, fmt), c in sorted(totals.items()):
        lines.append(f"| {style} | {fmt} | {c['expected']} | {c['parsed']} | "
                     f"{c['matched']} |")
    return "\n".join(lines) + "\n"


def published_pdfs(folder: Path) -> None:
    """Unaltered papers: every flag is a possible false alarm to check by hand."""
    parser, detector = DocumentParser(), CachedDetector()
    lines = [f"# Published PDFs as they are, AEGIS {__version__}", ""]
    for path in sorted(folder.glob("*.pdf")):
        parsed = parser.parse(path)
        verdicts = detector.verify_references(parsed.references)
        counts = Counter(v.verdict for v in verdicts)
        lines += [f"## {path.name}", "",
                  f"Entries read: {len(verdicts)}. "
                  + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), ""]
        for v in verdicts:
            if v.verdict in FLAGGED:
                lines += [f"- [ ] **{v.verdict}** {v.raw_text}",
                          f"  - {'; '.join(v.issues)}"]
        lines.append("")
        print(path.name, dict(counts), flush=True)
    OUT.mkdir(exist_ok=True)
    (OUT / "published_pdfs.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "heldout"))
    parser.add_argument("--final", action="store_true",
                        help="required for the held-out set")
    parser.add_argument("--pdfs", type=Path)
    args = parser.parse_args()
    if args.pdfs:
        published_pdfs(args.pdfs)
        return
    if not args.split:
        parser.error("give --split or --pdfs")
    if args.split == "heldout" and not args.final:
        parser.error("the held-out set is run once, after fixes are frozen: add --final")
    rows, documents = evaluate(args.split)
    (OUT / f"rows_{args.split}.json").write_text(
        json.dumps(rows, indent=1), encoding="utf-8")
    (HERE / f"results_{args.split}.md").write_text(
        report(args.split, rows, documents), encoding="utf-8")


if __name__ == "__main__":
    main()
