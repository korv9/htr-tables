# Experiment 0014: choosing lines instead of answers (M4)

**Label:** `exploratory`. Out of fold on 1,252 training pages, 855 printed and 397 hand-drawn. Plan: [extension 1.5.1](extension-1.5.1.md), frozen before the run. Run 2026-12-23, [Sprint 1.5.1](../sprints/tables/1.5.1-line-fusion.md).

## Short answer

1. **The gate is missed.** On printed pages M4c gets the whole structure right on 49.6%, always M2-5 on 50.2%: −0.6 points [−3.1, +1.9]. At least +3 was asked for.
2. **The lines are better.** Printed F1 is 0.920, against 0.901 for M3 (+0.018 [+0.008, +0.029]) and 0.892 for M2-5 (+0.028 [+0.015, +0.041]). There are 21% fewer line errors than with M3. At 1% tolerance F1 rises by 0.046 over M3.
3. **Better lines did not become more whole pages.** M4c corrects 58 printed pages of M3 and breaks 44. Against M2-5 it corrects 49 and breaks 54.
4. **Hand-drawn pages gain nothing** over M3: +0.003 [−0.001, +0.008].
5. No listed setting reaches M2-5's 50.2%. The best has 49.7%. **The choice of setting is not the reason.**

![Results per method](../figures/m4_results.png)

## Results

Mean per page.

| | F1 1% | **F1 2%** | F1 3% | **Structure** | Columns right | Missing | Additional |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Printed** | | | | | | | |
| M0+ | 0.713 | 0.825 | 0.838 | 8.8% | 16.5% | 2.80 | 3.69 |
| M1 | 0.717 | 0.882 | 0.906 | 45.6% | 57.4% | 2.01 | 2.39 |
| M2-5 | 0.724 | 0.892 | 0.917 | **50.2%** | **64.2%** | 1.81 | 2.31 |
| M3 | 0.750 | 0.901 | 0.922 | 47.9% | 60.8% | 1.61 | 2.08 |
| M4a, union | 0.776 | 0.895 | 0.908 | 36.0% | 44.2% | **1.08** | 3.28 |
| M4b, each line alone | 0.790 | 0.910 | 0.921 | 34.6% | 43.2% | 1.39 | 1.92 |
| **M4c, best path** | **0.796** | **0.920** | **0.932** | 49.6% | 60.7% | 1.32 | **1.60** |
| **Hand-drawn** | | | | | | | |
| M0+ | 0.683 | 0.793 | 0.812 | 11.1% | 17.6% | 2.91 | 4.77 |
| M1 | 0.366 | 0.591 | 0.651 | 0% | 12.6% | 6.04 | 9.15 |
| M2-5 | 0.364 | 0.588 | 0.651 | 0% | 12.8% | 5.98 | 9.40 |
| M3 | 0.679 | 0.792 | 0.812 | 11.1% | 17.6% | 2.91 | 4.82 |
| M4a | 0.591 | 0.685 | 0.703 | 0% | 1.0% | 2.49 | 11.60 |
| M4b | 0.688 | 0.795 | 0.813 | 11.6% | 17.4% | 2.67 | 5.47 |
| **M4c** | 0.689 | 0.795 | 0.815 | 10.6% | 15.9% | 2.85 | 4.80 |

### By how well the form is known, printed

| | Pages | F1: M2-5 / M3 / M4c | Structure: M2-5 / M3 / M4c |
|---|---:|---|---|
| Known, over 20 references | 701 | 0.927 / 0.916 / **0.940** | **57.6** / 54.2 / 56.4 |
| Rare, 1 to 20 | 42 | 0.912 / **0.920** / 0.911 | 40.5 / 40.5 / **42.9** |
| Absent | 92 | 0.643 / **0.808** / 0.793 | 0 / **5.4** / 4.3 |

On known forms M4c has the right number of columns on 5.9 points fewer pages than M2-5 [−11.3, −1.9]. Rare and absent forms have too few source groups for a judgement.

## The questions set beforehand

| Question | Result | Answer |
|---|---|---|
| **Gate:** M4c − M2-5, printed structure, at least +3 points | −0.6 [−3.1, +1.9] | **Missed** |
| M4c − M3, printed structure | +1.6 [−0.8, +4.0] | Not shown |
| M4c − M3, printed F1 | +0.018 [+0.008, +0.029] | Better |
| Safe on hand-drawn pages: lower limit above −0.02 | −0.000 | Yes |
| M4c − M4b: at least 0.005 F1, interval above 0 | Printed +0.010 [+0.001, +0.019]; structure +15.0 points [+10.9, +19.3] | On printed pages global constraints are worth it. On hand-drawn ones no difference |
| Folds 3 and 4: M4c − M2-5, printed | Structure −3.5 [−7.6, +0.9]; F1 +0.025 [+0.004, +0.051] | F1 same direction; structure worse |
| Folds 3 and 4: M4c − M3, printed | Structure −1.8 [−5.4, +2.0]; F1 +0.012 [−0.000, +0.026] | Same |

By fold, M4c − M2-5 in printed structure: +1.8, −0.6, +2.9, −1.8, −5.3 points. **The sample used for exploration lies in folds 0 to 2 and had promised +3.5.** Folds 3 and 4 show the opposite: exploration was too hopeful, and keeping two folds unseen is what revealed it.

**Second choice rule** (by structure instead of F1): 48.6% printed structure, F1 0.914. No better.

**M4 by the rule "simplest family first"** is M4b in every fold: its F1 over both materials is within 0.005 of M4c. It has far fewer whole pages right (34.6%). The protocol's criterion does not see that, which is a weakness of the criterion.

**Development split,** scored once: printed F1 0.892 and structure 52.7% for M4c, against 0.894 and 53.8% for M3. No gain there at all, not even in F1.

## Corrected and broken

![Pages corrected and broken](../figures/m4_pages.png)

| Printed, 855 pages | Against M3 | Against M2-5 |
|---|---:|---:|
| Whole pages corrected / broken | 58 / 44 | 49 / 54 |
| Line errors before → after | 3,159 → 2,497 | 3,517 → 2,497 |
| Errors removed on pages that improve | 992 on 163 pages | 1,429 on 227 pages |
| Errors introduced on pages that worsen | 330 on 113 pages | 409 on 113 pages |

Of the 54 pages where M2-5 was right and M4c is not, 28 have exactly one line missing and one too many, and 10 have one too many. The first kind often is one line drawn in another place. M4c repairs pages with many errors, which moves F1, and disturbs pages that were nearly or wholly right, which moves structure.

## Ablations

One fixed setting, one part taken away. They chose nothing. F1 / structure.

| | Printed | Hand-drawn |
|---|---|---|
| Fixed setting | 0.917 / 49.0% | 0.794 / 10.1% |
| Only M3 with its lines moved to rulings | 0.910 / 47.7% | 0.792 / 11.3% |
| No visual support | 0.912 / 48.1% | 0.786 / 9.3% |
| No votes for lines | 0.912 / 47.1% | 0.796 / 11.3% |
| **No votes for columns** | 0.667 / 5.4% | 0.323 / 0% |
| Always believe the references | 0.906 / 48.9% | 0.681 / 0.8% |
| Never believe their columns | 0.848 / 9.8% | 0.794 / 11.3% |
| Any number of tables | 0.812 / 42.9% | 0.637 / 5.3% |

- **Which lines are neighbours** carries the method. Without it, prices no longer balance either, so part of that fall is a setting out of tune.
- **About half of the gain in F1 over M3 is only drawing lines on the ruling.**
- Votes for single lines, and visual support, each add little when the other is there.

## Time and memory

120 pages, one thread, from image to answer: M3 0.25 s (median), building the candidates 0.009 s, the path 0.001 s. About 0.26 s per page if the rulings are kept from M0+; the present code reads them again, which doubles it. Peak memory of the whole process is 491 MB.

## What is left

Perfect choice among the lines of M0+ and M2-5 would give 72.6% printed structure (`oracle`, [0015](0015-line-errors.md)). M3 is 24.7 points below that, M4c 23.0. **M4c closes about 7% of the gap.**

## Interpretation

M2, M3 and M4 combine the same evidence in three ways: rulings found by filters, and annotated references. All three end at about 50% whole printed pages. This suggests that the evidence limits the result more than the rule that combines it. It does not prove it: a rule that weighs the evidence better may exist.

**M4c is not a replacement for M3.** It is worth using where the places of lines matter more than whole pages. Nothing here is ready for production.

## Limitations

- Exploratory: designed after all earlier results on these folds, 79 informal variants, many comparisons without correction.
- The number of tables and the top and bottom of each table come from M3.
- Weights were set by hand after looking at how often candidates are true on the sample.
- A page counts as wrong if one line is 2.1% off. Some of these differences come from the annotation ([0015](0015-line-errors.md)).

## Record

Frozen on 2026-12-23 before the run (SHA-256):

```
extension-1.5.1.md    04384b769dc8d797ccbfb8ddab582fe07cfaeb67b74db95384de1a689bc38231
fusion.py             9e183edf5c769b6c3dc6c196ca9dc5ae82afcf019c3ddbae95b51bb07046c2f4
fusion_study.py       b64b7c6df9724fd0d847797854b541140c5a4a62ffda9c7a811d83b924e88a33
configurations.json   2b0a23b0c78d3c236d503f444177ad5365c8c89dcbbbc4c7ec730dfa79dec992
uv.lock               7c7b8f9af1f6271eb5c596fc1401067a008570886c8ffa96008bd972211d451d
```

Neither file has changed since. The code was not committed at the time. Hardware: the owner's computer, 12 logical processors, no GPU. Grid 133 s with six processes.

**Leakage:** settings of M0+ and M1, references and the choice of M3 come from Sprint 1.5 for the same pair of folds. 20 pages were answered again from the image while annotation files could not be opened: 20 identical answers, no attempt to open one.

```
uv run python -m htr_tables.fusion_study rulings --workers 4
uv run python -m htr_tables.fusion_study grid --workers 6
uv run python -m htr_tables.fusion_study select
uv run python -m htr_tables.fusion_study isolate
uv run python -m htr_tables.fusion_study develop     # once
uv run python -m htr_tables.fusion_study timing
uv run python -m htr_tables.fusion_oracle
uv run python -m htr_tables.fusion_report
```

These need the ignored runs of Sprint 1.5. All numbers: `benchmark/results-1.5.1.json`.
