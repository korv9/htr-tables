# Experiment 0028: can wrong cells be told from right ones?

**Label:** `exploratory`; the last part `post-hoc`. Out of fold on 1,252 training pages, 472,464 found cells of M6b-P4 with rows from R3. Rules: [extension 1.5.5](extension-1.5.5.md), frozen before the run. Run 2026-12-23 and 24, [Sprint 1.5.5](../sprints/tables/1.5.5-cell-extraction.md). Module: `cell_study quality`. Numbers: `benchmark/results-1.5.5.json`.

## Short answer

**Not well enough. The frozen rule failed on both materials.** The best judge has an area under the ROC curve of 0.706 on printed and 0.732 on hand-drawn pages; 0.75 was asked for. No level of confidence gave 90% right cells, so **no cell can be accepted without review**, and no saving can be claimed.

The judge ranks a little and does not single out safe cells. One reason is the rows: more than half of the cells fail the target, and about half of those only because of the strict overlap.

![Trust](../figures/cells_trust.png)

## Results

Wrong means not linked. 54.0% of the printed and 60.9% of the hand-drawn cells are wrong.

| Judge | Area under ROC | Wrong cells found by reviewing the worst 5% | 10% | 20% | Accepted at 90, 95, 98% |
|---|---|---|---|---|---|
| Weaker of the two row lines | 0.625 / 0.676 | 7.6% / 7.3% | 14.6% / 13.9% | 27.5% / 26.5% | None |
| Fixed rule | 0.636 / 0.671 | 7.2% / 7.2% | 13.8% / 13.5% | 26.6% / 25.7% | None |
| Logistic regression | 0.696 / 0.720 | 7.9% / 7.7% | 15.3% / 14.7% | 29.2% / 28.2% | None |
| **Boosted trees** | **0.706 / 0.732** | 7.7% / 7.6% | 15.2% / 14.7% | 29.3% / 28.3% | None |

Intervals for the trees: [0.690, 0.723] and [0.712, 0.751]. Chance would find 5, 10 and 20%. With so many wrong cells, no judge could find more than 19% / 16% in the worst tenth.

- Confidence is honest on average: the calibration error is 0.027 / 0.019 for the trees and 0.45 / 0.51 for the plain strength of a row line. The strength of a line must therefore never be shown as a probability.
- Reviewing whole pages is worse than reviewing cells: the least trusted tenth of the pages holds 12.4% / 10.5% of the wrong cells.

Inputs, 21 in all, none from annotations: support of the four lines round a cell, agreement with M0+, M3 and M6b on them, height against neighbours, place in the table, and the weakest and mean lines of table and page.

## After the fact: a looser target

`post-hoc`, decided after the failure was seen, with the same inputs and models. Now a cell is right if person and variable are right at an overlap of 0.50, on the idea that a margin round the crop repairs small shifts ([0026](0026-automatic-rows.md)). 24.9% / 34.8% are wrong by that target.

| Goal | Accepted without review, printed / hand-drawn | Really right among them |
|---|---|---|
| 90% | 34.9% / 13.7% | 90.2% / 91.2% |
| 95% | 11.0% / 2.1% | 92.0% / 95.6% |
| 98% | 2.2% / 0.4% | 93.1% / 98.6% |

The area under the curve is 0.735 / 0.736, still under 0.75. Reviewing the worst 10% finds 24.6% / 20.8% of the wrong cells.

So about a third of the printed cells could pass at 90%, and one in ten of those would be wrong. For population data that is a high price. The higher goals are not kept on printed pages. **This is an idea for the next rule, not a result to build on:** the target was changed after looking.

## What this says about manual review

- **By the frozen rule, nothing can skip review.**
- Even the looser reading gives a share of *cells*, not of time. A reviewer opens pages, and nobody has measured how long that takes.
- `post-hoc`: **the judge hardly sees the main silent error.** Mean confidence of a page tells pages with whole columns from the others with an area of only 0.61 / 0.66. A page where every column after a gap is shifted looks as tidy as one that is right. A check of the number of columns against a known form might see it (`hypothesis`, [0027](0027-what-one-error-costs.md)).

## Limits

- The judge learns from four folds and is tried on the fifth, but the design had seen all.
- Agreement needs M0+, M3 and M6b on the same page, more costly than M6b alone.
- The share of right cells changes with the rows. Better rows need a new judge and new thresholds.

## Record

Hashes and changes after the freeze: [0025](0025-cells-with-annotated-rows.md#record). Two to four processes, about a minute per target. The post-hoc stage `loose` was added on 2026-12-24.
