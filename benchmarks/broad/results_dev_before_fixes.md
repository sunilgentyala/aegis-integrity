# Broad citation test: dev set, AEGIS 3.7.1

96 documents, 8 source papers, 1920 rendered references (28 left out because the style does not print the altered part).

Intervals are 95%, resampling source papers. The same references appear in every style and format, so n is not a count of independent references.

## Altered references (misses)

### All

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| all | 740 | 39% (32% to 46%) | 17% (15% to 19%) | 20% (14% to 26%) | 24% (19% to 29%) |

### By alteration

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| fake_doi | 96 | 76% (71% to 81%) | 0% (0% to 0%) | 0% (0% to 0%) | 24% (19% to 29%) |
| invented | 96 | 39% (9% to 67%) | 0% (0% to 0%) | 38% (9% to 65%) | 24% (19% to 29%) |
| later_author | 68 | 0% (0% to 0%) | 76% (72% to 81%) | 1% (0% to 5%) | 22% (17% to 27%) |
| other_doi | 96 | 76% (71% to 81%) | 0% (0% to 0%) | 0% (0% to 0%) | 24% (19% to 29%) |
| wrong_authors | 96 | 33% (8% to 58%) | 12% (8% to 17%) | 30% (7% to 52%) | 24% (19% to 29%) |
| wrong_title | 96 | 38% (9% to 65%) | 0% (0% to 0%) | 39% (9% to 67%) | 24% (19% to 29%) |
| wrong_venue | 96 | 0% (0% to 0%) | 67% (52% to 77%) | 9% (1% to 24%) | 24% (19% to 29%) |
| wrong_year | 96 | 38% (9% to 66%) | 0% (0% to 0%) | 38% (9% to 65%) | 25% (19% to 30%) |

### By alteration and DOI

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| fake_doi, DOI | 96 | 76% (71% to 81%) | 0% (0% to 0%) | 0% (0% to 0%) | 24% (19% to 29%) |
| invented, DOI | 48 | 77% (75% to 81%) | 0% (0% to 0%) | 0% (0% to 0%) | 23% (19% to 25%) |
| invented, no DOI | 48 | 0% (0% to 0%) | 0% (0% to 0%) | 75% (67% to 88%) | 25% (12% to 33%) |
| later_author, DOI | 36 | 0% (0% to 0%) | 75% (68% to 84%) | 0% (0% to 0%) | 25% (16% to 32%) |
| later_author, no DOI | 32 | 0% (0% to 0%) | 78% (75% to 83%) | 3% (0% to 10%) | 19% (13% to 24%) |
| other_doi, DOI | 96 | 76% (71% to 81%) | 0% (0% to 0%) | 0% (0% to 0%) | 24% (19% to 29%) |
| wrong_authors, DOI | 48 | 67% (67% to 67%) | 10% (8% to 15%) | 0% (0% to 0%) | 23% (19% to 25%) |
| wrong_authors, no DOI | 48 | 0% (0% to 0%) | 15% (8% to 21%) | 60% (52% to 71%) | 25% (12% to 33%) |
| wrong_title, DOI | 48 | 75% (67% to 88%) | 0% (0% to 0%) | 0% (0% to 0%) | 25% (12% to 33%) |
| wrong_title, no DOI | 48 | 0% (0% to 0%) | 0% (0% to 0%) | 77% (75% to 81%) | 23% (19% to 25%) |
| wrong_venue, DOI | 48 | 0% (0% to 0%) | 75% (67% to 88%) | 0% (0% to 0%) | 25% (12% to 33%) |
| wrong_venue, no DOI | 48 | 0% (0% to 0%) | 58% (35% to 73%) | 19% (2% to 46%) | 23% (19% to 25%) |
| wrong_year, DOI | 48 | 75% (69% to 81%) | 0% (0% to 0%) | 0% (0% to 0%) | 25% (19% to 31%) |
| wrong_year, no DOI | 48 | 0% (0% to 0%) | 0% (0% to 0%) | 75% (67% to 88%) | 25% (12% to 33%) |

### By style

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| apa | 128 | 32% (22% to 44%) | 14% (9% to 19%) | 16% (12% to 18%) | 38% (25% to 50%) |
| chicago | 128 | 27% (21% to 35%) | 22% (16% to 29%) | 13% (10% to 17%) | 38% (19% to 50%) |
| harvard | 116 | 39% (26% to 52%) | 10% (5% to 16%) | 20% (13% to 28%) | 31% (13% to 50%) |
| ieee | 124 | 52% (41% to 62%) | 21% (17% to 24%) | 27% (20% to 35%) | 0% (0% to 0%) |
| mla | 116 | 33% (27% to 39%) | 12% (9% to 17%) | 17% (9% to 26%) | 38% (20% to 50%) |
| vancouver | 128 | 50% (41% to 59%) | 23% (20% to 25%) | 27% (19% to 34%) | 0% (0% to 0%) |

### By format

| Group | n | Caught | Passed as VALID | Not confirmed | Not read |
|---|---|---|---|---|---|
| docx | 370 | 51% (42% to 60%) | 23% (19% to 25%) | 26% (20% to 33%) | 0% (0% to 0%) |
| pdf | 370 | 27% (19% to 33%) | 12% (10% to 14%) | 14% (9% to 19%) | 48% (37% to 58%) |

## Unaltered references (false alarms)

### All

| Group | n | False alarm | Confirmed | Not confirmed | Not read |
|---|---|---|---|---|---|
| all | 1152 | 2% (0% to 4%) | 74% (67% to 80%) | 0% (0% to 1%) | 24% (19% to 29%) |

### By style

| Group | n | False alarm | Confirmed | Not confirmed | Not read |
|---|---|---|---|---|---|
| apa | 192 | 2% (0% to 4%) | 58% (46% to 73%) | 2% (1% to 4%) | 38% (25% to 50%) |
| chicago | 192 | 2% (0% to 3%) | 61% (47% to 80%) | 0% (0% to 0%) | 38% (19% to 50%) |
| harvard | 192 | 2% (0% to 3%) | 67% (48% to 86%) | 0% (0% to 0%) | 31% (12% to 50%) |
| ieee | 192 | 3% (0% to 6%) | 97% (94% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) |
| mla | 192 | 2% (0% to 3%) | 61% (47% to 80%) | 0% (0% to 0%) | 38% (19% to 50%) |
| vancouver | 192 | 3% (0% to 6%) | 97% (94% to 100%) | 0% (0% to 0%) | 0% (0% to 0%) |

### By format

| Group | n | False alarm | Confirmed | Not confirmed | Not read |
|---|---|---|---|---|---|
| docx | 576 | 3% (0% to 6%) | 96% (93% to 99%) | 1% (0% to 1%) | 0% (0% to 0%) |
| pdf | 576 | 1% (0% to 2%) | 51% (40% to 62%) | 0% (0% to 0%) | 48% (38% to 58%) |

### By DOI

| Group | n | False alarm | Confirmed | Not confirmed | Not read |
|---|---|---|---|---|---|
| DOI | 576 | 0% (0% to 0%) | 76% (71% to 81%) | 0% (0% to 0%) | 24% (19% to 29%) |
| no DOI | 576 | 4% (0% to 9%) | 71% (63% to 79%) | 1% (0% to 1%) | 24% (19% to 29%) |

## Reading the list

| Style | Format | References | Entries parsed | Matched |
|---|---|---|---|---|
| apa | docx | 160 | 160 | 160 |
| apa | pdf | 160 | 53 | 39 |
| chicago | docx | 160 | 160 | 160 |
| chicago | pdf | 160 | 51 | 40 |
| harvard | docx | 160 | 160 | 160 |
| harvard | pdf | 160 | 70 | 60 |
| ieee | docx | 160 | 160 | 160 |
| ieee | pdf | 160 | 160 | 160 |
| mla | docx | 160 | 160 | 160 |
| mla | pdf | 160 | 52 | 40 |
| vancouver | docx | 160 | 160 | 160 |
| vancouver | pdf | 160 | 160 | 160 |
