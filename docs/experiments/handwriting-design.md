# Design: from Cells to Text

**Status:** done for dates in [0033](0033-reading-dates.md), under the rules of [extension 1.5.7](extension-1.5.7.md); names and places remain. The text below is the proposal as written.

**As proposed:** 2026-12-24. **Nothing has been run and no weights downloaded.** Needs the owner's approval of models, budget and a frozen extension.

## Question

How much of the loss in the text comes from the reader, and how much from the grid?

## Same text, three crops

| | Crop | Tells |
|---|---|---|
| A | Annotated cell | What the reader can do (`oracle`) |
| B | Automatic cell: M6b-P4 columns and the best automatic rows | What the whole chain does |
| C | B, but only cells that pass a check of quality | What is gained by leaving work to people, and what it costs in coverage |

The reader is the same in all three and is not adapted. Its settings are fixed on cells outside the evaluation. For C, the check is chosen on other folds; the simple rule and the learned judge of 1.5.5 did **not** separate good from bad cells well enough ([0028](0028-can-cells-be-trusted.md)), so C starts as an open question. The reader's own confidence is a new signal to try.

## Material

| Set | Cells | Role |
|---|---:|---|
| Training dates, all five folds | 9,112 readable, of 9,445 | **Main comparison A–B–C.** 149 source groups, about 54 in effect. Each page gets the grid of networks that have not seen its group |
| Pielavesi, ruled parts without headings | 16,694 readable and not marks, before repeats | Names, parishes, occupations. One group: described, without intervals over groups. The networks of outer fold 3 have not seen the parish |
| Development split | 1,832 without `?` | Kept for one check after the choice of reader |
| Test split | – | Sealed |

R4 exists for outer fold 3 only (2,249 dates) and did not meet its rules ([0029](0029-neural-rows.md)). **B uses R3 on all folds,** with R4 beside it on fold 3.

## Measures

Text is compared as annotated. Only white space is made alike, and letters are put in one Unicode form. A second score with full stops and spaces removed is reported beside the first, never instead of it.

| Measure | Over | Notes |
|---|---|---|
| Character and word error rate | Cells that have a crop | Sum of edits over sum of characters, and per page |
| Exact string | Same | The main measure of the reader: a date with one wrong digit is a wrong date |
| Exact digits | Dates and numbers | All digits right, whatever stands between |
| **Right text in the right place** | **All transcribed cells** | Exact string, right column number and the row of the right person. **A missing cell counts as wrong** |
| Coverage | All transcribed cells | Share that has a crop, and for C share that passes |

A cell from the grid belongs to the annotated cell that it overlaps by at least half, one to one, as in [cell-evaluation.md](../cell-evaluation.md).

## Where the loss arises

Every transcribed cell falls into exactly one class:

1. right text, right place
2. right text, wrong person or variable: silent and worst
3. right place, wrong in both A and B: the reader
4. right place, right in A and wrong in B: the crop
5. wrong place and wrong text
6. no crop: the grid

Class 4 is the price of poor crops with everything else equal. A few cells will be right in B and wrong in A; they are counted and shown.

![From page to record](../figures/chain_planned.png)

## Crops

Margins matter: a cell that is moved by 0.2 rows cuts letters and brings in others. Test crops as found, and with 15% added above and below. This choice is made on inner folds. Cells of several lines go to the reader line by line or not at all; which is decided before the run and reported. Empty cells have no annotated text here, so **made-up text for empty cells cannot be measured on the dates**. The marked `empty` cells of the training split (21,074) can be used for that: 1,000 drawn at random, and any text is an error.

## Rules proposed

- Report A − B on exact strings and on right text in right place, averaged over printed and hand-drawn, with intervals over source groups.
- A reader is preferred by exact strings in A on inner folds.
- No verdict on names or places from the dates.

## Readers

Order and reasons: [handwriting-models.md](../research/handwriting-models.md). First round, three readers: the Finnish multicentury TrOCR, the Finnish PP-OCRv6 with table cells, and Riksarkivet's large Swedish Lion. Two families and two archives. A fourth, the Finnish cell model, only if the first round is cheap.

Overlap: whether Kansallisarkisto trained on some of these pages is unknown. A − B is safe from this, A alone is not.

## Cost

| Step | Where | Estimate |
|---|---|---|
| Cutting crops | Private volume in Europe, CPU | Cents |
| 200 cells per reader, to measure speed and check settings | GPU | Must come first; at most $0.30 booked |
| About 28,000 cells × 2 crops × 3 readers | GPU | From the measured speed. **Not started if over $2 with the safety factor** |

No figure for the last row is given, since no speed has been measured here. Crops stay in the private volume. Names of living persons are not expected in records before 1920, but dates of birth reach later in a few cells, so nothing is shown in public.

## How much annotation does a reader need?

Can it be studied? **For dates, yes. For general handwriting, not with this material.**

| | Dates | General |
|---|---|---|
| Cells to learn from | About 5,400 in three folds | 16,694, all from one parish |
| Independent groups | About 90 in three folds | 1 |
| Cells to test on | About 1,800 per fold | 1,832 from 33 groups (development) |

A possible study, after the comparison above:

- **Sizes:** 100, 300, 1,000, 3,000 and all cells of three folds. Same number of updates. Cells that stop the training count as cost.
- **Ways to choose:** random; spread over volumes; one from each cluster of image features; least sure by the reader; half clusters and half unsure. Each may see only images, the reader's output and the volume, never the text of cells not chosen.
- **Cost of annotation** is counted in cells and characters. Time per cell has not been measured, so no hours or money.
- **Reader:** the small CTC model. Training a 2 GB model 25 times or more does not fit in the budget.
- **Runs:** 5 ways × 4 sizes, plus one with everything, × 3 draws = 63 runs. Too many for one step: begin with random against spread, 3 sizes and 3 draws, 18 runs.

What can be detected depends on how much groups differ, and is not known before the first reading. Work out the smallest detectable difference from the A–B run and drop the study if it is over 5 points.

Known before: small samples help much when a model is adapted to one writer or document ([Kohút and Hradiš, 2025](https://arxiv.org/abs/2503.19546), extract). Sampling by uncertainty has both helped and not in published work. None of the ways above is new.
