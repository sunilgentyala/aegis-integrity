# Broad citation test: dev set, AEGIS 3.7.2

96 documents, 8 source papers, 1920 rendered references (28 left out because the style does not print the altered part).

Intervals are 95%, resampling source papers. The same references appear in every style and format, so n is not a count of independent references.

## Altered references (misses)

### All

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| all | 740 | 51% (42% to 61%) | 20% (15% to 23%) | 28% (21% to 36%) | 1% (0% to 1%) |

### By alteration

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| fake_doi | 96 | 98% (94% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) | 2% (0% to 6%) |
| invented | 96 | 50% (12% to 88%) | 0% (0% to 0%) | 50% (12% to 88%) | 0% (0% to 0%) |
| later_author | 68 | 0% (0% to 0%) | 97% (90% to 100%) | 3% (0% to 10%) | 0% (0% to 0%) |
| other_doi | 96 | 99% (97% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) | 1% (0% to 3%) |
| wrong_authors | 96 | 50% (12% to 88%) | 0% (0% to 0%) | 50% (12% to 88%) | 0% (0% to 0%) |
| wrong_title | 96 | 50% (12% to 88%) | 0% (0% to 0%) | 50% (12% to 88%) | 0% (0% to 0%) |
| wrong_venue | 96 | 0% (0% to 0%) | 83% (58% to 98%) | 17% (2% to 42%) | 0% (0% to 0%) |
| wrong_year | 96 | 49% (12% to 85%) | 0% (0% to 0%) | 50% (12% to 88%) | 1% (0% to 3%) |

### By alteration and DOI

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| fake_doi, DOI | 96 | 98% (94% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) | 2% (0% to 6%) |
| invented, DOI | 48 | 100% (100% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) | 0% (0% to 0%) |
| invented, no DOI | 48 | 0% (0% to 0%) | 0% (0% to 0%) | 100% (100% to 100%) | 0% (0% to 0%) |
| later_author, DOI | 36 | 0% (0% to 0%) | 100% (100% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) |
| later_author, no DOI | 32 | 0% (0% to 0%) | 94% (80% to 100%) | 6% (0% to 20%) | 0% (0% to 0%) |
| other_doi, DOI | 96 | 99% (97% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) | 1% (0% to 3%) |
| wrong_authors, DOI | 48 | 100% (100% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) | 0% (0% to 0%) |
| wrong_authors, no DOI | 48 | 0% (0% to 0%) | 0% (0% to 0%) | 100% (100% to 100%) | 0% (0% to 0%) |
| wrong_title, DOI | 48 | 100% (100% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) | 0% (0% to 0%) |
| wrong_title, no DOI | 48 | 0% (0% to 0%) | 0% (0% to 0%) | 100% (100% to 100%) | 0% (0% to 0%) |
| wrong_venue, DOI | 48 | 0% (0% to 0%) | 100% (100% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) |
| wrong_venue, no DOI | 48 | 0% (0% to 0%) | 67% (21% to 96%) | 33% (4% to 79%) | 0% (0% to 0%) |
| wrong_year, DOI | 48 | 98% (94% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) | 2% (0% to 6%) |
| wrong_year, no DOI | 48 | 0% (0% to 0%) | 0% (0% to 0%) | 100% (100% to 100%) | 0% (0% to 0%) |

### By style

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| apa | 128 | 49% (41% to 58%) | 22% (16% to 25%) | 28% (19% to 34%) | 1% (0% to 2%) |
| chicago | 128 | 48% (38% to 59%) | 20% (16% to 23%) | 30% (23% to 36%) | 2% (0% to 5%) |
| harvard | 116 | 55% (45% to 64%) | 16% (10% to 20%) | 29% (20% to 38%) | 0% (0% to 0%) |
| ieee | 124 | 52% (41% to 62%) | 21% (17% to 24%) | 27% (20% to 35%) | 0% (0% to 0%) |
| mla | 116 | 54% (43% to 64%) | 16% (10% to 20%) | 29% (20% to 38%) | 1% (0% to 3%) |
| vancouver | 128 | 50% (41% to 59%) | 23% (20% to 25%) | 27% (19% to 34%) | 0% (0% to 0%) |

### By format

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| docx | 370 | 52% (42% to 62%) | 20% (15% to 23%) | 28% (21% to 36%) | 0% (0% to 0%) |
| pdf | 370 | 51% (41% to 61%) | 20% (15% to 23%) | 28% (21% to 36%) | 1% (0% to 3%) |

## Unaltered references (false alarms)

### All

| Group | n | False alarm | Confirmed | Not confirmed | Not read |
|---|---|---|---|---|---|
| all | 1152 | 0% (0% to 0%) | 96% (93% to 99%) | 4% (1% to 6%) | 0% (0% to 1%) |

### By style

| Group | n | False alarm | Confirmed | Not confirmed | Not read |
|---|---|---|---|---|---|
| apa | 192 | 0% (0% to 0%) | 94% (92% to 97%) | 6% (3% to 8%) | 0% (0% to 0%) |
| chicago | 192 | 0% (0% to 0%) | 96% (93% to 100%) | 3% (0% to 6%) | 1% (0% to 2%) |
| harvard | 192 | 0% (0% to 0%) | 97% (94% to 100%) | 3% (0% to 6%) | 0% (0% to 0%) |
| ieee | 192 | 0% (0% to 0%) | 97% (94% to 100%) | 3% (0% to 6%) | 0% (0% to 0%) |
| mla | 192 | 0% (0% to 0%) | 96% (93% to 100%) | 3% (0% to 6%) | 1% (0% to 2%) |
| vancouver | 192 | 0% (0% to 0%) | 97% (94% to 100%) | 3% (0% to 6%) | 0% (0% to 0%) |

### By format

| Group | n | False alarm | Confirmed | Not confirmed | Not read |
|---|---|---|---|---|---|
| docx | 576 | 0% (0% to 0%) | 96% (94% to 99%) | 4% (1% to 6%) | 0% (0% to 0%) |
| pdf | 576 | 0% (0% to 0%) | 96% (93% to 99%) | 3% (1% to 6%) | 0% (0% to 1%) |

### By DOI

| Group | n | False alarm | Confirmed | Not confirmed | Not read |
|---|---|---|---|---|---|
| DOI | 576 | 0% (0% to 0%) | 100% (99% to 100%) | 0% (0% to 0%) | 0% (0% to 1%) |
| no DOI | 576 | 0% (0% to 0%) | 93% (88% to 98%) | 7% (3% to 12%) | 0% (0% to 0%) |

## Reading the list

| Style | Format | References | Entries parsed | Matched |
|---|---|---|---|---|
| apa | docx | 160 | 160 | 160 |
| apa | pdf | 160 | 161 | 159 |
| chicago | docx | 160 | 160 | 160 |
| chicago | pdf | 160 | 160 | 157 |
| harvard | docx | 160 | 160 | 160 |
| harvard | pdf | 160 | 160 | 160 |
| ieee | docx | 160 | 160 | 160 |
| ieee | pdf | 160 | 160 | 160 |
| mla | docx | 160 | 160 | 160 |
| mla | pdf | 160 | 159 | 158 |
| vancouver | docx | 160 | 160 | 160 |
| vancouver | pdf | 160 | 160 | 160 |
