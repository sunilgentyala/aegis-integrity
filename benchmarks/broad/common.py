"""Shared paths and an on-disk HTTP cache for the broad citation test."""

from __future__ import annotations

import hashlib
import json
import os
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"
OUT = HERE / "out"
MANIFEST = HERE / "papers.json"

STYLES = {
    "apa": "apa",
    "ieee": "ieee",
    "vancouver": "nlm-citation-sequence",
    "mla": "modern-language-association",
    "harvard": "harvard-cite-them-right",
    "chicago": "chicago-author-date",
}
NUMBERED = {"ieee": "[{n}] ", "vancouver": "{n}. "}
FORMATS = ("docx", "pdf")

USER_AGENT = "AEGIS-broad-test/1.0"
_CACHEABLE = {200, 301, 302, 404}


class CachedResponse:
    def __init__(self, data: dict):
        self.status_code = data["status"]
        self.headers = data["headers"]
        self._body = data["body"]

    def json(self):
        if self._body is None:
            raise ValueError("response had no JSON body")
        return self._body


def cache_path(url: str, params: dict | None) -> Path:
    clean = {k: v for k, v in (params or {}).items() if k != "mailto"}
    key = url + "?" + json.dumps(clean, sort_keys=True)
    return CACHE / (hashlib.sha256(key.encode("utf-8")).hexdigest()[:32] + ".json")


def load_cached(url: str, params: dict | None) -> CachedResponse | None:
    path = cache_path(url, params)
    if not path.exists():
        return None
    return CachedResponse(json.loads(path.read_text(encoding="utf-8")))


def store(url: str, params: dict | None, response) -> None:
    """Keep definitive answers only; a 429 or 5xx must be asked again."""
    if response.status_code not in _CACHEABLE:
        return
    try:
        body = response.json()
    except ValueError:
        body = None
    headers = {}
    if "Location" in response.headers:
        headers["Location"] = response.headers["Location"]
    CACHE.mkdir(exist_ok=True)
    path = cache_path(url, params)
    tmp = path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(
        {"status": response.status_code, "headers": headers, "body": body}),
        encoding="utf-8")
    os.replace(tmp, path)
