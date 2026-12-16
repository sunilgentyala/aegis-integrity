"""
Reference lists in styles other than "[1] ...", and the checks that depend on
reading them. Most cases come from an external review of v3.7.0.
No test touches the network.
"""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from aegis.core import references as R
from aegis.core.document import DocumentParser, ParsedReference
from aegis.core.pipeline import AEGISPipeline, PipelineConfig
from aegis.detectors.citation import CitationIntegrityDetector


def _parse(text):
    return DocumentParser()._extract_references_heuristic(text)


STYLES = {
    "apa": (
        "Arden, T., Brook, L., & Çelik, Ö. (2020). Testing support tools. Journal of\n"
        "Testing, 17(1), 46. https://doi.org/10.1000/a1\n"
        "Hallorand, M., & Brezovan, J. (2023). Redesigning examinations. Journal of\n"
        "Testing, 19, 17. https://doi.org/10.1000/a2\n"
        "Quill, S. (2022). Version histories as evidence. Forensics, 6(2), 14-29.\n",
        [["Arden", "Brook", "Çelik"], ["Hallorand", "Brezovan"], ["Quill"]],
        ["2020", "2023", "2022"],
    ),
    "harvard_springer": (
        "Anderson N, Belavy DL (2023) AI did not write this. Sport Med 9:e001568.\n"
        "Bender EM, Gebru T, McMillan-Major A (2021) On the dangers of parrots. In:\n"
        "Proceedings of FAccT. ACM, New York, pp 610-623.\n"
        "van Oijen V. (2023). Text detectors: do they work? SURF Communities.\n"
        "https://communities.example.org/ai-\n"
        "detectors. Accessed 8 May 2023\n"
        "OpenAI. (2023). February version. https://chat.example.com/\n"
        "OpenAI. (2023). A new classifier. https://example.com/classifier\n",
        [["Anderson", "Belavy"], ["Bender", "Gebru", "McMillan-Major"],
         ["van Oijen"], [], []],
        ["2023", "2021", "2023", "2023", "2023"],
    ),
    "mla": (
        'Smith, John, and Jane Doe. "A Study of Things." Journal of Things, vol. 3,\n'
        "2019, pp. 1-9.\n"
        'Garcia, Maria. "Another Study of Things." Journal of Things, vol. 4, 2020.\n',
        [["Smith", "Doe"], ["Garcia"]],
        ["2019", "2020"],
    ),
    "vancouver_unnumbered": (
        "Smith AB, Jones CD. A study of clinical things. J Clin Things. 2019;3:1-9.\n"
        "Kumar R. Another study of clinical things. J Clin Things. 2020;4:10-19.\n",
        [["Smith", "Jones"], ["Kumar"]],
        ["2019", "2020"],
    ),
}


@pytest.mark.parametrize("style", sorted(STYLES))
def test_unnumbered_styles_are_split_per_reference(style):
    body, authors, years = STYLES[style]
    refs = _parse("Intro.\n\nReferences\n" + body)
    assert [r.authors for r in refs] == authors
    assert [r.year for r in refs] == years


def test_numbered_list_is_not_split_on_a_wrapped_year():
    refs = _parse("References\n[1] A. Author, \"A title here,\" J, 2020.\n"
                  "[2] B. Writer, \"Another title,\" Conf.\n2023. pp. 1-4.\n")
    assert len(refs) == 2


def test_word_list_numbered_by_word_is_one_entry_per_paragraph(tmp_path):
    docx = pytest.importorskip("docx")
    doc = docx.Document()
    doc.add_paragraph("Some title")
    doc.add_heading("References", 1)
    doc.add_paragraph("Tools for testing, a report of 2020, with no author.",
                      style="List Number")
    doc.add_paragraph("World Health Organization. Guidance on things. 2021.",
                      style="List Number")
    path = tmp_path / "p.docx"
    doc.save(path)
    assert len(DocumentParser().parse(path).references) == 2


def test_word_references_at_the_end_of_a_title_is_not_a_heading():
    text = ("A tool that checks references\n\nThis body sentence is private and "
            "must never be sent to any service at all.\n")
    assert _parse(text) == []
    refs = _parse(text + "\nReferences\n[1] A. Author, \"A title,\" J, 2020.\n")
    assert len(refs) == 1
    assert "private" not in refs[0].raw


def test_list_stops_at_the_publishers_note():
    refs = _parse("References\nSmith, A. (2020). A title of work. Journal, 1, 2.\n"
                  "Publisher's Note\nThe publisher remains neutral.\n")
    assert len(refs) == 1
    assert "neutral" not in refs[0].raw


def test_zero_width_spaces_do_not_hide_a_doi():
    refs = _parse("References\nSmith, A. (2020). A title. "
                  "https://​doi.​org/​10.​1145/​34421​88.​34459​22\n")
    assert refs[0].doi == "10.1145/3442188.3445922"


def test_doi_wrapped_after_the_slash():
    assert DocumentParser()._extract_doi(
        "https://doi.org/10.1136/\nbmjsem-2023-001568") == "10.1136/bmjsem-2023-001568"


@pytest.mark.parametrize("entry", [
    "T. Brown, \"Few-shot learners,\" arXiv, 2020. https://doi.org/10.48550/arXiv.2005.14165",
    "Brown, T. (2020). Few-shot learners. https://doi.org/10.48550/arXiv.2005.14165",
    "T. Brown, Few-shot learners, arXiv:2005.14165, 2020.",
])
def test_year_is_not_read_from_an_arxiv_identifier(entry):
    assert R.publication_year(entry) == "2020"


# ---------------------------------------------------------------------------
# Verdicts
# ---------------------------------------------------------------------------

def _reply(message, status=200):
    return SimpleNamespace(status_code=status, headers={}, json=lambda: {"message": message})


def _record(title, families, year=2023, doi="10.1000/real"):
    return {"title": [title], "DOI": doi,
            "author": [{"family": f, "given": "A"} for f in families],
            "issued": {"date-parts": [[year]]}}


def _check(entry, record, detector=None):
    ref = _parse("References\n" + entry + "\n")[0]
    det = detector or CitationIntegrityDetector()
    search = lambda url, **kw: _reply(
        {"items": [record]} if "params" in kw else record)
    with patch.object(det, "_get", side_effect=search):
        return det._verify_one(ref), ref


def test_invented_authors_on_a_real_title_and_doi_are_flagged():
    verdict, _ = _check(
        "Hallorand, M., & Brezovan, J. (2023). Recommendations on ethical use of AI. "
        "https://doi.org/10.1000/real",
        _record("Recommendations on ethical use of AI", ["Foltýnek", "Bjelobaba"]))
    assert verdict.verdict == "MISMATCH"
    assert any("First-author mismatch" in i for i in verdict.issues)


def test_invented_later_authors_are_flagged():
    verdict, _ = _check(
        "Foltýnek, T., Hallorand, M., & Brezovan, J. (2023). Recommendations on "
        "ethical use. https://doi.org/10.1000/real",
        _record("Recommendations on ethical use", ["Foltýnek", "Bjelobaba", "Khan"]))
    assert verdict.verdict == "MISMATCH"


def test_accents_and_particles_do_not_cause_an_author_mismatch():
    verdict, _ = _check(
        "Razi, S., & Oijen, V. (2023). Testing of detection tools. "
        "https://doi.org/10.1000/real",
        _record("Testing of detection tools", ["Razı", "van Oijen"]))
    assert verdict.verdict == "VALID"


def test_invented_reference_without_doi_is_not_matched_to_a_similar_real_one():
    verdict, ref = _check(
        "Tarnowell, E., & Ishiguren, B. (2023). Testing of detection tools for "
        "AI-generated images. Journal, 19.",
        _record("Testing of detection tools for AI-generated text", ["Weber-Wulff"]))
    assert verdict.verdict == "NO_DOI"
    assert verdict.claimed_title.endswith("images")
    assert "different authors" in verdict.issues[0]
    assert ref.doi is None  # the reference itself is left as written


def test_title_match_with_the_same_authors_is_still_found():
    verdict, ref = _check(
        "Weber-Wulff, D. (2023). Testing of detection tools for AI-generated text. "
        "Journal, 19.",
        _record("Testing of detection tools for AI-generated text", ["Weber-Wulff"]))
    assert verdict.verdict == "VALID"
    assert ref.doi is None


def test_a_later_repost_is_not_used_to_fault_the_year():
    verdict, _ = _check(
        "Vaswani, A. (2017). Attention is all you need. Proceedings of NIPS.",
        _record("Attention is all you need", ["Vaswani"], year=2025))
    assert verdict.verdict == "NO_DOI"


def test_arxiv_doi_title_is_checked_and_shown():
    ref = _parse("References\nBorji, A. (2023). A completely invented study of "
                 "penguins. https://doi.org/10.48550/arXiv.2302.03494\n")[0]
    det = CitationIntegrityDetector()

    def get(url, **kw):
        if url.endswith("/agency"):
            return _reply({"agency": {"id": "datacite"}})
        if url.startswith(det.DATACITE_BASE):
            return SimpleNamespace(status_code=200, headers={}, json=lambda: {"data": {"attributes": {
                "titles": [{"title": "A categorical archive of chatbot failures"}],
                "creators": [{"familyName": "Borji", "givenName": "Ali"}],
                "publicationYear": 2023}}})
        return _reply({}, 404)

    with patch.object(det, "_get", side_effect=get):
        verdict = det._verify_one(ref)
    assert verdict.verdict == "MISMATCH"
    assert "penguins" in verdict.claimed_title


# ---------------------------------------------------------------------------
# A list that cannot be read is reported, not judged
# ---------------------------------------------------------------------------

def test_unreadable_reference_list_is_reported(tmp_path):
    merged = " ".join(
        f"some words and https://doi.org/10.1000/x{i} then" for i in range(6))
    path = tmp_path / "p.txt"
    path.write_text("Body text.\n\nReferences\n" + merged + "\n", encoding="utf-8")
    report = AEGISPipeline(PipelineConfig(
        run_ai_detector=False, run_semantic=False, citation_offline=True,
        citation_network_offline=True, venue_offline=True,
    )).analyze(str(path))
    assert report.citation_verdicts == []
    assert report.detector_status["citation"]["status"] == "unavailable"
    assert any("NOT checked" in f for f in report.flags)


def test_offline_mode_keeps_the_dois_it_read():
    ref = _parse("References\nSmith, A. (2020). A title. https://doi.org/10.1000/a1\n")[0]
    verdict = CitationIntegrityDetector(offline=True)._verify_one(ref)
    assert verdict.doi == "10.1000/a1"
    assert verdict.verdict == "UNRESOLVABLE"


def test_low_coverage_does_not_hide_several_confirmed_problems():
    def summary(*kinds):
        return CitationIntegrityDetector().summary(
            [SimpleNamespace(verdict=k, doi=None) for k in kinds])

    assert summary(*["HALLUCINATED"] * 2, *["NO_DOI"] * 4)["assessment"] == "ASSESSED"
    assert summary("HALLUCINATED", *["NO_DOI"] * 5)["assessment"] == "INCONCLUSIVE"


def test_doi_and_surname_wrapped_at_a_hyphen():
    refs = _parse("References\nGuerrero-\nDib, J. (2022). A title. https://doi.org/10.1007/s40979-\n024-99872-1\n")
    assert refs[0].authors == ["Guerrero-Dib"]
    assert refs[0].doi == "10.1007/s40979-024-99872-1"


def test_two_fakes_in_a_short_list_are_rated():
    summary = CitationIntegrityDetector().summary(
        [SimpleNamespace(verdict=k, doi="x") for k in ("HALLUCINATED", "HALLUCINATED", "VALID")])
    assert summary["assessment"] == "ASSESSED"
    assert summary["risk_level"] == "HIGH"


def test_alias_doi_redirect_is_followed():
    det = CitationIntegrityDetector()
    ref = _parse("References\nHoward, R. (1995). Plagiarisms and authorship. "
                 "https://doi.org/10.2307/378403\n")[0]
    record = _record("Plagiarisms and authorship", ["Howard"], year=1995)

    def get(url, **kw):
        if url.endswith("378403"):
            return SimpleNamespace(status_code=301, headers={"Location": "/works/10.58680/x"},
                                   json=lambda: {})
        assert url == det.CROSSREF_BASE + "/10.58680/x"
        return _reply(record)

    with patch.object(det, "_get", side_effect=get):
        assert det._verify_one(ref).verdict == "VALID"


def test_title_is_not_cut_at_vs_or_at_a_wrapped_hyphen():
    det = CitationIntegrityDetector(offline=True)
    title = det._extract_title_from_raw(
        "Ma, Y. (2023). AI vs. Human - analysis of scientific con\u2011\ntent. arXiv.")
    assert title == "AI vs. Human - analysis of scientific content"


def _pdf_page(first: str, second: str, year: int) -> str:
    return (f"{first}, A. ({year}). A study of one thing in detail. Journal of\n"
            f"Things, 3(1), 1-9.\n{second}, B. ({year}). A study of another thing. "
            f"Journal of\nThings, 4(2), 10-19.")


def test_page_break_does_not_turn_each_page_into_one_entry():
    block = _pdf_page("Abel", "Baker", 2019) + "\n\n" + _pdf_page("Clark", "Dunn", 2020)
    entries = R.split_entries(block)
    assert [e.split(",")[0] for e in entries] == ["Abel", "Baker", "Clark", "Dunn"]


@pytest.mark.parametrize("entry, expected", [
    ("Bonettini, M., T. Johnston-Cox, and D. Xie. 2011. “Effect of cold water "
     "immersion on muscle”. Journal of Rehabilitation 90 (5): 356-63.",
     ["Bonettini", "Johnston-Cox", "Xie"]),
    ("Connell, W., and C. LUTHANS. “Crystal Growth in Gel Media”. Bulletin of "
     "Materials Science, vol. 4, 1982.", ["Connell", "LUTHANS"]),
    ("Eastwood, L. 1981. “Early Human Experience”. Developmental Psychology 17.",
     ["Eastwood"]),
])
def test_initial_style_author_lists_are_read(entry, expected):
    assert R.author_surnames(entry) == expected


@pytest.mark.parametrize("cited, verdict", [
    ("Integration of Basic Science and Clinical Medicine", "VALID"),
    ("Integration of Basic Science", "MISMATCH"),
    ("Teaching anatomy with virtual reality headsets", "MISMATCH"),
])
def test_subtitle_may_be_left_off_but_the_main_title_may_not(cited, verdict):
    main = "Integration of Basic Science and Clinical Medicine"
    result = CitationIntegrityDetector()._build_comparison_verdict(
        ParsedReference(raw="", authors=[], year=None, title=cited, doi=None,
                        url=None, journal=None, cite_key="[1]", line_number=None),
        "10.1/x", cited, None, [], cited,
        f"{main}: The Innovative Approach of the Cadaver Biopsy Project at the "
        "Boston University School of Medicine", [], None, None, None,
        main_title=main)
    assert result.verdict == verdict


def test_wrapped_issue_number_is_not_reference_number_one():
    block = ("Arden, T. 2019. \u201cA study\u201d. Journal of Things 12\n"
             "(1): 1-17. https://doi.org/10.1000/a1.\n"
             "Brook, L. 2020. \u201cAnother study\u201d. Journal of Things 4 (2): 10-19.")
    entries = R.split_entries(block)
    assert [e.split(",")[0] for e in entries] == ["Arden", "Brook"]
