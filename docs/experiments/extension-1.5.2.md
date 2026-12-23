# Exploratory Extension 1.5.2

**Status:** written and hashed on 2026-12-23, before the pilot was trained and before any result of M5 or M6 on fold 3 was read. Hashes: [0016](0016-m5-learned-lines.md#record), [0017](0017-m6-pilot.md#record).

Not part of protocol v1, which is unchanged, and neither are extensions [1.5](extension-1.5.md) and [1.5.1](extension-1.5.1.md). Everything was decided after the results of Sprint 1.5.1 were known. Nothing is confirmatory. The test split stays sealed.

## Questions

1. Does a small network see column lines that rulings, M0+ and M2-5 miss?
2. Does its answer add to theirs, or repeat them?
3. Do learned weights (M5) beat the hand-set ones of M4c on the same evidence?

**Hypothesis:** the network finds at least a quarter of the true lines that M0+ and M2-5 both miss, without more wrong lines per page than M3.

## Data

| Part | Folds | Pages | Use |
|---|---|---:|---|
| Training | 0, 1, 2 | 751 | Weights |
| Inner validation | 4 | 251 | Every second page stops the training; all choose the settings after it |
| **Outer** | **3** | 249 | Scored once |
| Development | dev | 188 | Not used for M6 in this sprint |

Folds never share a source group. **Why fold 3:** it was never used for exploration, and it has the most pages with a form that is absent from the references (38). It is therefore harder than the average fold and says more about new forms.

For M5, all five folds are nested as in 1.5.1, since that costs nothing. Fold 3 is its comparison with M6.

**An advantage for the older methods:** on fold 3, M0+, M2-5, M3 and M4c chose their settings on four folds, and look up references from four. M6 trains on three.

## M5

Logistic regression and histogram gradient boosting give each candidate of M4 a value; the path search of M4c chooses the lines. Input: the twelve kinds of evidence of 0015, the retrieval score, votes for sides, and two products (`learned.py`). 32 settings: four models × two scales × two prices × two weights for columns. The choice is the one of 1.5.1: best average of printed and hand-drawn F1 at 2% on the four other folds. LightGBM and CatBoost are left out: scikit-learn has the same kind of model, and no input is a category.

**Disputed candidates:** those drawn by exactly one of M0+ and M2-5. For each, does the model say rightly whether the line is real? Threshold 0.5. Compared with: always believe M0+; always believe M2-5; believe the more frequent answer; the choice of M3.

## M6

| | M6a | M6b |
|---|---|---|
| Encoder | U-Net from scratch, 24 channels at first | ResNet-18, `timm/resnet18.a1_in1k`, Apache-2.0 |
| Input | 1,024 × 640; mean, darkest pixel sideways, and paper removed | The same |
| Target | Soft lines, spread 2 pixels; maps for any line, left sides, right sides | The same |
| Loss | Weighted cross-entropy + Dice | The same |
| Training | 20 epochs, at most 15 minutes, AdamW, batch 8, a validation every second epoch, stops after 8 without gain | The same |
| Seed | 0 | 0 |

One setting each. Values come from literature and from the overfitting test, not from fold 3. A change after the overfitting test and before the pilot is noted in 0017.

**Three uses of the maps,** settings chosen on fold 4 by the same rule as above:

| Name | How | Settings |
|---|---|---:|
| M6a, M6b | The network alone: lines read from its maps, the path of M4c without references | 12 |
| M6a+R, M6b+R | The same, and the references of M4c vote for lines too | 12 |

## Judgement, on fold 3

| Question | Comparison | Rule |
|---|---|---|
| **Go for five folds** | The better of M6b+R and M6b minus M3, printed and hand-drawn averaged, F1 at 2% | At least +0.02, **and** whole structure not lower on either material |
| Finds what others miss | Share of true lines missed by both M0+ and M2-5 that M6 has within 2% | At least 25%, with no more wrong lines per page than M3 |
| Sees better than rulings | AUROC among candidates with a clear ruling, hand-drawn | From 0.77 to at least 0.85, printed not worse |
| Is pretraining worth it? | M6b minus M6a | Interval |
| Is a loss possible? | Upper end of the interval for go | Below 0: stop M6 |

**The settings.** Alone: price of a line 0.3, 0.4, 0.5 or 0.6, and weight of the sides 1, 2 or 4. With references: the value of a line is its support in the map, mixed with the share of references that have it (at most 20% or 40%, less when retrieval is poor); price 0.35 or 0.5; weight of the sides 1, 2 or 4. References do not vote on where tables begin and end: on maps drawn from the annotation of 32 pages of fold 4, that broke answers that were right. The number of tables is free.

**After the pilot,** on the inner fold only: soft against binary targets, and training without augmentation, 8 epochs each.

"The better" is the one with the better score on fold 4, not on fold 3. With one fold of about 80 source groups, intervals will be wide: **go** means that five folds are worth paying for, not that M6 is better. M3 stays the main method whatever happens here.

Reported in any case: F1 at 1%, 2% and 3%; whole structure; column counts; missing and additional lines; printed and hand-drawn; known, rare and absent forms; true lines recovered and errors added against M3; training and inference time and cost; what is left up to the ceilings of 0015. Pixel measures only beside these.

## Limits

One fold and one seed. Fold 4 both stops the training and chooses the settings, so scores on it are too good and are not reported as results. The annotation is silent on rulings that go on beyond a table.
