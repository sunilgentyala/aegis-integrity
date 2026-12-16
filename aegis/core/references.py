"""
Reading reference lists: finding the list, splitting it into entries and
picking out the author surnames and publication year of each entry.

Numbered lists ([1], (1), 1.) are split on their markers. Author-date and
other unnumbered styles (APA, Harvard, MLA, Chicago, Springer) are split on
paragraphs (Word, Markdown) or on lines that open a new entry (PDF, text).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Optional

# Zero-width spaces, joiners, word joiner, BOM and soft hyphen. Publishers put
# them inside DOIs and URLs to control line breaks; they are never visible.
_INVISIBLE_RE = re.compile("[­​‌‍⁠﻿]")

HEADING_RE = re.compile(
    r"^[ \t]*(?:(?:\d+|[IVXLC]+)\.?[ \t]+)?"
    r"(?:references(?:[ \t]+(?:list|cited))?|reference[ \t]+list|bibliography"
    r"|works[ \t]+cited|literature[ \t]+cited)[ \t]*:?[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)
# "References [1] A. Author ..." extracted as one line.
_INLINE_HEADING_RE = re.compile(
    r"^[ \t]*(?:references|bibliography)[ \t]*(?=\[1\])",
    re.IGNORECASE | re.MULTILINE,
)

# Headings that end a reference list.
_END_RE = re.compile(
    r"^[ \t]*(?:(?:appendix|appendices)(?:[ \t]+[A-Z0-9]{1,3}\b.{0,80})?"
    r"|publisher[’']?s[ \t]+note|about[ \t]+the[ \t]+authors?"
    r"|author(?:s[’']?)?[ \t]+(?:biograph\w+|information|contributions?)"
    r"|biograph(?:y|ies)|acknowledge?ments?|declarations?"
    r"|supplementary[ \t]+(?:materials?|information))[ \t]*:?[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)

# Punctuation after the bracket means a wrapped issue number, "12\n(1): 1-17".
_BRACKET_MARKER_RE = re.compile(
    r"^[ \t]*[\[(](\d{1,4})[\])](?![ \t]*[:;,.\-\u2013\u2014])[ \t]*", re.MULTILINE)
_DOT_MARKER_RE = re.compile(r"^[ \t]*(\d{1,3})\.(?:[ \t]+|[ \t]*\n)", re.MULTILINE)

# Upper-case letters used in initials, including accented ones (Ö, Ç, Ł, Š).
_UP = "A-ZÀ-ÖØ-ÞĆČĐĘĚİŁŃŇŐŘŚŞŠŢŤŮŰŹŻŽ"
_PARTICLE = r"(?:(?:van|von|de|del|della|der|den|da|di|du|dos|le|la|el|al|bin|ter)[ \t]+)"
_NAME = r"[^\W\d_a-z](?:[^\W\d_]|['’\-])+"
_SURNAME = rf"{_PARTICLE}{{0,3}}{_NAME}(?:[ \t]+{_NAME}){{0,2}}"

# A line that opens with an author name: "Surname, A." / "Surname AB," /
# "Surname, John, and Jane Doe" or "Surname, John. Title" (MLA, Chicago).
_AUTHOR_START_RE = re.compile(
    rf"^(?:{_SURNAME},[ \t]*(?:[{_UP}]\.|[A-Z][a-z]+(?:[ \t]+[A-Z]\.)?"
    rf"(?=,?[ \t]+(?:and|&)[ \t]+[A-Z][\w'’\-]*\.?[ \t]+[A-Z]|,[ \t]+et al|\.[ \t]+[\"“A-Z(\d]))"
    rf"|{_SURNAME}[ \t]+[{_UP}]{{1,3}}(?=[,.]|[ \t]*\()"
    r"|[—–\-]{3})"
)
# A line that opens with authors or an organisation followed by the year.
_DATED_START_RE = re.compile(
    rf"^(?=[A-Z]|[^\W\d_a-z]|{_PARTICLE})[^()\n\"“]{{2,120}}?\((?:(?:19|20)\d{{2}}[a-z]?|n\.d\.)[^)]{{0,30}}\)"
)

_DOI_OR_URL_RE = re.compile(r"(?:https?://|www\.|10\.\d{4,}/)\S*", re.IGNORECASE)
_DATED_RE = re.compile(r"\b(?:19|20)\d{2}[a-z]?\b|\bn\.d\.|\bin press\b", re.IGNORECASE)
_PAREN_YEAR_RE = re.compile(r"\(((?:19|20)\d{2})[a-z]?(?:,[^)]{0,30})?\)")

# Above this length, or with two DOIs, an entry is really several references.
MAX_ENTRY_CHARS = 1500
_DOI_RE = re.compile(r"10\.\d{4,}/[^\s\"<>]+")


def clean_text(text: str) -> str:
    """Remove invisible characters that break DOI and title matching."""
    return _INVISIBLE_RE.sub("", text)


# BioMed Central prints a "Ready to submit your research?" box on the last page,
# which PDF extraction can drop into the middle of the reference list.
_ADVERT_RE = re.compile(
    r"(?:^[^\n]{0,4}\n)*[^\n]{0,4}fast, convenient online submission.{0,900}?"
    r"(?:Choose BMC and benefit from:\s*(?:\?\s*)?){2}",
    re.IGNORECASE | re.DOTALL | re.MULTILINE,
)


def reference_block(text: str) -> Optional[str]:
    """Text of the reference list, or None if the document has no heading.

    Only a heading on its own line counts: the word "references" at the end of
    a title or sentence must not turn body text into a "reference list".
    """
    headings = list(HEADING_RE.finditer(text)) or list(_INLINE_HEADING_RE.finditer(text))
    if not headings:
        return None
    block = _ADVERT_RE.sub("", text[headings[-1].end():])
    end = _END_RE.search(block)
    if end and block[:end.start()].strip():
        block = block[:end.start()]
    return block.strip("\n")


def split_entries(block: str, paragraphs: bool = False) -> list[str]:
    """Split a reference list into one string per reference.

    ``paragraphs`` is True for formats where each paragraph is one reference
    (Word, including lists numbered automatically by Word).
    """
    numbered = _split_numbered(block)
    if numbered is not None:
        return numbered
    chunks = [c.strip() for c in re.split(r"\n[ \t]*\n", block) if c.strip()]
    if paragraphs:
        return chunks
    # Text, Markdown and PDF: trust blank lines when most chunks look like one
    # entry each. A PDF page break also leaves a blank line, and a page of
    # references opens like an entry but holds many.
    if (len(chunks) > 1
            and sum(map(_opens_entry, chunks)) >= 0.8 * len(chunks)
            and sum(len(_split_lines(c)) == 1 for c in chunks) >= 0.8 * len(chunks)):
        return chunks
    return _split_lines(block)


def _split_numbered(block: str) -> Optional[list[str]]:
    for pattern in (_BRACKET_MARKER_RE, _DOT_MARKER_RE):
        markers = []
        expected = 1
        for m in pattern.finditer(block):
            number = int(m.group(1))
            # Markers must count upwards from 1, so that a wrapped line
            # starting "2023. " or "(2020)" is not read as a new entry.
            if expected <= number <= expected + 2:
                markers.append(m)
                expected = number + 1
        if not markers or int(markers[0].group(1)) != 1 or markers[0].start() > 200:
            continue
        ends = [m.start() for m in markers[1:]] + [len(block)]
        return [block[m.end():end].strip() for m, end in zip(markers, ends)]
    return None


def _opens_entry(line: str) -> bool:
    return bool(_AUTHOR_START_RE.match(line) or _DATED_START_RE.match(line))


def _split_lines(block: str) -> list[str]:
    entries: list[list[str]] = []
    for raw_line in block.splitlines():
        line = raw_line.strip()
        if not line or re.fullmatch(r"\d{1,4}|Page \d+ of \d+", line):
            continue
        if not entries or (_opens_entry(line) and _is_complete(entries[-1], line)):
            entries.append([line])
        else:
            entries[-1].append(line)
    return ["\n".join(e) for e in entries]


def _is_complete(lines: list[str], next_line: str) -> bool:
    """Whether the entry so far can end before ``next_line``."""
    text = " ".join(lines)
    # A word hyphenated or a phrase left open across the line break.
    if re.search(r"(?:[,&:;\-\u2010\u2011]|\band|\bIn|\bvan|\bde)$", text):
        return False
    if _DATED_START_RE.match(next_line):
        return True
    if text.endswith("/"):  # probably a URL wrapped onto the next line
        return False
    return bool(_DATED_RE.search(text) or _DOI_OR_URL_RE.search(text))


def looks_merged(entry: str) -> bool:
    """True when one "entry" evidently holds more than one reference."""
    if len(entry) > MAX_ENTRY_CHARS:
        return True
    return len({d.rstrip(".,;)") for d in _DOI_RE.findall(entry)}) > 1


def publication_year(entry: str) -> Optional[str]:
    """The year the reference says the work was published."""
    # DOIs and URLs carry digit runs of their own: arXiv 2005.14165 is a 2020
    # paper, not a 2005 one.
    text = re.sub(r"\barXiv\s*:\s*\d{4}\.\d{4,}(?:v\d+)?", " ", entry, flags=re.IGNORECASE)
    text = re.sub(r"\bDOI\s*:\s*", " ", text, flags=re.IGNORECASE)
    text = _DOI_OR_URL_RE.sub(" ", text)

    # Author-date styles put the year right after the authors.
    dated = _PAREN_YEAR_RE.search(text)
    if dated and author_surnames(entry):
        head = text[:dated.start()]
        if not re.search(r"[\"“‘]", head) and _is_author_list(head):
            return dated.group(1)

    candidates = []
    for m in re.finditer(r"\b(?:19|20)\d{2}(?=[a-z]?\b)", text):
        before = text[max(0, m.start() - 10):m.start()]
        if re.search(r"(?:p\.|pp\.|vol\.|no\.|[-–—])\s*$", before, re.IGNORECASE):
            continue
        # ...or the start of a page range: "(2022) 2049-2065".
        if re.match(r"\s*[-–—]\s*\d", text[m.end():m.end() + 4]):
            continue
        candidates.append(m.group(0))
    # Otherwise the publication year comes near the end of the entry, after a
    # venue name that may embed an earlier year.
    return candidates[-1] if candidates else None


# ---------------------------------------------------------------------------
# Authors
# ---------------------------------------------------------------------------

_INITIALS = rf"(?:[{_UP}]\.[ \t\-]*){{1,4}}"
# APA / Harvard: "Surname, A. B."
_APA_AUTHOR_RE = re.compile(rf"({_SURNAME}),[ \t]*{_INITIALS}")
# Vancouver / Springer: "Surname AB"
_VAN_AUTHOR_RE = re.compile(rf"^({_SURNAME})[ \t]+[{_UP}]{{1,3}}\.?$")
# IEEE: "A. B. Surname"
_IEEE_AUTHOR_RE = re.compile(rf"^{_INITIALS}({_SURNAME})$")


def _name_list(segment: str) -> list[str]:
    parts = re.split(r",\s*(?:and\s+|&\s*)?|\s+and\s+|\s*[&;]\s*", segment)
    return [p.strip() for p in parts if p.strip()]


def _surnames_in(segment: str) -> list[str]:
    """Surnames from a string that holds only an author list, else []."""
    segment = re.sub(r"\s+", " ", segment).strip()
    segment = re.sub(r"\(eds?\.?\)", "", segment, flags=re.IGNORECASE)
    segment = re.sub(r",?\s*\bet al\b\.?", "", segment).strip(" ,;:")
    if not segment or len(segment) > 1500:
        return []

    apa = _APA_AUTHOR_RE.findall(segment)
    if apa:
        rest = _APA_AUTHOR_RE.sub("", segment)
        if not re.sub(r"(?:\band\b|[\s,;&.…])+", "", rest):
            return [s.strip() for s in apa]

    # Chicago / MLA with initials: only the first name is inverted,
    # "Surname, A., B. Second, and C. Third".
    first = re.match(rf"({_SURNAME}),[ \t]*{_INITIALS}", segment)
    if first:
        others = [_IEEE_AUTHOR_RE.match(n) for n in _name_list(segment[first.end():])]
        if others and all(others):
            return [first.group(1).strip()] + [m.group(1).strip() for m in others]

    names = _name_list(segment)
    found = []
    for name in names:
        m = _VAN_AUTHOR_RE.match(name) or _IEEE_AUTHOR_RE.match(name)
        if not m:
            return []
        found.append(m.group(1).strip())
    return found


def _is_author_list(segment: str) -> bool:
    return bool(_surnames_in(segment))


def author_surnames(entry: str) -> list[str]:
    """Author surnames named by a reference, or [] when they cannot be read
    with confidence (organisations, unusual styles). An empty list means "not
    checked", never "no authors"."""
    text = re.sub(r"\s+", " ", clean_text(entry)).strip()
    # A hyphenated surname broken across lines: "Guerrero-\nDib".
    text = re.sub(r"(?<=\w)([-\u2010\u2011]) (?=\w)", r"\1", text)
    text = re.sub(r"^(?:\[\d+\]|\(\d+\)|\d{1,3}\.)\s*", "", text)

    # Author-date: everything before "(2020)".
    dated = _PAREN_YEAR_RE.search(text)
    if dated:
        found = _surnames_in(text[:dated.start()])
        if found:
            return found

    # Quoted title (IEEE, MLA, Chicago): everything before the quote.
    quote = re.search(r"[\"“‘]", text)
    if quote:
        head = text[:quote.start()].strip(" ,.")
        # Chicago author-date puts the year between authors and title.
        head = re.sub(r"[.,]?\s*\b(?:19|20)\d{2}[a-z]?$", "", head).strip(" ,.")
        found = _surnames_in(head) or _surnames_in(head + ".")
        if found:
            return found
        # MLA / Chicago: "Surname, John, and Jane Doe."
        first = re.match(rf"({_SURNAME}), [A-Z][a-z]+", head)
        if first:
            second = re.match(
                rf"(?:\s[{_UP}]\.)?,? and (?:[^\W\d_][\w'’\-]*\.? ){{1,3}}?({_NAME})$",
                head[first.end():])
            return [first.group(1)] + ([second.group(1)] if second else [])

    # Vancouver: "Surname AB, Surname CD. Title."
    vancouver = re.match(
        rf"((?:{_SURNAME} [{_UP}]{{1,3}}, )*{_SURNAME} [{_UP}]{{1,3}})(?:, et al)?\. ", text)
    if vancouver:
        return _surnames_in(vancouver.group(1))
    return []


def fold(name: str) -> str:
    """Lower-case a name and drop accents, spaces and punctuation."""
    name = name.lower().translate(str.maketrans(
        {"ı": "i", "ø": "o", "ł": "l", "đ": "d", "ß": "ss", "æ": "ae", "œ": "oe"}))
    decomposed = unicodedata.normalize("NFKD", name)
    return "".join(c for c in decomposed if c.isalnum())
