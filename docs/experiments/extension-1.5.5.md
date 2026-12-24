# Exploratory Extension 1.5.5

**Status:** written and hashed on 2026-12-23, before any row method was scored on an outer fold. Hashes: [0025](0025-cells-with-annotated-rows.md#record).

Not part of protocol v1, which is unchanged, as are the earlier extensions. Definitions: [cell-evaluation.md](../cell-evaluation.md). Networks, columns and tables are those stored in 1.2 to 1.5.4; none is made again. The test split stays sealed and the development split is not read.

## Questions

1. How many annotated cells come out right when rows are given and columns are predicted?
2. How many when rows are found automatically too?
3. How many cells are right on pages whose structure is not whole?
4. Which single errors do most harm?
5. Can wrong cells be told from right ones without annotations?

## What was known when this was written

- The columns: P4 and its scores on all five folds, from 1.5.4.
- Check A on 150 pages from all folds, to test the code: 99.9% of cells recovered at IoU 0.75.
- Row methods were tried on 240 pages from folds 0 to 2, about 75 informal settings. R3 was then fitted on the other two of those folds. Row F1 at IoU 0.75, printed / hand-drawn: R0 0.60 / 0.54, R1 0.61 / 0.54, R2 0.65 / 0.62, R3 0.76 / 0.71.
- No row method has been run on folds 3 and 4, and no cell score has been computed for predicted rows or columns.

## Configurations

| Name | Rows | Columns | Kind |
|---|---|---|---|
| A | Annotated, as straight lines | Annotated, as straight lines | `oracle`, check of the pipeline |
| B, C, D, E | Annotated | M0+, M3, M6b, M6b-P4 | `oracle` |
| P4 + R0 | Rulings | M6b-P4 | Automatic |
| P4 + R1 | Rulings and even spacing | M6b-P4 | Automatic |
| P4 + R2 | The same and writing | M6b-P4 | Automatic |
| P4 + R3 | The same chain, evidence weighed by gradient boosting | M6b-P4 | Automatic |
| Oracle columns + R3 | R3 | Annotated | `oracle` |

In B to E every predicted table gets the rows of the annotated table it overlaps most.

R3 is not a neural network. It is fitted on three folds. Settings are chosen on the inner fold: 12 for R0, 18 for R1, 24 for R2, 9 for R3, by row F1 at IoU 0.75, averaged over printed and hand-drawn. A tie goes to the first listed.

**A dependency to know about:** row models learn on tables that P4 placed on the training folds. The networks behind those tables had seen the outer fold. Only the outlines and the places of the columns pass through, never an annotation of an outer page.

## Measures

Main: share of correct cells and of linked cells per page. Also everything in [cell-evaluation.md](../cell-evaluation.md).

A page has *whole structure* if frozen protocol v1 says so for its columns. Rows are not part of that.

## Rules decided in advance

1. **Row method.** R3 is chosen if it has at least 2 points more correct cells than the best of R0 to R2, averaged, with an interval above 0. Otherwise the best of the simpler ones.
2. **A neural row detector is worth proposing** if annotated rows give at least 10 points more correct cells than automatic rows on the same columns, with an interval above 0.
3. **Cells are useful where structure is not whole** if at least half of the cells on such pages are correct with annotated rows, averaged.
4. **Trust can be judged automatically** if the area under the ROC curve for wrong cells is at least 0.75 on both materials, and if the share right among accepted cells is at most 2 points below what the threshold was set for.

## Simulated errors

One error at a random place in the annotated grids of every training page with a table of at least four columns and five rows. Everything else stays true. Label: `simulated`.

## Trust

Target: a found cell is *linked*. Cells in unused parts are left out. Four scores: the weaker of its two row lines; a fixed rule multiplying support of row and column lines and agreement of methods; logistic regression; gradient boosting. The last two learn from the other four folds and use thresholds set on pages they did not see. Thresholds aim at 90, 95 and 98% right. Review budgets: 5, 10 and 20% of the cells.

## Limits

The labels are one annotator's. The size of the disagreement between annotators is unknown here, because the pages annotated twice belong to the sealed test set. Exploratory: the design of the row methods was seen on pages that are in outer folds 0 to 2, so folds 3 and 4 are reported apart.
