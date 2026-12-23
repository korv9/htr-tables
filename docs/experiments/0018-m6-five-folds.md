# Experiment 0018: M6b on five folds

**Label:** `exploratory`, one seed. Rules frozen before training: [extension 1.5.3](extension-1.5.3.md). Numbers: `benchmark/results-1.5.3.json`.

**Answer: M6b meets the five conditions on performance, on the four folds that the pilot did not use. The sixth, that the image alone gives the same answer, holds on 1,000 of 1,002 pages, so to the letter it is not met.** M6b is better than M3 at lines and at whole pages, on printed and hand-drawn tables. **It is worse at one thing:** it finds the right number of tables on fewer pages.

![M6b minus M3](../figures/m6_five_folds.png)

## Conditions, on folds 0, 1, 2 and 4 (1,002 pages, 272 source groups)

| | Condition | Result | |
|---|---|---|---|
| 1 | Averaged F1 at least 0.02 over M3, interval above 0 | **+0.064 [+0.046, +0.080]** | Yes |
| 2 | Whole structure not lower on either material; averaged interval above 0 | +10.5 points printed, +26.4 hand-drawn; averaged +18.5 [14.4, 22.4] | Yes |
| 3 | Averaged F1 above M3 in each fold | +0.068, +0.091, +0.062, +0.033 (folds 0, 1, 2, 4) | Yes, but fold 4 alone: [−0.003, +0.070] |
| 4 | Absent printed forms at most 0.01 lower | +0.098 (54 pages) | Yes |
| 5 | Averaged F1 above M4c and M5 | +0.052 [0.036, 0.068]; +0.050 [0.035, 0.065] | Yes |
| 6 | The image alone gives the same answer | The same tables and lines on 1,000 of 1,002 pages; no attempt to open an annotation | **Not to the letter**, see below |

**Condition 6.** The stored answers come from maps made on the GPU, the repetition from the same weights on a CPU. The maps differ by at most 6 of 255 steps. On two pages that is enough to tip one line over a threshold:

| Page | Lines per table, GPU | CPU | True | F1 |
|---|---|---|---|---|
| Hand-drawn, fold 1 | 7, 5 | 7, 6 | 7, 6 | 0.960 to 1.000 |
| Printed, fold 0 | 10, 9 | 11, 9 | 11, 10 | 0.950 to 0.976 |

Both changes happen to be for the better; the reported numbers keep the GPU's answers. On the other pages lines move 0.001 pixels in the median, less than 2 at 99% and 16 at most (1.6% of the table width). No annotation is involved, which is what the condition was meant to test. But it was frozen as "the same answer", without a tolerance, and it is not loosened afterwards. A first check with 40 pages per fold had found no difference.

The extension says: if condition 1 holds and another fails, M3 stays. The condition is recorded as **failed**. The owner made M6b the main method on 2026-12-23 as a documented exception ([ADR 0019](../adr/0019-m6b-replaces-m3.md)).

*Averaged* is the mean of the printed and the hand-drawn mean. Per page, where printed pages count for two thirds, the gain is +0.055 [+0.038, +0.069]; per source group +0.041 [+0.024, +0.058].

## Results

Printed / hand-drawn. F1 is boundary F1; structure is the share of pages with everything right.

| Four new folds | F1 at 1% | F1 at 2% | F1 at 3% | Structure | Column counts right | Number of tables right | Missing lines per page | Extra lines per page |
|---|---|---|---|---|---|---|---|---|
| M0+ | 0.706 / 0.677 | 0.816 / 0.789 | 0.829 / 0.809 | 8.8% / 11.0% | 16.8% / 18.2% | 85.5% / 90.3% | 2.87 / 2.90 | 3.83 / 5.01 |
| M2-5 | 0.732 / 0.358 | 0.892 / 0.585 | 0.918 / 0.648 | 50.6% / 0% | 65.1% / 12.3% | **94.9% / 92.5%** | 1.77 / 5.86 | 2.22 / 9.62 |
| M3 | 0.749 / 0.673 | 0.896 / 0.787 | 0.917 / 0.808 | 48.2% / 11.0% | 60.8% / 18.2% | 93.4% / 90.9% | 1.65 / 2.91 | 2.20 / 5.09 |
| M4c | 0.795 / 0.683 | 0.916 / 0.790 | 0.929 / 0.810 | 50.3% / 10.7% | 60.2% / 16.4% | 93.9% / 90.9% | 1.33 / 2.88 | 1.63 / 5.06 |
| M5 | 0.798 / 0.687 | 0.917 / 0.793 | 0.928 / 0.813 | 46.6% / 11.6% | 54.8% / 16.7% | 93.4% / 90.9% | 1.34 / 2.87 | 1.51 / 4.61 |
| **M6b** | **0.839 / 0.781** | **0.935 / 0.876** | **0.939 / 0.888** | **58.8% / 37.4%** | **65.2% / 46.2%** | 90.6% / 84.0% | **1.04 / 1.98** | **1.21 / 1.88** |

| M6b | F1 at 2% | Structure | M6b − M3, averaged F1 | M6b − M3, averaged structure |
|---|---|---|---|---|
| Fold 3, pilot | 0.965 / 0.909 | 62.6% / 39.2% | +0.070 [0.040, 0.098] | +21.8 [14.2, 28.8] |
| Four new folds | 0.935 / 0.876 | 58.8% / 37.4% | +0.064 [0.046, 0.080] | +18.5 [14.4, 22.4] |
| All five | 0.941 / 0.882 | 59.5% / 37.8% | +0.065 [0.050, 0.079] | +19.1 [15.6, 22.5] |

**The pilot's fold was a kind one** for absolute scores, for all methods. The gain over M3 is nearly the same. The four folds are the number to quote; "all five" contains the fold that led to this experiment.

![All methods](../figures/m6_five_folds_methods.png)

## Where M6b is worse or not clearly better

| Four new folds | Difference | |
|---|---|---|
| Number of tables right, against M3 | Printed −2.8 points [−6.0, +0.3]; **hand-drawn −6.9 [−11.7, −2.1]** | Two tables read as one on 88 of the 115 failing pages. **Fold 3 did not show this for printed pages** |
| Known printed forms, against always M2-5 | F1 +0.021 [−0.002, +0.044]; structure +5.2 points [−0.7, +10.9] | Not settled |
| – number of tables, column counts | **−4.1 [−8.0, −0.5]; −4.8 [−9.4, −0.2]** | M2-5 is better here |
| Known printed forms, F1 against M4c | +0.007 [−0.011, +0.024] | Same. Structure +6.2 [0.7, 11.5] |

So on a printed form that is well covered by references, retrieval is still a real rival. The large gains are elsewhere.

## Known and unknown forms, printed, all five folds

| References with the form | Pages (groups) | M3: F1, structure | M4c | M6b |
|---|---:|---|---|---|
| None | 92 (17) | 0.808, 5.4% | 0.793, 4.3% | **0.897, 28.3%** |
| 1 to 20 | 42 (26) | 0.920, 40.5% | 0.911, 42.9% | **0.959, 59.5%** |
| 21 to 60 | 213 (73) | 0.905, 46.0% | 0.936, 47.4% | **0.957, 64.3%** |
| 61 to 150 | 488 (180) | 0.920, 57.8% | 0.942, 60.2% | **0.945, 64.1%** |

The remaining 20 pages have a form that cannot be named. Frequency of the form matters much less to M6b than to the methods that copy.

## Source groups, pages and lines

| M6b against M3 | Four new folds | All five |
|---|---:|---:|
| Groups with at least five pages: better | 51 of 63 | 65 of 79 |
| – worse by more than 0.01 | 7 | 8 |
| – gain at 5%, median, 95% of groups | −0.110, +0.064, +0.171 | −0.091, +0.062, +0.191 |
| Pages that become right / wrong | 235 / 79 | 300 / 95 |
| – printed | 141 / 69 | 181 / 82 |
| – hand-drawn | 94 / 10 | 119 / 13 |
| Line errors: M3, M6b | 5,172, 2,771 | 6,228, 3,271 |
| – corrected / new | 3,427 / 1,026 | 4,152 / 1,195 |

**On printed pages M6b breaks about one page for every two it repairs** (69 against 141). It is not M3 plus something.

## Distance of matched lines from the annotation, all five folds

| % of table width: median, 95% | Printed | Hand-drawn |
|---|---|---|
| M0+ | 0.51, 1.42 | 0.54, 1.63 |
| M2-5 | 0.58, 1.71 | 0.92, 2.38 |
| M3 | 0.56, 1.58 | 0.54, 1.66 |
| M4c | 0.51, 1.42 | 0.53, 1.63 |
| **M6b** | **0.47, 1.26** | **0.51, 1.34** |

All methods end near 0.5%, which suggests that this is how exact the annotation is.

## Training and cost

![Curves](../figures/m6_five_folds_curves.png)

| Outer fold | Best epoch | Line F1, inner | Reading chosen on the inner fold | Job |
|---|---:|---:|---|---:|
| 0 | 18 | 0.969 | Price 0.4, sides 4 | 836 s |
| 1 | 20 | 0.967 | Price 0.3, sides 4 | 838 s |
| 2 | 20 | 0.964 | Price 0.3, sides 2 | 837 s |
| 3, pilot | 18 | 0.975 | Price 0.3, sides 2 | 870 s |
| 4 | 20 | 0.973 | Price 0.4, sides 4 | 833 s |

- With the pilot's reading in every fold: 0.933 / 0.877 and 57.7% / 36.8%. The choice matters little.
- **The four folds cost $1.28 to $1.31**, $0.32 per network, on A10. This GPU was cheapest per epoch in the measurements of [0017](0017-m6-pilot.md): $0.02 per 1,000 training pages. No job was repeated or interrupted.
- Reading a page without a GPU takes 2 to 4 s on two cores while other work runs; 1.6 s was measured alone in 0017.

## What this does not show

- **One seed.** The intervals cover the choice of pages, not of trainings. How much a new training changes the result is unknown.
- **Selection.** M6b was chosen because of fold 3, so that fold is too good a witness. The input and the reading of lines were developed on pages of folds 0 to 2, as were M0+ to M4. The four folds are new as outer folds, not new to the project.
- Networks of different folds share training pages, so the folds are not independent.
- M6 trains on three folds, the older methods on four. That counts against M6.
- 54 pages with absent printed forms, in few groups. The estimate is coarse.
- One collection from one archive. Nothing here speaks for Swedish records.
- The sealed test split and the development split were not used.

## Record

| | |
|---|---|
| Frozen 2026-12-23 21:02, before the start at 21:03 | Extension `df898b96…`, `segmenter.py` `63eb08bd…`, `separators.py` `533eb5f0…`, `neural.py` `b90b9db8…`, `fusion.py` `e3d6fe14…`, `neural_study.py` `cfcb9ddb…`, `validation_study.py` `ff4d1bac…` (SHA-256, first 8 digits) |
| Changed after the start | `segmenter.py` and `neural.py` got the weaker augmentation of [0019](0019-weaker-augmentation.md); the old path gives the same bits. `validation_study.py` got the command `mild`; its scoring is unchanged |
| Runs | `folds-modal-gpu-15c6cad8` and `pilot-modal-gpu-48a737e8`. The configuration is identical but for the time limit, so fold 3 was not trained again |
| Reproduce | `cloud start folds --on modal-gpu --gpu A10`; `validation_study score <id>`, `select`, `repeat <id>`; `validation_oracle <ids>`; `validation_report <ids>` |

## Deviations

- The extension says that the weaker transformations would be written into 0018. They are in 0019, hashed before their training.
- The interval in 0017, [+0.039, +0.106], came from a bootstrap with fixed weights. The corrected one is [+0.040, +0.098]. The record of 0017 is left as written.
- The division into tables was examined after the results were seen. It is `post-hoc`, and nothing was changed because of it.
