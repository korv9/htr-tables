# Experiment 0035: do published readers carry over from Finnish to Swedish dates?

**Label:** `exploratory`, rules of [extension 1.5.10](extension-1.5.10.md) frozen in advance. 744 Swedish cells of 41 volumes (DARE), 4,016 Finnish cells of 69 source groups (folds 2 and 3, `oracle` cells). Run 2026-12-24, [Sprint 1.5.10](../sprints/tables/1.5.10-dates-across-datasets.md). Nothing was trained. Numbers: `benchmark/dates-1.5.10.json`.

## Short answer

**The Finnish reader is the best on Swedish dates too: 78.0% [71.8, 83.1] of whole dates right.** Swedish Lion gets 72.6% [66.5, 78.0], the small `ctc` 56.5% [50.9, 61.5]. The order is the same as on Finnish cells, but the lead of `fin` over `lion` shrinks from 21 points to 5. About two thirds of the errors of `fin` could be read by eye; the rest are cells cut wrongly or labels that do not fit the picture.

![Readers on two datasets](../figures/dates_datasets.png)

| | fin | lion | ctc |
|---|---|---|---|
| **Swedish, whole date** | **78.0% [71.8, 83.1]** | 72.6% [66.5, 78.0] | 56.5% [50.9, 61.5] |
| Same, month word one or two letters off allowed | 80.6% | 76.2% | 69.0% |
| Raw text exact | 77.4% | 72.4% | 54.2% |
| Day / month / year | 88.2 / 84.0 / 91.3% | 85.5 / 80.4 / 86.7% | 78.1 / 67.6 / 84.0% |
| Character / digit error rate | 7.5 / 7.2% | 8.7 / 8.6% | 12.5 / 10.6% |
| Date that no calendar has | 0.4% | 0.8% | 0.5% |
| **Finnish, whole date** | **61.0% [54.5, 66.1]** | 40.4% [33.3, 47.5] | 20.5% [15.0, 25.3] |
| Character / digit error rate | 15.1 / 13.8% | 22.6 / 19.0% | 30.8 / 28.2% |

The columns of DARE are known in advance and used for normalising, so its results are adapted to the source. Its labels are dates, not transcriptions; raw measures use the nearest way of writing the label and flatter the readers. The Finnish rows are answers of [0033](0033-reading-dates.md) scored again, not new evidence.

## The frozen rules

| Rule | Result | |
|---|---|---|
| 1. Better reader, Swedish | `fin` − `lion` +5.4 [2.6, 8.1]; `fin` − `ctc` +21.5 [17.1, 25.6] | `fin` |
| 1. Better reader, Finnish | +20.6 [16.1, 25.2]; +40.5 [36.5, 43.8] | `fin` |
| 2. Swedish minus Finnish above −10 points | `fin` +17.0 [8.9, 25.4], `lion` +32.2 [22.9, 41.3], `ctc` +35.9 [28.6, 43.6] | Met by all |
| 3. Model to fine-tune | Rule 1 decides | `fin` |
| 4. Room of 10 points or more | 32 of 48 wrong cells legible × 22.0% wrong = 14.7 points | Met |
| 6. Picture quality | 2 of 15 comparisons above 0 | See below |

**Rule 2 does not say that Swedish is easier for these readers.** The Swedish cells are larger, evenly scanned and hold two clear columns; the Finnish ones hold small stacked fractions. The rule only excludes a collapse.

One of the three readers is right in 84.5% [78.7, 89.3] of the Swedish cells (`oracle`), all three in 50.5%.

## What is written matters

![Two kinds of dates](../figures/dates_two_kinds.png)

| `date` right | fin | lion | ctc | Cells |
|---|---:|---:|---:|---:|
| Swedish: month word, day | 79.6% | 75.5% | 57.5% | 412 |
| Swedish: year, day/month | 75.9% | 69.0% | 55.1% | 332 |
| Finnish: day and month | 65.3% | 56.2% | 30.2% | 1,760 |
| Finnish: with year of two digits | 61.7% | 24.4% | 15.7% | 1,271 |
| Finnish: with year of four digits | 54.7% | 33.9% | 9.8% | 906 |
| Finnish: with ditto mark | 24.1% | 21.5% | 3.8% | 79 |

Hardest are ditto marks, then Finnish dates with a year. The part of DARE that was evaluated has no ditto marks. `lion` loses most when the year stands beside a stacked day and month.

## Kinds of errors

![Kinds of errors](../figures/dates_kinds.png)

| Share of wrong dates | fin, Swedish | lion, Swedish | ctc, Swedish | fin, Finnish |
|---|---:|---:|---:|---:|
| Visual: digits lost, added or replaced | 66% | 61% | 54% | 76% |
| Language or form: month word, letters for digits, not understood | 33% | 38% | 45% | 14% |
| Nothing read | 1% | 1% | 1% | 10% |

- Month words fail as `lan`, `kan` or `han` for *Jan*, `Syst` for *Sept*, `Noo` for *Nov*, `alla` for *Aug*. No reader knows that a month is expected. A list of months would repair at most 2.7 points for `fin` and 12.5 for `ctc` (the difference between the first two rows of the first table).
- Digits: 0, 9 and 1 are read worst in Swedish cells; 5 and 9 turn into 3. Loss is more frequent than confusion in Finnish cells.
- The names describe the output. They do not prove a cause, and labels that do not fit count as visual errors.

![Digits](../figures/dates_confusion.png)

## Pictures

![Examples](../figures/dates_examples.png)

Drawn by the frozen rule: the first two by hash of each kind. The last four, with doubtful label or cut, were added by the same order after the reading by eye. Finnish and ARDIS examples are in a local gallery: `python -m htr_tables.experiments.date_views gallery`.

**Seen in the gallery, Finnish side** (fifteen cells looked at in a montage): the day stands above the month beside a large year, strokes of the next row cross the cell, the top of the day is often cut by the outline, and photographs in colour are mixed with hard black and white copies. Swedish cells are even in size and tone, and their trouble is the line that strikes out an entry.

**Reading by eye.** 72 cells, mixed, without labels or answers; one reader who is not an expert and wrote the program too.

| | As the label | Part of the date not in the picture | Something else than the label |
|---|---:|---:|---:|
| `fin` right (24) | 24 | 0 | 0 |
| `fin` wrong (48) | 32 | 8 | 8 |

- Cells with a missing part come mostly from volume `A0031365`, cut one column too far to the right. `fin` gets 21% there.
- Of the eight that differ, some labels look plainly wrong (`20 27/6` labelled 27-06-00), others are a matter of 3 against 9.
- So a third of the errors, about 7 points, is probably out of reach for any reader. **78% is nearer to the ceiling than it looks.**

## Picture quality, hands and period

Best minus worst third, in points of `date`:

| | fin | lion | ctc |
|---|---|---|---|
| Contrast | +0.9 [−10.9, 15.0] | −1.1 [−13.5, 12.6] | −1.6 [−13.6, 12.0] |
| **Sharpness** | **+11.3 [1.3, 22.1]** | +9.7 [−0.8, 20.1] | +10.1 [−1.2, 21.0] |
| Ink | −0.8 [−11.4, 12.1] | −4.8 [−16.1, 8.9] | −0.8 [−12.6, 12.2] |
| Bright paper | −7.1 [−20.3, 4.0] | −5.9 [−19.3, 6.0] | −0.9 [−12.4, 10.6] |
| **Nothing written above** | **+9.3 [0.3, 19.9]** | +3.2 [−5.9, 13.2] | +6.5 [−4.3, 18.2] |

Sharpness points the same way for all three readers. With fifteen comparisons and two narrow hits this is a hint, not a finding.

**Hands** have no labels. Volumes differ by more than chance: the standard deviation between Swedish volumes is 15.4 points for `fin`, 10.3 expected if all were alike, so about 11.5 are real. Between Finnish groups it is 20.9. A volume can mean a hand, a scanner or a way of cutting; which one is not known.

**Period** cannot be seen in DARE, which covers deaths of 1918 to 1920. ARDIS gives years only, on this computer only:

| Year right, ARDIS | lion | ctc |
|---|---|---|
| **All, 261 pictures of 124 volumes** | **95.8% [93.2, 98.0]** | **96.2% [93.4, 98.6]** |
| 1890s and 1900s, 100 | 99% | 99% |
| 1910s and 1920s, 100 | 94% | 95% |
| 1930s, 37 | 95% | 97% |
| 1940s to 1970s, 24 | 92% | 88% |

The first two decades look easiest, but one to five pictures decide each difference: **no effect of period is shown.** What it does show is that four ready-cut digits in a row are nearly solved, even for the reader that is worst on dates in tables. The difficulty lies in the form of the cell, small stacked figures and month words, more than in Swedish digits as such. `ctc` has an advantage here ([contamination](#contamination)). `fin` was not run: its weights are not on this computer.

## Confidence

![Confidence](../figures/dates_trust.png)

All readers are too sure: on Swedish cells by 0.16 (`fin`), 0.20 (`lion`) and 0.25 (`ctc`), on Finnish cells by 0.32, 0.47 and 0.51. Confidence ranks errors fairly (AUROC 0.77, 0.82, 0.77). **At 95% right, `fin` could skip review for no cell at all**, `lion` for 23% of the Swedish cells and 1% of the Finnish ones. A limit chosen on one dataset would not hold on the other.

## Time and cost

L4 with two cores and 12 GiB, loading left out:

| | fin | lion | ctc |
|---|---:|---:|---:|
| Reading 744 cells | 22 s | 19 s | 5 s |
| $ per 1,000 cells | 0.0082 | 0.0068 | 0.0018 |

The whole sprint booked $0.33 of $2.

## Cutting

Six cuts on 355 development cells. The lower three quarters gave the highest score for every reader, sure for `ctc` only. **Two ideas did harm:** keeping the proportions with white padding (`fin` 31 to 64% instead of 64 to 72%) and reading the two columns apart (`fin` 63.9%).

## Contamination

| Reader | Its makers name | DARE | Finnish pages |
|---|---|---|---|
| `fin` | 913,000 lines, sources not named | Unknown | Unknown, same country and archives |
| `lion` | About 1.6 million lines, mainly 17th to 19th century; warns of worse results after 1900 | Unknown, not named | Unlikely |
| `ctc` | Lines of both national archives, table cells, DIDA digits | Not named | Unknown |

DIDA is made by the people behind ARDIS, so `ctc` on ARDIS is no evidence of unseen material. No two of our 2,034 Swedish pictures are the same.

**`tablecell-htr`**, by its card only: MIT, TrOCR large, trained from the multicentury reader on 6,704 lines of Finnish death and census tables of the 1930s, 10.7% character errors on its own validation. It is **relevant**: same family, same kind of cell, and it runs with our code. It also shows that a few thousand cells is a usual amount. The card warns that it may generalise poorly. Its weights (2.2 GB) need the owner's approval.

## What this does not show

- Nothing about Rotemansarkivet. DARE has the same way of writing a date, but larger digits and one kind of form.
- Nothing about names, places or whole tables; the cells are given.
- Not that language explains the difference between the datasets.
- Not how much training would give. Room is an upper limit.

## Record

Frozen 2026-12-24T14:55:16+01:00, before any evaluation cell was read:

| File | SHA-256, first 16 |
|---|---|
| `docs/experiments/extension-1.5.10.md` | `c9dacfef15db9aa2` |
| `benchmark/dates-volumes-v1.json` | `25526d8507a6366e` |
| `benchmark/dates-choice-v1.json` | `78b7a082b7a4536e` |
| `benchmark/dates-development-v1.json` | `f1670fe58f0500de` |
| `benchmark/cloud/dare-cells.csv` | `58112f324d1a0cb3` |
| `src/htr_tables/date_norm.py` | `f54aa107c8fc5214` |
| `src/htr_tables/dates.py` | `5b7ccd591c0969dc` |
| `src/htr_tables/crops.py` | `c13c558649838660` |
| `src/htr_tables/readers.py` | `9548263a68773382` |
| `src/htr_tables/experiments/reading.py` | `4dbe15c825a33fce` |
| `src/htr_tables/experiments/date_study.py` | `3edd1b8c209bcaaf` |
| `src/htr_tables/experiments/date_results.py` | `cd063843dc6302ad` |
| `src/htr_tables/experiments/date_ardis.py` | `6f109c1b44ba4a55` |

**Changed after the freeze, no rule and no score:** `develop` moved from `date_study.py` to `date_results.py`, and `date_ardis.py` got its own start, since the three files imported each other in a circle. Rules 2, 4, 6 and 7 were frozen in words; their code in `date_results.py` was written after the main scores had been seen. The thirds, the measures of a picture and the seeds follow from the text or are the first ones tried.

Runs: `dates-smoke-modal-gpu-e0b5d835` (drawn dates), `dates-develop-modal-gpu-49afbae7`, `dates-formal-modal-gpu-3c4cac2d`. Again: `python -m htr_tables.experiments.date_results`, then `date_views figures`.
