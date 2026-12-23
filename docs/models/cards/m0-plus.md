# M0+: slanted lines with rules

The baseline: what can be read from the image alone with classical methods and no learning.

**Evidence:** nested folds on training data, exploratory. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** Columns can be recovered from the image alone, on a processor.
- **Problem addressed:** M0 confuses paper edges and joined tables with columns.
- **Architecture or algorithm:** Black-hat rulings, slanted line search over **32 horizontal bands** and 41 slopes, least-squares fit, rejection rules, one cut near the middle where the halves agree.
- **Design rationale:** Broken pieces of one ruling add up when support is counted along a slanted line.
- **Inputs and outputs:** A page image in; one or two tables out, with a reason for every rejected line.
- **Dataset and splits:** Finnish migration records, 1,252 training pages (855 printed, 397 hand-drawn) in five folds; no source group is on both sides. See [methodology](../evaluation-methodology.md).
- **Training procedure:** None.
- **Hyperparameters:** 48 listed, plus about 90 informal variants. Chosen: no guided search (four folds), no relative support (one).
- **Preprocessing and postprocessing:** Shrunk to 1,200 pixels wide; rules for margins, twins and open columns afterwards.
- **Evaluation methodology:** Protocol v1: boundary F1 at 2% of the table width and whole pages right, printed and hand-drawn apart. Settings chosen inside the other folds.
- **Quantitative results:** A large step over M0. Lines are mostly right, pages seldom.

<!-- generated: results -->
Five outer folds of the training split, 855 printed and 397 hand-drawn pages. Printed / hand-drawn.

| | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Number of tables |
|---|---|---|---|---|---|
| M0+ | 0.713 / 0.682 | 0.825 / 0.793 | 0.838 / 0.812 | 8.8% / 11.1% | 87.0% / 90.2% |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from a paired bootstrap over source groups, 10,000 draws. No randomness in the method.
- **Baseline comparisons:** M0+ − M0: F1 +0.354 [0.326, 0.383] printed, +0.289 [0.258, 0.319] hand-drawn.
- **Ablations:** Slant matters most (−0.084 / −0.092 without it), then the choice between one and two tables and joining broken lines. Several rules do nothing.
- **Failure analysis:** Header inside the table 97% (printed), double lines 56%, extra outer border 54%, missing inner column 30%.
- **Known limitations:** At most two tables; near-vertical straight lines.
- **Generalization evidence:** Folds 3 and 4, not scored while designing: 0.849 / 0.795. Official development split, scored once: 0.861 / 0.789.
- **Training and inference cost:** Training none; 0.063 s per page.
- **Hardware requirements:** Any processor. No GPU.
- **Reproducibility:** Reproduced from a clean clone of `8262ea1`, identical.
- **Licensing:** Own code, Apache-2.0. Images may not be redistributed; annotations CC BY.
- **Experiment and commit references:** [0002](../../experiments/0002-m0-plus.md), Sprint 1.2, `8262ea1`.
- **Model-selection decision:** Kept as **baseline** and as the fallback of M3.
- **Lessons learned:** F1 and whole pages are different goals: half of the printed pages had F1 of 0.9 and still a wrong line.
