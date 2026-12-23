# Experiment 0003: what does an imperfect outline cost a copied layout?

**Label:** `oracle` and `exploratory`. Development data, protocol v1. Run 2026-12-23. Joint search is also `post-hoc`.

| Field | Value |
|---|---|
| Question | Does the gate for Sprint 1.3 hold: at most 0.05 F1 lost on printed pages with automatic instead of true outlines? |
| Method | For every table, take the most similar annotated table and place its columns in the outline. One neighbour, no checks, no fallback. **A measuring tool, not M1** |
| Similarity | Cosine between profiles of vertical ruling across the outline, 200 bins |
| Alignment | Each side may move up to 6% of table width, 81 positions |
| Pool | Training pages of the four other folds; same pool in every row. References checked after the run |
| Isolation | True outlines are handed out only by `oracle_study.py`. A test fails if any module imports it |
| Parameters | Set once, not tuned |
| Numbers | `benchmark/results-1.2.json` |

## Result: the gate is missed

Boundary F1 at 2%, out of fold. Rows with a true outline are oracle results and are not available in practice.

| Copied nearest layout | Printed, automatic | Printed, true outline | Loss, 95% interval |
|---|---:|---:|---:|
| Plain | 0.590 | 0.901 | **0.311** [0.278, 0.343] |
| With alignment | 0.599 | 0.899 | **0.300** [0.268, 0.330] |
| Joint search, post-hoc | 0.749 | 0.892 | **0.142** [0.117, 0.171] |

| Copied nearest layout | Hand-drawn, automatic | Hand-drawn, true outline | Loss, 95% interval |
|---|---:|---:|---:|
| Plain | 0.470 | 0.616 | 0.145 [0.125, 0.165] |
| With alignment | 0.464 | 0.593 | 0.129 [0.108, 0.150] |
| Joint search, post-hoc | 0.410 | 0.486 | 0.076 [0.056, 0.096] |

The target of 0.05 lies outside every interval. With alignment, 48% of printed pages lose 0.3 or more and 23% are within 0.05.

For comparison, M0+ lines score 0.825 with automatic and 0.945 with true outlines on printed pages, and 0.793 and 0.901 on hand-drawn ones.

![Loss](../figures/outline_loss.png)

## Where the loss comes from

Printed pages, with alignment, compared with 0.599 when all is automatic:

| Only this uses the truth | F1 change |
|---|---:|
| Choosing the reference | +0.083 [0.067, 0.100] |
| Placing the columns | +0.100 [0.081, 0.118] |
| Both | +0.300 [0.268, 0.330] |

Each alone gives less than a third: a right reference in a wrong frame does not fit, nor does a wrong reference in a right one.

References seen through automatic outlines, instead of annotated ones, gain **+0.095** [0.077, 0.113]. Query and reference then have the same margins and the errors partly cancel. On hand-drawn pages it costs 0.023.

**Observation:** the mean loss of the aligned copy is 0.26 on printed pages where the number of tables is right, and 0.60 where it is wrong.

**Interpretation:** 41% of left and 31% of right outer sides are more than 1% of the image too wide. A margin of 4% of the image is about 9% of one table on an opening, which is outside the 6% that alignment may correct, and the reference is chosen before alignment.

**Test of that interpretation, decided after seeing the loss:** choose the reference and the frame together, and let each side move in by up to 20%.

- F1 rises from 0.599 to 0.749, and the loss halves.
- With the right number of tables the loss is 0.084 [0.063, 0.106]; with the wrong number it is 0.54. **What remains is mostly the number of tables.**
- It does worse on hand-drawn pages (0.410 against 0.464), where more freedom finds more wrong matches.

![Outline error against F1](../figures/outline_error_and_f1.png)

## What this says about retrieval

| Printed pages, all automatic | Boundary F1 | Column counts right | Whole structure right |
|---|---:|---:|---:|
| M0+ | **0.825** | 16.5% | 8.8% |
| Joint search, post-hoc | 0.749 | **40.7%** | **22.6%** |

One copied layout has lower F1 than M0+ (−0.075 [−0.102, −0.050]) but the right structure more often (+0.138 [0.099, 0.182]). The two fail in different ways, which is what M3 needs. On hand-drawn pages the copy is worse on both (F1 −0.383; structure −0.111).

**Hypotheses for Sprint 1.3, not tested:**
1. Retrieving a whole opening, and not single tables, takes the number of tables from the reference and removes most of the remaining loss.
2. M0+ lines used to place the frame are better than the profile alone.

## Limitations

- The joint search was added after the gate failed. Its search range follows from the errors seen on the same pages. It needs a proper evaluation as part of M1.
- One neighbour and one similarity. The random and most-frequent controls belong to Sprint 1.3 and were not run.
- The effect of the outline is measured through these methods; another could be more or less sensitive.
