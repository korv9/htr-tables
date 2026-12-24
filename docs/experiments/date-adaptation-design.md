# Design: adapting a reader to dates, and choosing what to annotate

**Status:** proposal, 2026-12-24. **Nothing has been trained.** Needs the owner's approval, a budget and a frozen extension.

*Added after Sprint 1.5.10:* stage 1 is replaced by the [design after 0035](fine-tuning-design.md). Stage 2 stays as a later step.

## Why

`fin` reads 64% of the dates on annotated cells and causes 55% of the losses of the automatic chain ([0033](0033-reading-dates.md)). Both frozen conditions for proposing this are met. If every one of its errors vanished, delivered records would go from 52% to at most 78% (`oracle`, an upper limit and not a forecast).

Hypothesis: the errors are partly a matter of form. The reader was trained on lines of text and meets stacked fractions. A few thousand examples could teach the form. **Not shown.**

## Material

| Role | Folds | Cells | Pages | Source groups |
|---|---|---:|---:|---:|
| To learn from | 2, 3, 4 | 5,983 | 186 | 96 |
| To measure on, not read so far | 0, 1 | 3,462 | 114 | 53, weighing as 22 |
| For a last comparison | development split | 1,947 | 41 | 33 |

- One fifth of the learning groups stops the training, and counts as annotated.
- Folds 0 and 1 must **both** be measured on: the smallest difference that can be seen (5% two-sided, 80% power) is then about 3 points between similar readers and 4.5 between unlike ones. With fold 1 alone it is 4.4 to 6.7. Worked out from the spread between groups in 0033; an estimate.
- Folds 2 and 3 have been used for comparing readers, fold 4 for choosing crops. As learning material that does no harm.

## Stage 1: does it help at all?

`fin` adapted with all learning material, three seeds, against `fin` as published. Cuts as in 0032.

**Rule to freeze:** at least +5 points of `digits` on annotated cells of folds 0 and 1, interval above 0, and hand-drawn pages do not fall. Without this, no stage 2.

## Stage 2: what should be annotated?

| Choice of cells | Uses |
|---|---|
| Random pages | Baseline. Whole pages, since that is how people work |
| Spread over volumes | Name of the volume |
| Spread over clusters of pictures | Embeddings of the reader |
| Least sure first | Confidence of `fin` |
| Half unsure, half spread | Both |

- Budgets: 100, 400 and 1,600 cells, and all. Same number of updates for each.
- Three draws for each, with their own seeds.
- Rule to freeze: a strategy is better than random if its interval at 400 cells lies above 0, after correction for four comparisons. With 22 effective groups **only differences of about 5 points or more could be seen**, so "no difference shown" is the likely outcome for some.
- Cells come in columns: a person who opens a page reads the whole column. Cost must be counted in pages and cells. No time has been measured.

## Are the embeddings any good for this?

Tried on 297 development cells with the encoder of `lion`, mean over the picture (`exploratory`, 2026-12-24).

| Nearest neighbour has the same | By chance | From any other cell | From another source group |
|---|---:|---:|---:|
| Page | 1% | 55% | – |
| Source group | 9% | 68% | – |
| Way of writing the date | 31 to 33% | 83% | 63% |
| Material | 70 to 72% | 95% | 76% |
| First digit | 28% | 35% | 36% |

- For unseen groups a linear model explains 60% of the variation in paper brightness, 54% in contrast, 82 to 84% in height and width of the cell.
- With the paper removed first, brightness is gone (−7%), but the neighbour is still from the same page in 44% of cases, and height and width remain at 77% and 82%.

**Observation:** the clusters follow page, scan, size and form of the date, hardly the digits. **Not shown:** whether they follow the hand, since writers are not labelled and one page is mostly one hand. "Clusters of handwriting" would be a claim without evidence. As a way to spread a sample over kinds of material they may still do.

## Traps

- **Unsure first** picks faint and wrongly annotated cells. Confidence is too high by 0.3, and empty answers count as sure ([0034](0034-confidence-and-review.md)).
- A test set chosen by any of the strategies would be biased. Folds 0 and 1 are used whole.
- Ten source groups hold a third of the cells.
- Unknown overlap between the training of `fin` and these pages can hide a gain or make one.

## Cost

Speed of training was not measured. Reading runs at 46 cells per second on an L4. If a training step costs three times as much, 5,000 cells for five epochs take about 30 minutes, or $0.50.

| Part | Trainings | Calculated | Booked, doubled |
|---|---:|---:|---:|
| Measure speed and memory | – | $0.10 | $0.20 |
| Stage 1 | 3 | $1.50 | $3.00 |
| Stage 2: 5 strategies × 3 budgets × 3 draws, half as many updates | 45 | $11 | $22 |

**Stage 1 fits the budget. Stage 2 as a whole does not.** Random against one strategy at two budgets is 12 trainings, about $3, booked $6. Adapting only the decoder, or a small CTC model, would be cheaper and is a choice for the measured stage.
