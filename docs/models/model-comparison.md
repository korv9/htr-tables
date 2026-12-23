# Model comparison

The tables are written by `python -m htr_tables.model_docs write` from `benchmark/results-*.json`. All methods, same pages: five outer folds of the training split. Every cell is printed / hand-drawn. Averages over both are not shown, since they hide opposite effects.

**Label:** nested cross-validation, `exploratory`. Not held-out results. How strong each kind of evidence is: [methodology](evaluation-methodology.md#kinds-of-evidence).

## Scores

<!-- generated: methods -->
| Method | F1 at 0.5% | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Column counts | Number of tables |
|---|---|---|---|---|---|---|---|
| [M0](cards/m0.md) | – / – | 0.393 / 0.396 | 0.470 / 0.504 | 0.490 / 0.539 | 0.0% / 1.3% | 0.7% / 3.0% | 29.5% / 33.8% |
| [M0+](cards/m0-plus.md) | 0.425 / 0.373 | 0.713 / 0.682 | 0.825 / 0.793 | 0.838 / 0.812 | 8.8% / 11.1% | 16.5% / 17.6% | 87.0% / 90.2% |
| [M1](cards/m1.md) | 0.404 / 0.151 | 0.717 / 0.366 | 0.882 / 0.591 | 0.906 / 0.651 | 45.6% / 0.0% | 57.4% / 12.6% | 92.6% / 91.2% |
| [M2](cards/m2.md) | 0.408 / 0.151 | 0.723 / 0.370 | 0.890 / 0.594 | 0.915 / 0.656 | 48.8% / 0.0% | 62.3% / 12.3% | 95.0% / 92.7% |
| [M2-5](cards/m2.md) | 0.409 / 0.148 | 0.724 / 0.364 | 0.892 / 0.588 | 0.917 / 0.651 | 50.2% / 0.0% | 64.2% / 12.8% | 95.3% / 92.2% |
| [M3](cards/m3.md) | 0.428 / 0.372 | 0.750 / 0.679 | 0.901 / 0.792 | 0.921 / 0.812 | 47.9% / 11.1% | 60.8% / 17.6% | 94.2% / 90.9% |
| [M4a](cards/m4.md) | 0.464 / 0.326 | 0.776 / 0.591 | 0.895 / 0.685 | 0.907 / 0.703 | 36.0% / 0.0% | 44.2% / 1.0% | 94.2% / 90.9% |
| [M4b](cards/m4.md) | 0.472 / 0.382 | 0.790 / 0.688 | 0.910 / 0.794 | 0.921 / 0.813 | 34.6% / 11.6% | 43.2% / 17.4% | 94.2% / 90.9% |
| [M4c](cards/m4.md) | 0.476 / 0.382 | 0.796 / 0.689 | 0.920 / 0.795 | 0.932 / 0.815 | 49.6% / 10.6% | 60.7% / 15.9% | 94.4% / 90.9% |
| [M5](cards/m5.md) | 0.478 / 0.384 | 0.800 / 0.693 | 0.922 / 0.799 | 0.933 / 0.818 | 46.2% / 11.6% | 55.3% / 16.1% | 94.2% / 90.9% |
| [M6b](cards/m6b.md) | 0.517 / 0.440 | 0.843 / 0.787 | 0.941 / 0.882 | 0.946 / 0.894 | 59.5% / 37.8% | 68.4% / 47.1% | 91.9% / 84.6% |
| [M6b-P1](cards/m6b-p1.md) | 0.504 / 0.444 | 0.815 / 0.796 | 0.911 / 0.893 | 0.917 / 0.906 | 55.9% / 39.6% | 64.1% / 49.4% | 85.9% / 89.2% |
| [M6b-P2](cards/m6b-p2.md) | 0.523 / 0.449 | 0.854 / 0.805 | 0.956 / 0.904 | 0.962 / 0.917 | 61.8% / 39.0% | 71.1% / 49.1% | 95.1% / 90.7% |
| [M6b-P3](cards/m6b-p3.md) | 0.527 / 0.457 | 0.860 / 0.819 | 0.963 / 0.918 | 0.969 / 0.931 | 62.6% / 39.6% | 71.8% / 49.4% | 96.5% / 94.0% |
| [M6b-P4](cards/m6b-p4.md) | 0.524 / 0.460 | 0.857 / 0.824 | 0.960 / 0.925 | 0.966 / 0.938 | 62.2% / 40.3% | 71.5% / 50.4% | 96.0% / 95.2% |
| [M6b-bands](cards/m6b-bands.md) | 0.515 / 0.439 | 0.841 / 0.784 | 0.941 / 0.883 | 0.947 / 0.894 | 59.5% / 37.5% | 68.4% / 47.1% | 91.9% / 84.6% |
<!-- end -->

M0 was scored before F1 at 0.5% was in use. F1 at 0.5% comes from the distances of pairs matched at 3%.

![F1 and whole pages](../figures/models_f1_structure.png)

Lines and whole pages do not follow each other. M4c and M5 have better lines than M2-5 on printed pages and fewer whole pages.

## Kinds of errors

<!-- generated: errors -->
| Method | Table overlap | Missing lines per page | Extra lines per page | Pages with tables merged | Pages with tables split |
|---|---|---|---|---|---|
| M0 | 0.292 / 0.470 | 8.720 / 7.776 | 13.971 / 9.013 | – / – | – / – |
| M0+ | 0.759 / 0.846 | 2.796 / 2.907 | 3.685 / 4.768 | 5.4% / 6.8% | 7.6% / 3.0% |
| M1 | 0.886 / 0.806 | 2.014 / 6.040 | 2.389 / 9.154 | 3.3% / 3.3% | 4.1% / 5.5% |
| M2 | 0.898 / 0.814 | 1.854 / 5.965 | 2.308 / 9.073 | 2.3% / 2.0% | 2.7% / 5.3% |
| M2-5 | 0.901 / 0.810 | 1.807 / 5.980 | 2.306 / 9.396 | 2.1% / 2.3% | 2.6% / 5.5% |
| M3 | 0.894 / 0.853 | 1.613 / 2.907 | 2.082 / 4.824 | 2.6% / 5.8% | 3.3% / 3.3% |
| M4a | 0.895 / 0.853 | 1.078 / 2.489 | 3.276 / 11.597 | 2.6% / 5.8% | 3.3% / 3.3% |
| M4b | 0.895 / 0.853 | 1.386 / 2.667 | 1.921 / 5.468 | 2.6% / 5.8% | 3.3% / 3.3% |
| M4c | 0.894 / 0.851 | 1.316 / 2.854 | 1.605 / 4.803 | 2.9% / 5.8% | 2.7% / 3.3% |
| M5 | 0.892 / 0.845 | 1.295 / 2.844 | 1.458 / 4.343 | 2.6% / 5.8% | 3.3% / 3.3% |
| M6b | 0.912 / 0.855 | 0.966 / 1.904 | 1.127 / 1.826 | 5.9% / 12.6% | 2.2% / 2.8% |
| M6b-P1 | 0.863 / 0.880 | 1.643 / 1.567 | 1.812 / 1.496 | 13.2% / 10.1% | 0.9% / 0.8% |
| M6b-P2 | 0.936 / 0.895 | 0.709 / 1.461 | 0.837 / 1.383 | 2.5% / 7.0% | 2.5% / 2.3% |
| M6b-P3 | 0.945 / 0.915 | 0.587 / 1.257 | 0.724 / 1.229 | 1.6% / 3.3% | 1.9% / 2.8% |
| M6b-P4 | 0.943 / 0.923 | 0.626 / 1.131 | 0.765 / 1.093 | 1.6% / 2.3% | 2.3% / 2.5% |
| M6b-bands | 0.912 / 0.855 | 0.958 / 1.892 | 1.119 / 1.814 | 5.9% / 12.6% | 2.2% / 2.8% |
<!-- end -->

![Merged and split](../figures/m6_division_counts.png)

## Differences with intervals

Only differences that decided something. Averaged over printed and hand-drawn unless said.

| Comparison | F1 | Whole pages, points | Record |
|---|---|---|---|
| M0+ − M0, printed | +0.354 [0.326, 0.383] | +8.8 [6.4, 11.6] | [0002](../experiments/0002-m0-plus.md) |
| M3 − M0+, printed (protocol v1) | +0.077 [0.062, 0.092] | +39.2 [33.1, 45.7] | [0010](../experiments/0010-m3-router.md) |
| M4c − M2-5, printed | +0.028 | −0.6 [−3.1, +1.9] | [0014](../experiments/0014-m4-fusion.md) |
| M5 − M3, printed | +0.021 [0.013, 0.030] | −1.8 [−5.4, +1.5] | [0016](../experiments/0016-m5-learned-lines.md) |
| M6b − M3, four new folds | +0.064 [0.046, 0.080] | +18.5 [14.4, 22.4] | [0018](../experiments/0018-m6-five-folds.md) |
| M6b-P2 − M6b | +0.018 [0.012, 0.026] | +1.7 [0.8, 2.8] | [0021](../experiments/0021-table-division.md) |
| M6b-P4 − M6b | +0.031 [0.022, 0.040] | +2.6 [1.4, 3.9] | 0021 |
| M6b-bands − M6b | +0.001 [0.000, 0.001] | −0.1 [−0.6, +0.3] | [0023](../experiments/0023-bands.md) |

## Cost

<!-- generated: costs -->
| Method | Training | Seconds per page | Cores | Per 1,000 pages, estimated | Time from |
|---|---|---:|---:|---:|---|
| M0 | None | 0.046 | 1 | $0.001 | 0002 |
| M0+ | None | 0.063 | 1 | $0.002 | 0010 |
| M1 | None | 0.182 | 1 | $0.004 | 0004 |
| M2 | None | not measured | – | not measured | – |
| M2-5 | None | 0.171 | 1 | $0.004 | 0010 |
| M3 | Under 1 s | 0.237 | 1 | $0.006 | 0010 |
| M4a | None | not measured | – | not measured | – |
| M4b | None | not measured | – | not measured | – |
| M4c | None | 0.26 | 1 | $0.006 | 0014 |
| M5 | Under 4 min, processor | not measured | – | not measured | – |
| M6a | About $0.35 per network | not measured | – | not measured | – |
| M6b | $0.32 per network | 1.6 | 2 | $0.079 | 0017 |
| M6b-P1 | None | 1.6 | 2 | $0.079 | 0021 |
| M6b-P2 | None | 1.6 | 2 | $0.079 | 0021 |
| M6b-P3 | None | 1.77 | 2 | $0.087 | 0021 |
| M6b-P4 | Under 1 s, processor | 1.77 | 2 | $0.087 | 0021 |
| M6b-bands | None | 1.63 | 2 | $0.080 | 0023 |
<!-- end -->

Seconds were measured on the owner's computer in different sprints, at times with other work running, so small differences mean nothing. The time of the M6b variants is the sum of parts measured apart. Dollars are an **estimate**, not a bill: seconds × cores × the price of a rented core with 1 GiB × 1.6, the overhead measured in [0013](../experiments/0013-modal-backend.md).

![Cost](../figures/models_cost.png)
