# Experiment 0031: are the cell scores of Sprint 1.5.5 right?

**Label:** `audit`. No model, nothing chosen. Run 2026-12-24, [Sprint 1.5.6](../sprints/tables/1.5.6-row-segmentation.md). Numbers under audit: `benchmark/results-1.5.5.json` ([0025](0025-cells-with-annotated-rows.md), [0026](0026-automatic-rows.md)). Nothing in those records was changed.

## Short answer

**Yes.** All reported numbers come back, and a second program written apart from the first gives the same linked cells on 60 random pages. "53.1 points" and "207,765 cells" are both right; they answer different questions with different weights.

## How 53.1 is worked out

1. For each page: correct cells over scored cells.
2. Mean over the pages of one material (*page-weighted*, "macro").
3. Mean of printed and hand-drawn, each counting half (*averaged*).

| Correct cells | Printed | Hand-drawn | Averaged |
|---|---:|---:|---:|
| Annotated rows, columns of M6b-P4 (`oracle`) | 81.91% | 75.91% | 78.91% |
| Rows of R3, same columns | 34.55% | 17.07% | 25.81% |
| **Difference** | 47.4 | 58.8 | **53.1** |

So it is the loss when row *lines, count and numbers* are automatic, given the same columns. It is counted in *correct* cells, which need the exact row number. In *linked* cells, where the row must hold the right person whatever its number, the loss is 37.7 points.

## 207,765 linked cells

153,438 on printed pages and 54,327 on hand-drawn ones, of 470,624 scored cells (329,393 and 141,231) on 1,243 pages.

| Linked, P4 + R3 | Printed | Hand-drawn | Both |
|---|---:|---:|---:|
| Page-weighted | 45.15% | 37.24% | 41.20% averaged; 42.63% over all pages |
| Cell-weighted | 46.58% | 38.47% | 42.52% averaged; **44.15% over all cells** |

207,765 / 470,624 is 44.15%. The 45.1% and 37.2% in the reports are page-weighted. Large tables do slightly better, so cell weights are higher.

Correct cells: 141,653, or 30.10% of all cells, 25.81% page-weighted and averaged.

## Is a linked cell really the right one?

A second program was written for this audit: exact overlap of polygons, best one-to-one assignment, and its own test of column number and person.

| Check, 60 random pages | Result |
|---|---|
| Linked cells, second program against stored | 10,090 = 10,090 |
| Annotated rows with linked cells | 1,905 |
| – whose linked cells lie in more than one found row | **0** |

What it means: same column number, and an overlap of at least 0.75, in a found row that mostly holds that person. It does **not** mean that the text was read, or that the row number is right.

## Other points

| Point | Finding |
|---|---|
| Merged cells | None in the material. Nothing to assign |
| Pages left out | 9 of 1,252 have no scored cell: one has no table, eight have only tables of one or two rows |
| Tall empty ends, tables of under 3 rows | Not scored, on either side |
| Errors in scoring mended during 1.5.5 | Listed in [0025](0025-cells-with-annotated-rows.md) and [the sprint record](../sprints/tables/1.5.5-cell-extraction.md); the stored scores are from after the repair |
| Post-hoc measures | Margin around crops, and trust at a looser level. Both labelled, neither used for a decision |
| Leakage, R3 | Its trees were trained on tables outlined by networks that had seen the scored fold. Only outlines are concerned, and no annotation of the scored fold. **Small and in favour of R3.** The comparison with R4 therefore leans against R4 |
