# Exploratory Extension 1.5.3

**Status:** written and hashed on 2026-12-23, before any network was trained for folds 0, 1, 2 or 4 as outer folds. Hashes: [0018](0018-m6-five-folds.md#record).

Not part of protocol v1, which is unchanged, as are the earlier extensions. The result of the pilot on fold 3 was known. The test split stays sealed, and the development split is not scored.

## Question

Does M6b beat M3 on source groups that had no part in the decision to go on with it?

## Folds

| Outer | Stops the training and chooses how lines are read | Trains on | Outer pages, printed + hand-drawn |
|---|---|---|---|
| 3 (pilot, reused) | 4 | 0, 1, 2 | 171 + 79 |
| 4 | 0 | 1, 2, 3 | 171 + 79 |
| 0 | 1 | 2, 3, 4 | 171 + 80 |
| 1 | 2 | 0, 3, 4 | 171 + 80 |
| 2 | 3 | 0, 1, 4 | 171 + 79 |

The inner fold is always the next one, as in the pilot. Folds never share a source group. **Reported apart:** fold 3; the four others; all five. The four others decide.

## Fixed: the M6b of the pilot

| | |
|---|---|
| Network | U-Net on ResNet-18, `timm/resnet18.a1_in1k`; `segmenter.py` and `separators.py` as in 1.5.2, byte for byte |
| Training | 20 epochs, batch 8, AdamW, rate 0.001 (encoder a quarter), cosine, soft targets, the augmentation of the pilot, seed 0, A10 |
| Early stopping | Line F1 on every second page of the inner fold, every second epoch; the best state is kept; stops after 8 validations without gain |
| Reading of lines | The same 12 settings; the best mean of printed and hand-drawn F1 on the inner fold |
| Changed | Only the time limit, from 900 to 1,200 s, as a margin for a slow machine. It has no effect on a run that reaches 20 epochs, as the pilot did |

**Why the setting is chosen again in each fold** and not copied from the pilot: that one was chosen on fold 4, which is now an outer fold. Its result is reported as a check.

## Measures

Boundary F1 at 2% decides. Also: 1% and 3%; whole structure; column and table counts; missing and additional lines; displacement of matched lines; printed and hand-drawn; known, rare and absent forms; source groups; pages corrected and broken; cost. Compared with M0+, M2-5, M3, M4c and M5 on the same pages, whose answers exist and are not changed.

**Average.** "Averaged F1" is the mean of the printed mean and the hand-drawn mean, as in protocol 5.2. The mean per page is given beside it, because printed pages are two thirds.

**Intervals.** 95%, paired, 10,000 draws of whole source groups. For the averaged F1 both means are computed again in every draw. The pilot kept the weights fixed, which made its interval slightly wrong.

## When M6b replaces M3

All must hold on **the four other folds**:

1. Averaged F1 at least 0.02 above M3, and the interval above 0.
2. Whole structure not lower than M3 on printed or on hand-drawn pages, and the interval of the averaged difference above 0.
3. Averaged F1 above M3 in each of the four folds.
4. Printed pages with an absent form: F1 not more than 0.01 below M3.
5. Averaged F1 above M4c and above M5, intervals above 0. Otherwise the better of these is the rival, not M3.
6. The outer pages can be read again from the image alone with the same answer.

If 1 holds and another fails, M6b is reported as better at lines and M3 stays.

## Weaker augmentation

A separate configuration. It cannot change the one above, whatever it shows. Trained on folds 0, 1 and 2, judged on fold 4 as in the pilot. The transformations are chosen from measurements on training pages of folds 0 to 2 and written into 0018 before they are trained. **Worth a five-fold run later** if the averaged F1 on fold 4 is at least 0.01 above the pilot's 0.914.

Fold 4 is an outer fold of the validation above. The two do not touch: nothing from this pilot goes into that network.

## Cost

At most $6 for the sprint, by the owner's approval, all pilots included; enforced in `cloud.py`. Expected: $1.6 for the folds, $0.5 for the augmentation.

## Limits

- **One seed.** Differences between trainings are not part of the intervals.
- M6b was picked after its success on fold 3, and its input and reading of lines were developed on pages of folds 0 to 2 (as were M0+ to M4). The four folds are new as *outer* folds of a trained network, not new to the project.
- Networks of different folds share half to two thirds of their training pages, so the folds are not independent.
