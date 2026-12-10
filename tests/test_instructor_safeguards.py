"""Retry on rate limits, the inconclusive notice, and classroom scoring."""

import random
import string
from unittest.mock import MagicMock

import requests

from aegis.detectors.batch_analyzer import BatchAnalyzer
from aegis.detectors.citation import CitationIntegrityDetector


def _detector(monkeypatch, *responses):
    det = CitationIntegrityDetector()
    session = MagicMock()
    session.get.side_effect = list(responses)
    det._session = session
    waits = []
    monkeypatch.setattr("aegis.detectors.citation.time.sleep", waits.append)
    return det, session, waits


def _response(status, headers=None):
    return MagicMock(status_code=status, headers=headers or {})


def test_rate_limit_is_retried_and_honours_retry_after(monkeypatch):
    det, session, waits = _detector(
        monkeypatch, _response(429, {"Retry-After": "5"}), _response(200))
    assert det._get("https://api.crossref.org/works/x").status_code == 200
    assert session.get.call_count == 2
    assert 4.0 <= waits[0] <= 6.0


def test_retry_gives_up_after_max_attempts(monkeypatch):
    det, session, waits = _detector(monkeypatch, *[_response(503)] * 4)
    assert det._get("https://api.crossref.org/works/x").status_code == 503
    assert session.get.call_count == det.MAX_ATTEMPTS
    assert len(waits) == det.MAX_ATTEMPTS - 1


def test_timeout_is_retried(monkeypatch):
    det, session, _ = _detector(
        monkeypatch, requests.exceptions.Timeout(), _response(404))
    assert det._get("https://api.crossref.org/works/x").status_code == 404
    assert session.get.call_count == 2


def test_inconclusive_headline_names_references_to_check():
    text = CitationIntegrityDetector.inconclusive_headline(
        {"assessment": "INCONCLUSIVE", "verdict_counts": {"HALLUCINATED": 2}})
    assert "INCONCLUSIVE" in text and "2 not found" in text
    assert CitationIntegrityDetector.inconclusive_headline({"assessment": "ASSESSED"}) is None


SAME = ("The proposed study compares the attendance records of three libraries "
        "across two academic years and reports the differences observed.")


def _essay(i):
    rng = random.Random(i)
    return " ".join("".join(rng.choices(string.ascii_lowercase, k=7)) for _ in range(60))


def _batch(copies, class_size, **kwargs):
    texts = [SAME] * copies + [_essay(i) for i in range(class_size - copies)]
    names = [f"s{i}" for i in range(class_size)]
    return BatchAnalyzer().analyze(names, texts, **kwargs)


def test_review_level_scales_with_class_size():
    assert _batch(4, 6).overall_risk == "HIGH"
    # The same six similar pairs in a large class are a smaller share of it.
    assert _batch(4, 40).overall_risk == "MEDIUM"


def test_ai_scores_never_change_the_review_level():
    plain = _batch(0, 6)
    scored = _batch(0, 6, ai_scores=[0.99] * 6)
    assert plain.overall_risk == scored.overall_risk == "LOW"
    assert any("Informational only" in f for f in scored.flags)
