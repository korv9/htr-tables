# Cell trust: which cells can skip review?

Four judges of how likely a found cell is to have the right person and variable.

**Evidence:** nested folds, exploratory. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** Support of lines, agreement of methods and regularity tell right cells from wrong ones.
- **Problem addressed:** Wrong variable and wrong person cannot be seen in the crop.
- **Architecture or algorithm:** (1) The weaker of the two row lines. (2) A fixed product of supports and agreement. (3) Logistic regression. (4) 100 boosted trees with 15 leaves.
- **Design rationale:** From plain to learned, so that the gain of learning is seen.
- **Inputs and outputs:** 21 measures per cell in, a confidence from 0 to 1 out. Needs the answers of M0+, M3 and M6b, and so references through M3.
- **Dataset and splits:** Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; 1,243 have scored cells. No source group is on both sides. See [methodology](../evaluation-methodology.md). 472,464 found cells.
- **Training procedure:** Fitted on the other four folds. Thresholds for 90, 95 and 98% set on pages the judge had not seen.
- **Hyperparameters:** One setting each. Nothing chosen.
- **Preprocessing and postprocessing:** Cells in unused parts of tables are left out.
- **Evaluation methodology:** Area under the ROC curve for wrong cells, average precision, share found in review budgets, share accepted. Rule 4 of [extension 1.5.5](../../experiments/extension-1.5.5.md).
- **Quantitative results:** Below the limit of 0.75 on both materials.

<!-- generated: results -->
| Judge | Area under ROC curve | Average precision for wrong cells | Wrong cells found in the worst 10% | Accepted at a goal of 90% right | Really right among them |
|---|---|---|---|---|---|
| row lines | 0.625 / 0.676 | 0.670 / 0.757 | 14.6% / 13.9% | 0.0% / 0.0% | – / – |
| rule | 0.636 / 0.671 | 0.665 / 0.747 | 13.8% / 13.5% | 0.0% / 0.0% | – / – |
| logistic | 0.696 / 0.720 | 0.720 / 0.797 | 15.3% / 14.7% | 0.0% / 0.0% | – / – |
| boosting | 0.706 / 0.732 | 0.724 / 0.802 | 15.2% / 14.7% | 0.0% / 0.0% | – / – |
<!-- end -->

- **Statistical uncertainty:** Trees: area 0.706 [0.690, 0.723] printed and 0.732 [0.712, 0.751] hand-drawn, bootstrap over source groups.
- **Baseline comparisons:** The trees are about 0.07 / 0.06 above the fixed rule and 0.01 above logistic regression.
- **Ablations:** `post-hoc`: with a looser target (overlap 0.50) the area is 0.735 / 0.736, and 34.9% / 13.7% of the cells pass at a goal of 90%.
- **Failure analysis:** No confidence level had 90% right cells. A page with shifted columns looks as tidy as a right one: mean confidence tells the two apart with an area of 0.61 / 0.66 only.
- **Known limitations:** Tied to rows from R3. Better rows need a new judge.
- **Generalization evidence:** Out of fold only.
- **Training and inference cost:** About a minute for all folds. Use needs three methods per page.
- **Hardware requirements:** Any computer. No GPU.
- **Reproducibility:** Stage `quality` of `cell_study`; hashes in [0025](../../experiments/0025-cells-with-annotated-rows.md#record).
- **Licensing:** Own code, Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0028](../../experiments/0028-can-cells-be-trusted.md), Sprint 1.5.5.
- **Model-selection decision:** **Rejected** for skipping review. The order may still be used to decide what to look at first.
- **Lessons learned:** First make the cells right, then ask which to trust. The support of a line is not a probability.
