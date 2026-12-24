# Annotation Efficiency

How many annotated cells does the reader need, and does it matter which? **Simulated** with labels that already exist: nobody's time was measured, and no saving is claimed. Record: [0042](../../docs/experiments/0042-which-cells-to-annotate.md).

**Answer:** 203 cells taken at random give about two thirds of what 4,063 give. No way of choosing beat chance.

| File | One row is |
|---|---|
| [sets.csv](sets.csv) | A training set, by way of choosing and share of the pool, judged on 1,073 Finnish cells |
| [choices-against-chance.csv](choices-against-chance.csv) | A way of choosing against random choice, in shares, with 95% interval |

`choice`: `random` (three draws), `spread` over source groups, `unsure` first, `varied` in look, `both`, or `all`. `dates_right`, `hand_drawn_right` and `ditto_marks_right` are shares; `letter_error_rate` is letters wrong per letter.

Model: `fin`, trained further as the record tells. Source: Finnish migration records, totals only. One seed. Exported by `publish annotation-efficiency` from `benchmark/annotation-v1.json`.
