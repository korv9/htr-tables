# Experiment 0029: a neural row detector, pilot on one fold

**Label:** `exploratory`, one outer fold, one seed. Rules: [extension 1.5.6](extension-1.5.6.md), part A, frozen before training. Run 2026-12-24, [Sprint 1.5.6](../sprints/tables/1.5.6-row-segmentation.md). Modules: `row_maps`, `segmenter`, `row_study`, `row_report`. Numbers: `benchmark/results-1.5.6.json`, parts `rows` and `after`.

## Short answer

**R4 is a little better than R3, far from what was asked. Three of five frozen rules failed, so training on five folds is not justified.**

On the same 248 pages and the same columns, cells with the right person and variable (*linked*) go from 46.0% to 47.0% on printed pages and from 35.1% to 40.6% on hand-drawn ones: +3.2 points averaged [0.5, 5.7]. Asked for: +5. Correct cells rise by 3.4 points [−0.1, 6.8]. Asked for: +10. R4 closes **8%** of the distance to annotated rows. Asked for: 25%.

The gain is in hand-drawn books. On printed pages no difference is shown.

## Results

Outer fold 3: 250 pages, 248 with scored cells (169 printed, 79 hand-drawn), 67 source groups. Printed / hand-drawn, each page counts once.

| Configuration | Row F1 at 0.75 | Rows at the right number | Recovered cells | Correct | **Linked** | Wrong variable | Wrong person |
|---|---|---|---|---|---|---|---|
| A: annotated rows and columns (`oracle`) | 1.000 / 1.000 | 100% / 100% | 99.9% / 99.8% | 99.9% / 99.8% | 99.9% / 99.8% | 0.0% / 0.0% | 0.0% / 0.0% |
| B: annotated rows, P4 columns (`oracle`) | 0.996 / 0.982 | 100.0% / 98.6% | 92.3% / 89.7% | 85.9% / 75.1% | 85.9% / 74.5% | 7.1% / 16.4% | 0.0% / 0.9% |
| C: R3, P4 columns | 0.754 / 0.655 | 63.0% / 38.0% | 49.9% / 44.2% | 35.1% / 19.1% | 46.0% / 35.1% | 6.4% / 13.8% | 0.0% / 0.9% |
| **D: R4, P4 columns** | 0.742 / 0.685 | 64.5% / 44.7% | 51.2% / 50.2% | 36.1% / 24.9% | 47.0% / 40.6% | 6.7% / 13.7% | 0.0% / 1.0% |
| R3, annotated columns (`oracle`) | 0.763 / 0.700 | 63.1% / 44.0% | 69.9% / 61.1% | 52.4% / 35.4% | 69.9% / 61.0% | 0.0% / 0.0% | 0.0% / 0.2% |
| E: R4, annotated columns (`oracle`) | 0.750 / 0.707 | 66.1% / 51.2% | 70.3% / 64.7% | 54.8% / 41.9% | 70.3% / 64.7% | 0.0% / 0.0% | 0.0% / 0.1% |

Counting every cell once instead of every page, linked goes from 47.5% / 38.2% to 50.3% / 44.7%.

![Results](../figures/rows_results.png)

| Difference in points, averaged | Correct | Linked | Recovered | Row number | Wrong person |
|---|---|---|---|---|---|
| **D − C: R4 against R3** | +3.4 [−0.1, 6.8] | **+3.2 [0.5, 5.7]** | +3.7 [0.8, 6.3] | +4.0 [−1.9, 9.7] | 0.0 [0.0, 0.1] |
| – printed only | +1.0 [−3.7, 4.7] | +1.0 [−3.1, 4.0] | +1.3 [−2.9, 4.5] | +1.4 [−5.8, 6.7] | 0.0 |
| – hand-drawn only | +5.8 [−0.3, 11.9] | +5.5 [2.1, 8.8] | +6.1 [2.4, 9.6] | +6.6 [−3.7, 17.1] | +0.1 [−0.1, 0.3] |
| R4 against R3, annotated columns (`oracle`) | +4.5 [0.0, 8.9] | +2.1 [−1.1, 5.1] | +2.0 [−1.1, 5.0] | +5.1 [−0.1, 10.4] | 0.0 [−0.1, 0.0] |
| B − D: what annotated rows would add (`oracle`) | +50.0 [45.8, 53.8] | +36.4 [32.2, 40.9] | +40.3 [36.3, 44.4] | +44.7 [38.0, 51.6] | −0.1 [−0.1, 0.0] |

### Frozen rules

| | Asked for | Got | |
|---|---|---|---|
| 1. Correct cells | +10, interval above 0 | +3.4 [−0.1, 6.8] | **Failed** |
| 2. Linked cells | +5, interval above 0 | +3.2 [0.5, 5.7] | **Failed** |
| 3. Neither material falls | – | Both rise | Met |
| 4. Wrong person | At most +1 point | 0.0 / +0.1 | Met |
| 5. Distance to annotated rows closed, linked | 25% | 8.1% (2.5% / 13.8%) | **Failed** |

## Place, count and number

| Row lines | Precision | Recall | F1 | Tables with the right number of rows |
|---|---|---|---|---|
| R3 | 0.902 / 0.860 | 0.924 / 0.843 | 0.913 / 0.851 | 36.9% / 22.8% |
| R4 | 0.876 / 0.875 | 0.949 / 0.875 | 0.911 / 0.875 | 34.2% / 26.2% |

A line counts here when it is within a quarter of a row. Found lines are off by 7% of a row in the median, for both. R4 finds more of the printed lines and adds more false ones.

**Which part matters?** `post-hoc`, `oracle`: repair one thing at a time.

| R4, averaged | Correct | Linked |
|---|---|---|
| As it is | 30.6% | 43.8% |
| Found lines moved to the annotated line they stand for | 44.8% | 65.0% |
| Extra lines removed and missing ones added, the rest left alone | 57.4% | 57.1% |
| Both (B) | 80.5% | 80.2% |

![What each error costs](../figures/rows_lost.png)

- For the right **person**, place matters most (+21 points), then count (+13).
- For the right row **number**, count matters most (+27), then place (+14).
- R3 gives nearly the same figures (64.8% and 53.1% linked).

**The two methods make the same mistakes.** Of R4's 932 / 439 extra lines, 73% / 74% are in R3 too. Of the 372 / 409 it missed, 55% / 58% were missed by R3. 36% / 47% of the extra lines lie inside an annotated row that is more than one and a half times as tall as usual.

Observed: two methods with different evidence, trees on profiles and a network on pixels, fail in the same places. Hypothesis, **not tested**: a good part of those places can be cut in more than one sensible way, so that the annotation follows a choice the image does not show. Pages annotated twice would tell.

**Bigger crops.** `post-hoc`: of all cells, 76% / 62% have the right person and variable at an overlap of 0.50. With 30% margin above and below, 74% / 60% also have at least 95% of the cell in the crop (R3: 74% / 57%). For reading, the grid is less bad than the strict score says; the crop then holds parts of neighbours.

## The network

One table at a time, straightened, with 6% margin, turned a quarter so that rows run as columns do in M6b. 1,024 pixels down the rows, 640 across. Three maps: any row line, first, last. U-Net on ResNet-18, 14.4 million weights, 10 epochs, batch 8, seed 0. 1,280 tables in training, 207 to stop on. A chain of lines is then chosen, each with its own fall from side to side.

Setting chosen on inner fold 4 out of 48: ImageNet start, price 0.4, spacing 0.15, ends 0.5.

| Start | Line F1 on the inner fold at epochs 2, 4, 6, 8, 10 | Correct / linked on fold 3, averaged |
|---|---|---|
| ImageNet, **chosen** | 0.784, 0.797, 0.816, 0.819, 0.821 | 30.6% / 43.8% |
| Column weights of M6b | 0.794, 0.802, 0.810, 0.805, 0.818 | 31.6% / 44.0% |

The two are level: −1.1 [−3.0, 0.9] in correct cells. The other start gives +4.5 [0.6, 7.8] correct and +3.4 [0.7, 5.9] linked over R3, and fails the same three rules. Chosen by row F1 instead of cells, R4 gives +3.0 / +2.9. So the verdict does not hang on the choice.

Both curves had their best value at the last epoch. Longer training might give more; it was not tried, and the rules do not leave room for a second try on this fold.

## Learning by heart

| Run | Steps | Row F1 on the nine tables it learned |
|---|---|---|
| First | 120 | 0.037, **failed** |
| Second | 400 | 0.829 after 80 steps, 0.993 after 160, 0.991 at the end |

After the first run the targets were checked: maps drawn from the annotation gave F1 0.99, and the pictures showed lines in the right places. The network had not had enough steps. Eight pages of columns had needed 80.

## Checks

- Twelve pages again in a process where opening an annotation is an error: same cell numbers on all, corners at most 3.0 pixels apart. The outline passes through an 8-bit crop made here instead of on Modal; 1.7 s per page.
- C, D and E use the same pages, tables and columns. R3 is as stored in 1.5.5.
- No table of fold 3 or 4 was used in training. The column network of fold 3 saw folds 0 to 2 only.

## Cost

| Run | Calculated |
|---|---:|
| `rows-prepare-modal-cpu-9973f882`, 32 jobs, 3,187 tables | $0.014 |
| `rows-overfit-modal-gpu-c45a9808` | $0.016 |
| `rows-overfit-modal-gpu-7ae6a4b4` | $0.037 |
| `rows-pilot-modal-gpu-b4f439e5`, two networks on A10, 12 minutes each | $0.709 |
| **Total** | **$0.78** |

Target for the pilot was $0.64. Booked for it: $1.75, the estimate doubled. In use: 24 s on an A10 for the maps of 1,789 tables.

## Limits

- One fold, one seed. The intervals cover other pages, not other trainings.
- 67 source groups, 79 hand-drawn pages. A true gain of 5 points of linked cells lies inside the interval; one of 10 points of correct cells does not.
- Tables that P4 placed wrongly are cut wrongly, and the network never saw such crops in training.
- R3 was fitted on tables placed by networks that had seen the outer fold; R4 was not. That small leak favours R3 ([0031](0031-audit-of-cell-scores.md)).
- The annotated line follows one project's rule for where to cut. The cost of that rule is part of every number here.
- "Linked" is about place. No text was read.

## Record

Frozen 2026-12-24T01:53:45Z, before the pilot's outer fold was scored. First characters of SHA-256; the full list is in the ignored `runs/1.5.6/frozen.txt`.

| File | Hash |
|---|---|
| `extension-1.5.6.md` | `de2efd0008ea98ca` |
| `cell-evaluation.md` | `114d998060c75fe5` |
| `row_maps.py` | `06d0d7b490338a74` |
| `rows.py` | `a33790e04f02530c` |
| `segmenter.py` | `50651d6501b1ff85` |
| `neural.py` | `5b2fefda670ac0bc` |
| `row_study.py`, as frozen | `bdeda5cc8527afdb` |
| `row_report.py`, as frozen | `9a889f4261aa3d1c` |
| `forms.py` | `eaec8f48a3bde249` |

**Changed after the freeze:** `row_study.py` first unpacked the maps of both networks at once, 7 GB, and was stopped for lack of memory before anything was chosen or scored. It now reads them a few tables at a time. The stage `look` and the part `after` were added once the result was known. `row_report.py` got a missing import. No setting, rule or score changed.

Settings tried: 48 on fold 4. The outer fold was scored once.
