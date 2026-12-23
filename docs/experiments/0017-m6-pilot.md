# Experiment 0017: a small network that marks column lines (M6), pilot

**Label:** `exploratory`. One outer fold (3) of the training pages: 171 printed and 79 hand-drawn. One seed. Plan: [extension 1.5.2](extension-1.5.2.md), frozen before the pilot was read. Run 2026-12-23, [Sprint 1.5.2](../sprints/tables/1.5.2-neural-separators.md).

## Short answer

1. **Go.** M6b, a U-Net on a pretrained ResNet-18, beats M3 by 0.070 F1 [+0.039, +0.106], printed and hand-drawn averaged. The rule asked for 0.02. Every other rule set beforehand is met too.
2. **Whole pages at last.** Structure right on 62.6% of printed pages (M3 46.8%, M2-5 48.5%) and on 39.2% of hand-drawn ones (M3 11.4%).
3. **It sees what others miss.** Of the 199 true lines that neither M0+ nor M2-5 has, it finds 127 (64%). M4c finds 29. It draws half as many wrong lines as M3.
4. **It needs no references.** Adding their votes afterwards gave no gain, and a small loss for M6a on printed pages. For this project's main idea that is a result against it, at this step.
5. **Pretraining is not shown to matter.** From scratch (M6a) F1 is the same on printed pages.
6. One fold and one seed. **M3 stays the main method** until five folds agree.

![Results on fold 3](../figures/m6_results.png)

## Results on the outer fold

Mean per page. All methods on the same 250 pages.

| | F1 1% | **F1 2%** | F1 3% | **Structure** | Columns right | Missing | Wrong |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Printed, 171** | | | | | | | |
| M0+ | 0.743 | 0.859 | 0.872 | 8.8% | 15.2% | 2.50 | 3.11 |
| M2-5 | 0.695 | 0.891 | 0.915 | 48.5% | 60.8% | 1.94 | 2.65 |
| M3 | 0.756 | 0.923 | 0.941 | 46.8% | 60.8% | 1.48 | 1.61 |
| M4c | 0.803 | 0.934 | 0.947 | 46.8% | 62.6% | 1.26 | 1.51 |
| M5 | 0.811 | 0.943 | 0.956 | 44.4% | 57.3% | 1.12 | 1.25 |
| M6a, from scratch | 0.847 | 0.965 | 0.975 | 58.5% | 77.8% | 0.67 | **0.75** |
| **M6b, pretrained** | **0.856** | **0.965** | 0.974 | 62.6% | **81.3%** | **0.67** | 0.78 |
| M6a+R | 0.835 | 0.951 | 0.961 | 60.2% | 76.6% | 0.96 | 1.08 |
| M6b+R | 0.850 | 0.958 | 0.967 | **63.2%** | 80.1% | 0.88 | 0.82 |
| **Hand-drawn, 79** | | | | | | | |
| M0+ | 0.704 | 0.809 | 0.826 | 11.4% | 15.2% | 2.94 | 3.80 |
| M2-5 | 0.388 | 0.598 | 0.663 | 0% | 15.2% | 6.46 | 8.48 |
| M3 | 0.703 | 0.811 | 0.829 | 11.4% | 15.2% | 2.91 | 3.76 |
| M4c | 0.712 | 0.817 | 0.834 | 10.1% | 13.9% | 2.76 | 3.76 |
| M5 | 0.717 | 0.822 | 0.839 | 11.4% | 13.9% | 2.73 | 3.27 |
| M6a | 0.789 | 0.894 | 0.904 | 36.7% | 48.1% | 1.94 | 1.48 |
| **M6b** | **0.810** | **0.909** | **0.919** | **39.2%** | **50.6%** | **1.59** | 1.61 |
| M6a+R | 0.786 | 0.897 | 0.905 | 36.7% | 50.6% | 1.86 | 1.67 |
| M6b+R | 0.801 | 0.894 | 0.906 | 38.0% | 49.4% | 2.27 | **1.13** |

M6b was named as the method to judge by its score on fold 4, before fold 3 was scored.

### By form, printed

| | Pages | F1: M3 / M4c / M6b | Structure: M2-5 / M3 / M6b |
|---|---:|---|---|
| Known, over 20 references | 120 | 0.948 / 0.965 / **0.978** | 62.5 / 60.0 / **75.8** |
| Rare, 1 to 20 | 11 | 0.900 / 0.935 / **0.939** | 63.6 / 63.6 / 63.6 |
| Absent | 38 | 0.861 / 0.842 / **0.939** | 0 / 0 / **21.1** |

Rare forms are 11 pages, and absent ones come from only 4 source groups. Neither carries a conclusion. M6a gets 31.6% of the absent pages.

## The rules set beforehand

| Question | Result | Answer |
|---|---|---|
| **Go:** better than M3 by at least 0.02 F1, structure not lower on either material | +0.070 [+0.039, +0.106]. Structure +15.8 points printed [+4.0, +25.0], +27.8 hand-drawn [+16.1, +39.7] | **Go** |
| Finds at least 25% of the lines missed by both, with no more wrong lines per page than M3 | 64%; 1.04 wrong lines per page against 2.29 | Yes |
| AUROC among rulings, hand-drawn, at least 0.85; printed not worse | **0.963**, from 0.782 for the ruling; printed 0.976, from 0.876 | Yes |
| Is pretraining worth it? M6b − M6a | F1 printed 0.000 [−0.009, +0.010], hand-drawn +0.015 [−0.013, +0.041] | Not shown |
| Upper end below 0? | No | Do not stop |

| M6b minus | F1 printed | F1 hand-drawn | Structure printed, points | Structure hand-drawn, points |
|---|---|---|---|---|
| M2-5 | +0.074 [+0.013, +0.139] | +0.311 [+0.261, +0.357] | +14.0 [+2.9, +23.1] | +39.2 [+28.7, +50.0] |
| M4c | +0.031 [+0.001, +0.058] | +0.091 [+0.039, +0.145] | +15.8 [+3.5, +25.3] | +29.1 [+17.5, +41.0] |
| M5 | +0.023 [−0.001, +0.041] | +0.087 [+0.035, +0.138] | +18.1 [+5.5, +28.1] | +27.9 [+16.1, +39.7] |

## Lines found again, and new errors

![Lines found again](../figures/m6_recovery.png)

| | Printed | Hand-drawn |
|---|---:|---:|
| True lines | 3,399 | 1,371 |
| Missed by both M0+ and M2-5 | 89 | 110 |
| – found by M4c | 24 | 5 |
| – **found by M6b** | **50** | **77** |
| – found by M6b where no earlier method had even a candidate | 12 of 35 | 20 of 36 |
| Lost by M6b though M0+ or M2-5 had them | 24 | 25 |
| Line errors, M3 to M6b | 529 to 247 | 527 to 253 |
| – removed / introduced | 363 / 81 | 362 / 88 |
| Whole pages corrected / broken, against M3 | 40 / 13 | 25 / 3 |

**Complementary?** Yes for lines: M6b recovers most of what the others miss, and judges disputed candidates rightly in 89% (printed) and 91% (hand-drawn). But the others have little left to give back: 49 lines on 250 pages.

## Do the references still help?

Not as votes after the network. M6b+R minus M6b: F1 −0.007 [−0.020, +0.002] printed, −0.015 [−0.037, +0.002] hand-drawn; structure +0.6 and −1.3 points, both within noise. It also misses more lines: +0.21 per page printed [+0.02, +0.47] and +0.67 hand-drawn [+0.36, +1.09]. **For M6a the votes do harm on printed pages:** F1 −0.014 [−0.030, −0.002]. References do more for the weaker rulings of M4c than for the network's maps. Whether they help *inside* the network is the question of [M7](m7-design.md).

## What is still wrong

| Pages with M6b | Printed | Hand-drawn |
|---|---:|---:|
| Right | 107 | 31 |
| **Right number of columns, a line out of place** | **32** | 9 |
| Wrong columns, one or two line errors | 20 | 11 |
| Wrong columns, more errors | 7 | 18 |
| Wrong number of tables | 5 | 10 |

- **72% of the wrong lines on printed pages lie 2% to 4% from a true line** (49 of 68; hand-drawn 43 of 67). They are the right line, slightly out of place.
- **68% of the missing lines on printed pages are sides of tables** (43 of 63; hand-drawn 29 of 58). Where a table ends is partly a decision of the annotator.
- **M6a makes the same errors:** 87% of M6b's missing printed lines are missing there too, and 84% of the wrong ones are drawn there too. Two networks that began differently agree against the annotation. That points to the data or the annotation, not to chance in training. Training more seeds will not remove these.
- Some missing lines leave neither a trace in the map nor a ruling: 24 printed, 20 hand-drawn.

### Room that is left

| Whole pages, fold 3 | Printed | Hand-drawn |
|---|---:|---:|
| M3 | 46.8% | 11.4% |
| **M6b** | **62.6%** | **39.2%** |
| Best use of lines drawn by M0+ and M2-5 (`oracle`) | 63.7% | 45.6% |
| Best use of all candidates of M4 (`oracle`) | 74.9% | 76.0% |

M6b is not bound by these ceilings, since it finds lines of its own: 18 pages are right that no choice among the old candidates could have made right.

## Checks against a false success

| Check | Result |
|---|---|
| Source groups or volumes shared by the 877 pages used in training and stopping, and the outer fold | 0 |
| Test pages used | 0 |
| 20 outer pages read again from the image alone on this computer, annotations closed | 20 of 20 the same number of tables and lines; at most 1.8 pixels apart; no attempt to open an annotation |
| Maps of another page of the same kind | F1 0.22 and 0.23, structure 0% |
| Lines read from error-free maps, drawn from the annotation (126 pages of folds 0 to 2) | Structure 100% printed, 97.5% hand-drawn. Resolution and reading of lines are not what limits M6 |
| Eight pages learnt by heart | Line F1 0.996 for both networks |

## Method

![Architecture](../figures/m6_architecture.png)

- **Input:** 1,024 × 640. Pixels are kept sideways and saved downwards. A line of 2 pixels on a page 9,000 wide would vanish, so one channel keeps the darkest pixel sideways and one has the paper divided away.
- **Target:** drawn on the GPU from the annotated line *after* the page has been bent and shifted, so no thin mask is ever resampled. Just above and below a table the pixels do not count, since rulings often go on there without annotation.
- **Networks:** M6a 2.8 million weights, M6b 14.4 million. Three maps: any line, left sides, right sides.
- **Augmentation:** skew, scale, mirror, uneven light, faded stretches, ink from the other side, blur, noise.
- **Reading lines:** the slanted search of M0+ on the map. A line found takes its pixels away, since one line otherwise gives several. Then the path of M4c, without references.

![Training](../figures/m6_curves.png)

Both still rose slightly at the end; the best was epoch 18 of 20.

![Synthetic page](../figures/m6_invented_page.png)

### Targets and augmentation

M6a, 8 epochs, **scored on the inner fold only**, with the settings of the pilot:

| | Line F1 | F1 printed / hand-drawn | Structure |
|---|---:|---|---|
| Soft target | 0.965 | 0.899 / 0.854 | 58.5% / 27.9% |
| Binary target | 0.966 | 0.802 / 0.831 | 36.8% / 26.6% |
| **Soft, without augmentation** | **0.976** | **0.924 / 0.860** | **60.8% / 41.8%** |

- Soft and binary find lines equally well. Binary loses whole pages, but the settings were chosen for soft maps, so part of that is unfair.
- **Augmentation does not help in 8 epochs.** It is probably too strong for so short a training. Whether it helps in 20 is not known. This is the cheapest thing to try next, and the pilot may have been held back by it.

## Speed and cost

Measured with the real training step, batch 8.

| GPU | Pages per second, M6a / M6b | Dollars per 1,000 pages |
|---|---|---|
| T4 | 8.2 / 9.1 | 0.027 / 0.024 |
| L4 | 12.7 / 14.2 | 0.022 / 0.020 |
| **A10** | **19.5 / 21.1** | **0.019 / 0.017** |

In the pilot itself the A10 did 17.6 pages per second. 9.5 GB of GPU memory. One network took 14 to 15 minutes.

| Cost of this sprint | |
|---|---:|
| Pilot, two networks (calculated from time) | $0.69 |
| Targets, three short runs | $0.42 |
| Eight pages by heart; speed on three GPUs | $0.16 |
| Preparing 1,440 pages, CPU | $0.02 |
| Sum, calculated | $1.29 |
| **Metered by Modal for this project, all of the sprint** | **$1.34 to $1.52** |
| Billed | $0 |

**Reading a page:** 0.02 s on the A10; **1.6 s on two cores of the owner's computer**, of which 1.5 s is the network. No GPU is needed for use.

### Full training, from these measurements

Modal gave different totals at different times on the same evening: the hourly report says $1.34, and the summary once implied $1.52 and later $1.41. The highest is used here. It is 1.18 times the calculated cost, which gives $0.40 per network and fold.

| | Runs | Expected | Booked by our rules |
|---|---:|---:|---:|
| **M6b on the four other folds, one seed** | 4 | **$1.60** | about $3.70 |
| M6a and M6b on the four other folds | 8 | $3.20 | about $7.40 |
| M6b, five folds, three seeds | 14 more | $5.60 | about $13 |

All fit in the budget that is left. **None fits the booking limit of $2 per experiment,** so the owner must decide.

## Recommendation

**Go for five folds of M6b, one seed, about $1.60.** Before that, on the inner fold: 20 epochs with weaker augmentation (about $0.40). Report M6a only if the licence of the pretrained weights becomes a question. M7 waits.

## Record

| | |
|---|---|
| Frozen, 18:51 | Extension `adc5fca2…`, `separators.py` `533eb5f0…`, `segmenter.py` `63eb08bd…`, `neural.py` `730f5823…`, `neural_study.py` `bbcf4afd…`, `fusion.py` `e3d6fe14…` (SHA-256, first 8 digits) |
| Known at that time | Line F1 on fold 4 up to epoch 8. Nothing about fold 3 |
| After the freeze | Only checks and reports were added to `neural_study.py`; the scoring is unchanged |
| Runs | `pilot-modal-gpu-48a737e8`, `targets-modal-gpu-873279b8`, `overfit-modal-gpu-69de1461`, `speed-{t4,l4,a10}-modal-gpu-f1dc93e1`, `prepare-modal-cpu-3d818db4` |
| Data | Images `07cea7d-60da7d29`, annotations `07cea7d-bd4ef346`, all hashes verified after the upload |
| Software | PyTorch 2.16.0, CUDA 13.2, machines in `eu-west`; `uv.lock` `44f64d68…` |
| Reproduce | `cloud start pilot --on modal-gpu --gpu A10`; `neural_study score <id>`, `select`; `neural_report <id> <others>` |
| Numbers | `benchmark/results-1.5.2.json` |

## Deviations

- **Between the overfitting test and the pilot,** the input of the pretrained part was brought to the scale it was trained with. Without that, M6b had learnt far more slowly than M6a in the speed test (line F1 0.61 against 0.94 after three epochs).
- **While the pilot ran,** the use of references (+R) was changed four times. Maps drawn from the annotation of fold 4 showed that it broke right answers. No output of a trained network was used.
- The extension states 751, 251 and 249 pages. The right numbers are 752, 250 and 250.
- GPU runs repeat closely, not bit for bit: some operations have no repeatable version. Resuming was tested bit for bit on the CPU.

## Limits

- **One fold, one seed.** Wide intervals, and fold 3 may be kind to M6.
- Fold 4 stopped the training and chose the settings. Its scores are too good and are not reported as results.
- M6 trained on three folds, while the older methods used four. That counts against M6.
- The older methods were chosen on folds that also shaped their design; M6 has met none of that. The comparison is fair in data but not in history.
- Sides of tables follow annotators' habits, which a network can learn. Part of the gain may be that, and it is a gain only for this benchmark.
- Not compared with SEMv3, TSRFormer or the YOLO models of the original study.
