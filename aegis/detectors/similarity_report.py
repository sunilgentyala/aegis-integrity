"""
Word-level similarity report and character-manipulation flags.

Gives a reviewer the summary layout that commercial similarity reports use,
computed locally and only against sources you supply (files or the AEGIS
corpus). It does not search the web or publisher databases, so its percentage
is not comparable with a commercial service's figure.

  * overall similarity: share of submission words inside a matched passage
  * top sources, ranked by the share of the submission each one matches
  * match groups: whether each matched passage is quoted and/or cited
  * exclusions: reference list, quoted text, short matches
  * integrity flags: look-alike letters from another alphabet, invisible
    characters, and hidden text in DOCX or PDF files

Matching is exact on lower-cased word sequences. Paraphrase is left to the
semantic detector. Flags and matches are prompts for human review, not
findings of misconduct.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path

_WORD_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")

GROUPS = ("not_cited_or_quoted", "missing_quotations", "missing_citation", "cited_and_quoted")

_QUOTE_RES = (
    re.compile(r"“[^“”]{1,1500}”"),
    re.compile(r'"[^"\n]{1,1500}"'),
    re.compile(r"‘‘.{1,1500}?’’", re.S),
    re.compile(r"``.{1,1500}?''", re.S),
)
_CITATION_RE = re.compile(
    r"\[\s*\d{1,3}(?:\s*[,–-]\s*\d{1,3})*\s*\]"
    r"|\([^()\n]{0,80}?(?:19|20)\d{2}[a-z]?\s*\)"
    r"|\\cite[tp]?\{[^}]+\}"
)

# Cyrillic and Greek letters that are visually identical to Latin letters.
# Ordinary mathematical Greek (sigma, beta, pi, ...) is deliberately absent.
_LOOKALIKES = frozenset(
    "аеорсухіјѕԁԛԝ"
    "АВЕКМНОРСТХІЈЅ"
    "οΑΒΕΖΗΙΚΜΝΟΡΤΥΧ"
)
# zero width space / joiners, word joiner, BOM, and bidirectional overrides
_INVISIBLE = frozenset("\u200b\u200c\u200d\u2060\ufeff\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")


@dataclass
class MatchSpan:
    source: str
    words: int
    group: str
    excerpt: str
    start: int = 0
    end: int = 0


@dataclass
class IntegrityFlag:
    kind: str          # "replaced_characters" | "invisible_characters" | "hidden_text"
    count: int
    examples: list[str] = field(default_factory=list)


@dataclass
class SimilarityReport:
    overall_percent: float
    total_words: int
    matched_words: int
    sources: list[dict]
    match_groups: dict[str, dict]
    matches: list[MatchSpan]
    flags: list[IntegrityFlag]
    exclusions: dict
    sources_compared: int

    def to_dict(self) -> dict:
        return asdict(self)


def _tokens(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(0).lower(), m.start(), m.end()) for m in _WORD_RE.finditer(text)]


def _quoted_ranges(text: str) -> list[tuple[int, int]]:
    return [(m.start(), m.end()) for rx in _QUOTE_RES for m in rx.finditer(text)]


def _inside(start: int, end: int, ranges: list[tuple[int, int]]) -> bool:
    return any(a <= start and end <= b for a, b in ranges)


def _is_cited(text: str, start: int, end: int) -> bool:
    """A citation marker inside the passage or before the sentence ends."""
    tail = text[end:end + 160]
    stop = re.search(r"[.!?]\s+(?=[A-Z])", tail)
    if stop:
        tail = tail[:stop.start() + 1]
    return bool(_CITATION_RE.search(text[start:end] + tail))


def _group(quoted: bool, cited: bool) -> str:
    if quoted and cited:
        return "cited_and_quoted"
    if quoted:
        return "missing_citation"
    if cited:
        return "missing_quotations"
    return "not_cited_or_quoted"


def scan_characters(text: str) -> list[IntegrityFlag]:
    """Flag look-alike letters inside Latin words, and invisible characters."""
    replaced: list[str] = []
    n_replaced = 0
    for m in _WORD_RE.finditer(text):
        word = m.group(0)
        odd = [c for c in word if c in _LOOKALIKES]
        if not odd or sum(c.isascii() and c.isalpha() for c in word) < 2:
            continue
        n_replaced += len(odd)
        if len(replaced) < 10:
            names = ", ".join(sorted({unicodedata.name(c, "?") for c in odd}))
            replaced.append(f"{word} ({names})")

    invisible = [(i, c) for i, c in enumerate(text) if c in _INVISIBLE and i > 0]
    flags = []
    if n_replaced:
        flags.append(IntegrityFlag("replaced_characters", n_replaced, replaced))
    if invisible:
        examples = [f"{unicodedata.name(c, hex(ord(c)))} near "
                    f"{text[max(0, i - 20):i + 20]!r}" for i, c in invisible[:5]]
        flags.append(IntegrityFlag("invisible_characters", len(invisible), examples))
    return flags


def scan_hidden_text(path: str | Path) -> list[IntegrityFlag]:
    """White, hidden or unreadably small text in DOCX and PDF files.

    White text on a dark table header is legitimate, so check each example.
    """
    path = Path(path)
    found: list[str] = []
    if path.suffix.lower() == ".docx":
        import docx
        document = docx.Document(str(path))
        paragraphs = list(document.paragraphs)
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    paragraphs.extend(cell.paragraphs)
        for para in paragraphs:
            for run in para.runs:
                if not run.text.strip():
                    continue
                font = run.font
                white = (font.color is not None and font.color.type is not None
                         and str(getattr(font.color, "rgb", "")) == "FFFFFF")
                tiny = font.size is not None and font.size.pt <= 1.5
                if font.hidden or white or tiny:
                    found.append(run.text.strip()[:80])
    elif path.suffix.lower() == ".pdf":
        import fitz
        with fitz.open(str(path)) as pdf:
            for number, page in enumerate(pdf, 1):
                for block in page.get_text("dict")["blocks"]:
                    for line in block.get("lines", []):
                        for span in line["spans"]:
                            text = span["text"].strip()
                            if text and (span["color"] == 0xFFFFFF or span["size"] <= 1.5):
                                found.append(f"p{number}: {text[:80]}")
    if not found:
        return []
    return [IntegrityFlag("hidden_text", len(found), found[:10])]


def build_report(
    text: str,
    sources: list[tuple[str, str]],
    *,
    min_words: int = 8,
    exclude_quotes: bool = False,
    file_path: str | Path | None = None,
    excluded_bibliography: bool = False,
) -> SimilarityReport:
    """Compare *text* with ``(label, text)`` sources."""
    if min_words < 3:
        raise ValueError("min_words must be at least 3")
    tokens = _tokens(text)
    words = [t[0] for t in tokens]
    total = len(words)

    grams: dict[tuple[str, ...], list[int]] = {}
    for i in range(total - min_words + 1):
        grams.setdefault(tuple(words[i:i + min_words]), []).append(i)

    covered_by: dict[str, set[int]] = {}
    for label, source_text in sources:
        source_words = [t[0] for t in _tokens(source_text)]
        hit = covered_by.setdefault(label, set())
        for j in range(len(source_words) - min_words + 1):
            for i in grams.get(tuple(source_words[j:j + min_words]), ()):
                hit.update(range(i, i + min_words))

    quoted = _quoted_ranges(text)
    if exclude_quotes:
        drop = {i for i, (_, a, b) in enumerate(tokens) if _inside(a, b, quoted)}
        for hit in covered_by.values():
            hit -= drop

    union = set().union(*covered_by.values()) if covered_by else set()

    spans: list[tuple[int, int]] = []
    for i in sorted(union):
        if spans and i == spans[-1][1] + 1:
            spans[-1] = (spans[-1][0], i)
        else:
            spans.append((i, i))

    matches = []
    for first, last in spans:
        start, end = tokens[first][1], tokens[last][2]
        members = set(range(first, last + 1))
        source = max(covered_by, key=lambda s: len(covered_by[s] & members))
        is_quoted = any(a <= tokens[first][1] and tokens[last][2] <= b for a, b in quoted)
        matches.append(MatchSpan(
            source=source, words=len(members),
            group=_group(is_quoted, _is_cited(text, start, end)),
            excerpt=" ".join(text[start:end].split())[:300],
            start=start, end=end,
        ))

    def pct(n: int) -> float:
        return round(100.0 * n / total, 1) if total else 0.0

    ranked = sorted(
        ({"source": s, "matched_words": len(h), "percent": pct(len(h))}
         for s, h in covered_by.items() if h),
        key=lambda r: r["matched_words"], reverse=True,
    )
    groups = {
        g: {"matches": sum(m.group == g for m in matches),
            "percent": pct(sum(m.words for m in matches if m.group == g))}
        for g in GROUPS
    }
    flags = scan_characters(text)
    if file_path:
        flags += scan_hidden_text(file_path)
    return SimilarityReport(
        overall_percent=pct(len(union)), total_words=total, matched_words=len(union),
        sources=ranked, match_groups=groups, matches=matches, flags=flags,
        exclusions={"bibliography": excluded_bibliography, "quotes": exclude_quotes,
                    "min_match_words": min_words},
        sources_compared=len(sources),
    )


def format_report(report: SimilarityReport, top: int = 10) -> str:
    """Plain-text summary."""
    lines = [
        f"Overall similarity: {report.overall_percent}% "
        f"({report.matched_words} of {report.total_words} words, "
        f"{report.sources_compared} source(s) compared)",
        "Exclusions: bibliography={bibliography}, quotes={quotes}, "
        "matches under {min_match_words} words".format(**report.exclusions),
        "", "Match groups:",
    ]
    for name, g in report.match_groups.items():
        lines.append(f"  {name.replace('_', ' ')}: {g['matches']} match(es), {g['percent']}%")
    lines += ["", "Top sources:"]
    lines += [f"  {s['percent']}%  {s['source']}" for s in report.sources[:top]] or ["  none"]
    lines += ["", "Integrity flags:"]
    if not report.flags:
        lines.append("  none")
    for flag in report.flags:
        lines.append(f"  {flag.kind.replace('_', ' ')}: {flag.count}")
        lines += [f"    {e}" for e in flag.examples[:5]]
    if report.matches:
        lines += ["", "Longest matches:"]
        for m in sorted(report.matches, key=lambda m: m.words, reverse=True)[:top]:
            lines.append(f"  [{m.words} words, {m.group.replace('_', ' ')}, {m.source}] {m.excerpt}")
    lines += ["", "Compared only with the sources listed above, not the web or publisher "
                  "databases. Results support human review; they are not a finding of misconduct."]
    return "\n".join(lines)
