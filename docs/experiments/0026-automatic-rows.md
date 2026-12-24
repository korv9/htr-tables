# Experiment 0026: cells from automatic rows and columns

**Label:** `exploratory`. Out of fold on 1,252 training pages. Rules: [extension 1.5.5](extension-1.5.5.md), frozen before the run. Run 2026-12-23, [Sprint 1.5.5](../sprints/tables/1.5.5-cell-extraction.md). Modules: `rows`, `cell_study`. Numbers: `benchmark/results-1.5.5.json`.

## Short answer

**Rows are now what holds the chain back.** End to end, without any annotation, 34.5% of the cells on printed pages and 17.1% on hand-drawn ones are correct by exact number. Counting a cell as right when person and variable are right, though rows may be numbered differently (*linked*), it is **45.1% and 37.2%**.

Going from annotated to automatic rows costs 53 points of correct and 38 points of linked cells. Trained trees (R3) are clearly better than rules, and not good enough. A row detector on the network of M6b is worth proposing by the rule set in advance.

## Methods

All find rows per table, inside the tables of M6b-P4, on the straightened crop.

| | Evidence at each height | Choice of rows |
|---|---|---|
| R0 | Horizontal ruling | Every clear peak |
| R1 | The same | Best chain; uneven spacing costs |
| R2 | The same, minus writing that would be cut | Same chain |
| R3 | 250 boosted trees on rulings, writing, starts of text and place | Same chain |

R0 to R2 lay each line 0.27 of a row below its ruling, since annotators do that to avoid cutting writing ([audit](../datasets/finnish-migration-cells.md)). Every fold chose that shift. R3 learns it.

R3 is not a neural network and saw no pixels directly. Trained on three folds, chosen on a fourth, scored on the fifth.

## Results, end to end

| | Row F1 at 0.50 | Row F1 at 0.75 | Recovered at 0.50 | at 0.75 | Correct | **Linked** | Wrong variable | Wrong person | GriTS |
|---|---|---|---|---|---|---|---|---|---|
| P4 + R0 | 0.776 / 0.703 | 0.553 / 0.446 | 77.2% / 64.7% | 37.6% / 28.8% | 1.4% / 8.0% | 33.4% / 24.2% | 8.5% / 10.5% | 0.5% / 0.7% | 0.581 / 0.526 |
| P4 + R1 | 0.788 / 0.711 | 0.570 / 0.457 | 76.2% / 63.4% | 38.0% / 28.9% | 7.3% / 8.1% | 33.8% / 24.1% | 8.4% / 10.5% | 0.5% / 0.7% | 0.594 / 0.531 |
| P4 + R2 | 0.803 / 0.719 | 0.602 / 0.505 | 77.7% / 64.6% | 40.0% / 32.0% | 14.8% / 9.7% | 35.6% / 26.8% | 8.5% / 10.6% | 0.4% / 0.7% | 0.606 / 0.539 |
| **P4 + R3** | 0.862 / 0.812 | 0.742 / 0.663 | 82.4% / 74.3% | 50.5% / 44.1% | 34.5% / 17.1% | 45.1% / 37.2% | 8.7% / 11.7% | 0.5% / 0.7% | 0.657 / 0.604 |
| oracle columns + R3 (`oracle`) | 0.877 / 0.837 | 0.760 / 0.697 | 87.5% / 83.0% | 70.2% / 62.0% | 54.6% / 34.1% | 70.2% / 62.0% | 0.0% / 0.0% | 0.0% / 0.2% | 0.747 / 0.704 |

Pooled over cells, P4 + R3 has 35.7% / 17.1% correct and 46.6% / 38.5% linked: 207,765 linked cells of 470,624.

| Difference, averaged, in points | Correct | Linked |
|---|---|---|
| R3 − R2 | **+13.6 [12.1, 15.2]** | +10.0 [8.6, 11.6] |
| R3 − R0 | +21.1 [19.4, 23.0] | +12.4 [10.9, 13.9] |
| Annotated rows − R3, same columns | **+53.1 [50.7, 55.6]** | +37.7 [35.7, 39.6] |
| Annotated columns − P4, same rows (R3) | +18.5 [16.5, 20.5] | +24.9 [23.1, 26.7] |

Folds 3 and 4, not used while designing, agree: 35.5% / 16.6% correct, 46.8% / 35.9% linked; R3 − R2 +12.4 [10.2, 14.8].

**Outcome of the frozen rules:**

1. R3 is chosen: 13.6 points over R2, 2 were asked for.
2. A neural row detector is worth proposing: 53.1 points between annotated and automatic rows, 10 were asked for.

## What goes wrong

- **Rows are found but lie a little wrong.** Row F1 is 0.86 / 0.81 at an overlap of 0.50 and 0.74 / 0.66 at 0.75. A row 40 pixels high fails 0.75 when it is about 6 pixels off. Columns fail far more seldom, being wider.
- **Row numbers shift.** The number is right for 63.2% / 32.9% of the rows. One extra row at the top of a table moves all below it. This hurts *correct* and not *linked*, and does not mix up persons. It matters if row numbers are compared with a printed number or with another source.
- **Persons are seldom mixed up:** 0.5% / 0.7% of the cells. Rows found within a table stay together across its columns, since a row line crosses the whole table.
- **Wrong variable** (8.7% / 11.7%) comes from the columns, not the rows. It is lower than with annotated rows only because fewer cells are recovered at all.
- 6.8% / 12.7% of the cells are missing, 5.6% / 9.9% merged and 8.9% / 10.5% split.
- **Hardly any page is right end to end:** 1.4% / 0.3% have at least 90% linked cells. 9.2% / 16.9% have under 10%.
- R2 may lock on to every second gap where rulings are broken. A test documents it.

On whole pages 53.7% / 49.5% are linked, on the others 31.0% / 28.9%. So even perfect columns leave half the cells, because of rows.

## After the fact: what if the crop gets a margin?

`post-hoc`, written after the results were seen. An overlap of 0.75 is strict for a thin row, and a reader is given a crop, not a score. For P4 + R3, share of annotated cells whose person and variable are right:

| | Printed / hand-drawn |
|---|---|
| Overlap at least 0.50 | 73.6% / 62.4% |
| – and at least 95% of the cell inside the crop, no margin | 18.1% / 17.5% |
| – margin of 15% of the cell's height and width | 66.6% / 53.8% |
| – margin of 30% | 71.4% / 58.8% |

So the place in the grid is right for about two cells in three, and a margin gets nearly all of those into the crop. **The price is not measured:** a margin also brings in writing from the neighbours, and whether a reader copes is a question for a test with text.

## Can M6b find rows? Feasibility only, nothing trained

| Option | For | Against |
|---|---|---|
| **Second pair of maps on the same network** (row lines and table ends), encoder shared | One pass per page; training data exists for every page, 51,983 rows; row line search and chain exist (R1, R3) | Input is 640 pixels high. A row of 45 pixels on a page 1,700 high becomes 17, and an overlap of 0.75 allows about 2 pixels |
| **Own network, page turned** (1,024 high) | 60% more pixels per row; columns untouched | Double inference; still whole page |
| Per table, on the straightened crop | Best resolution; angles already gone | Depends on P4's outlines |
| Frozen encoder of M6b, new decoder only | Cheapest; cannot harm the columns | The encoder was trained to see upright lines |

**Proposal:** a pilot on one fold with the third option, and the first as comparison. Same recipe as M6b, which cost $0.32 per network ([0018](0018-m6-five-folds.md)); two networks come to about $0.64, booked double. Gate to set beforehand, for example +10 points of linked cells over R3 on the pilot fold. **Needs the owner's approval; nothing has been started.**

What the pilot must answer first: whether a network can learn a line that is *not* on the ruling but where an annotator would cut. R3 learns part of it from writing alone.

## Works without annotations

Twenty pages were run in a process where opening any annotation file is an error. Every cell had the same table, row and column number as in the study, and corners differed by 0.0 pixels. Rows and cells take 0.14 s per page in the median, M6b not included.

492 cells were refused rather than given a number, since their lines crossed. They count as missing.

## Limits

- Exploratory. About 75 informal settings were tried on 240 pages of folds 0 to 2 before the freeze.
- R3 is trained inside tables that P4 placed on training folds. Networks behind those had seen the outer fold; only outlines and places of columns pass through.
- R3 learns one project's rule for where to cut. Another archive's rule would need new training.
- No text has been read. Linked does not mean legible.

## Record

Hashes and changes after the freeze: [0025](0025-cells-with-annotated-rows.md#record). Settings tried per fold: 12, 18, 24 and 9. All five folds chose the same: R0 price 0.3; R1 price 0.4, spacing 1; R2 price 0.1, spacing 1, writing 1; R3 price 0.8, spacing 0.3; shift 0.27 for R0 to R2. R3 saw 311,000 to 321,000 heights per fold. Ten minutes for the whole row stage on the owner's computer. Modal: $0.
