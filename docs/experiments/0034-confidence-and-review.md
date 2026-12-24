# Experiment 0034: can doubtful readings be found, and do three readers help each other?

**Label:** `exploratory`, rules 5 and 6 of [extension 1.5.7](extension-1.5.7.md) frozen in advance. Automatic chain D, 4,063 records of folds 2 and 3, reader `fin` unless said. Run 2026-12-24, [Sprint 1.5.7](../sprints/tables/1.5.7-handwriting-recognition.md). Numbers: `benchmark/reading-1.5.7.json`, parts `review` and `together`.

## Short answer

**At 95% right, at most 3% of the records could be accepted without review; 20% was asked for.** All signals together rank errors well (AUROC 0.85), so they can order the work of a reviewer. They cannot replace one. A vote of the three readers is worse than the best reader alone.

## Signals

The combined score is a logistic regression fitted on the 467 development records, where nothing was tuned on folds 2 and 3.

| Signal | AUROC, digits right | AUROC, delivered | Coverage at 90% delivered | At 95% | At 99% |
|---|---:|---:|---:|---:|---:|
| Reader's confidence | 0.777 | 0.751 | 0% | 0% | 0% |
| Its least sure letter | 0.758 | 0.736 | 0% | 0% | 0% |
| Geometry of the cell | 0.609 | 0.645 | 2.7% | 0% | 0% |
| Reader × geometry | 0.675 | 0.703 | 4.2% | 2.7% | 0% |
| Number of other readers that agree | 0.639 | 0.626 | 0% | 0% | 0% |
| Looks like a date | 0.725 | 0.688 | 0% | 0% | 0% |
| Is a possible day and month | 0.754 | 0.714 | 0% | 0% | 0% |
| **All together** | **0.886** | **0.851** | **10.4%** | **0%** | **0%** |

**Frozen rule 5:** at least 20% of the records at 95% delivered. Got 2.7% at best and 0% with all signals. **Failed.**

For the *text alone* the combined score accepts 44.4% at 90% right and 12.1% at 95%. What spoils it is the place: a surely read date in the wrong column looks like any other.

| Reviewed first, by the combined score | 5% | 10% | 20% | 30% |
|---|---:|---:|---:|---:|
| Undelivered records found | 10.3% | 20.1% | 38.8% | 55.8% |
| By the reader's confidence | 10.2% | 19.6% | 35.8% | 48.6% |

48% of the records are undelivered, so no order could find more than 62% of them by reviewing 30%. PR AUC for errors: 0.860 combined, 0.770 reader.

![Confidence](../figures/read_confidence.png)

## Sure and wrong

- **All three readers are far too sure.** Mean gap between confidence and accuracy: `fin` 0.31, `lion` 0.42, `ctc` 0.46. At 0.9 and above `fin` has all digits right in 73% of the records.
- Of 2,255 records with a confidence of at least 0.95, 698 are not delivered (`post-hoc`). **203 of those are right texts in the wrong place,** the largest group next to the reader's own errors. Confidence of reading cannot see them.
- Among the surest tenth, 9.1% lie at the wrong variable or person.
- **An empty answer is a sure answer:** median confidence 0.98 on D. Flag empty readings by rule, never by confidence.

## Three readers

| | A (`oracle`) | D |
|---|---|---|
| Best reader, `fin` | 64.1% | 59.3% |
| At least one of three right (`oracle` choice) | 73.1% [66.8, 78.2] | 67.3% [60.8, 72.6] |
| Vote | 62.5% | 57.4% |
| Vote − `fin` | −1.5 [−2.5, −0.6] | **−2.0 [−2.7, −1.3]** |

**Frozen rule 6 failed:** two weaker readers outvote a better one. Only `lion` is right in 199 records of D, only `ctc` in 67. So there is something to gain, at most 8 points, but nobody has shown how to choose.

Agreement is a signal, though: where all three agree (857 records of D) 83% are right, where none do 39%.

`post-hoc`, an idea to test on other folds: where `fin` answers nothing, ask `lion`. +1.6 points [0.6, 2.7] on D.

## Limits

- The logistic regression has 467 records behind it. More might help the text, not the place.
- Agreement needs all three readers, about $0.02 per 1,000 cells.
- `Possible date` judges day and month only. It is a flag and never changes a text.
- Overlap of the readers' training with these pages is unknown and could make confidence look better than it is.

Code, hashes and cost: [0033](0033-reading-dates.md#record).
