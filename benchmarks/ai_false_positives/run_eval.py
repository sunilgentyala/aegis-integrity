"""How often the AEGIS AI-text detector flags human text, and AI text.

The human samples predate ChatGPT (November 2022), so each "AI" label on them
is a false positive. The AI samples come from the same study and show whether
the detector catches anything at all. Texts are downloaded when the script runs
and are not stored in this repository.

    pip install -e ".[ml]"
    python benchmarks/ai_false_positives/run_eval.py --write

Sources
  * Human and GPT-generated essays from Liang et al. (2023), pinned to one commit of
    github.com/Weixin-Liang/ChatGPT-Detector-Bias (no licence file is
    published there, so nothing is redistributed).
  * arXiv abstracts submitted in 2018 (arXiv metadata is CC0).
"""

from __future__ import annotations

import argparse
import json
import math
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

from aegis import __version__
from aegis.detectors.ai_detector import AIContentDetector

HERE = Path(__file__).resolve().parent
COMMIT = "1d05ed8242d4694a0ed7b73a79c52be8864470f9"
RAW = ("https://raw.githubusercontent.com/Weixin-Liang/ChatGPT-Detector-Bias/"
       f"{COMMIT}/Data_and_Results/{{}}/data.json")
ESSAY_SETS = [
    ("TOEFL essays, non-native English writers", "Human_Data/TOEFL_real_91"),
    ("US 8th-grade student essays", "Human_Data/HewlettStudentEssay_real_88"),
    ("US college admission essays", "Human_Data/CollegeEssay_real_70"),
    ("Stanford CS224N final project text", "Human_Data/CS224N_real_145"),
]
AI_SETS = [
    ("College admission essays written by GPT-3.5", "GPT_Data/CollegeEssay_gpt3_31"),
    ("The same, prompted to sound literary", "GPT_Data/CollegeEssay_gpt3PromptEng_31"),
    ("CS224N project text written by GPT-3.5", "GPT_Data/CS224N_gpt3_145"),
    ("The same, prompted to sound technical", "GPT_Data/CS224N_gpt3PromptEng_145"),
    ("TOEFL essays rewritten by GPT-4", "Human_Data/TOEFL_gpt4polished_91"),
]
ARXIV_CATEGORIES = ["cs.CL", "cs.CR", "econ.GN", "q-bio.NC", "physics.ed-ph"]
PER_CATEGORY = 20
FLAGGED = {"AI_LIKELY", "AI_DETECTED"}


def essays(folder: str) -> list[str]:
    r = requests.get(RAW.format(folder), timeout=60)
    r.raise_for_status()
    return [item["document"] for item in r.json()]


def arxiv_abstracts() -> list[str]:
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for cat in ARXIV_CATEGORIES:
        r = requests.get("https://export.arxiv.org/api/query", params={
            "search_query": f"cat:{cat} AND submittedDate:[201801010000 TO 201812312359]",
            "sortBy": "submittedDate", "sortOrder": "ascending",
            "max_results": PER_CATEGORY}, timeout=60)
        r.raise_for_status()
        entries = ET.fromstring(r.content).findall("a:entry", ns)
        out += [" ".join(e.findtext("a:summary", "", ns).split()) for e in entries]
        time.sleep(3)  # arXiv asks for one request every three seconds
    return out


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a proportion."""
    if not n:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def evaluate(detector: AIContentDetector, texts: list[str]) -> dict:
    scored = flagged = any_para = uncertain = non_en = 0
    for text in texts:
        res = detector.detect(text)
        if not res.paragraph_scores:  # no paragraph of 50+ words
            continue
        scored += 1
        flagged += res.document_verdict in FLAGGED
        uncertain += res.document_verdict == "UNCERTAIN"
        any_para += res.ai_fraction > 0
        non_en += res.detected_language != "en"
    lo, hi = wilson(flagged, scored)
    return {"texts": len(texts), "scored": scored, "flagged_ai": flagged,
            "flag_rate": round(flagged / scored, 4) if scored else None,
            "ci95": [round(lo, 4), round(hi, 4)], "uncertain": uncertain,
            "with_any_flagged_paragraph": any_para,
            "detected_non_english": non_en}


def table(sets: dict) -> list[str]:
    lines = ["| Sample | Texts scored | Flagged as AI | Rate (95% interval) | Uncertain "
             "| Any paragraph flagged |", "|---|--:|--:|--:|--:|--:|"]
    for name, r in sets.items():
        rate = (f"{r['flag_rate']:.1%} ({r['ci95'][0]:.1%} to {r['ci95'][1]:.1%})"
                if r["scored"] else "not scored")
        lines.append(f"| {name} | {r['scored']} of {r['texts']} | {r['flagged_ai']} | {rate} "
                     f"| {r['uncertain']} | {r['with_any_flagged_paragraph']} |")
    return lines


def total(sets: dict, key: str) -> int:
    return sum(r[key] for r in sets.values())


def markdown(results: dict) -> str:
    human, ai = results["human"], results["ai"]
    return "\n".join([
        "# AI-text detector evaluation", "",
        f"AEGIS {results['aegis_version']}, default settings, run {results['date']}.", "",
        "## Summary", "",
        f"- Human-written texts flagged as AI: **{total(human, 'flagged_ai')} of "
        f"{total(human, 'scored')}**",
        f"- AI-written or AI-rewritten texts flagged as AI: **{total(ai, 'flagged_ai')} of "
        f"{total(ai, 'scored')}**", "",
        "Read both lines together. A detector that rarely flags anything has few false "
        "positives for that reason alone. A result of \"not AI\" from AEGIS is not "
        "evidence that a person wrote the text.", "",
        "## Human-written text (every flag is wrong)", "", *table(human), "",
        "## AI-written text (every flag is right)", "", *table(ai), "",
        "## Limits", "",
        "- The AI samples come from GPT-3.5 and GPT-4 as of 2023. Newer models were not "
        "tested.",
        "- Texts with no paragraph of at least 50 words are not scored.",
        "- Samples are small and from a few sources. Rates for your students may differ.",
        "- arXiv authors' first languages are unknown, and arXiv replaces an abstract "
        "when a paper is revised, so a few may have been edited after 2022.",
        "- No score is evidence of misconduct.", "",
        "Reproduce: `python benchmarks/ai_false_positives/run_eval.py --write`", ""])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="update results.md and results.json")
    args = ap.parse_args()

    detector = AIContentDetector()
    human = {name: essays(folder) for name, folder in ESSAY_SETS}
    human["arXiv abstracts, 2018"] = arxiv_abstracts()
    ai = {name: essays(folder) for name, folder in AI_SETS}
    results = {"aegis_version": __version__, "date": time.strftime("%Y-%m-%d")}
    for group, sets in (("human", human), ("ai", ai)):
        results[group] = {}
        for name, texts in sets.items():
            results[group][name] = evaluate(detector, texts)
            print(name, results[group][name], flush=True)
    report = markdown(results)
    print(report)
    if args.write:
        (HERE / "results.md").write_text(report, encoding="utf-8", newline="\n")
        (HERE / "results.json").write_text(
            json.dumps(results, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
