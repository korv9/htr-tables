# M6b-P1: a rule for dividing tables

Two tables if the halves look alike and the division lies near the usual fold.

**Evidence:** nested folds, exploratory. The idea came from errors on the same outer folds. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** Geometry with a simple rule repairs M6b's divisions.
- **Problem addressed:** M6b reads two tables as one on about 100 pages ([0022](../../experiments/0022-division-errors.md)).
- **Architecture or algorithm:** Takes the best page with two tables if its halves are alike enough and it is cut within 5% of the usual fold, otherwise the best page with one.
- **Design rationale:** The easiest rule to explain.
- **Inputs and outputs:** Lines of M6b in; the same lines, divided, out.
- **Dataset and splits:** The lines and maps of M6b, unchanged. Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; no source group is on both sides. See [methodology](../evaluation-methodology.md).
- **Training procedure:** None.
- **Hyperparameters:** 5 listed: least likeness 0.3 to 0.7. Chosen: 0.3 in every fold, the lowest on offer.
- **Preprocessing and postprocessing:** After M6b's reading of lines.
- **Evaluation methodology:** Protocol v1: boundary F1 at 2% of the table width and whole pages right, printed and hand-drawn apart. Settings chosen inside the other folds.
- **Quantitative results:** Better on hand-drawn pages, worse on printed ones.

<!-- generated: results -->
Five outer folds of the training split, 855 printed and 397 hand-drawn pages. Printed / hand-drawn.

| | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Number of tables |
|---|---|---|---|---|---|
| M6b-P1 | 0.815 / 0.796 | 0.911 / 0.893 | 0.917 / 0.906 | 55.9% / 39.6% | 85.9% / 89.2% |
| M6b | 0.843 / 0.787 | 0.941 / 0.882 | 0.946 / 0.894 | 59.5% / 37.8% | 91.9% / 84.6% |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over source groups, 10,000 draws. No randomness in the method.
- **Baseline comparisons:** P1 − P0: whole pages −0.9 points [−2.4, +0.5].
- **Ablations:** It is itself the ablation that shows a rule is not enough.
- **Failure analysis:** Reads two tables as one on 111 printed pages (P0: 48).
- **Known limitations:** Throws away what the maps say about table sides.
- **Generalization evidence:** Folds 3 and 4: −0.8 points.
- **Training and inference cost:** None; 0.001 s per page after M6b.
- **Hardware requirements:** As M6b.
- **Reproducibility:** Frozen code and settings; hashes in [0021](../../experiments/0021-table-division.md). P0 gives M6b's score on every page.
- **Licensing:** Own code, Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0021](../../experiments/0021-table-division.md), Sprint 1.5.4.
- **Model-selection decision:** **Rejected:** fails all five conditions.
- **Lessons learned:** Likeness is a good witness and a bad judge.
