# Experiment 0016: learned values for candidate lines (M5)

**Label:** `exploratory`. Out of fold on 1,252 training pages, 855 printed and 397 hand-drawn. Plan: [extension 1.5.2](extension-1.5.2.md). Run 2026-12-23, [Sprint 1.5.2](../sprints/tables/1.5.2-neural-separators.md).

## Short answer

1. **Learning judges disputed lines far better.** Where exactly one of M0+ and M2-5 draws a line, M5 is right about it in 81% of cases on printed pages. Each of the two methods is right in 50%, and M3 in 67%.
2. **That gives better lines, but not more whole pages.** Printed F1 is 0.922, +0.021 [+0.013, +0.030] over M3 and level with M4c (0.920). Whole structure is 46.2%, below M2-5 (50.2%).
3. **This is what the evidence allows.** Rules (M4c) and learning (M5) use the same inputs and end at the same place. The next step needed new evidence, and [M6](0017-m6-pilot.md) brought it.

## Results

| | F1 2% printed | hand-drawn | Structure printed | hand-drawn |
|---|---:|---:|---:|---:|
| M2-5 | 0.892 | 0.588 | **50.2%** | 0% |
| M3 | 0.901 | 0.792 | 47.9% | 11.1% |
| M4c | 0.920 | 0.795 | 49.6% | 10.6% |
| M5, logistic regression | 0.920 | 0.795 | 43.4% | 9.3% |
| **M5, gradient boosting** (chosen in every fold) | **0.922** | **0.799** | 46.2% | 11.6% |
| M5, chosen by structure | 0.918 | 0.798 | 47.3% | 11.8% |

| Difference | F1, printed | Structure, printed, points | F1, hand-drawn |
|---|---|---|---|
| M5 − M3 | +0.021 [+0.013, +0.030] | −1.8 [−5.4, +1.5] | +0.007 [+0.002, +0.012] |
| M5 − M4c | +0.003 [−0.002, +0.007] | **−3.4 [−6.1, −1.0]** | +0.004 [−0.000, +0.008] |
| Boosting − logistic | +0.002 [+0.001, +0.004] | +2.8 [+0.9, +4.9] | +0.004 [0.000, +0.008] |

## Disputed candidates

Candidates inside a true table that exactly one of M0+ and M2-5 has.

| Right about the line | Printed (3,696) | Hand-drawn (5,347) |
|---|---:|---:|
| Always believe M0+ | 50.3% | 81.6% |
| Always believe M2-5 | 49.7% | 18.4% |
| The choice of M3 | 67.4% | 81.0% |
| **M5** | **81.4%** | **87.4%** |
| M5 − M3, points | +14.0 [+7.8, +21.4] | +6.4 [+4.2, +8.8] |
| AUROC of M5 | 0.894 | 0.940 |

47% of the disputed printed candidates are real lines. That is the 47% named in the brief.

**Why does this not give whole pages?** A page has about 20 lines, and all must be right. M5 also values each line for itself; the votes for columns, which carried M4c, count less in the settings it chose (weight 1, the lowest on offer).

## Method

Input: 18 numbers per candidate (`learned.py`): the twelve of [0015](0015-line-errors.md), the retrieval score, votes for sides and two products. None uses the annotation of the page. Labels: a candidate is true if it is the nearest one to a true line, within 2%. Every page weighs the same. For outer fold *k*, models that choose settings are trained without *k* and without the inner fold they are judged on; the final model on all four others. The path search is that of M4c. 32 settings; nested as in 1.5.1.

**LightGBM and CatBoost were not used.** scikit-learn has the same kind of model without a new dependency, and no input is a category. Boosting beats logistic regression by 0.002 F1, so the kind of trees is not what limits M5.

**Cost:** under four minutes for everything on the owner's computer. $0.

## Record

| | |
|---|---|
| Frozen | Extension `adc5fca2…`, `learned.py` `961fb527…`, `learned_study.py` `259ad429…`, `fusion.py` `e3d6fe14…` (SHA-256, first 8 digits) |
| Order | The runs were made before the extension was hashed, with the settings already listed. Their results on outer folds were first read after it |
| Reproduce | `python -m htr_tables.learned_study graphs`, `values`, `grid`, `select`; then `neural_report` |
| Numbers | `benchmark/results-1.5.2.json`, "M5, all folds" |
| Change in shared code | `fusion.py` got learned values as an option. Off by default; the tests of M4 pass unchanged |

## Limits

The folds have shaped M0+ to M4, whose outputs are inputs here. The candidates are the same as in M4, so lines without a candidate stay lost.
