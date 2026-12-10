# AEGIS for instructors

**No AEGIS score is evidence of misconduct.** A flag is a reason to read more closely and to talk with the student.

## A good first use

Ask students to check their own references before they submit, then fix or explain anything flagged. This is the part of AEGIS that is easiest to verify: open the DOI and look.

```bash
pip install aegis-integrity
aegis analyze draft.pdf --html report.html --no-ai --no-stylometric --no-self-plagiarism
```

## What it can and cannot tell you

| Check | What it can tell you | What it cannot tell you |
|---|---|---|
| Citations | A DOI does not exist, or its record differs from the reference | Whether the source supports the claim. References without a DOI are often not verifiable |
| Overlap | Text is shared with documents **you** supplied | Anything about the web or publisher databases, which are not searched |
| Classroom review | Which submissions resemble each other | Why. Shared prompts, templates, quotations and group work all cause overlap |
| AI-text score | Very little. See below | Whether a person or a model wrote the text |
| Writing style | Parts of a document read differently from the rest | Who wrote them |
| Publisher guidelines | Possible style problems | Anything about integrity |

## AI detection

In [our evaluation](../benchmarks/ai_false_positives/results.md) the detector flagged none of 493 human-written texts and also none of 438 AI-written or AI-rewritten texts. Do not use it to decide anything about a student. A low score does not mean the work is their own.

## Reading citation results

| Verdict | Meaning | What to do |
|---|---|---|
| `VALID` | Matches the registry record | Nothing, though the source may still be misused |
| `MISMATCH` | The DOI exists but details differ | Compare by hand; typos are common |
| `HALLUCINATED` | The DOI was not found in any registry | Ask the student. A mistyped DOI also looks like this |
| `UNAVAILABLE`, `UNRESOLVABLE`, `NOT_FOUND_IN_CROSSREF`, `NO_DOI` | Not checked | Do not treat as a problem |

With fewer than 5 references, or under 80% verified, the report says the reference check is **inconclusive** and leaves it out of the overall risk. Read the reference list anyway.

## What data leaves the computer

- Document files and body text stay on the computer that runs AEGIS.
- Online checks send reference details (DOIs, titles, authors) and the paper's own title to Crossref, DataCite and OpenAlex. A title or reference list can identify a student's work.
- `--offline` makes no such calls, and then citations are not verified.
- The first use of the model-based checks downloads models from Hugging Face.
- AEGIS has not been assessed or certified for FERPA, GDPR or institutional policy. Check with your institution before running it on student work, especially on a shared server.

## Before using a result in a decision

Follow your institution's academic integrity process, verify each flag yourself, and give the student a chance to respond with drafts and notes.

## Feedback

Wrong results are the most useful reports: [open an issue](https://github.com/sunilgentyala/aegis-integrity/issues). Do not include student text or names.
