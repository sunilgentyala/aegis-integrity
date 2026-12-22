"""Tests for per-venue guideline compliance checking."""

from aegis.detectors.math_formula import MathFormulaChecker
from aegis.detectors.grammar import GrammarLanguageChecker
from aegis.guidelines.checker import GuidelineComplianceChecker
from aegis.guidelines.profiles import (
    DEFAULT_GUIDELINE_VENUES, GUIDELINE_PROFILES, resolve_guideline_profiles,
)

_GRAMMAR = GrammarLanguageChecker(use_spacy=False)
_MATH = MathFormulaChecker()


def _run_check(text: str, venues=None):
    grammar_result = _GRAMMAR.analyze(text)
    math_result = _MATH.analyze("paper.pdf", "pdf", text)
    checker = GuidelineComplianceChecker(
        math_result=math_result, grammar_result=grammar_result,
        full_text=text, word_count=len(text.split()),
    )
    return checker.check_all(venues)


class TestProfileRegistry:

    def test_all_seven_venues_present(self):
        assert set(GUIDELINE_PROFILES.keys()) == {
            "IEEE", "ACM", "BCS", "IET", "ISACA", "ELSEVIER", "SPRINGER", "IOP",
        }

    def test_default_venues_matches_registry(self):
        assert set(DEFAULT_GUIDELINE_VENUES) == set(GUIDELINE_PROFILES.keys())

    def test_resolve_defaults_to_all_venues(self):
        profiles = resolve_guideline_profiles(None)
        assert {p.key for p in profiles} == set(DEFAULT_GUIDELINE_VENUES)

    def test_resolve_subset_case_insensitive(self):
        profiles = resolve_guideline_profiles(["ieee", "Isaca"])
        assert {p.key for p in profiles} == {"IEEE", "ISACA"}


class TestScansRunSeparately:

    def test_each_requested_venue_gets_its_own_result(self):
        results = _run_check("A plain sentence with no notable issues here.",
                              ["IEEE", "ACM", "BCS", "IET", "ISACA", "ELSEVIER", "SPRINGER", "IOP"])
        assert set(results.keys()) == {"IEEE", "ACM", "BCS", "IET", "ISACA", "ELSEVIER", "SPRINGER", "IOP"}
        for venue, res in results.items():
            assert res.venue == venue
            assert res.source_name  # every venue must cite its own source
            assert res.source_url.startswith("http")

    def test_venue_specific_divergence_on_spelling(self):
        # UK spelling should read differently against IEEE/ACM/ISACA (US)
        # vs BCS/IET (UK) -- this is the core "checked separately" property.
        text = "We analyse the colour of the observed behaviour in detail."
        results = _run_check(text, ["IEEE", "BCS"])
        spelling_ieee = next(c for c in results["IEEE"].checks if "Spelling" in c.rule)
        spelling_bcs = next(c for c in results["BCS"].checks if "Spelling" in c.rule)
        assert spelling_ieee.status == "NEEDS_REVIEW"
        assert spelling_bcs.status == "PASS"


class TestContractionRule:

    def test_ieee_flags_contractions_bcs_does_not(self):
        text = "It's clear that we don't need this additional step at all."
        results = _run_check(text, ["IEEE", "BCS"])
        contraction_ieee = next(c for c in results["IEEE"].checks if c.rule == "Contractions")
        contraction_bcs = next(c for c in results["BCS"].checks if c.rule == "Contractions")
        assert contraction_ieee.status == "NEEDS_REVIEW"
        assert contraction_bcs.status == "PASS"


class TestIsacaSpecificRules:

    def test_first_person_flagged_only_for_isaca(self):
        text = "I believe this approach works well for most practitioners."
        results = _run_check(text, ["IEEE", "ISACA"])
        person_ieee = next(c for c in results["IEEE"].checks if "person" in c.rule.lower())
        person_isaca = next(c for c in results["ISACA"].checks if "person" in c.rule.lower())
        assert person_ieee.status == "NOT_ENOUGH_DATA"
        assert person_isaca.status == "NEEDS_REVIEW"

    def test_word_count_only_checked_for_isaca(self):
        text = "Short draft." * 5
        results = _run_check(text, ["IEEE", "ISACA"])
        wc_ieee = next(c for c in results["IEEE"].checks if "word count" in c.rule.lower())
        wc_isaca = next(c for c in results["ISACA"].checks if "word count" in c.rule.lower())
        assert wc_ieee.status == "NOT_ENOUGH_DATA"
        assert wc_isaca.status == "NEEDS_REVIEW"


class TestElsevierSpecificRules:

    def test_either_spelling_variant_passes_us_and_uk(self):
        us_text = "We analyze the color of the observed behavior in detail."
        uk_text = "We analyse the colour of the observed behaviour in detail."
        for text in (us_text, uk_text):
            results = _run_check(text, ["ELSEVIER"])
            spelling = next(c for c in results["ELSEVIER"].checks if "Spelling" in c.rule)
            assert spelling.status == "PASS"

    def test_either_spelling_variant_flags_mixed(self):
        text = "We analyse the color of the observed behaviour in detail."
        results = _run_check(text, ["IEEE", "ELSEVIER"])
        spelling_ieee = next(c for c in results["IEEE"].checks if "Spelling" in c.rule)
        spelling_elsevier = next(c for c in results["ELSEVIER"].checks if "Spelling" in c.rule)
        assert spelling_ieee.status == "NEEDS_REVIEW"
        assert spelling_elsevier.status == "NEEDS_REVIEW"

    def test_credit_statement_required_only_for_elsevier(self):
        text = "This paper has no author-contribution section at all."
        results = _run_check(text, ["IEEE", "ELSEVIER"])
        credit_ieee = next(c for c in results["IEEE"].checks if "CRediT" in c.rule)
        credit_elsevier = next(c for c in results["ELSEVIER"].checks if "CRediT" in c.rule)
        assert credit_ieee.status == "NOT_ENOUGH_DATA"
        assert credit_elsevier.status == "NEEDS_REVIEW"

    def test_credit_statement_detected_when_present(self):
        text = ("Some body text.\n\n"
                "CRediT authorship contribution statement\n"
                "Jane Doe: Conceptualization, Writing - Original Draft.")
        results = _run_check(text, ["ELSEVIER"])
        credit = next(c for c in results["ELSEVIER"].checks if "CRediT" in c.rule)
        assert credit.status == "PASS"

    def test_conflict_of_interest_and_data_availability_missing(self):
        text = "A short manuscript with none of the required Elsevier sections."
        results = _run_check(text, ["ELSEVIER"])
        coi = next(c for c in results["ELSEVIER"].checks
                    if "Competing Interest" in c.rule)
        data = next(c for c in results["ELSEVIER"].checks
                    if "Data Availability" in c.rule)
        assert coi.status == "NEEDS_REVIEW"
        assert data.status == "NEEDS_REVIEW"

    def test_conflict_of_interest_and_data_availability_present(self):
        text = ("Declaration of competing interest\n"
                "The authors declare no competing financial interests.\n\n"
                "Data availability\n"
                "Data will be made available on request.")
        results = _run_check(text, ["ELSEVIER"])
        coi = next(c for c in results["ELSEVIER"].checks
                    if "Competing Interest" in c.rule)
        data = next(c for c in results["ELSEVIER"].checks
                    if "Data Availability" in c.rule)
        assert coi.status == "PASS"
        assert data.status == "PASS"

    def test_highlights_within_limits_passes(self):
        text = ("Highlights\n"
                "- A novel L1L2R2 regularisation method is proposed.\n"
                "- Ensemble hyperparameter tuning improves accuracy notably.\n"
                "- The model outperforms prior state-of-the-art baselines.\n\n"
                "1. Introduction\nBody text follows here.")
        results = _run_check(text, ["ELSEVIER"])
        highlights = next(c for c in results["ELSEVIER"].checks if "Highlights" in c.rule)
        assert highlights.status == "PASS"

    def test_highlights_too_few_bullets_needs_review(self):
        text = ("Highlights\n"
                "- Only one bullet point here.\n\n"
                "1. Introduction\nBody text follows here.")
        results = _run_check(text, ["ELSEVIER"])
        highlights = next(c for c in results["ELSEVIER"].checks if "Highlights" in c.rule)
        assert highlights.status == "NEEDS_REVIEW"

    def test_highlights_not_required_for_other_venues(self):
        text = "Highlights\n- One bullet.\n\n1. Introduction\nBody text follows here."
        results = _run_check(text, ["IEEE"])
        highlights = next(c for c in results["IEEE"].checks if "Highlights" in c.rule)
        assert highlights.status == "NOT_ENOUGH_DATA"


class TestOverallStatus:

    def test_overall_needs_review_when_any_check_needs_review(self):
        text = "It's a bad example, don't you think?"
        results = _run_check(text, ["IEEE"])
        assert results["IEEE"].overall_status == "NEEDS_REVIEW"

    def test_never_reports_fail(self):
        # These are advisory style checks, never adjudicated pass/fail --
        # overall_status must only ever be one of these three values.
        text = "It's a bad example, don't you think? I really do."
        results = _run_check(text, list(DEFAULT_GUIDELINE_VENUES))
        assert "ELSEVIER" in results
        for res in results.values():
            assert res.overall_status in ("COMPLIANT", "NEEDS_REVIEW", "NOT_ENOUGH_DATA")
            for check in res.checks:
                assert check.status in ("PASS", "NEEDS_REVIEW", "NOT_ENOUGH_DATA")


class TestElsevierWritingPattern:
    """Pattern checks measured on two Information Fusion 139 (2027) papers."""

    GOOD = (
        "Abstract\n" + " ".join(["This study examines a fusion rule under uncertain provenance and reports measured results."] * 8) +
        "\nKeywords:\nInformation fusion\nProvenance\n\n1. Introduction\nWe study evidence fusion [1]. Our contributions are listed here. "
        "The rest of the paper is organized as follows. Section 2 reviews related work [2].\n\n2. Related work\nPrior work is discussed [3].\n\n"
        "3. Method\nThe method has a limitation. Another limitation is stated.\n\n4. Conclusions\nWe conclude.\n\n"
        "Corresponding author: A. Author\nCRediT authorship contribution statement\nA. Author: Writing.\n"
        "Declaration of competing interest\nNone.\nDeclaration of generative AI and AI-assisted technologies in the manuscript preparation process\nNone used.\n"
        "Data availability\nOn request.\n\nReferences\n[1] A. Author, Title one, J. Test 1 (2025) 1-2.\n[2] B. Author, Title two, J. Test 2 (2025) 3-4.\n"
        "[3] C. Author, Title three, J. Test 3 (2025) 5-6.\n"
    )

    def _result(self, text):
        checks = _run_check(text, ["ELSEVIER"])["ELSEVIER"].checks
        return {c.rule: c for c in checks}

    def test_good_skeleton_passes_core_checks(self):
        r = self._result(self.GOOD)
        for rule in ("Introduction ends with a roadmap sentence", "Introduction states the contributions",
                     "Declarations present and ordered like the published papers",
                     "Numbered references by first citation, all cited, all resolved"):
            assert r[rule].status == "PASS", (rule, r[rule].detail)

    def test_em_dash_flagged(self):
        r = self._result(self.GOOD.replace("We conclude.", "We conclude — briefly."))
        assert r["No em or en dashes in running text"].status == "NEEDS_REVIEW"

    def test_missing_genai_declaration_flagged(self):
        text = self.GOOD.replace("Declaration of generative AI and AI-assisted technologies in the manuscript preparation process\nNone used.\n", "")
        assert self._result(text)["Declarations present and ordered like the published papers"].status == "NEEDS_REVIEW"

    def test_out_of_order_citations_flagged(self):
        text = self.GOOD.replace("We study evidence fusion [1].", "We study evidence fusion [2].")
        assert self._result(text)["Numbered references by first citation, all cited, all resolved"].status == "NEEDS_REVIEW"

    def test_other_venues_do_not_run_house_style(self):
        assert "No em or en dashes in running text" not in {c.rule for c in _run_check(self.GOOD, ["IEEE"])["IEEE"].checks}


def _springer_paper(abstract_words: int, keywords: str) -> str:
    abstract = " ".join(["method"] * abstract_words)
    return (f"A Sample Title\n\nAbstract\n{abstract}\n\nKeywords: {keywords}\n\n"
            "1 Introduction\nWe study the problem (Smith 2020).\n")


class TestSpringerProfile:

    def test_profile_cites_official_source_and_rules(self):
        p = GUIDELINE_PROFILES["SPRINGER"]
        assert p.source_url.startswith("https://www.springer.com/")
        assert p.abstract_word_range == (150, 250)
        assert p.keyword_count_range == (4, 6)
        assert p.citation_style == "varies"

    def test_abstract_and_keywords_within_range_pass(self):
        text = _springer_paper(200, "federated learning, anomaly detection, edge, privacy")
        checks = {c.rule: c for c in _run_check(text, ["SPRINGER"])["SPRINGER"].checks}
        assert checks["Abstract length"].status == "PASS"
        assert checks["Keyword count"].status == "PASS"

    def test_short_abstract_and_too_many_keywords_need_review(self):
        text = _springer_paper(60, "a, b, c, d, e, f, g")
        checks = {c.rule: c for c in _run_check(text, ["SPRINGER"])["SPRINGER"].checks}
        assert checks["Abstract length"].status == "NEEDS_REVIEW"
        assert checks["Keyword count"].status == "NEEDS_REVIEW"

    def test_other_venues_do_not_check_abstract_or_keywords(self):
        text = _springer_paper(60, "a, b")
        checks = {c.rule: c for c in _run_check(text, ["IEEE"])["IEEE"].checks}
        assert checks["Abstract length"].status == "NOT_ENOUGH_DATA"
        assert checks["Keyword count"].status == "NOT_ENOUGH_DATA"


def _iop_paper(abstract: str, tail: str = "") -> str:
    return f"A Sample Title\n\nAbstract\n{abstract}\n\n1 Introduction\nWe study it [1].\n{tail}"


class TestIOPProfile:

    def _checks(self, text):
        return {c.rule: c.status for c in _run_check(text, ["IOP"])["IOP"].checks}

    def test_complete_paper_passes(self):
        text = _iop_paper("We study a solver.", "Funding\nNo external funding.\n"
                          "Conflict of interest\nNone.\nData availability statement\nOn request.\n")
        checks = self._checks(text)
        assert checks["Abstract length"] == "PASS"
        assert checks["Funding disclosure"] == "PASS"
        assert checks["Data Availability Statement"] == "PASS"
        assert checks["Declaration of Competing Interest"] == "PASS"

    def test_long_abstract_with_citation_and_no_statements_flagged(self):
        checks = self._checks(_iop_paper("word " * 301 + "[2] see Table 1"))
        assert checks["Abstract length"] == "NEEDS_REVIEW"
        assert checks["Abstract free of references, table/figure numbers and displayed equations"] == "NEEDS_REVIEW"
        assert checks["Funding disclosure"] == "NEEDS_REVIEW"
        assert checks["Data Availability Statement"] == "NEEDS_REVIEW"

    def test_competing_interests_heading_accepted(self):
        text = _iop_paper("We study a solver.", "Competing interests\nThe authors declare no competing interests.\n")
        assert self._checks(text)["Declaration of Competing Interest"] == "PASS"
