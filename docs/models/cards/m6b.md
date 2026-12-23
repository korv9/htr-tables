# M6b: U-Net on a pretrained encoder

The network in use since 2026-12-23: a small network marks the column lines, and a path search puts the page together. This card also covers P0, its own way to divide tables.

**Evidence:** nested folds on training data, exploratory. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** A network trained on lines beats M3 on unseen volumes, on both materials.
- **Problem addressed:** New evidence instead of new rules for old evidence.
- **Architecture or algorithm:** U-Net on a ResNet-18, 14.4 million weights, three maps: any line, left sides, right sides. Lines are read from the maps, and the best path with one to three tables is taken.
- **Design rationale:** Pixels are kept sideways, where lines are thin. References are left out, since votes on lines gave nothing ([ADR 0017](../../adr/0017-neural-segmentation.md)).
- **Inputs and outputs:** A page image in; tables with straight column lines out. No references.
- **Dataset and splits:** Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; no source group is on both sides. See [methodology](../evaluation-methodology.md). Each network trains on three folds and is stopped on a fourth.
- **Training procedure:** 20 epochs, batch 8, distorted pages, soft targets, Dice and cross-entropy, half precision on an A10. Best epoch 18 to 20.
- **Hyperparameters:** One training setting, that of the pilot. 12 ways to read, chosen per inner fold: price 0.3 or 0.4, sides 2 or 4.
- **Preprocessing and postprocessing:** Input 1,024 × 640 with three channels: mean, darkest pixel sideways, and paper divided away. Afterwards lines are read from 32 bands of the map and the path search of M4 picks them.
- **Evaluation methodology:** Protocol v1: boundary F1 at 2% of the table width and whole pages right, printed and hand-drawn apart. Settings chosen inside the other folds. Six conditions frozen before training ([0018](../../experiments/0018-m6-five-folds.md)).
- **Quantitative results:** Best at lines and at whole pages on both materials.

<!-- generated: results -->
Five outer folds of the training split, 855 printed and 397 hand-drawn pages. Printed / hand-drawn.

| | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Number of tables |
|---|---|---|---|---|---|
| M6b | 0.843 / 0.787 | 0.941 / 0.882 | 0.946 / 0.894 | 59.5% / 37.8% | 91.9% / 84.6% |
| M0+ | 0.713 / 0.682 | 0.825 / 0.793 | 0.838 / 0.812 | 8.8% / 11.1% | 87.0% / 90.2% |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over source groups, 10,000 draws. One seed: the spread between trainings is **not measured**.
- **Baseline comparisons:** M6b − M3 on the four folds that the pilot did not use: averaged F1 +0.064 [0.046, 0.080], whole pages +18.5 points [14.4, 22.4].
- **Ablations:** Weaker augmentation: no gain ([0019](../../experiments/0019-weaker-augmentation.md)). Votes of references on lines: no gain ([0017](../../experiments/0017-m6-pilot.md)). Bands: no gain ([0023](../../experiments/0023-bands.md)).
- **Failure analysis:** Wrong number of tables on 8% and 15% of pages; doubled lines at the fold; sides that annotators place differently ([0020](../../experiments/0020-where-errors-arise.md), [0022](../../experiments/0022-division-errors.md)).
- **Known limitations:** One seed, one collection. Worse than M3 at the number of tables, by 6.3 points on hand-drawn pages.
- **Generalization evidence:** Five outer folds of unseen source groups. Unknown printed forms: F1 0.897, 28% whole pages; M3 0.808 and 5%.
- **Training and inference cost:** $0.32 per network, $1.28 to $1.31 for four folds. 1.6 s per page on two cores, 0.02 s on an A10.
- **Hardware requirements:** GPU for training (9.5 GB). A processor is enough for reading.
- **Reproducibility:** Read again on a processor: the same tables and lines on 1,250 of 1,252 pages ([0024](../../experiments/0024-gpu-and-cpu.md)). Training is not repeatable bit for bit.
- **Licensing:** Encoder `timm/resnet18.a1_in1k`, Apache-2.0, trained on ImageNet. Weights of ours are not published. Own code, Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0017](../../experiments/0017-m6-pilot.md), [0018](../../experiments/0018-m6-five-folds.md), [0020](../../experiments/0020-where-errors-arise.md), [0024](../../experiments/0024-gpu-and-cpu.md). Sprints 1.5.2 and 1.5.3, `b30af5e`, `2f48893`.
- **Model-selection decision:** **The network under the incumbent M6b-P4.** Accepted by an exception ([ADR 0019](../../adr/0019-m6b-replaces-m3.md)): frozen condition 6 failed on 2 of 1,002 pages, and the owner accepted that.
- **Lessons learned:** Seeing better was worth more than combining better. What is left is to put a page together.
