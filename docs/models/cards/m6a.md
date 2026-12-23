# M6a: U-Net from scratch

The control for M6b: the same task and shape, without pretrained weights.

**Evidence:** pilot, **one outer fold and one seed**. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** A network trained on lines sees what rulings and references miss, even without pretraining.
- **Problem addressed:** Earlier methods share their evidence and its limits.
- **Architecture or algorithm:** U-Net, 2.8 million weights, three maps: any line, left sides, right sides.
- **Design rationale:** Thin lines need skip connections and full width.
- **Inputs and outputs:** A page image in; maps, then tables out. No references.
- **Dataset and splits:** Outer fold 3 of the training split: 171 printed and 79 hand-drawn pages. Trained on three folds, stopped on fold 4.
- **Training procedure:** 20 epochs, batch 8, distorted pages, soft targets, half precision on an A10. Best epoch 18.
- **Hyperparameters:** One training setting; 12 ways to read, chosen on fold 4: price 0.4, sides 4.
- **Preprocessing and postprocessing:** Input 1,024 × 640 with three channels: mean, darkest pixel sideways, and paper divided away. Afterwards lines are read from 32 bands of the map and the path search of M4 picks them.
- **Evaluation methodology:** As protocol v1, on one fold.
- **Quantitative results:** Level with M6b on printed pages, lower on hand-drawn ones.

<!-- generated: results -->
Pilot: outer fold 3 only, 171 printed and 79 hand-drawn pages, one seed. Printed / hand-drawn.

| | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Number of tables |
|---|---|---|---|---|---|
| M6a | 0.847 / 0.789 | 0.965 / 0.894 | 0.975 / 0.904 | 58.5% / 36.7% | 97.1% / 84.8% |
| M6b | 0.856 / 0.810 | 0.965 / 0.909 | 0.974 / 0.919 | 62.6% / 39.2% | 97.1% / 87.3% |
<!-- end -->

- **Statistical uncertainty:** Intervals over 68 source groups. Spread between seeds **not measured**.
- **Baseline comparisons:** M6b − M6a: printed 0.000 [−0.009, +0.010], hand-drawn +0.015 [−0.013, +0.041].
- **Ablations:** Binary targets lose whole pages. Without augmentation better after 8 epochs. Votes of references do harm.
- **Failure analysis:** 87% of M6b's missing printed lines are missing here too.
- **Known limitations:** One fold.
- **Generalization evidence:** One outer fold, unseen by training.
- **Training and inference cost:** About $0.35 per network, half of the pilot's $0.69. Time per page on a processor **not measured** apart from M6b.
- **Hardware requirements:** GPU for training (9.5 GB). A processor is enough for reading.
- **Reproducibility:** Not bit for bit on a GPU. Hashes in the record.
- **Licensing:** Own weights; no foreign ones. Own code, Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0017](../../experiments/0017-m6-pilot.md), Sprint 1.5.2, `b30af5e`.
- **Model-selection decision:** **Pilot only.** Would matter if the licence of the pretrained weights became a question.
- **Lessons learned:** Two different starts make the same errors, so more seeds will not remove them.
