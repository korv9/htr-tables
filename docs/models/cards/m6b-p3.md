# M6b-P3: P2 with votes of references

Retrieval comes back, for the number of tables only.

**Evidence:** nested folds, exploratory. The idea came from errors on the same outer folds. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** Retrieval is worth more for the structure of the whole page than for single lines.
- **Problem addressed:** Geometry cannot tell a form that crosses the fold from two similar tables.
- **Architecture or algorithm:** P2, plus the share of the five best references with that number of tables, plus credit for a division where theirs is.
- **Design rationale:** The number of tables survives a poor alignment, unlike the place of a line.
- **Inputs and outputs:** Lines of M6b and an index of annotated openings in; divided lines out.
- **Dataset and splits:** The lines and maps of M6b, unchanged. Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; no source group is on both sides. See [methodology](../evaluation-methodology.md). The index never holds the page's own source group or fold.
- **Training procedure:** None.
- **Hyperparameters:** 48 listed. Weight of votes 2 in every fold, of places 0 in every fold.
- **Preprocessing and postprocessing:** After M6b's reading of lines and the search of M1.
- **Evaluation methodology:** Protocol v1: boundary F1 at 2% of the table width and whole pages right, printed and hand-drawn apart. Settings chosen inside the other folds. Controls: usual number, random references, references without geometry.
- **Quantitative results:** The right number of tables on 96.5% and 94.0% of pages.

<!-- generated: results -->
Five outer folds of the training split, 855 printed and 397 hand-drawn pages. Printed / hand-drawn.

| | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Number of tables |
|---|---|---|---|---|---|
| M6b-P3 | 0.860 / 0.819 | 0.963 / 0.918 | 0.969 / 0.931 | 62.6% / 39.6% | 96.5% / 94.0% |
| M6b | 0.843 / 0.787 | 0.941 / 0.882 | 0.946 / 0.894 | 59.5% / 37.8% | 91.9% / 84.6% |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over source groups, 10,000 draws. No randomness in the method.
- **Baseline comparisons:** P3 − P2: number of tables +2.3 points [1.0, 3.8], F1 +0.010 [0.005, 0.016]. P3 − random references: +1.7 points [0.6, 2.9].
- **Ablations:** References without geometry: +1.4 points of whole pages over P0. The places of their divisions got no weight.
- **Failure analysis:** 16 printed and 10 hand-drawn pages with one table are still split.
- **Known limitations:** Random references give a good part of the gain, since most openings have two tables.
- **Generalization evidence:** Folds 3 and 4: +3.5 points. No gain over P2 on unknown forms.
- **Training and inference cost:** None; 0.003 s per page after M6b, plus about 0.17 s for the search.
- **Hardware requirements:** As M6b.
- **Reproducibility:** Frozen code and settings; hashes in [0021](../../experiments/0021-table-division.md). P0 gives M6b's score on every page.
- **Licensing:** Own code, Apache-2.0. Images may not be redistributed; annotations CC BY. The index is made of annotations.
- **Experiment and commit references:** [0021](../../experiments/0021-table-division.md), Sprint 1.5.4.
- **Model-selection decision:** **Alternative**, level with P4 and easier to explain.
- **Lessons learned:** The project's first idea works where a page's form is the question.
