# R4: rows by a network

The network of M6b, turned a quarter and shown one table at a time.

**Evidence:** pilot on one outer fold with one seed, exploratory. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** A network that sees the pixels finds rows clearly better than trees that see profiles.
- **Problem addressed:** With R3, annotated rows would still give 38 points more linked cells (`oracle`).
- **Architecture or algorithm:** U-Net on ResNet-18, 14.4 million weights. One straightened table with 6% margin in, three maps out: any row line, first line, last line. The best chain of lines is then read from the maps, each with its own fall from side to side.
- **Design rationale:** Everything but the crop and the chain existed. Rows are thin beside a page, so a table is enlarged to 1,024 pixels down the rows. Alternatives: [row-segmentation.md](../../research/row-segmentation.md).
- **Inputs and outputs:** The image and the tables of M6b-P4 in; rows per table out. No references.
- **Dataset and splits:** Finnish migration records. Trained on 1,280 annotated tables of folds 0 to 2, stopped and chosen on fold 4, scored on fold 3: 248 pages, 169 printed and 79 hand-drawn.
- **Training procedure:** 10 epochs, batch 8, seed 0, recipe of M6b without mirroring. Two starts: ImageNet and the column weights of M6b.
- **Hyperparameters:** 48 listed settings, chosen by correct and linked cells on fold 4: ImageNet, price 0.4, spacing 0.15, ends 0.5.
- **Preprocessing and postprocessing:** Table straightened and turned; lines carried back to the page and crossed with columns ([ADR 0021](../../adr/0021-cells-from-crossed-lines.md)).
- **Evaluation methodology:** [Cell evaluation](../../cell-evaluation.md) and [extension 1.5.6](../../experiments/extension-1.5.6.md), frozen before scoring.
- **Quantitative results:** Slightly better than R3 on hand-drawn pages, level on printed ones. Same pages for both:

<!-- generated: results -->
| Rows | Row F1 at 0.50 | Row F1 at 0.75 | Row number right | Correct cells | Linked cells | Wrong person |
|---|---|---|---|---|---|---|
| [R3](rows-r3.md) | 0.867 / 0.805 | 0.754 / 0.655 | 63.0% / 38.0% | 35.1% / 19.1% | 46.0% / 35.1% | 0.0% / 0.9% |
| [R4](rows-r4.md) | 0.852 / 0.812 | 0.742 / 0.685 | 64.5% / 44.7% | 36.1% / 24.9% | 47.0% / 40.6% | 0.0% / 1.0% |
| Annotated rows (`oracle`) | 0.996 / 0.982 | 0.996 / 0.982 | 100.0% / 98.6% | 85.9% / 75.1% | 85.9% / 74.5% | 0.0% / 0.9% |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over 67 source groups, 10,000 draws. Spread between seeds not measured.
- **Baseline comparisons:** R4 − R3: correct +3.4 points [−0.1, 6.8], linked +3.2 [0.5, 5.7]. Closes 8% of the distance to annotated rows in linked cells.
- **Ablations:** Start from column weights: level. Chosen by row F1 instead of cells: level.
- **Failure analysis:** Three quarters of its extra lines are made by R3 as well. Right places would add 21 points of linked cells, right counts 13 (`oracle`, `post-hoc`).
- **Known limitations:** Trained on annotated tables, used on predicted ones. Learns one project's rule for where to cut. Both training curves were still rising at the last epoch.
- **Generalization evidence:** Fold 3 only. No other archive tried.
- **Training and inference cost:** $0.71 for two networks, 12 minutes each on an A10. In use 24 s for 1,789 tables on an A10; 1.7 s per page on a CPU with everything after M6b.
- **Hardware requirements:** A GPU with 12 GB for training (10.5 GB used). None for use.
- **Reproducibility:** Hashes in [0029](../../experiments/0029-neural-rows.md#record). Twelve pages again with annotations locked away: same cell numbers, at most 3.0 pixels of difference.
- **Licensing:** Weights from `timm/resnet18.a1_in1k`, Apache-2.0. Own code Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0029](../../experiments/0029-neural-rows.md), [ADR 0022](../../adr/0022-keep-r3-for-rows.md). Sprint 1.5.6.
- **Model-selection decision:** **Not adopted.** Three of five frozen rules failed. R3 stays, and five folds are not proposed.
- **Lessons learned:** For columns a network brought new evidence. For rows it repeats the mistakes of R3, so the limit may lie in what counts as a row and where it is cut.
