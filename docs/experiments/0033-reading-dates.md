# Experiment 0033: reading historical dates, and what automatic cells cost

**Label:** `exploratory`, rules frozen before the evaluation folds were read ([extension 1.5.7](extension-1.5.7.md)). Configurations with annotated rows or columns are `oracle`. Run 2026-12-24 on Modal (L4), [Sprint 1.5.7](../sprints/tables/1.5.7-handwriting-recognition.md). Modules: `dates`, `reading_study`, `reading_results`, `reading_posthoc`. Numbers: `benchmark/reading-1.5.7.json`, `reading-posthoc-1.5.7.json`.

## Short answer

**The reader of the National Archives of Finland (`fin`) reads 64% of the dates with every digit right on annotated cells. With the automatic chain 52% are read right and belong to the right person and variable.**

- The reader is now the largest single cause: 55% of the losses. Poor crops cost 21%, wrong variables 14%.
- **Of the two axes, columns cost more than rows:** −8.3 points against −3.4. A few tables with shifted column numbers do most of it.
- Overlap below 0.75 is often good enough: 41% of all delivered dates come from such cells.

## Material

4,063 transcribed cells of folds 2 and 3: 126 pages, 69 source groups that weigh as 21.5 equal ones. All are dates or parts of dates. Nothing was left out; every reader got the same records. Main measure `digits`: all digits right, in order.

## Recognition, annotated cells (`oracle`)

| | `fin` | `lion` | `ctc` |
|---|---|---|---|
| **All digits right** | **64.1% [58.0, 68.8]** | 48.8% [42.7, 54.4] | 25.1% [19.3, 30.0] |
| Whole date right, of all cells | 60.7% | 40.0% | 20.4% |
| Numbers right, separators ignored | 60.3% | 39.8% | 20.5% |
| Text right as annotated | 52.9% | 36.1% | 18.8% |
| Character error rate, as annotated / normalised | 17.6% / 15.4% | 24.4% / 22.8% | 30.2% / 30.9% |
| Digit error rate | 14.1% | 19.2% | 28.4% |
| Digits replaced / lost / added | 929 / 1,511 / 195 | 1,215 / 2,106 / 281 | 1,072 / 4,082 / 160 |
| Nothing read / letters in the answer | 155 / 94 | 9 / 247 | 91 / 90 |
| Printed / hand-drawn, each cell once | 66.5% / 55.8% | 49.6% / 46.1% | 25.8% / 22.8% |

Paired differences: `fin` − `lion` +15.3 points [12.1, 18.6], `fin` − `ctc` +39.0 [35.3, 42.6], `lion` − `ctc` +23.7 [20.0, 27.1]. The order is the same on automatic cells.

![Readers](../figures/read_models.png)

| Written as | Cells | `fin` | `lion` | `ctc` |
|---|---:|---|---|---|
| Day and month | 1,760 | **67.0%** | 59.0% | 33.8% |
| Day, month, year of two digits | 1,271 | **66.2%** | 43.4% | 23.4% |
| Day, month, year of four digits | 906 | **57.3%** | 36.5% | 12.1% |
| Day, month and ditto mark | 79 | **67.1%** | 62.0% | 7.6% |
| Year alone | 11 | 8 cells | 9 cells | 10 cells |
| Other | 36 | 2 cells | 3 cells | 2 cells |

`fin` is best on every form with enough cells to tell. With the ditto mark demanded too, it falls from 67.1% to 24.1%: the mark is mostly dropped. Dates that occur once: 60.5%, dates that recur: 67.1%.

**Which digits?** `fin` reads digits of years right in 95 to 97% of cases, days and months in 79 to 88%. Day and month are often written as a small stacked fraction, and that is where digits get lost. 4 is the hardest digit for all three.

![By place](../figures/read_places.png)
![Confusions](../figures/read_confusion.png)

**Between volumes** the share for `fin` runs from 0% to 90% in the 61 groups with at least ten cells; median 60%. An archive cannot rely on the average.

## What automatic cells cost

Shares of all 4,063 records. A record without a cell is wrong.

| Rows + columns | Kind | `fin` digits right | **`fin` delivered** | `lion` delivered | `ctc` delivered |
|---|---|---|---|---|---|
| A: annotated + annotated | `oracle` | 64.1% | 64.1% [58.0, 68.8] | 48.8% | 25.1% |
| B: annotated + M6b-P4 | `oracle` | 63.4% | 55.8% [48.5, 61.7] | 43.8% | 23.3% |
| C: R3 + annotated | `oracle` | 60.7% | 60.7% [54.0, 66.0] | 45.9% | 23.9% |
| **D: R3 + M6b-P4** | automatic | 59.3% [53.4, 64.1] | **51.8% [45.0, 57.2]** | 39.0% | 22.0% |

*Delivered:* digits right, right column number, and a row that holds mostly the right person. Judged against annotated geometry. Nobody is identified.

| Loss in points against A | `fin` | `lion` | `ctc` |
|---|---|---|---|
| D, digits | −4.8 [−7.2, −2.3] | −4.5 [−7.1, −2.2] | 0.0 [−1.8, 1.5] |
| **D, delivered** | **−12.3 [−15.7, −8.7]** | −9.8 [−12.5, −6.9] | −3.2 [−4.9, −1.2] |
| B, delivered (columns) | −8.3 [−11.7, −4.9] | −5.0 [−7.8, −2.2] | −1.8 [−3.8, 0.1] |
| C, delivered (rows) | −3.4 [−5.6, −1.6] | −2.9 [−4.8, −1.0] | −1.2 [−2.1, −0.1] |

![Losses](../figures/read_degradation.png)

- Of the cells D found with overlap 0.75 or more, 66.4% are read right, against 61.3% of all cells found.
- With `fin` on D: 308 right texts in the wrong place (7.6% of all; 293 wrong variable, 36 wrong person, some both), 132 records without a cell, 7 cells claimed by two records, 12 readings equal to the date of the row above or below.
- Each page counted once, delivered is 54.3% printed and 36.3% hand-drawn.

**Wrong variables come in whole tables** (`post-hoc`): of 174 tables, 20 have every record in the wrong column and hold 456 of the 566 wrong records. In 146 none is wrong. Someone who corrects the number of the first column in those 20 tables repairs most of it.

**R4 judged by reading** (`post-hoc`, fold 3, 2,249 records): delivered 55.5% with R4 against 52.8% with R3, +2.7 points [0.0, 4.8]; with annotated columns +0.2 [−1.5, 2.0]. Nothing here speaks against [ADR 0022](../adr/0022-keep-r3-for-rows.md).

## Where dates are lost

Each record of D has one name, taken in a fixed order. A failure is the crop's only if the same reader was right on the annotated cell.

| `fin`, all automatic | Records | Of all | Of the losses |
|---|---:|---:|---:|
| Delivered, overlap at least 0.75 / below | 1,237 / 866 | 51.8% | |
| **Reader wrong on the annotated cell too** | 1,078 | 26.5% | **55%** |
| – fewer digits / wrong digits / nothing / more digits | 491 / 390 / 112 / 85 | | |
| Crop: cuts writing / holds other cells / else | 349 / 32 / 21 | 9.9% | 21% |
| Right text, wrong variable | 272 | 6.7% | 14% |
| No cell | 132 | 3.2% | 7% |
| Right text, wrong person | 36 | 0.9% | 2% |
| Annotation doubtful (`?` or impossible date) | 40 | 1.0% | 2% |

![Kinds](../figures/read_kinds.png)

Looking at 42 development failures by eye: many are hard for a person too (faint, bleeding, a day over a month in a few pixels), some annotations look wrong, and **`fin` sometimes answers nothing to a clear date in a wide cell**. Impressions from a small sample, not counts.

## Does overlap predict reading?

AUROC of overlap for right digits: 0.598 over all found cells, **0.757 among records that `fin` reads right on the annotated cell.** The frozen rule asked for 0.70, so overlap is a useful measure of the *harm done by the crop*. It says little about whether a text is right.

![Overlap](../figures/read_overlap.png)

- From an overlap of about 0.7 there is no loss against the annotated cell. Between 0.6 and 0.7 it is about 7 points, below 0.5 half of the dates are lost.
- **Below 0.75:** 1,746 records, 54.9% read right, 49.6% delivered.
- So "correct cell" at 0.75 in 1.5.5 and 1.5.6 is too strict as a stand-in for reading. Those records stand as written.
- Overlap needs an annotation. It cannot sort cells in use.

## The rules

| Frozen rule | Result | |
|---|---|---|
| 1. Best reader | `fin`, both intervals above 0 | Decided |
| 4. Overlap useful, AUROC at least 0.70 | 0.757 | Met |
| 5. Confidence useful in practice | [0034](0034-confidence-and-review.md) | **Failed** |
| 6. Vote of three | [0034](0034-confidence-and-review.md) | **Failed** |
| 7. Fine-tuning worth proposing: below 80% on A, reader more than half of the failures | 64.1%; 55% | Met |
| 8. Annotation study worth proposing: 5 points detectable | About 3 to 4.5 points if **both** kept folds are used for measuring; 4.4 to 6.7 with fold 1 alone | Met, narrowly |

## Limits

- **Overlap with the readers' training is unknown.** The makers of `fin` and `ctc` used Finnish archives, tables among them. If `fin` has seen these pages, its lead and its 64% are too good. The losses from A to D compare a reader with itself and suffer less.
- Dates only, one collection, 21.5 effective groups. Ten groups hold a third of the cells.
- The annotation is one person's reading: 333 cells of 9,445 have a `?`, and years such as 1489 and 3034 occur. Errors by annotators count against the readers.
- The readers met single cells, not lines as in training. None was adapted.
- `digits` accepts `1/11` for `11/1`. `date` is stricter by 3.4 points for `fin`.
- One transcribed column per table, as a rule. The loss by columns depends on where that column stands.

## Record

Frozen 2026-12-24T11:35:18+01:00, again at 11:36:03 before any score, and at 11:45:22. First characters of SHA-256; full list in the ignored `runs/1.5.7/frozen.txt`.

| File | Hash |
|---|---|
| `extension-1.5.7.md` | `96d52522ed8acf8b` |
| `reading-choice-v1.json` | `585698f540423c36` |
| `reading-v1.csv` | `f50809181e5c59f1` |
| `dates.py` | `5b7ccd591c0969dc` |
| `crops.py` | `c13c558649838660` |
| `readers.py` | `d01f3ffdd6503d32` |
| `reading.py` | `85e7f91889eb7a38` |
| `reading_results.py`, second freeze | `50a90e2672d3c98e` |
| `reading_study.py`, third | `63831fdf8ebe80ec` |

**Changed after the freeze:** `reading_results.py` was repaired before any score was made; the export for HTRflow was added to `reading_study.py`. No rule, recipe or measure changed. The scores of `fin` were seen before `lion` and `ctc` had read the evaluation folds; recipes were frozen, so nothing could follow from it. `reading_posthoc.py` was written afterwards. After the results the manifest was written again without spaces between its task names, to fit the size limit of the repository: same rows, new hash `9baf0e2b6cdc1cd8`, and `reading_study.py` is now `c10aa1ea7b053601`.

| Run | Upper cost |
|---|---:|
| Fetching three sets of weights | $0.060 (estimate) |
| Speed, four runs, two of them failed for a missing library | $0.099 |
| Development, five runs | $0.443 |
| `read-formal-fin-modal-gpu-ada72de9` | $0.168 |
| `read-formal-lion-modal-gpu-8cbfed46` | $0.144 |
| `read-formal-ctc-modal-gpu-2fbc9b66` | $0.039 |
| **Total** | **$0.95** of $2 |
