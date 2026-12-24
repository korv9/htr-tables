# M6b-P4: learned choice between one table and two

A logistic regression on eight measures of geometry and references.

**Evidence:** nested folds, exploratory. The idea came from errors on the same outer folds. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** A small learned choice beats weights set by hand.
- **Problem addressed:** As P3.
- **Architecture or algorithm:** Logistic regression with eight inputs: difference in value, distance to the usual fold, likeness, balance, lines under one table, share of references with two tables, distance to their divisions, retrieval score.
- **Design rationale:** Few inputs, and weights that can be read.
- **Inputs and outputs:** As P3.
- **Dataset and splits:** The lines and maps of M6b, unchanged. Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; no source group is on both sides. See [methodology](../evaluation-methodology.md). The index never holds the page's own source group or fold.
- **Training procedure:** Fitted on the inner fold of each network, 250 to 251 pages. Label: more than one true table.
- **Hyperparameters:** 1 listed: C 0.3, sliver 0.5. Nothing chosen.
- **Preprocessing and postprocessing:** As P3.
- **Evaluation methodology:** Protocol v1: boundary F1 at 2% of the table width and whole pages right, printed and hand-drawn apart. Settings chosen inside the other folds.
- **Quantitative results:** The highest averages of all methods.

<!-- generated: results -->
Five outer folds of the training split, 855 printed and 397 hand-drawn pages. Printed / hand-drawn.

| | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Number of tables |
|---|---|---|---|---|---|
| M6b-P4 | 0.857 / 0.824 | 0.960 / 0.925 | 0.966 / 0.938 | 62.2% / 40.3% | 96.0% / 95.2% |
| M6b | 0.843 / 0.787 | 0.941 / 0.882 | 0.946 / 0.894 | 59.5% / 37.8% | 91.9% / 84.6% |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over source groups, 10,000 draws. No randomness in the method. The spread from the small training set is not measured apart.
- **Baseline comparisons:** P4 − P0: whole pages +2.6 points [1.4, 3.9], F1 +0.031 [0.022, 0.040], number of tables +7.3 points [5.1, 9.6]. P4 − P2: +0.9 points [0.1, 1.7].
- **Ablations:** `post-hoc`: with geometry only 60.2% / 39.8% whole pages, with references only 60.6% / 39.3%, with both 62.2% / 40.3%.
- **Failure analysis:** Merged tables fall from 50 to 14 pages (printed) and 50 to 9 (hand-drawn). Split tables stay at 20 and 10.
- **Known limitations:** Decides only between one and two tables. Needs an index.
- **Generalization evidence:** Folds 3 and 4: +3.5 points [1.4, 5.8]. Unknown forms: same as P2.
- **Training and inference cost:** Under 1 s to fit; 0.003 s per page after M6b, plus about 0.17 s for the search.
- **Hardware requirements:** As M6b.
- **Reproducibility:** Frozen code and settings; hashes in [0021](../../experiments/0021-table-division.md). P0 gives M6b's score on every page. Fitted again by another program: same scores.
- **Licensing:** Own code, Apache-2.0. Images may not be redistributed; annotations CC BY. The index is made of annotations.
- **Experiment and commit references:** [0021](../../experiments/0021-table-division.md), [0022](../../experiments/0022-division-errors.md), Sprint 1.5.4, [ADR 0020](../../adr/0020-divide-by-whole-hypotheses.md).
- **Model-selection decision:** **Incumbent** by the owner's decision. It came first by the frozen order, which had a flaw; it is not shown to be better than P3.
- **Lessons learned:** It is as good as being told the true number of tables. The rest lies elsewhere.

## The mean of five networks

Added 2026-12-24 for the final test. The maps of the five networks are averaged and read with one set of settings (`benchmark/v2/system.json`); nothing was trained. On the 188 development pages: F1 0.920 printed and 0.937 hand-drawn, whole pages 68% and 46% ([0044](../../experiments/0044-rehearsal-of-the-final-test.md)). Not comparable with the numbers above, which come from other pages and single networks.
