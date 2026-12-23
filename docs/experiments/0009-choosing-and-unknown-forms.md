# Experiment 0009: how much can a choice between methods give, and are unknown forms noticed?

**Label:** `exploratory`; the selectors are `oracle`. Development data, protocol v1. Run 2026-12-23. No selection model was trained and no threshold was chosen. Extends [0006](0006-complementarity.md) with M2.

## Oracle selectors

Somebody who knows the answer picks the best finished prediction for every page. **Upper limits, not methods.**

| | Best fixed method | M0+ or M1 | M0+ or M2 | All three | Gain of all three over the best fixed |
|---|---:|---:|---:|---:|---:|
| F1 printed | 0.890 (M2) | 0.923 | 0.926 | 0.928 | +0.037 [0.023, 0.053] |
| F1 hand-drawn | 0.793 (M0+) | 0.806 | 0.806 | 0.807 | +0.014 [0.009, 0.019] |
| F1 all pages | 0.815 (M0+) | 0.886 | 0.888 | 0.889 | +0.075 |
| Structure printed | 48.8% (M2) | 48.0% | 51.2% | 51.8% | +3.0 points |
| Structure hand-drawn | 11.1% (M0+) | 11.1% | 11.1% | 11.1% | 0 |
| Structure all pages | 33.3% (M2) | 36.3% | 38.5% | 38.9% | +5.6 points |

![Potential](../figures/m2_potential.png)

- **M0+ and M2 are enough.** Adding M1 as a third choice gives at most 0.001 F1.
- Most of the value is in sending hand-drawn pages to M0+. "Best fixed per material" is not available to a method, because the material is not given to it.
- **Choosing by F1 also gives the most right structures.** The two aims did not conflict on any page for the oracle.
- The interval of the gain measures uncertainty between volumes. An oracle maximum is also raised by chance differences between methods, so the reachable gain is smaller.

| Share of pages | Printed | Hand-drawn |
|---|---:|---:|
| M0+ has strictly the highest F1 | 22% | 89% |
| M2 strictly, over both | 6% | 1% |
| M1 strictly, over both | 2% | 1% |
| All three below 0.8 | 11% | 32% |
| No structure right | 48% | 89% |
| M2 below 0.8, M0+ not | 10% | 58% |
| M0+ below 0.8, M2 not | 17% | 1% |
| M1 and M2 both below 0.8 | 21% | 90% |
| Exactly one of M1 and M2 below 0.8 | 3% | 2% |
| M0+ and M2 differ by at most 0.02 in F1 | 12% | 4% |
| M0+ and M2 differ by more than 0.1 | 46% | 86% |
| – share of the summed difference that lies there | 83% | 97% |

**Shared failures:** M1 and M2 fail together, since M2 votes among M1's references. **Complementary failures:** M0+ and M2 fail for different reasons, faint or extra lines against missing references.

## Signals

AUROC for "M2 has higher F1 than M0+". Below 0.5 the signal points the other way. "All" partly measures printed against hand-drawn; the two other columns are the harder tests. The last column asks another question: is M2's structure right on a printed page?

| Signal | All | Printed | Hand-drawn | Structure of M2 right, printed |
|---|---:|---:|---:|---:|
| **Mean score of the five nearest** | **0.87** | **0.79** | 0.39 | **0.78** |
| Score of the second | 0.87 | 0.79 | 0.40 | 0.78 |
| Score of the first | 0.87 | 0.79 | 0.43 | 0.78 |
| Residual of the alignment | 0.16 | 0.24 | 0.41 | 0.29 |
| Share of reference boundaries matched | 0.83 | 0.75 | 0.47 | 0.69 |
| Share of equal votes | 0.77 | 0.66 | 0.32 | 0.70 |
| Entropy of the vote | 0.22 | 0.34 | 0.65 | 0.30 |
| Agreement in geometry, M0+ and M2 | 0.74 | 0.69 | 0.19 | 0.76 |
| Agreement in geometry, M0+ and M1 | 0.72 | 0.67 | 0.20 | 0.75 |
| Unexplained rulings | 0.32 | 0.38 | 0.51 | 0.34 |
| Likeness of the two halves | 0.32 | 0.33 | 0.24 | 0.52 |
| Image proportions, width, contrast | 0.62 to 0.64 | 0.44 to 0.53 | 0.48 to 0.52 | 0.44 to 0.51 |
| Spread of the five scores | 0.38 | 0.44 | 0.58 | 0.46 |
| Margin to the second reference | 0.42 | 0.45 | 0.55 | 0.50 |
| Slant | 0.55 | 0.49 | 0.57 | 0.48 |

- **The scores of the references carry most of the information,** and the first, second and mean score say nearly the same.
- Agreement in the vote adds a second view: it tells whether M2's structure is right.
- Image measures only tell the two materials apart. Within one material they are close to chance, so they are likely to be shortcuts for scanner or volume.
- Within hand-drawn pages M2 wins on too few pages (about one in ten) for firm conclusions.
- Nothing tells well when M2 beats M1 (at most 0.69 on printed pages).

## Unknown forms

The catalogue judges afterwards. 835 catalogued printed pages: 92 whose form is absent from their pool (**23 forms, 17 source groups**), 743 whose form is present (14 forms). Intervals resample whole forms.

| Low mean score of the five as an alarm | Naturally absent form | Form taken out on purpose |
|---|---:|---:|
| Positive / negative pages | 92 / 743 | 743 / 743 (same pages) |
| AUROC | **0.93** [0.90, 0.96] | **0.77** [0.67, 0.86] |
| PR AUC (chance) | 0.53 (0.11) | 0.72 (0.50) |
| False alarms at 80% recall | 10% | 38% |
| False alarms at 90% recall | 12% | 50% |
| False alarms at 95% recall | 14% | 61% |

| AUROC of other signals | Naturally absent | Taken out |
|---|---:|---:|
| Score of the first reference | 0.93 [0.90, 0.96] | 0.72 [0.63, 0.83] |
| Residual | 0.89 [0.85, 0.93] | 0.74 [0.64, 0.84] |
| Entropy of the vote | 0.80 [0.70, 0.90] | 0.72 [0.50, 0.89] |
| M0+ and M1 disagree | 0.79 [0.72, 0.86] | not run |
| Unexplained rulings | 0.68 [0.61, 0.76] | 0.59 [0.54, 0.68] |
| Small margin to the second | 0.47 [0.39, 0.55] | 0.39 [0.34, 0.45] |

![Curves](../figures/m2_unknown_forms.png)

**Read the precision, not only the AUROC.** At 90% recall about half of the flagged pages have a known form, although absent forms are 11% of the pages. 27 of the 92 pages come from two forms.

| Kind of page | Pages | Score of the first, quartiles | Vote entropy, mean | F1: M0+ / M2 |
|---|---:|---|---:|---:|
| Known form, annotated as usual | 413 | 0.75, 0.81, 0.84 | 0.21 | 0.853 / 0.959 |
| Known form, scale changed by over 10% | 117 | 0.70, 0.78, 0.83 | 0.29 | 0.812 / 0.900 |
| Known form, annotated otherwise or damaged | 213 | 0.69, 0.75, 0.81 | 0.36 | 0.788 / 0.864 |
| Form taken out, related forms remain | 743 | 0.60, 0.71, 0.78 | 0.53 | – |
| **Form absent** | 92 | **0.55, 0.59, 0.62** | 0.61 | **0.811 / 0.656** |

- **Entirely unfamiliar forms stand apart.** Their upper quartile lies below the lower quartile of every known kind.
- **Related but unseen forms do not.** They overlap with known forms of unusual size or annotation. The cost is smaller too, since a relative often nearly fits ([0006](0006-complementarity.md#unknown-forms)).
- Unusual geometry, deviating annotation and damage cannot be told apart by the score. They were separated here with the catalogue and the truth.
- "Taken out" is a simulation: a whole form is removed from every pool.

**No threshold is proposed and no use in production is claimed.** 17 source groups are too few for that. For M3 the useful question is different and easier: is M2 likely to be worse than M0+?

## Limitations

- Development data, used before. Signals were judged one at a time, on out-of-fold output. A trained router needs the nested scheme in the [M3 proposal](m3-proposal.md).
- An AUROC near 0.79 on printed pages leaves many wrong choices. How many pages matter is shown by the rows on the gap above.
