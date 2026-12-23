# Experiment 0019: weaker augmentation for M6

**Label:** `exploratory`, inner fold only. Rules: [extension 1.5.3](extension-1.5.3.md#weaker-augmentation). The section *Method* was written and hashed before the networks were trained.

## Why did the old one not help?

Measured on 64 training pages of folds 0 to 2, on this computer. *Contrast* is the darkness of an annotated line against its surroundings, median, 1 without augmentation. *Clear* is the share of lines that stand out by more than three standard deviations.

| | Contrast kept | Clear, printed | Clear, hand-drawn |
|---|---:|---:|---:|
| None | 1.00 | 72% | 53% |
| **All of the old one together** | **0.74** | **64%** | **46%** |
| – blur, 3 × 3 (a quarter of the pages) | 0.74 | 65% | 45% |
| – fading at its strongest | 0.79 | 67% | 50% |
| – gamma 0.6 | 0.86 | 71% | 51% |
| – any shift or skew, by resampling alone | 0.91 | 70% | 51% |
| – noise; another page shining through | 0.99 to 1.00 | 72% | 53% |
| The weaker one | 0.86 | 69% | 51% |

**Thin lines were weakened, not destroyed.** What was unrealistic: half of the pages were mirrored, handwriting included; other pages shone through with lines at wrong places; up to 10% of scale pushed table sides over the edge (5 to 6% of lines partly outside, 3% before) and smeared the border.

## Method

`segmenter.mild`: rotation up to half a degree, scale and stretch up to 3%, shift up to 1%, slight perspective, uneven light up to 20%, gamma 0.85 to 1.2, fading up to half on 30% of the pages, **gaps** in every fifth line on half of the pages (3 to 12% of the height; the target goes on through the gap), a third of the old blur, noise up to 2%. No mirror, no other page.

| Network | Epochs | Compared with | Everything else |
|---|---:|---|---|
| M6b | 20 | The pilot's M6b | Same pages (folds 0, 1, 2), seed and stopping on fold 4 |
| M6a | 8 | Old augmentation, and none ([0017](0017-m6-pilot.md#targets-and-augmentation)) | Same |

Pages of fold 4 are read with the pilot's settings, and with the best of the 12, for both sides. **Rule, set before:** worth five folds if the averaged F1 of M6b on fold 4 is at least 0.01 above the pilot's 0.914. One seed: a difference below about 0.01 cannot be told from chance.

## Results, inner fold 4 (250 pages)

| | Averaged F1, pilot's reading | Best of 12 readings | Structure, printed / hand-drawn | Line F1 while training |
|---|---:|---:|---|---:|
| M6b, 20 epochs, old | **0.914** | **0.914** | 64.9% / 45.6% | 0.975 |
| M6b, 20 epochs, weaker | 0.900 | 0.906 | 62.0% / 35.4% | 0.976 |
| M6a, 8 epochs, none | **0.892** | **0.894** | 60.8% / 41.8% | 0.976 |
| M6a, 8 epochs, weaker | 0.878 | 0.880 | 62.0% / 30.4% | 0.973 |
| M6a, 8 epochs, old | 0.876 | 0.876 | 58.5% / 27.8% | 0.965 |

Structure is for the pilot's reading.

**Rule not met: 0.900, needed 0.924. The weaker augmentation is not worth five folds,** and M6b keeps the original one.

- Printed pages gained nothing worth naming (0.947 to 0.948). Hand-drawn pages lost 0.03 (0.882 to 0.851).
- **Line F1 during training did not foresee this.** It was slightly higher with the weaker augmentation. It counts lines and says nothing of how they form tables. It is a poor guide for choosing between networks.
- The best epoch was 12 of 20 with the weaker augmentation and 18 with the old one, while the last loss was lower (0.31 against 0.37). That fits earlier overfitting: the old augmentation, unrealistic as it is, holds back more.
- In short trainings no augmentation is still best, as in 0017.

**Why the diagnosis did not lead to a gain:** it was right that contrast was lost, but that was not what limits the network. See the [error analysis](0020-where-errors-arise.md).

## Limits

One seed, one fold, 79 hand-drawn pages. A loss of 0.014 is near what chance may do. The result supports "no gain", not "harmful". The transformations were tried together, so no single one is judged.

## Record

| | |
|---|---|
| Frozen before training | This file up to and with *Method* `cdaab25a…`, `segmenter.py` `101582f4…`, `neural.py` `be46d3ff…` |
| Run | `mild-modal-gpu-200f904a`, A10, $0.47 to $0.66; target about $0.40 |
| Reproduce | `cloud start mild --on modal-gpu --gpu A10`; `validation_study mild <id>` |
