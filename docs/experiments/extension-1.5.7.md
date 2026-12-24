# Exploratory Extension 1.5.7

**Status:** written and hashed on 2026-12-24, after the recipes were compared on the development fold and before any reader saw a cell of the evaluation folds. Hashes: [0033](0033-reading-dates.md#record).

Protocol v1 and the earlier extensions are unchanged. The test split stays sealed. The development split of the release is not opened. Nothing is trained: the readers are used as published.

## A. Material and its division

Transcribed cells of the training pages: 9,445 on 300 pages in 149 source groups. `benchmark/reading-v1.csv` names every cell, its role and what it can be asked for. Source groups never cross a fold.

| Role | Folds | Cells | Pages | Groups | Use |
|---|---|---:|---:|---:|---|
| Development | 4 | 1,920 | 60 | 27 | Recipes, thresholds, combined confidence |
| Evaluation | 2, 3 | 4,063 | 126 | 69 | Read once with frozen recipes |
| Reserve | 0, 1 | 3,462 | 114 | 53 | Not read. For fine-tuning and the annotation study |
| Development split of the release | – | 1,947 | – | 33 | Not opened. For a final comparison |
| Test split | – | – | – | – | Sealed |

**No cell is left out.** Doubtful annotations, `?` and impossible dates count and are also reported apart. All readers get the same records.

**Leakage.** The rows and columns of configurations B to D were predicted by models that had not seen the fold. Whether the publishers of the readers trained on these pages is unknown and cannot be checked by us.

## B. Comparing text

`src/htr_tables/dates.py`. The annotation is never changed.

| Name | Compares |
|---|---|
| `literal` | The text as annotated. NFC, white space runs become one space |
| `numbers` | Groups of digits, ditto marks and letters in order. Separators do not matter |
| `date` | Day, month and year as three parts. Only cells whose annotation is a whole date |
| `digits` | All digits in a row. **Main measure** |

`digits` is the main measure because the annotators write a stacked fraction as `28/8 74`, and whether a reader writes a space after the month says nothing about what it saw. Its weakness: `1/11` and `11/1` are equal. `date` is stricter and is always reported beside it.

`?` in the annotation matches any one digit. A missing century is not filled in, and no reading is corrected. Error rates: edits summed over all cells, divided by summed length.

## C. Readers and recipes

`fin`, `lion` and `ctc` ([registry](../models/README.md)). Fifteen ways of cutting were compared one at a time on 467 cells, eight from each development page: [`reading-development-v1.json`, 0032](0032-cutting-cells.md).

**Rule:** the cut with the highest mean of `digits` on annotated cells (A) and automatic cells (D). A tie goes to the first listed. Another change (tone, fit, decoding) is taken only if its interval on A lies above 0 and it costs at most a quarter more. The rule was written with the results in view, so the development numbers are not evidence.

| Reader | Cut | Else |
|---|---|---|
| `fin` | White outside the polygon, no margin: what HTRflow does | Greedy, as published |
| `lion` | The same | Greedy. Four beams gave +1.7 points [0.3, 3.5] and doubled the time, so they were not taken |
| `ctc` | Box with 10% of the cell height above and below | 320 pixels wide at least; 1,536 as published is within the noise and four times slower |

## D. Configurations

| | Rows | Columns | Kind |
|---|---|---|---|
| A | annotated | annotated | `oracle` |
| B | annotated | M6b-P4 | `oracle` |
| C | R3 | annotated | `oracle` |
| D | R3 | M6b-P4 | automatic |
| C4, D4 | R4 | annotated, M6b-P4 | `oracle`, automatic. Fold 3 only, best reader only |

For each record, the found cell with the largest overlap is read, one to one. **Every share is over all records.** A record without a cell is wrong.

`delivered`: all digits right, and the cell has the right column number, and its row holds mostly cells of the right person. Person and variable are judged by position against annotated geometry. Nobody is identified by name.

## E. Analyses and rules

1. **Best reader:** highest `digits` on A. Better than another only if the paired interval lies above 0. Intervals: 95%, 10,000 draws of source groups.
2. **Loss:** `delivered` on D minus `digits` on A, for each reader; B and C show which axis costs what.
3. **Kinds of failure:** one name per record of D, in the order of `reading_results.KINDS`. A failure belongs to the crop only if the same reader was right on the annotated cell.
4. **Overlap:** useful as a predictor of reading if its AUROC for right `digits` on D is at least 0.70 among records read right on A.
5. **Confidence:** AUROC, PR AUC of errors, errors found when 5 to 30% are reviewed, coverage at 90, 95 and 99% right. The combined score is a logistic regression fitted on the development records only. Whether a reading looks like a date is a signal and never changes it. Useful in practice if at least 20% of the records can be accepted at 95% `delivered`.
6. **Vote:** if two readers give the same digits, those; otherwise the best reader. Adopted if its interval against the best reader lies above 0 on D.
7. **Fine-tuning is worth proposing** if the best reader is below 80% `digits` on A and more than half of the failures on D are the reader's.
8. **The annotation study is worth proposing** if, in addition, a difference of 5 points can be detected on the folds kept for it.

## Known before

Development results in 0032. Counts of the annotation in [datasets](../datasets/finnish-migration-cells.md). No number on folds 2 and 3.
