# AI-text detector evaluation

AEGIS 3.5.2, default settings, run 2026-12-10.

## Summary

- Human-written texts flagged as AI: **0 of 493**
- AI-written or AI-rewritten texts flagged as AI: **0 of 438**

Read both lines together. A detector that rarely flags anything has few false positives for that reason alone. A result of "not AI" from AEGIS is not evidence that a person wrote the text.

## Human-written text (every flag is wrong)

| Sample | Texts scored | Flagged as AI | Rate (95% interval) | Uncertain | Any paragraph flagged |
|---|--:|--:|--:|--:|--:|
| TOEFL essays, non-native English writers | 91 of 91 | 0 | 0.0% (0.0% to 4.0%) | 2 | 0 |
| US 8th-grade student essays | 88 of 88 | 0 | 0.0% (0.0% to 4.2%) | 0 | 0 |
| US college admission essays | 70 of 70 | 0 | 0.0% (0.0% to 5.2%) | 0 | 0 |
| Stanford CS224N final project text | 145 of 145 | 0 | 0.0% (0.0% to 2.6%) | 1 | 0 |
| arXiv abstracts, 2018 | 99 of 100 | 0 | 0.0% (0.0% to 3.7%) | 2 | 0 |

## AI-written text (every flag is right)

| Sample | Texts scored | Flagged as AI | Rate (95% interval) | Uncertain | Any paragraph flagged |
|---|--:|--:|--:|--:|--:|
| College admission essays written by GPT-3.5 | 29 of 31 | 0 | 0.0% (0.0% to 11.7%) | 4 | 0 |
| The same, prompted to sound literary | 30 of 31 | 0 | 0.0% (0.0% to 11.3%) | 2 | 0 |
| CS224N project text written by GPT-3.5 | 144 of 145 | 0 | 0.0% (0.0% to 2.6%) | 80 | 0 |
| The same, prompted to sound technical | 144 of 145 | 0 | 0.0% (0.0% to 2.6%) | 68 | 0 |
| TOEFL essays rewritten by GPT-4 | 91 of 91 | 0 | 0.0% (0.0% to 4.0%) | 5 | 0 |

## Limits

- The AI samples come from GPT-3.5 and GPT-4 as of 2023. Newer models were not tested.
- Texts with no paragraph of at least 50 words are not scored.
- Samples are small and from a few sources. Rates for your students may differ.
- arXiv authors' first languages are unknown, and arXiv replaces an abstract when a paper is revised, so a few may have been edited after 2022.
- No score is evidence of misconduct.

Reproduce: `python benchmarks/ai_false_positives/run_eval.py --write`
