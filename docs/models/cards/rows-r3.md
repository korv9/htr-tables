# R3: rows by boosted trees and a chain

Trees judge every height of a table, and a chain picks the rows. Not a neural network.

**Evidence:** nested folds, exploratory. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** Weighing rulings, writing and starts of text by learning beats weights set by hand.
- **Problem addressed:** R2 finds rows at 0.75 overlap with F1 0.60 / 0.51 only.
- **Architecture or algorithm:** For each height: four profiles (ruling, writing, spread, starts of text) read at distances counted in row heights, and nine measures of place and table. A histogram gradient boosting classifier gives the chance of a row line there. The chain of R1 chooses the lines.
- **Design rationale:** Cheapest test of whether better evidence helps, before asking for a network.
- **Inputs and outputs:** As R2.
- **Dataset and splits:** Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; 1,243 have scored cells. No source group is on both sides. See [methodology](../evaluation-methodology.md). Trained on three folds, inside the tables P4 placed.
- **Training procedure:** 250 rounds, learning rate 0.08, on 311,000 to 321,000 heights per fold, one model per outer fold, seed 0.
- **Hyperparameters:** 9 listed settings of the chain, chosen on the inner fold. All folds: price 0.8, spacing 0.3. The trees had one setting.
- **Preprocessing and postprocessing:** As R2, without the fixed shift, which is learnt.
- **Evaluation methodology:** [Cell evaluation](../../cell-evaluation.md), frozen before the outer folds were scored: row F1, correct and linked cells, wrong variable and wrong person.
- **Quantitative results:** Best automatic rows so far.

<!-- generated: results -->
| Rows | Idea | Row F1 at 0.50 | Row F1 at 0.75 | Correct cells | Linked cells | Status |
|---|---|---|---|---|---|---|
| [R2](rows-rules.md) | R1, and no writing across a row line | 0.803 / 0.719 | 0.602 / 0.505 | 14.8% / 9.7% | 35.6% / 26.8% | Fallback without training data |
| [R3](rows-r3.md) | The same chain, evidence weighed by boosted trees | 0.862 / 0.812 | 0.742 / 0.663 | 34.5% / 17.1% | 45.1% / 37.2% | **Baseline for rows** |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over source groups, 10,000 draws. Correct cells averaged 25.8% [24.0, 27.7], linked 41.2% [39.5, 43.0]. Spread between seeds not measured.
- **Baseline comparisons:** R3 − R2: correct +13.6 points [12.1, 15.2], linked +10.0 [8.6, 11.6]. Annotated rows are 53.1 points better in correct and 37.7 in linked cells (`oracle`).
- **Ablations:** Not measured.
- **Failure analysis:** Rows are found but a few pixels off: F1 0.86 / 0.81 at 0.50 and 0.74 / 0.66 at 0.75. Row number right for 63.2% / 32.9%. Persons mixed up in 0.5% / 0.7% of the cells.
- **Compared with a network:** On fold 3, [R4](rows-r4.md) gives 3.2 points more linked cells [0.5, 5.7], most of it on hand-drawn pages, and makes mostly the same mistakes ([0029](../../experiments/0029-neural-rows.md)).
- **Known limitations:** Learns one project's rule for where to cut. Learns inside tables whose networks had seen the outer fold; only outlines pass through.
- **Generalization evidence:** Folds 3 and 4: linked 46.8% / 35.9%, as all folds. No other archive tried ([design](../../experiments/swedish-validation-design.md)).
- **Training and inference cost:** Ten minutes for all folds and row methods together on the owner's computer, $0. About 0.14 s per page for rows and cells, M6b not included.
- **Hardware requirements:** Any computer. No GPU.
- **Reproducibility:** Frozen code with hashes in [0025](../../experiments/0025-cells-with-annotated-rows.md#record). Twenty pages again with annotations locked away: same numbers, 0.0 pixels of difference.
- **Licensing:** Own code, Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0026](../../experiments/0026-automatic-rows.md), [extension 1.5.5](../../experiments/extension-1.5.5.md), [ADR 0021](../../adr/0021-cells-from-crossed-lines.md) . Sprint 1.5.5.
- **Model-selection decision:** **Automatic row baseline** by the owner's decision of 2026-12-24; it met frozen rule 1. R4 did not replace it.
- **Lessons learned:** Learning on the same evidence helps, unlike for columns (M4, M5). The gap that is left calls for new evidence.
