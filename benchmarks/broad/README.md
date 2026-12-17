# Broad citation test

Reference lists from published papers, in several citation styles, as Word and
PDF, with a known part altered. It reports missed fakes and false alarms.

The design was suggested by an external reviewer of v3.7.0.

## Design

- **Source papers** (`papers.json`, frozen): journal articles from 2022 to 2024
  in eight journals across education, psychology, medicine, engineering,
  computing and sustainability. One paper per journal is for development, two
  are held out. Chosen with a fixed seed from Crossref.
- **References:** 20 per paper, taken from the paper's own reference list (only
  journal and conference items with a DOI).
- **Alterations,** one of each per paper:

| Name | What is changed | Should AEGIS flag it? |
|---|---|---|
| `fake_doi` | DOI that does not exist | yes |
| `other_doi` | DOI of a different paper | yes |
| `wrong_title` | invented title | yes |
| `wrong_authors` | all authors replaced | yes |
| `later_author` | only the second author replaced | yes, known weak point |
| `wrong_year` | four years earlier | yes |
| `wrong_venue` | a different journal | yes, not checked today |
| `invented` | invented title and authors, sometimes an invented DOI | yes |

  The other twelve are left alone. About half of all references carry a DOI.
- **Rendering:** APA, IEEE, Vancouver (NLM), MLA, Harvard and Chicago
  author-date, using the published CSL style files, each as DOCX and PDF. Where
  a style does not print the altered part (for example a second author hidden
  behind "et al."), that item is left out of the score.

## Results

| File | Set | AEGIS |
|---|---|---|
| `results_dev_before_fixes.md` | development | 3.7.1, subtitles left out of references |
| `results_dev.md` | development | 3.7.2 |
| `results_heldout.md` | held out | 3.7.2 |

The 3.7.2 runs used the release code just before the version number was
changed. The held-out set was run once, on 16 December 2026. It has now been
seen, so measuring a later change fairly needs new source papers.

## Run

```bash
pip install -e . -r benchmarks/broad/requirements.txt
python benchmarks/broad/build.py --split dev
python benchmarks/broad/run.py --split dev
```

Building the PDF files needs Arial or DejaVu Sans; the font paths are listed
in `write_pdf` in `build.py`. The published results were produced on Windows.

Answers from Crossref, DataCite and doi.org are kept in `cache/`, so a second
run is quick and sees the same records. Delete it to query again.

To try published PDFs as they are:

```bash
python benchmarks/broad/run.py --pdfs path/to/folder
```

This writes `out/published_pdfs.md` with every flag for checking by hand. Real
papers contain real mistakes, so a flag there is not automatically a false
alarm.

## Rules for reporting

1. Fix things using the development set only.
2. When the code is frozen, run the held-out set once:
   `build.py --split heldout` then `run.py --split heldout --final`.
3. Report the held-out numbers, with the version, whatever they are.

## Limits

- Reference strings are generated from Crossref metadata, and AEGIS checks
  against the same metadata. Real authors abbreviate, mistype and omit, so the
  false-alarm rate here is likely **lower** than in practice.
- Only journal and conference references with a DOI on record. Books, theses
  and web pages are not tested.
- English-language journals, and one layout per format (single column).
- The same references appear in every style and format. Intervals resample
  source papers, and the sample is small.
