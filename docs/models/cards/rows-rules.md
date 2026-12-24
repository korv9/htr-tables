# Rows by rules: R0, R1 and R2

Three steps of image processing that find the rows of a table that has already been placed.

**Evidence:** nested folds, exploratory. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** Rulings, even spacing and writing are enough to place rows.
- **Problem addressed:** M6b-P4 gives tables and columns only. Without rows there are no cells.
- **Architecture or algorithm:** The table is straightened and levelled. R0: every clear peak in horizontal ruling is a line. R1: the chain of peaks with the best sum of support, less a price for uneven spacing, by dynamic programming. R2: R1, less a price for writing that a line would cut. The line is laid 0.27 of a row below the ruling.
- **Design rationale:** The column method turned sideways, and then the two things that make rows different: they follow entries, and annotators avoid cutting writing ([audit](../../datasets/finnish-migration-cells.md)).
- **Inputs and outputs:** Image and tables of M6b-P4 in; row lines per table with a support for each out. No references, no annotations.
- **Dataset and splits:** Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; 1,243 have scored cells. No source group is on both sides. See [methodology](../evaluation-methodology.md).
- **Training procedure:** None.
- **Hyperparameters:** 12, 18 and 24 listed settings, chosen on the inner fold by row F1 at 0.75. All folds chose the same: price 0.3 (R0), 0.4 (R1), 0.1 (R2), spacing and writing 1, shift 0.27.
- **Preprocessing and postprocessing:** 6% margin above and below the table. Afterwards lines are crossed with the columns; lines that cross each other give no cell.
- **Evaluation methodology:** [Cell evaluation](../../cell-evaluation.md), frozen before the outer folds were scored: row F1, correct and linked cells, wrong variable and wrong person.
- **Quantitative results:** R2 is the best of the rules on both materials.

<!-- generated: results -->
| Rows | Idea | Row F1 at 0.50 | Row F1 at 0.75 | Correct cells | Linked cells | Status |
|---|---|---|---|---|---|---|
| [R0](rows-rules.md) | Every clear ruling is a row line | 0.776 / 0.703 | 0.553 / 0.446 | 1.4% / 8.0% | 33.4% / 24.2% | Reference |
| [R1](rows-rules.md) | Best chain of rulings with even spacing | 0.788 / 0.711 | 0.570 / 0.457 | 7.3% / 8.1% | 33.8% / 24.1% | Rejected |
| [R2](rows-rules.md) | R1, and no writing across a row line | 0.803 / 0.719 | 0.602 / 0.505 | 14.8% / 9.7% | 35.6% / 26.8% | Fallback without training data |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over source groups, 10,000 draws. No randomness in the method.
- **Baseline comparisons:** R3 has 13.6 points more correct cells than R2 [12.1, 15.2] and 10.0 more linked [8.6, 11.6].
- **Ablations:** The three are steps of one method. Even spacing alone adds little (linked 33.4% to 33.8% on printed pages); avoiding writing adds 1.8 and 2.7 points.
- **Failure analysis:** Rulings that are broken, dotted or absent. R2 may lock on to half a row off, which a test documents. Row numbers are often shifted by header lines: under R0 only 1.4% of printed cells have exactly the right number.
- **Known limitations:** Straight rows only. The shift of 0.27 is this project's annotation habit.
- **Generalization evidence:** Folds 3 and 4, unseen while designing, give R3 − R2 of the same size (+12.4). No other archive tried.
- **Training and inference cost:** No training. Rows and cells take about 0.14 s per page.
- **Hardware requirements:** Any computer. No GPU.
- **Reproducibility:** Frozen code with hashes in [0025](../../experiments/0025-cells-with-annotated-rows.md#record). Same answer without access to annotations on 20 pages, tried with R3 on the same path.
- **Licensing:** Own code, Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0026](../../experiments/0026-automatic-rows.md), [extension 1.5.5](../../experiments/extension-1.5.5.md), [ADR 0021](../../adr/0021-cells-from-crossed-lines.md) . Sprint 1.5.5.
- **Model-selection decision:** R0 is the reference and R1 rejected. **R2 is the fallback** where no annotated rows exist, by the owner's decision of 2026-12-24.
- **Lessons learned:** What works for columns does not carry over. A row is an entry, not a ruling.
