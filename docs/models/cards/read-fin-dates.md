# fin-dates: `fin` trained on Finnish dates, and mixed with itself

`fin` ([card](read-fin.md)) with a decoder trained further on 3,927 Finnish date cells, and the mean of those weights and the published ones ("half-way").

**Evidence:** exploratory, rules frozen first; mixtures read once on 31 new volumes. One seed. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** A few thousand cells of one country make a reader better at dates everywhere.
- **Problem addressed:** The reader causes most of the lost dates ([0033](../../experiments/0033-reading-dates.md)).
- **Architecture or algorithm:** As `fin`: TrOCR large, 558 million weights. Half-way: each weight is the plain mean of before and after.
- **Design rationale:** With a frozen encoder the picture side stays as it was; a second arm trains it too. Averaging is known to keep more of the old skill ([Wortsman 2022](https://arxiv.org/abs/2109.01903)).
- **Inputs and outputs:** The picture of one cell in; one line of text and a confidence out. Meant to be used with the guide of [0037](../../experiments/0037-dates-written-by-the-calendar.md).
- **Dataset and splits:** Learns from Finnish folds 2 and 3, epoch chosen on fold 4, judged on folds 0 and 1 (53 source groups) and on DARE (41 volumes), from which it never learned.
- **Training procedure:** Five epochs, batches of 16, AdamW, rate 5e-5 (2e-5 when all weights learn), small turns, slants, shifts and changes of light.
- **Hyperparameters:** None searched for. Share of the mixture: 0.5 fixed beforehand, then 0.25 to 1 tried by a frozen rule.
- **Preprocessing and postprocessing:** As `fin`.
- **Evaluation methodology:** [Extension 1.5.11](../../experiments/extension-1.5.11.md) and [1.5.12](../../experiments/extension-1.5.12.md).
- **Quantitative results:** The trained readers win on Finnish cells and lose on Swedish ones, the more the more weights learned. Half-way wins on both.

<!-- generated: results -->
| Reader | Finnish, plain | Finnish, guided | Swedish, plain | Swedish, guided |
|---|---|---|---|---|
| [fin](read-fin.md), as published | 58.4% [53.6, 63.1] | 66.0% [61.5, 70.9] | 78.0% [71.8, 83.1] | 86.0% [80.1, 90.6] |
| [fin-dates](read-fin-dates.md), trained | 71.9% [67.5, 76.5] | 71.5% [66.8, 76.5] | 32.4% [27.9, 36.8] | 73.7% [67.1, 79.4] |
| [fin-dates](read-fin-dates.md), half-way | 72.4% [68.2, 77.0] | 72.2% [67.9, 77.1] | 70.4% [64.7, 75.5] | 87.8% [82.6, 91.9] |
| [fin-dates](read-fin-dates.md), all weights trained | 80.7% [77.1, 84.3] | 80.2% [76.5, 84.0] | 15.3% [12.2, 18.6] | 58.1% [50.7, 65.1] |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from 10,000 draws of whole source groups or volumes. The luck of one training run is not in them.
- **Baseline comparisons:** Against `fin` with the same guide, in [0039](../../experiments/0039-learning-from-finnish-dates.md) and [0040](../../experiments/0040-what-the-reader-forgets.md).
- **Ablations:** With and without guide. Decoder or all weights; the first run of all weights was lost to a stopped machine and made again.
- **Failure analysis:** The trained reader begins Swedish years with 1 or 2 too often, as if they were days, which come first in the Finnish cells.
- **Known limitations:** One seed, two datasets. The Finnish gain is not confirmed on unread cells.
- **Generalization evidence:** Swedish cells: −12.4 points trained, −28.0 with all weights, +1.7 half-way, guided. **31 new Swedish volumes, guided** ([0045](../../experiments/0045-weights-on-the-way.md)): half-way +0.3 [−0.5, 1.1], a quarter of the fully trained weights +1.5 [0.3, 2.6], fully trained −26.8.
- **Training and inference cost:** 434 s on an A10, 1,271 s for all weights; reading as `fin`.
- **Hardware requirements:** 7 GB of GPU memory with a frozen encoder, 16 GB for all weights; reading as `fin`.
- **Reproducibility:** `tuning_study.py` and `tuning.py`; weights in the private volume with their hash in `benchmark/tuning-v2.json`.
- **Licensing:** Base Apache-2.0. **The weights are not published**: they were made from pictures that may not be redistributed.
- **Experiment and commit references:** [0039](../../experiments/0039-learning-from-finnish-dates.md), [0040](../../experiments/0040-what-the-reader-forgets.md). [0045](../../experiments/0045-weights-on-the-way.md). Sprints 1.5.11, 1.5.12 and 1.5.17.
- **Model-selection decision:** Trained: **rejected.** Half-way decoder: replaced. **Proposed for Finnish dates:** a quarter of the fully trained weights, 78.4% guided ([ADR 0028](../../adr/0028-half-way-weights-for-dates.md)).
- **Lessons learned:** Judge a trained reader on a register it has not seen; on its own kind the harm is invisible.
