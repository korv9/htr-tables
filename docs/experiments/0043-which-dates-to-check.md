# Experiment 0043: which dates to check first

**Label:** `exploratory`, rules frozen first in [extension 1.5.15](extension-1.5.15.md) (SHA-256 `9e5d78f6…50b118`; a wrong link in it was mended afterwards). Sprint 1.5.15, 2026-12-24. Numbers: `benchmark/dates-review-v1.json`.

## Short answer

**Ask a second reader.** Whether Swedish Lion says the same date tells more about errors than everything else together. With 10% of the Swedish dates checked, 55% of the wrong ones are found, against 34% by confidence alone. Checking whole pages finds fewer errors than checking single cells.

![Risk and coverage](../figures/dates_review.png)

## Against the frozen rules

| Rule | Swedish, 744 dates, 104 wrong | Finnish, 964 dates, 344 wrong | |
|---|---|---|---|
| 1. All signals against confidence, AUROC | 0.870 against 0.796, **+0.074** [0.032, 0.109] | 0.839 against 0.809, **+0.030** [0.018, 0.042] | **Met** |
| 2. The second reader is worth it | +0.073 [0.038, 0.111] | +0.024 [0.012, 0.037] | **Met** |
| 3. Share that is safely 95% right | 50% (confidence: none) | None | Swedish only, see the warning |
| 4. Whole pages against cells, 10% checked | One cell per page | 19% of the errors against 24% | Cells |

## Signal by signal

| Added to confidence | Swedish AUROC | Gain | Finnish AUROC | Gain |
|---|---:|---|---:|---|
| nothing | 0.796 | – | 0.809 | – |
| same reader without guide | 0.820 | +0.024 [0.008, 0.040] | 0.813 | +0.004 [−0.001, 0.009] |
| **second reader** | **0.878** | +0.082 [0.054, 0.109] | 0.836 | +0.027 [0.015, 0.039] |
| distance to known cells | 0.795 | −0.001 [−0.012, 0.011] | 0.811 | +0.002 [−0.001, 0.005] |
| picture and layout | 0.775 | −0.021 [−0.075, 0.028] | – | |
| all | 0.870 | +0.074 [0.032, 0.109] | 0.839 | +0.030 [0.018, 0.042] |

Distance and picture measures add nothing, though each finds odd cells by itself ([0038](0038-groups-of-alike-cells.md)). **The simplest useful rule is confidence and agreement of two readers.**

| Wrong dates found | 5% checked | 10% | 20% |
|---|---:|---:|---:|
| Swedish: confidence / with second reader | 21 / 32% | 34 / 55% | 54 / 75% |
| Finnish: confidence / with second reader | 12 / 12% | 22 / 23% | 44 / 44% |

In the Finnish cells a third of all dates are wrong, so 10% of checking cannot find more than 28% of them. There the gain lies among the sure answers.

## Warning about "safe"

The 50% of rule 3 were found by trying shares on the evaluation cells. As a fairer test, added after the results, the limit was set on development cells alone, where 95% above it were right:

| Limit from development cells | Kept without review | Right among them |
|---|---:|---|
| Swedish, confidence | 58% | 96.3% [93.7, 98.3] |
| Swedish, with second reader | 75% | 96.1% [94.0, 97.7] |
| Finnish, confidence | 24% | 90.9% [85.0, 95.1] |
| Finnish, with second reader | 24% | 93.2% [88.1, 96.7] |

The lower ends stay below 95%. **No share is shown to be safe on new material**, and the Finnish limit promised more than it kept. A limit must be checked on every new register.

Calibration of the combined chance: expected error 0.02 Swedish, 0.04 to 0.05 Finnish.

## Not covered

- Wrong person and wrong variable: no reader can see them. They come from rows and columns ([0033](0033-reading-dates.md), [0028](0028-can-cells-be-trusted.md)).
- Agreement with a register: only on restricted data, not used.
- Whether a page is quicker to check than scattered cells: not measured. If it saves more than a fifth of the time per cell, pages would win.

## For people

`python -m htr_tables.experiments.review_page review` makes a local page with the most doubtful dates of ledger 07393 first; `blind` shows no suggestion. Both keep who, when, how long and what was shown.
