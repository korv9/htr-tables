# Exploratory Extension 1.5.17

**Status:** written on 2026-12-24, before any weights at the shares 0.25 and 0.75 had read a date and before any cell of the 31 reserve volumes of DARE had been read by a model or shown to a person. Hash: [0045](0045-weights-on-the-way.md).

**Question:** how should the weights of a published reader and of the same reader trained on Finnish dates be mixed, and does the gain hold on volumes that nobody has used?

The method is WiSE-FT ([Wortsman 2022](https://arxiv.org/abs/2109.01903)): weights (1 − α)·published + α·trained. They worked with zero-shot image classifiers and recommend α = 0.5 when nothing is known of the target. Here a reader of handwriting is mixed, and no training is done.

## Step 1: choosing α, on cells used before

- α in 0, 0.25, 0.5, 0.75, 1, between `fin` as published and arm `decoder` of [1.5.11](extension-1.5.11.md).
- Dates: 744 Swedish cells (41 volumes) and 1,073 Finnish cells (folds 0 and 1), read with the guide and freely. Both have been read before, so they are development data now.
- Text: the 180 lines of [1.5.12](extension-1.5.12.md), read freely on this computer. Letter and word error rates.
- **Rule:** among the α whose letter error rate in text rises by less than 1 point, the one with the highest mean of the Swedish and the Finnish share of whole dates right, guided. Ties within 0.2 points go to the smaller α.

## Step 2: confirmation, once

- **Cells:** from each of the 31 reserve volumes two pieces of 250 kB from the births and two from the deaths of `TypeA`, first person of the page, a third and two thirds into the volume. Places are worked out from file names and sizes alone. All training cells in the pieces whose label holds a digit are read. The makers' test part is left out.
- **Before reading:** no reserve volume among those read; no picture with the same hash as one that was read; all lists and weights hashed.
- **Predefined hypothesis:** α = 0.5 against α = 0, both guided, whole dates right. **Confirmed** if the interval of the difference over volumes lies above 0. **Harmless** if it only lies above −2 points. Otherwise **failed**.
- The α of step 1, if it is another, is compared with 0.5 in the same way, second. The other shares are described.
- Also described: free reading, births and deaths apart, each volume, digits.

Intervals: 10,000 draws of whole volumes. No share, guide, cut or rule is changed afterwards.

**Limits known beforehand:** the reserve volumes are of the same register, years and form as the 41 read before, so this tests new volumes and hands and not a new kind of source. No Finnish cell is left unread outside the sealed test set, so the Finnish gain is not confirmed here. One training run, one seed.

## Amendment, before any reserve cell was read

2026-12-24. The arm `whole` of 1.5.11, lost when Modal moved it, has been trained again with the same settings, now with checkpoints. During training it read more dates right on the check cells than `decoder` ever did. It is therefore mixed in the same way: α in 0.25, 0.5, 0.75, 1 between `fin` as published and `whole`, chosen by the same rule on the same cells and lines, apart from `decoder`.

The predefined hypothesis stays: `decoder` at 0.5 against published. The reserve volumes are read by both mixtures in the same single confirmation. Order of the comparisons there: first the predefined one; second the chosen α of `decoder` against 0.5; third the chosen α of `whole` against `decoder` at 0.5. All else is described.
