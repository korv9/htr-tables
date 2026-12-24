# Experiment 0038: do groups of alike cells tell anything useful?

**Label:** `exploratory`, rules frozen first in [extension 1.5.10.3](extension-1.5.10.3.md) (SHA-256 `d290f522…eabff`). Sprint 1.5.10.3, 2026-12-24. Numbers: `benchmark/dates-clusters-v1.json`.

## Short answer

**The groups themselves are of no use. Standing alone is.** Encoders of the readers see the form, the way of writing and to some degree the month, not only the book. But groups are less stable than required, simple rules tell the form better, and no grouping adds anything to the confidence of the reader. Cells far from all others are blank or cut wrongly ten times as often as the rest, and most of them are read wrongly.

![Groups](../figures/dates_clusters.png)

![Use](../figures/dates_clusters_use.png)

## Against the frozen rules

Groups from development cells, judged on cells of other volumes.

| Features | Kind of form, AMI | Stable over halves, ARI | Gain over confidence, AUROC | Blank and shifted among the oddest 37 | Verdict |
|---|---:|---:|---|---:|---|
| Asked for | ≥ 0.50, above rules | ≥ 0.60 | interval above 0 | ≥ 5 times their share (≥ 7) | |
| Simple rules | 0.51 | – | +0.032 [−0.022, 0.088] | – | baseline |
| Random | 0.00 | – | −0.133 | – | control |
| `look` | 0.38 | **0.73** | −0.125 [−0.179, −0.076] | **14** | odd cells only |
| `profile` | 0.31 | 0.47 | −0.050 [−0.142, 0.029] | **17** | not stable |
| Encoder of `fin` | 0.45 | 0.35 | −0.018 [−0.072, 0.034] | **15** | not stable |
| Encoder of `lion` | 0.41 | 0.40 | −0.036 [−0.115, 0.030] | **15** | not stable |
| Finnish, `fin` | 0.34 | 0.45 | −0.021 [−0.036, −0.006] | – | none |
| Finnish, `lion` | 0.31 | 0.45 | −0.044 [−0.070, −0.014] | – | none |

By the letter `look` is of use, for odd cells. That use needs no groups, only distances, and the flag `shifted` of [0036](0036-quality-of-date-cells.md) finds the same cells more surely where the form is known.

## What the groups catch

- **Form:** the nearest development cell has the same printed columns in 98% (`fin`, 48% by chance). Four-digit years, stacked and slanted dates get groups of their own.
- **Month:** the nearest cell has the same month in 41% (`fin`) and 38% (`lion`), against 7 to 9% by chance.
- **Volume:** agreement 0.17 to 0.26 in DARE. In the Finnish cells page and source group (0.32 to 0.38) weigh as much as the way of writing (0.31 to 0.34).
- **Not caught:** strokes through the writing, or a year above, by the encoders (at most 0.04).
- **Density:** HDBSCAN finds two dense groups and leaves 6 to 69% of the cells out. In DARE these are the two printed forms.

## Odd cells

| Among the oddest 5% | Wrong answers of `fin` | All cells |
|---|---:|---:|
| DARE, `look` / `profile` / `fin` / `lion` | 54 / 76 / 68 / 65% | 22% |
| Finnish, `fin` / `lion` | 71 / 77% | 39% |

The 5% that the reader itself is least sure of are as good for this (76% in DARE; counted after the rules were frozen). Over all cells standing alone says little: AUROC 0.56 to 0.71, against 0.77 and 0.79 for confidence.

## Decision

Keep distances to known cells as one signal for review (Sprint 1.5.15) and for choosing cells to annotate (1.5.13). **No more work on clusters.** Whether groups follow a hand cannot be said, since writers are not labelled.
