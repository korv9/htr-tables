# M6b-bands: a second look in 8 to 64 bands

Each chosen line is placed again from its own neighbourhood in the map.

**Evidence:** nested folds, exploratory. The idea came from errors on the same outer folds. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** Local evidence in horizontal bands places lines better.
- **Problem addressed:** Lines 2 to 4% away are the most common wrong lines.
- **Architecture or algorithm:** Weighted centre or bending path per band, then a robust straight line; the old line is kept without evidence.
- **Design rationale:** Bands bridge breaks and follow slanted lines, as in M0+.
- **Inputs and outputs:** A map and the lines of M6b in; the same lines, moved, out.
- **Dataset and splits:** The lines and maps of M6b, unchanged. Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; no source group is on both sides. See [methodology](../evaluation-methodology.md).
- **Training procedure:** None.
- **Hyperparameters:** 8 listed: 8, 16, 32, 64 bands, two ways.
- **Preprocessing and postprocessing:** After M6b's choice of lines.
- **Evaluation methodology:** Protocol v1: boundary F1 at 2% of the table width and whole pages right, printed and hand-drawn apart. Settings chosen inside the other folds. F1 at 0.5% and 1% decide.
- **Quantitative results:** No gain with any setting.

<!-- generated: results -->
Five outer folds of the training split, 855 printed and 397 hand-drawn pages. Printed / hand-drawn.

| | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Number of tables |
|---|---|---|---|---|---|
| M6b-bands | 0.841 / 0.784 | 0.941 / 0.883 | 0.947 / 0.894 | 59.5% / 37.5% | 91.9% / 84.6% |
| M6b | 0.843 / 0.787 | 0.941 / 0.882 | 0.946 / 0.894 | 59.5% / 37.8% | 91.9% / 84.6% |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over source groups, 10,000 draws. No randomness in the method.
- **Baseline comparisons:** Chosen setting − P0: F1 at 0.5% −0.001 [−0.005, +0.002], at 1% −0.002 [−0.004, 0.000].
- **Ablations:** Four numbers of bands and two ways; the weighted centre does slight harm at 0.5%. Together with P4: nothing added.
- **Failure analysis:** The ridge of the network lies elsewhere than the annotation. Reading it more finely does not move it.
- **Known limitations:** Straight lines only, as in the annotation.
- **Generalization evidence:** Five outer folds: none gains.
- **Training and inference cost:** None; 0.02 to 0.05 s per page.
- **Hardware requirements:** As M6b.
- **Reproducibility:** Frozen code and settings; hashes in [0021](../../experiments/0021-table-division.md). P0 gives M6b's score on every page.
- **Licensing:** Own code, Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0023](../../experiments/0023-bands.md), Sprint 1.5.4.
- **Model-selection decision:** **Rejected.**
- **Lessons learned:** M6b had this idea built in already: it reads its lines from 32 bands.
