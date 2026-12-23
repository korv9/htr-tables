# Experiment 0006: do M0+ and M1 fail in different ways, and are unknown forms noticed?

**Label:** `exploratory`; the selector is `oracle`. Development data, protocol v1. Run 2026-12-23. No selection model was trained.

## Complementarity

| Share of pages | Printed | Hand-drawn | All |
|---|---:|---:|---:|
| M1 has higher F1 | 65% | 9% | 47% |
| M0+ has higher F1 | 24% | 89% | 45% |
| Equal | 11% | 2% | 8% |
| Both below 0.8 | 11% | 32% | 18% |
| Both structures right | 6% | 0% | 4% |
| Only M1 right | **39%** | 0% | 27% |
| Only M0+ right | 2% | **11%** | 5% |
| Neither right | 52% | 89% | 64% |

![Pages](../figures/m1_complementarity.png)

**Oracle selector:** somebody who knows the answer picks the better finished prediction for every page. It is an upper limit for choosing between the two, not a method.

| | M0+ | M1 | Oracle selector | Over M0+ | Over M1 |
|---|---:|---:|---:|---:|---:|
| F1 printed | 0.825 | 0.882 | 0.923 | +0.098 | +0.041 |
| F1 hand-drawn | 0.793 | 0.591 | 0.806 | +0.013 | +0.215 |
| Structure printed | 8.8% | 45.6% | 48.0% | +39.2 points | +2.3 points |
| Structure hand-drawn | 11.1% | 0.0% | 11.1% | 0 | +11.1 points |

- Choosing is worth much, because it protects hand-drawn pages from M1.
- Choosing alone adds almost no right structures on printed pages. Those need better templates, or a combination of lines within a page.

![Potential](../figures/m1_potential.png)

## What tells which method is better?

AUROC for "M1 has the higher F1"; 0.5 is chance, and below 0.5 the signal points the other way.

| Signal | All | Printed | Hand-drawn |
|---|---:|---:|---:|
| **Retrieval score** | **0.86** | **0.78** | 0.42 |
| Residual of the alignment | 0.16 | 0.24 | 0.42 |
| Share of reference boundaries matched | 0.82 | 0.74 | 0.48 |
| Same column pattern among the five best | 0.77 | 0.67 | 0.34 |
| Unexplained rulings | 0.32 | 0.37 | 0.50 |
| Matched boundaries | 0.63 | 0.55 | 0.39 |
| Likeness of the two halves | 0.34 | 0.38 | 0.24 |
| Margin between one and two tables | 0.57 | 0.57 | 0.42 |
| Mean support of M0+ lines | 0.53 | 0.54 | 0.38 |
| Different number of tables | 0.52 | 0.49 | 0.68 |
| Candidate rulings | 0.50 | 0.48 | 0.40 |
| Change of scale | 0.48 | 0.42 | 0.57 |
| Margin to the second reference | 0.43 | 0.47 | 0.55 |
| Difference in number of boundaries | 0.42 | 0.42 | 0.63 |

- **M1 wins** when the score is high, the residual is low and several near references agree.
- **M0+ wins** when the score is low, rulings are left unexplained, or the layout is hand-drawn.
- The margin to the second reference is useless: many references of the same form score alike.

"All" is partly easy because it separates printed from hand-drawn. "Printed" is the harder test.

![Score and quality](../figures/m1_score_and_quality.png)

**One threshold on the score, chosen by nobody:** use M1 above it and M0+ below. Shown for all thresholds in the results file. Picking the best row here would be tuning on the reported pages.

| Threshold | Printed F1 | Printed structure | Hand-drawn F1 | Hand-drawn pages using M1 |
|---|---:|---:|---:|---:|
| None, always M1 | 0.882 | 45.6% | 0.591 | 100% |
| 0.55 | 0.886 | 45.6% | 0.714 | 41% |
| 0.60 | 0.892 | 44.7% | 0.768 | 16% |
| 0.65 | 0.893 | 43.7% | 0.791 | 2% |
| 0.70 | 0.884 | 42.1% | 0.792 | 0% |
| Always M0+ | 0.825 | 8.8% | 0.793 | 0% |

Between 0.60 and 0.70 the result is stable: close to M1 on printed pages and to M0+ on hand-drawn ones. **This is the strongest argument for M3**, and needs nested selection before it counts as a result.

## Unknown forms

The catalogue is used only to judge afterwards.

| 835 catalogued pages | Pages | F1 of M1 | F1 of M0+ | M1 structure right | Median score |
|---|---:|---:|---:|---:|---:|
| Form in the pool | 743 | 0.913 | 0.828 | 51.6% | 0.79 |
| Form absent from the pool | 92 | **0.656** | **0.811** | **0.0%** | 0.59 |
| Same 743 pages, form taken out | 743 | 0.847 | 0.828 | 24.2% | 0.70 |

| Can a signal tell that the form is missing? | AUROC |
|---|---:|
| Low score, naturally absent forms | **0.93** |
| High residual, naturally absent forms | 0.89 |
| Low score, form taken out on purpose | **0.72** |

- Truly unfamiliar forms are recognised well.
- When a common form is removed, a related form often fits, and the score falls less. The F1 of 0.847 and 24% right structures show that the stand-in is often nearly right. Such cases are harder to notice and also less harmful.
- 0.93 rests on 92 pages from few forms, and has no interval. Treat it as promising.
- The retrieval score is **not** a probability.

## How many references does a form need?

| References of the same form in the pool | Pages | F1 of M1 | Structure right |
|---|---:|---:|---:|
| None | 92 | 0.656 | 0.0% |
| 1 to 5 | 15 | 0.895 | 26.7% |
| 6 to 20 | 27 | 0.978 | 59.3% |
| 21 to 60 | 213 | 0.917 | 47.4% |
| More than 60 | 488 | 0.908 | 53.7% |

**Observation:** the step from none to a few is large; from a few to hundreds there is no clear gain. Two groups are very small, and forms differ in difficulty.

**Hypotheses for choosing pages to annotate, not tested:**
1. A few pages of every form are worth more than many pages of common forms.
2. Pages with a low retrieval score point to forms that are missing from the references.
3. Hand-drawn volumes gain little from more references. They may need examples from the same volume, which protocol v1 forbids by design.

No saving in annotation time is claimed.
