# fin-dates: `fin` trained on Finnish dates, and half-way back

`fin` ([card](read-fin.md)) with a decoder trained further on 3,927 Finnish date cells, and the mean of those weights and the published ones ("half-way").

**Evidence:** exploratory, rules frozen first. One seed. Held-out test: **not evaluated**, the split is sealed. The 31 reserve volumes of DARE are unread.

- **Research hypothesis:** A few thousand cells of one country make a reader better at dates everywhere.
- **Problem addressed:** The reader causes most of the lost dates ([0033](../../experiments/0033-reading-dates.md)).
- **Architecture or algorithm:** As `fin`: TrOCR large, 558 million weights. Half-way: each weight is the plain mean of before and after.
- **Design rationale:** With a frozen encoder the picture side stays as it was. Averaging is known to keep more of the old skill ([Wortsman 2022](https://arxiv.org/abs/2109.01903)).
- **Inputs and outputs:** The picture of one cell in; one line of text and a confidence out. Meant to be used with the guide of [0037](../../experiments/0037-dates-written-by-the-calendar.md).
- **Dataset and splits:** Learns from Finnish folds 2 and 3, epoch chosen on fold 4, judged on folds 0 and 1 (53 source groups) and on DARE (41 volumes), from which it never learned.
- **Training procedure:** Five epochs, batches of 16, AdamW, rate 5e-5, small turns, slants, shifts and changes of light.
- **Hyperparameters:** None searched for. Share of the average fixed at 0.5 beforehand.
- **Preprocessing and postprocessing:** As `fin`.
- **Evaluation methodology:** [Extension 1.5.11](../../experiments/extension-1.5.11.md) and [1.5.12](../../experiments/extension-1.5.12.md).
- **Quantitative results:** The trained reader wins on Finnish cells and loses on Swedish ones. Half-way wins on both.

<!-- generated: results -->
| Reader | Finnish, plain | Finnish, guided | Swedish, plain | Swedish, guided |
|---|---|---|---|---|
| [fin](read-fin.md), as published | 58.4% [53.6, 63.1] | 66.0% [61.5, 70.9] | 78.0% [71.8, 83.1] | 86.0% [80.1, 90.6] |
| [fin-dates](read-fin-dates.md), trained | 71.9% [67.5, 76.5] | 71.5% [66.8, 76.5] | 32.4% [27.9, 36.8] | 73.7% [67.1, 79.4] |
| [fin-dates](read-fin-dates.md), half-way | 72.4% [68.2, 77.0] | 72.2% [67.9, 77.1] | 70.4% [64.7, 75.5] | 87.8% [82.6, 91.9] |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from 10,000 draws of whole source groups or volumes. The luck of one training run is not in them.
- **Baseline comparisons:** Against `fin` with the same guide, in [0039](../../experiments/0039-learning-from-finnish-dates.md) and [0040](../../experiments/0040-what-the-reader-forgets.md).
- **Ablations:** With and without guide. Training of all weights was started and lost to a stopped machine.
- **Failure analysis:** The trained reader begins Swedish years with 1 or 2 too often, as if they were days, which come first in the Finnish cells.
- **Known limitations:** One seed, one share, two datasets. The half-way comparison used cells that had been judged once before.
- **Generalization evidence:** Swedish cells: −12.4 points trained, +1.7 half-way, guided.
- **Training and inference cost:** 434 s on an A10; reading as `fin`.
- **Hardware requirements:** 7 GB of GPU memory with a frozen encoder; reading as `fin`.
- **Reproducibility:** `tuning_study.py` and `tuning.py`; weights in the private volume with their hash in `benchmark/tuning-v1.json`.
- **Licensing:** Base Apache-2.0. **The weights are not published**: they were made from pictures that may not be redistributed.
- **Experiment and commit references:** [0039](../../experiments/0039-learning-from-finnish-dates.md), [0040](../../experiments/0040-what-the-reader-forgets.md). Sprints 1.5.11 and 1.5.12.
- **Model-selection decision:** Trained: **rejected.** Half-way: see [0040](../../experiments/0040-what-the-reader-forgets.md).
- **Lessons learned:** Judge a trained reader on a register it has not seen; on its own kind the harm is invisible.
