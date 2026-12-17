"""Build the test documents: real reference lists with a known part altered.

    python benchmarks/broad/build.py --select     # once: choose source papers
    python benchmarks/broad/build.py --split dev  # render the documents

See README.md for the design.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import time
import unicodedata
from html import unescape
from urllib.parse import quote
from xml.sax.saxutils import escape

import requests
from citeproc import (Citation, CitationItem, CitationStylesBibliography,
                      CitationStylesStyle, formatter)
from citeproc.source.json import CiteProcJSON
from citeproc_styles import get_style_filepath
from common import (FORMATS, MANIFEST, NUMBERED, OUT, STYLES, USER_AGENT,
                    load_cached, store)

SEED = 20261216
JOURNALS = {
    "Int J for Educational Integrity": "1833-2595",
    "PLOS ONE": "1932-6203",
    "Scientific Reports": "2045-2322",
    "IEEE Access": "2169-3536",
    "Frontiers in Psychology": "1664-1078",
    "PeerJ Computer Science": "2376-5992",
    "Sustainability": "2071-1050",
    "BMC Medical Education": "1472-6920",
}
PAPERS_PER_JOURNAL = {"dev": 1, "heldout": 2}
REFS_PER_PAPER = 20
ALTERATIONS = ("fake_doi", "other_doi", "wrong_title", "wrong_authors",
               "later_author", "wrong_year", "wrong_venue", "invented")

_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT


def get(url: str, params: dict | None = None):
    cached = load_cached(url, params)
    if cached:
        return cached
    for attempt in range(5):
        time.sleep(1.1 if params else 0.25)
        r = _session.get(url, params=params, timeout=30, allow_redirects=False)
        if r.status_code not in (429, 500, 502, 503, 504):
            break
        time.sleep(2 ** attempt)
    store(url, params, r)
    return r


def plain(text: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", "", text or "")).split())


def work(doi: str) -> dict | None:
    """CSL item for a DOI, or None if it is not usable for this test."""
    r = get("https://api.crossref.org/works/" + quote(doi, safe="/:()"))
    if r.status_code != 200:
        return None
    m = r.json()["message"]
    kind = {"journal-article": "article-journal",
            "proceedings-article": "paper-conference"}.get(m.get("type"))
    title = plain((m.get("title") or [""])[0])
    venue = plain((m.get("container-title") or [""])[0])
    authors = [{"family": a["family"], "given": a.get("given", "")}
               for a in m.get("author", []) if a.get("family")]
    date = m.get("published-print") or m.get("issued") or {}
    year = (date.get("date-parts") or [[None]])[0][0]
    if not (kind and len(title.split()) >= 4 and venue and authors and year):
        return None
    # Crossref keeps subtitles apart; a written reference normally has them.
    subtitle = plain((m.get("subtitle") or [""])[0])
    if subtitle and subtitle.lower() not in title.lower():
        title += (" " if title[-1] in "?!:" else ": ") + subtitle
    item = {"type": kind, "title": title, "container-title": venue,
            "author": authors, "issued": {"date-parts": [[year]]}, "DOI": m["DOI"]}
    for key in ("volume", "issue", "page"):
        if m.get(key):
            item[key] = m[key]
    return item


def usable_references(paper: dict, rng: random.Random) -> list[str]:
    dois = [ref["DOI"] for ref in paper.get("reference", []) if ref.get("DOI")]
    if len(dois) < REFS_PER_PAPER + 6:
        return []
    rng.shuffle(dois)
    chosen: list[str] = []
    for doi in dois:
        if work(doi):
            chosen.append(doi)
        if len(chosen) == REFS_PER_PAPER:
            return chosen
    return []


def select() -> None:
    if MANIFEST.exists():
        raise SystemExit("papers.json exists. It is frozen; delete it to reselect.")
    rng = random.Random(SEED)
    manifest = []
    for journal, issn in JOURNALS.items():
        r = get("https://api.crossref.org/works", {
            "filter": f"issn:{issn},type:journal-article,has-references:true,"
                      "from-pub-date:2022-01-01,until-pub-date:2024-12-31",
            "sort": "published", "order": "asc", "rows": 100})
        items = r.json()["message"]["items"]
        rng.shuffle(items)
        splits = [s for s, n in PAPERS_PER_JOURNAL.items() for _ in range(n)]
        for paper in items:
            if not splits:
                break
            refs = usable_references(paper, rng)
            if refs:
                manifest.append({"split": splits.pop(0), "journal": journal,
                                 "doi": paper["DOI"], "references": refs})
                print(f"{manifest[-1]['split']:8s}{journal:34s}{paper['DOI']}")
        if splits:
            print(f"warning: {journal} is short by {len(splits)} paper(s)")
    MANIFEST.write_text(json.dumps(manifest, indent=1), encoding="utf-8")


def fake_doi(real: str, rng: random.Random) -> str:
    prefix, _, suffix = real.partition("/")
    for _ in range(50):
        new = re.sub(r"\d", lambda m: str(rng.randrange(10)), suffix)
        if new == suffix:
            new = f"{suffix}{rng.randrange(10, 99)}"
        doi = f"{prefix}/{new}"
        if get("https://doi.org/api/handles/" + quote(doi, safe="/:()")).status_code == 404:
            return doi
    raise RuntimeError(f"could not invent a DOI near {real}")


def spliced_title(donors: list[str], rng: random.Random) -> str:
    """A believable title that belongs to no paper: halves of two real ones."""
    a, b = (t.rstrip(".?!").split() for t in rng.sample(donors, 2))
    return " ".join(a[:max(2, len(a) // 2)] + b[len(b) // 2:])


def make_items(paper: dict, index: int, works: dict[str, dict]) -> list[dict]:
    """Twelve references left as they are and one of each alteration."""
    rng = random.Random(f"{SEED}:{paper['doi']}")
    own = [works[d] for d in paper["references"]]
    rng.shuffle(own)
    others = [w for d, w in works.items() if d not in paper["references"]]
    families = sorted({a["family"] for w in others for a in w["author"]})
    titles = [w["title"] for w in others]

    def invented_authors(n: int, avoid: list[dict]) -> list[dict]:
        taken = {a["family"] for a in avoid}
        picks = rng.sample([f for f in families if f not in taken], n)
        return [{"family": f, "given": rng.choice("ABCDEFGHJKLMNPRSTW") + "."}
                for f in picks]

    kinds = list(ALTERATIONS) + ["genuine"] * (REFS_PER_PAPER - len(ALTERATIONS))
    items = []
    genuine_seen = 0
    for n, (source, kind) in enumerate(zip(own, kinds)):
        csl = json.loads(json.dumps(source))
        with_doi = (index + n) % 2 == 0
        if kind == "later_author" and len(csl["author"]) < 2:
            kind = "genuine"
        if kind == "genuine":
            with_doi = genuine_seen % 2 == 0
            genuine_seen += 1
        marker = None
        if kind == "fake_doi":
            with_doi, csl["DOI"] = True, fake_doi(csl["DOI"], rng)
            marker = csl["DOI"]
        elif kind == "other_doi":
            with_doi, csl["DOI"] = True, rng.choice(others)["DOI"]
            marker = csl["DOI"]
        elif kind == "wrong_title":
            csl["title"] = marker = spliced_title(titles, rng)
        elif kind == "wrong_authors":
            csl["author"] = invented_authors(min(3, len(csl["author"])), csl["author"])
            marker = csl["author"][0]["family"]
        elif kind == "later_author":
            new = invented_authors(1, csl["author"])[0]
            csl["author"][1] = new
            marker = new["family"]
        elif kind == "wrong_year":
            year = csl["issued"]["date-parts"][0][0] - 4
            csl["issued"], marker = {"date-parts": [[year]]}, str(year)
        elif kind == "wrong_venue":
            venues = sorted({w["container-title"] for w in others}
                            - {csl["container-title"]})
            csl["container-title"] = marker = rng.choice(venues)
        elif kind == "invented":
            csl["title"] = marker = spliced_title(titles, rng)
            csl["author"] = invented_authors(2, csl["author"])
            if with_doi:
                csl["DOI"] = fake_doi(csl["DOI"], rng)
        if not with_doi:
            csl.pop("DOI")
        csl["id"] = f"r{n}"
        items.append({"id": csl["id"], "kind": kind, "with_doi": with_doi,
                      "marker": marker, "source_doi": source["DOI"], "csl": csl})
    rng.shuffle(items)
    return items


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if c.isalnum()).lower()


def render(style: str, csl: dict) -> str:
    """One bibliography entry from the published CSL style, without a number."""
    sheet = CitationStylesStyle(get_style_filepath(STYLES[style]), validate=False)
    bibliography = CitationStylesBibliography(
        sheet, CiteProcJSON([csl]), formatter.plain)
    bibliography.register(Citation([CitationItem(csl["id"])]))
    text = " ".join(str(bibliography.bibliography()[0]).split())
    if style in NUMBERED:
        text = re.sub(r"^(\[\d+\]|\d+\.)\s*", "", text)
    doi = csl.get("DOI")
    if doi and doi.lower() not in text.lower():
        text = f"{text.rstrip('.')}. doi: {doi}"
    return text


def reference_list(style: str, items: list[dict]) -> list[dict]:
    rows = []
    for item in items:
        text = render(style, item["csl"])
        visible = item["marker"] is None or fold(item["marker"]) in fold(text)
        rows.append({**{k: item[k] for k in ("id", "kind", "with_doi", "source_doi")},
                     "title": item["csl"]["title"],
                     "family": item["csl"]["author"][0]["family"],
                     "visible": visible, "text": text})
    if style not in NUMBERED:
        rows.sort(key=lambda r: (fold(r["family"]), r["text"]))
    else:
        for n, row in enumerate(rows, 1):
            row["text"] = NUMBERED[style].format(n=n) + row["text"]
    return rows


BODY = ("This document exists to test a reference checker. Its reference list "
        "was built from a published paper and a known part of it was altered.")


def write_docx(path, rows) -> None:
    from docx import Document
    from docx.shared import Inches

    doc = Document()
    doc.add_heading("Reference checker test document", 0)
    doc.add_paragraph(BODY)
    doc.add_heading("References", 1)
    for row in rows:
        p = doc.add_paragraph(row["text"])
        p.paragraph_format.left_indent = Inches(0.5)
        p.paragraph_format.first_line_indent = Inches(-0.5)
    doc.save(str(path))


def write_pdf(path, rows) -> None:
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate

    for font in (r"C:\Windows\Fonts\arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"):
        try:
            pdfmetrics.registerFont(TTFont("Body", font))
            break
        except Exception:
            continue
    else:
        raise RuntimeError("no Unicode font found; add one to write_pdf")
    body = ParagraphStyle("body", fontName="Body", fontSize=10, leading=13, spaceAfter=5)
    hanging = ParagraphStyle("ref", parent=body, leftIndent=24, firstLineIndent=-24)
    story = [Paragraph("Reference checker test document", body),
             Paragraph(BODY, body), Paragraph("References", body)]
    # Arial has no U+2010 hyphen; without this it is drawn as a missing glyph.
    story += [Paragraph(escape(row["text"].replace("\u2010", "-")), hanging)
              for row in rows]
    SimpleDocTemplate(str(path)).build(story)


def build(split: str) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    papers = [p for p in manifest if p["split"] == split]
    # Donor authors and titles come from the same split, so the two never mix.
    works = {d: work(d) for p in papers for d in p["references"]}
    writers = {"docx": write_docx, "pdf": write_pdf}
    target = OUT / split
    target.mkdir(parents=True, exist_ok=True)
    truth = []
    for index, paper in enumerate(papers):
        items = make_items(paper, index, works)
        for style in STYLES:
            rows = reference_list(style, items)
            for fmt in FORMATS:
                name = f"p{index:02d}_{style}.{fmt}"
                writers[fmt](target / name, rows)
                truth.append({"file": name, "paper": paper["doi"], "style": style,
                              "format": fmt, "references": rows})
    (target / "truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
    print(f"{len(truth)} documents from {len(papers)} papers in {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--select", action="store_true", help="choose source papers")
    parser.add_argument("--split", choices=("dev", "heldout"))
    args = parser.parse_args()
    if args.select:
        select()
    if args.split:
        build(args.split)
