# Experiment 0039: learning from Finnish dates

**Label:** `exploratory`, rules frozen first in [extension 1.5.11](extension-1.5.11.md) (SHA-256 `f190e184…bfbd786`). Sprint 1.5.11, 2026-12-24. Numbers: `benchmark/tuning-v1.json`.

## Short answer

**Training helps the dates it is trained on and ruins the others.** After 3,927 Finnish cells `fin` reads 71.5% of new Finnish dates right under the guide, up from 66.0%. On Swedish dates it falls from 86.0% to 73.7%, and without the guide from 78.0% to 32.4%. By the frozen rules the trained reader is **rejected**. The arm that trains all weights was never finished.

![Results](../figures/tuning.png)

## Against the frozen rules

| Rule | `decoder` | `whole` |
|---|---|---|
| 1. Gain on Finnish cells, guided: at least +5, interval above 0 | **+5.5** [2.7, 8.3], 109 mended, 50 broken. Met | Not measured |
| 2. Swedish cells, guided: interval above −2 | **−12.4** [−15.5, −9.5], 13 mended, 105 broken. **Failed** | Not measured |
| 3 and 4. Choice | The guided published reader stays | |

Without the guide: +13.4 [9.9, 17.2] on Finnish cells, −45.6 [−49.4, −41.1] on Swedish ones.

The guide and the training mend largely the same mistakes: the guide adds 7.5 points to the published reader and nothing to the trained one (71.9% plain, 71.5% guided). **More than half of what training gives on Finnish cells (13.4 points) is had without any training (7.5).**

## What is lost and gained

| Dates right, guided, % | Published | `decoder` |
|---|---:|---:|
| Finnish: day / month / year | 77 / 86 / 90 | 83 / 90 / 91 |
| Finnish: printed / hand-drawn tables | 68 / 49 | 72 / 63 |
| Finnish: day and month never seen in learning (35 cells) | 40 | 49 |
| Finnish: year never seen in learning (19 cells) | 58 | 47 |
| Swedish: day / month / year | 93 / 93 / 95 | 86 / 92 / **72** |
| Swedish: born / died (month word) | 79 / 92 | 58 / 87 |

Swedish years suffer most: 38 becomes 28, 47 becomes 37, 80 becomes 20. It is not that these years are rare in the Finnish records: 99% of the Swedish ones occur there, and years from 1870 to 1899 are read no better (58%) than the others (62%). A likelier cause is the **order**. In the Finnish cells the first number is a day, which begins with 1, 2 or 3; in the Swedish ones it is the year. The trained reader begins 78 answers with a 1 and 56 with a 2, where 33 and 14 do. This was looked for after the result and not tested apart. Groups with 19 and 35 cells are too few to conclude from.

![Cells](../figures/tuning_examples.png)

## Training

One seed, five epochs, 253.6 million of 558 million weights learn. On the check cells 56.0% became 71.6%; the last three epochs gave 0.7 points, while the loss on the learning cells went on falling (0.15 to 0.05). More epochs would not have helped. 434 s on an A10, 7 GB.

## Deviation: the arm `whole`

Modal took the controller's machine back after ten minutes and the run ended without weights, in its fourth epoch. On the check cells it stood at 73.1%, 72.2% and 74.2% after one to three epochs, a little above `decoder` (63.9%, 69.8%, 70.9%). That is no result: the judging cells were never read, and whether it forgets as much is unknown. A new run would bring the bookings of this experiment to $2.42, over the owner's limit of $2, so it was not started.

## What follows

- The choice between a specialist and one reader for all goes on in [0040](0040-what-the-reader-forgets.md), where weights half-way between the two do better than either.
- Swedish cells were read before by `published`; no choice here used them.

**Cost:** upper estimate $0.61 in all, $0.31 of it for the lost run.

## Addendum, 2026-12-24: the arm `whole`, trained again

The owner raised the budget and approved a new attempt. Data, settings, seed and scoring are those frozen in 1.5.11; new are only a saved state after each epoch, by which a moved run goes on, and a longer time in which a machine may take over. The run was not moved. What it adds is the judgement that the lost run never reached (`tuning-v2.json`; every number that was in v1 is unchanged):

| Dates right, % | Published | `decoder` | `whole` |
|---|---|---|---|
| Finnish, 1,073 | 58.4 | 71.9 | **80.7** [77.1, 84.3] |
| Finnish, guided | 66.0 | 71.5 | **80.2** [76.5, 84.0] |
| Swedish, 744 | **78.0** | 32.4 | 15.3 [12.2, 18.6] |
| Swedish, guided | **86.0** | 73.7 | 58.1 [50.7, 65.1] |

Training all the weights is the best way to a reader of Finnish dates we have, and the worst reader of Swedish ones: what it gains at home, +22 points, it loses about threefold elsewhere. The guide no longer helps at home, since the reader has learned the form itself. On the check cells the five epochs gave 70.2, 76.4, 76.6, 77.0 and 82.3; the last was kept, and it is not certain that more would not have helped. The lost run had 73.1, 72.2 and 74.2 after three, with the same seed, so runs on a GPU differ by a few points. One run each is no measure of that spread.

**Cost of the new run:** 1,271 s on an A10.
