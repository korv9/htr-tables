# Experiment 0025: how many cells come out right when the rows are given?

**Label:** `oracle`. Every configuration here uses annotated rows, so **none is an end-to-end result**; those are in [0026](0026-automatic-rows.md). Out of fold on 1,252 training pages. Rules: [extension 1.5.5](extension-1.5.5.md) and [cell evaluation](../cell-evaluation.md), frozen before the run. Run 2026-12-23, [Sprint 1.5.5](../sprints/tables/1.5.5-cell-extraction.md). Modules: `cells`, `cell_truth`, `cell_metrics`, `cell_study`. Numbers: `benchmark/results-1.5.5.json`.

## Short answer

**With given rows, 79% of the cells are right** with the columns of M6b-P4: 81.9% on printed pages and 75.9% on hand-drawn ones. Right means at least 0.75 overlap, and the right table, row and column number.

**A page that is not whole still has 61% right cells.** Of the pages, 62% and 40% are whole; the page score hides most of the usable cells. But on the same pages **26% of the cells are filed under the wrong variable**, without any visible sign in the crop.

![Cells and whole pages](../figures/cells_methods.png)

## Results

Mean over pages, printed / hand-drawn. 1,243 pages have scored cells, 470,624 in all (329,393 and 141,231).

| | Recovered at 0.50 | at 0.75 | at 0.90 | **Correct cells** | Wrong variable | Wrong person | GriTS |
|---|---|---|---|---|---|---|---|
| A: annotated columns too | 100.0% / 100.0% | 99.8% / 99.8% | 98.3% / 98.4% | 99.8% / 99.8% | 0.0% / 0.0% | 0.0% / 0.0% | 0.987 / 0.986 |
| B: M0+ | 88.3% / 82.9% | 77.7% / 73.3% | 48.5% / 49.3% | 38.6% / 42.6% | 45.7% / 36.7% | 1.6% / 1.5% | 0.728 / 0.719 |
| C: M3 | 93.0% / 82.9% | 81.3% / 73.0% | 48.1% / 48.9% | 67.8% / 42.7% | 16.9% / 36.4% | 0.6% / 1.4% | 0.802 / 0.719 |
| D: M6b | 97.1% / 93.0% | 89.6% / 86.3% | 58.4% / 59.1% | 79.5% / 71.1% | 11.7% / 17.7% | 1.5% / 2.8% | 0.848 / 0.818 |
| **E: M6b-P4** | 98.0% / 94.6% | 91.1% / 88.9% | 59.5% / 61.4% | **81.9% / 75.9%** | 10.4% / 14.9% | 0.4% / 0.6% | 0.867 / 0.855 |

Pooled over cells instead of pages, E has 81.4% and 75.1% correct: 268,138 and 106,057 cells, together 374,195.

| Difference in correct cells | Printed | Hand-drawn | Averaged |
|---|---|---|---|
| E − D | +2.4 [1.3, 3.5] | +4.8 [2.7, 7.0] | **+3.6 [2.5, 4.8]** |
| E − C | +14.1 [10.3, 18.0] | +33.2 [28.6, 37.9] | +23.7 [21.1, 26.1] |
| E − B | +43.3 [39.5, 47.1] | +33.3 [28.7, 38.0] | +38.3 [35.4, 41.0] |

Folds 3 and 4 alone give E − D +3.4 [1.6, 5.3].

M0 was not scored on cells. The figure of all models by page is [models_evolution](../figures/models_evolution.png).

**Check A** says that the way of building cells costs almost nothing: straight lines crossed give 99.8% of the annotated cells back.

## Is a page that is not whole useless?

*Whole* is the frozen page score for columns. Configuration E.

| Pages | Number | Recovered at 0.75 | Correct | Wrong variable |
|---|---|---|---|---|
| Whole | 528 / 160 | 94.9% / 96.9% | 94.9% / 96.9% | 0.0% / 0.0% |
| **Not whole** | 319 / 236 | 84.7% / 83.6% | **60.3% / 61.7%** | 27.7% / 25.0% |

Averaged over the two materials, 61.0% [57.8, 64.5] are correct on pages that are not whole. The frozen rule 3 asked for half: **met, with annotated rows.** With automatic rows it would not be: 30.0% linked, 17.8% correct ([0026](0026-automatic-rows.md)).

- 60.2% / 49.8% of the pages have at least 90% correct cells, and 21.8% / 22.5% at least 99%.
- 2.6% / 6.6% have under 10%.

**The two scores measure different things.** The page score says "nothing to correct here". The cell score says how much is left when something is wrong. Neither can stand for the other: one page in the "not whole" group may have 99% right cells or none.

## Overlap

![Overlap](../figures/cells_overlap.png)

Most cells lie above 0.85 with annotated rows. At 0.90 only six of ten pass. The columns are placed within about 0.5% of the table width in the median; on a narrow column that is a tenth of its width. So 0.90 mostly asks about narrow columns.

## Limits

- Annotated rows also tell which rows belong to which table and where a table ends. Automatic rows do not.
- "Correct" is about place. **No text has been read.** An overlap of 0.75 may still cut writing.
- One annotator per page. How far two would differ is unknown.
- The columns come from P4, whose design was shaped by errors on the same folds.

## Record

Frozen 2026-12-23 23:34, before any cell score with predicted lines and before any row method was run on folds 3 and 4. SHA-256, first 16 characters:

| File | At the freeze | As run |
|---|---|---|
| `extension-1.5.5.md` | `981d416a613b1807` | Same |
| `cell-evaluation.md` | `114d998060c75fe5` | Same |
| `rows.py` | `37cd2301e45245be` | Same |
| `cells.py` | `0052635db4a7cad0` | Same |
| `cell_truth.py` | `4ef16a00168b3260` | Same |
| `cell_metrics.py` | `9cda22c42c96d5ff` | `8dcbd2b6681d058a` |
| `cell_study.py` | `993a1dc7a54fdb87` | `71968060049da089` |

**Changes after the freeze,** none of which touches a method or a rule:

1. Nine pages without data tables or scored cells stopped the program. They now give empty results and are left out of all means.
2. OpenCV's intersection of polygons was wrong for a few very thin cells: 4 of 424,741 pairs, found because one page had a GriTS above 1. Cells under 300 square pixels are now intersected exactly. All scores were computed again, and none is above 1.
3. Later, changes for type checking, and a post-hoc stage in `cell_study` ([0028](0028-can-cells-be-trusted.md)). The final code gives the same scores on every eighth page (157).

Hardware: the owner's computer, two to four processes. Scoring all configurations took 4 minutes. Modal was not used.
