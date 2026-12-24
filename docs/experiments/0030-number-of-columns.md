# Experiment 0030: do similar pages tell how many columns there should be?

**Label:** `exploratory`, with annotated rows (`oracle` for rows only). Out of fold on 1,252 training pages. Rules: [extension 1.5.6](extension-1.5.6.md), part B, frozen before the run. Run 2026-12-24, [Sprint 1.5.6](../sprints/tables/1.5.6-row-segmentation.md). Modules: `forms`, `row_study forms`. Numbers: `benchmark/results-1.5.6.json`.

## Short answer

**As a warning, yes on printed pages. As a repair, no.** When the nearest annotated pages agree on another number of columns than M6b-P4 found, the page is wrong in 62% of the cases on printed material, against 28% of all printed pages. The warning finds 42% of the wrong ones. Reading the page again with the expected number gains 0.4 points of correct cells, where 1 was asked for. M6b-P4 stays as it is.

## Method

The five nearest annotated pages, found from the lines on the page as in M6b-P4, vote on the number of columns per table. Nobody tells which form a page is on: neither the query's form nor any form name is used. Too little agreement or likeness means *form not recognised*, and nothing is done.

- **Flag:** the agreed numbers differ from those of P4.
- **Repair:** the best path through the lines of M6b with exactly the agreed numbers, if it is worth at most `loss` less.

## Results

| | Printed | Hand-drawn |
|---|---:|---:|
| Pages | 855 | 397 |
| Wrong number of columns by P4 | 28.4% | 49.6% |
| Form recognised | 77.8% | 12.3% |
| Pages flagged | 165 | 40 |
| – that really are wrong | **61.8%** | 50.0% |
| – where the agreed number is the right one | 33.9% | 10.0% |
| Wrong pages that are flagged | **42.0%** | 10.2% |
| Pages changed by the repair | 47 | 3 |

| Averaged, annotated rows | M6b-P4 | With repair | Difference, points |
|---|---:|---:|---|
| Correct cells | 78.9% | 79.4% | +0.4 [0.0, 0.8] |
| – printed | 81.9% | 82.6% | +0.7 [0.0, 1.4] |
| – hand-drawn | 75.9% | 76.1% | +0.2 [−0.2, 0.6] |
| Wrong variable | 12.7% | 12.2% | −0.4 [−0.8, 0.0] |

**Outcome of the frozen rules:** 1. the flag is useful (60% and 30% were asked for): **yes**, narrowly on the first. 2. the repair replaces P4: **no**.

## Why the repair does so little

- The agreed number is right on only a third of the flagged printed pages. **The flag knows that something is off, but not what.** Annotators divide the same printed form in different ways: 29% of printed pages deviate from the usual annotation of their form.
- Where the missing line has left no trace in the maps, the path has nothing to choose and costs too much. The setting chosen in every fold was the strictest on this.
- Hand-drawn pages have no form in common, so nearly nothing is recognised. The rule stays silent there, as it should.

## Use

Send flagged pages to a person first. By this measure 165 of 855 printed pages would be looked at, and 102 of them need it. This is a filter for pages, and says nothing about single cells.

## Limits

- The network and path of each page are those of its own outer fold, so the pages that chose a setting for one fold were read by networks that had seen that fold. Two settings came up, nearly alike, and the effect should be small.
- The 60% rule was passed by 1.8 points, without an interval in the rule. It may fail on other pages.
- "Wrong" means other numbers than the annotation of this page, which may itself be the odd one.
- An unknown form that resembles a known one can be flagged for no reason. That happened to 63 printed pages.

## Record

| | |
|---|---|
| Settings per fold | 18. Votes 3 in folds 0, 1 and 3, votes 4 in folds 2 and 4; score 0.5 and loss 1 in all |
| Hardware | The owner's computer, 8 processes, 81 s. No cloud |
| Deviation | After the freeze an import was added to `row_report.py`, since the stored scores of 1.5.5 could not be opened without it. No rule or number was touched |
