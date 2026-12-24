# 0045: Weights on the way

**Label:** `exploratory`, rules frozen first in [extension 1.5.17](extension-1.5.17.md) (SHA-256 `58207ce723eca2694b7199cceacde473a79ab9effc5563d6d073ff7d4a873166`; before its amendment `8a10a149…`). One confirmation on cells that nobody had read. Numbers: `benchmark/blending-v1.json`. Sprint 1.5.17.

**In short:** the gain on Swedish dates that half-way weights had shown **did not hold** on 31 new volumes: +0.3 points [−0.5, 1.1] instead of +1.7. The mixture does no harm there either. A quarter of the way to the reader with *all* weights trained is better: +1.5 [0.3, 2.6] on the new volumes, and +12.4 on Finnish dates. By far the largest gain on the new volumes comes from the guide, without any training: **+8.8 [7.4, 10.3]**.

![Dates and text by share](../figures/blending.png)

## What was done

The method is WiSE-FT ([Wortsman 2022](https://arxiv.org/abs/2109.01903)), made for image classifiers: weights (1 − α)·published + α·trained. We apply it to a reader of handwriting trained on 3,927 Finnish dates, once with only the decoder trained (`decoder`), once with everything (`whole`). It costs nothing but the mixing.

## Step 1: the share, on cells used before

Whole dates right in per cent, with the guide. 744 Swedish cells of 41 volumes, 1,073 Finnish cells of new source groups, 180 lines of Swedish running text.

| | Swedish | Finnish | Text, letters wrong | Text, words wrong |
|---|---|---|---|---|
| Published, α = 0 | 86.0 | 66.0 | 6.3 | 22.4 |
| `decoder` 0.25 | 87.0 | 71.3 | 6.4 | 23.0 |
| **`decoder` 0.5** | 87.8 | 72.2 | 6.8 | 24.4 |
| `decoder` 0.75 | 84.0 | 72.1 | 9.2 | 26.4 |
| `decoder` 1 | 73.7 | 71.5 | 13.5 | 30.7 |
| **`whole` 0.25** | 86.4 | 78.4 | 6.4 | 22.9 |
| `whole` 0.5 | 81.9 | 82.0 | 7.3 | 25.6 |
| `whole` 0.75 | 70.7 | 82.2 | 9.5 | 30.0 |
| `whole` 1 | 58.1 | 80.2 | 24.1 | 44.5 |

The frozen rule chose 0.5 for `decoder` and 0.25 for `whole` (bold). Both choices were committed before any new cell was scored.

## Step 2: 31 volumes nobody had read

1,775 cells, 860 births and 915 deaths, 95% intervals over volumes.

| Order | Comparison, guided | Points | Mended / broken | Outcome |
|---|---|---|---|---|
| 1, predefined | `decoder` 0.5 against published | +0.3 [−0.5, 1.1] | 34 / 29 | **Not confirmed.** *Harmless* by the frozen words |
| 2 | Chosen `decoder` share against 0.5 | – | – | The same share |
| 3 | `whole` 0.25 against `decoder` 0.5 | **+1.2 [0.2, 2.2]** | 49 / 28 | Better |
| described | `whole` 0.25 against published | +1.5 [0.3, 2.6] | 51 / 25 | |
| described | Published, guided against free | **+8.8 [7.4, 10.3]** | 160 / 4 | |

| Whole dates right, % | Free | Guided | Births, guided | Deaths, guided |
|---|---|---|---|---|
| Published | 78.0 [75.2, 80.6] | 86.8 [84.5, 89.0] | 77.3 | 95.6 |
| `decoder` 0.5 | 72.0 | 87.0 [84.7, 89.3] | 78.5 | 95.1 |
| `decoder` 1 | 33.6 | 76.1 | 59.5 | 91.7 |
| `whole` 0.25 | 78.6 | **88.2 [86.1, 90.3]** | 80.1 | 95.8 |
| `whole` 1 | 16.8 | 59.9 | 32.6 | 85.7 |

![Cells of new volumes](../figures/blending_examples.png)

*Cells: DARE, CC BY 4.0. First cells of each kind in an order drawn by hash.*

## How to read this

- **The published reader and the guide hold.** 78.0 and 86.8% on new volumes, 78.0 and 86.0% on the old. The curves of both arms lie on top of the earlier ones.
- **The +1.7 of [0040](0040-what-the-reader-forgets.md) was mostly luck of the sample,** although its interval lay above 0. This is what an untouched set is for.
- **The article's advice of half and half is not the best here.** The further training has moved the weights, the smaller the share that the old skill bears. With all weights trained, half-way costs 3.2 points on new Swedish volumes.
- **Mixing saves dates only up to a point, then the loss is steep.** Between a quarter and the end of `whole` lie 28 points.
- **Mixing cures forgetting** almost wholly at a quarter: letters wrong in running text rise by 0.07 points, against 17.8 without mixing.

## Limits

- `whole` 0.25 against published was not the predefined hypothesis, and several comparisons are made without correction. It is the best candidate, not a confirmed one.
- **The Finnish gains are not confirmed,** since no unread Finnish cells are left outside the sealed test set. The share was chosen on the same Finnish cells that show +12.4.
- The new volumes are of the same register and form as the old. A new kind of source is not tested.
- One training run and one seed for each arm. About a tenth of the lines of running text met the reader's limit of 32 tokens, about as many at each share.
- Overlap: no new volume among those read, no picture with the hash of one that was read, the makers' test part left out. Whether `fin` itself has seen such cells cannot be ruled out; that would lift all rows alike.

## Decision

[ADR 0028](../adr/0028-half-way-weights-for-dates.md) keeps its preliminary status and is changed in content: a quarter of `whole` instead of half of `decoder`, for books like the Finnish ones. **For Swedish dates the published reader with the guide is enough**; what training adds there is small.

**Cost:** sweeps $0.98, of which $0.74 for runs that ended without a result for lack of memory, and the confirmation $0.29, all upper estimates. No training. Text was read on this computer.
