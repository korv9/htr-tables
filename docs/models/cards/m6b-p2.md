# M6b-P2: whole hypotheses with geometry

The best page with one, two and three tables are compared as wholes. No references.

**Evidence:** nested folds, exploratory. The idea came from errors on the same outer folds. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** Comparing whole hypotheses with geometric evidence divides better than M6b's own sum.
- **Problem addressed:** M6b divides on two marks at the fold and nothing else ([0022](../../experiments/0022-division-errors.md)).
- **Architecture or algorithm:** The exact path search is run for each number of tables. Likeness of halves is added, and a very thin column at the fold is charged for.
- **Design rationale:** Evidence such as likeness belongs to a whole page and not to one line, so it cannot be part of a line's worth.
- **Inputs and outputs:** Lines of M6b in; the same lines, divided and chosen again, out.
- **Dataset and splits:** The lines and maps of M6b, unchanged. Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; no source group is on both sides. See [methodology](../evaluation-methodology.md).
- **Training procedure:** None.
- **Hyperparameters:** 12 listed: weight of likeness 0 to 8, price of a sliver 0 to 1.
- **Preprocessing and postprocessing:** After M6b's reading of lines.
- **Evaluation methodology:** Protocol v1: boundary F1 at 2% of the table width and whole pages right, printed and hand-drawn apart. Settings chosen inside the other folds.
- **Quantitative results:** Passes all conditions without references.

<!-- generated: results -->
Five outer folds of the training split, 855 printed and 397 hand-drawn pages. Printed / hand-drawn.

| | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Number of tables |
|---|---|---|---|---|---|
| M6b-P2 | 0.854 / 0.805 | 0.956 / 0.904 | 0.962 / 0.917 | 61.8% / 39.0% | 95.1% / 90.7% |
| M6b | 0.843 / 0.787 | 0.941 / 0.882 | 0.946 / 0.894 | 59.5% / 37.8% | 91.9% / 84.6% |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over source groups, 10,000 draws. No randomness in the method.
- **Baseline comparisons:** P2 − P0: whole pages +1.7 points [0.8, 2.8], F1 +0.018 [0.012, 0.026].
- **Ablations:** In one fold likeness got weight 0, so the price of a sliver did the work there.
- **Failure analysis:** 28 hand-drawn pages still have two tables read as one.
- **Known limitations:** The usual place of the fold is a constant of this material.
- **Generalization evidence:** Folds 3 and 4: +2.3 points. Unknown forms: F1 0.932 from 0.897.
- **Training and inference cost:** None; 0.001 s per page after M6b.
- **Hardware requirements:** As M6b.
- **Reproducibility:** Frozen code and settings; hashes in [0021](../../experiments/0021-table-division.md). P0 gives M6b's score on every page.
- **Licensing:** Own code, Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0021](../../experiments/0021-table-division.md), Sprint 1.5.4.
- **Model-selection decision:** **Fallback** where no references are available.
- **Lessons learned:** Most of the gain needs no references.
