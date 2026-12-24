# Evaluation of Cells and Rows

Used from Sprint 1.5.5. It adds to [evaluation.md](evaluation.md), which is frozen and scores tables and column boundaries; nothing there changes. Code: `cell_metrics.py`, `cell_truth.py`, `cell_study.py`.

## What counts as an annotated cell

- Every cell of a data table, that is a table object with more than one cell. Headings are separate objects without rows and are left out, as before.
- **Unused parts are not scored.** The guidelines tell annotators not to divide empty tables, nor the empty beginning or end of a table. Such a part is one tall row. A first or last row more than 3 times the median height, and every table with fewer than 3 rows, is therefore *ignored*: its cells are not asked for, and found cells lying mainly there are not counted as wrong.
- Cells without area are ignored. Cells that reach outside the image are kept.
- Cells keep the corners that were annotated. They are not fitted.

## Matching

Cells of a page are paired one to one by intersection over union (IoU), largest first, over all tables at once. Tables are paired the same way by their outlines, as in evaluation.md. A pair says that two cells cover the same place. Whether the number of the table, column and row also agree is asked afterwards. The two are always reported apart.

| Term | Meaning |
|---|---|
| Recovered at 0.50, 0.75, 0.90 | The annotated cell has a partner with at least that IoU |
| Right index | Partner has the same table, row and column number |
| **Correct cell** | IoU at least 0.75 and right index |
| **Linked cell** | IoU at least 0.75, right table and column number, and its row holds mostly cells of the same annotated row. Rows may be numbered differently, for example after one extra row at the top; the person and the variable are still right |
| Wrong variable | IoU at least 0.50, but another column or table number |
| Wrong person | IoU at least 0.50, in a row that mostly holds another annotated row |
| Foreign | IoU at least 0.50, and more than a quarter of the crop lies in other annotated cells |
| Merged | The found cell holds more than half of each of two or more annotated cells |
| Split | Two or more found cells lie mainly inside the annotated one |
| Missing | No partner, or IoU below 0.1 |

Wrong variable and wrong person are **silent**: the crop looks fine, and a perfect reader would file the value in the wrong place.

"Correct" and "linked" are about geometry and place. They say nothing about whether the text would be read correctly.

**Whole-table similarity:** GriTS for cell location ([Smock et al., 2022](https://arxiv.org/abs/2203.12555)), computed here from the paper's description. It finds the most similar rows and columns of two grids, keeping their order, so one missing column costs one column and not all that follow. The value given is the lower bound, which is that of a real alignment. Tables are first paired by outline, and ignored cells are left out. Values are not comparable with those of published benchmarks.

**Rows and columns** are compared as intervals across the middle of the annotated table, one to one, at the same three levels.

## Averages

- **Macro:** share per page, averaged over pages. **Micro:** pooled over cells.
- "Averaged" is the mean of the printed and the hand-drawn value, as in extension 1.5.3.
- Intervals are 95% percentile intervals over source groups drawn with replacement, 10,000 times, for macro and micro alike. Cells and pages are never treated as independent.

## Names of runs

Every configuration that used a true coordinate has `oracle` in its name. Only `P4 + R0` to `P4 + R3` are end to end.
