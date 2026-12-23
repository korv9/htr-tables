# Exploratory Extension 1.5.1

**Status:** written and hashed on 2026-12-23, before any setting of M4 was scored on folds 3 and 4, and before the nested run. Hashes: [0014](0014-m4-fusion.md#record).

Not part of protocol v1, which is unchanged, and neither is [extension 1.5](extension-1.5.md). Everything here was decided after the results of Sprint 1.5 were known. Nothing is confirmatory. The test split stays sealed.

## Question

Does choosing single column lines give more pages with the whole structure right than choosing one whole answer?

**Hypothesis:** M4c has more whole structures right than always M2-5 on printed pages, without losing F1 on hand-drawn ones.

## What was known when this was written

- The ceilings of [0012](0012-boundary-oracle.md), from the annotations of all five folds.
- **79 informal variants**, scored on 251 pages of folds 0 to 2 (every third page) with the settings and references of Sprint 1.5. Log: ignored `runs/1.5.1/exploration.jsonl`. The limit was 100.
- On that sample: M2-5 48.0% printed structure, M3 43.9%, the best M4c variants 50% to 52%; F1 printed 0.888, 0.886 and about 0.91.
- On the same sample, how often a candidate is a true line for each level of ruling and votes. The weights below were chosen by looking at that table.

Folds 3 and 4 have not been scored for M4. They have been used for every earlier method.

## Method

**Candidates:** rulings listed by M0+ with support of at least 0.4, the lines of M0+, and those of up to ten references placed on the page as in M1. Lines closer than `join` become one, drawn at the ruling if there is one.

| | How it chooses |
|---|---|
| M4a | All lines of M0+ and M2-5 between the sides of a chosen answer, doubled lines joined |
| M4b | Every candidate by itself: ruling + votes − price above 0, between the sides of a chosen answer |
| **M4c** | The path worth most from left to right. Lines are worth ruling + votes − price. A column is worth the share of voters for whom its two lines are neighbours. The references count fully above one mean score and M0+ alone below another. The number of tables comes from M3 or M2-5. Exact, by dynamic programming |

M3 is the fallback: when no path exists or the gain is below `margin`.

**48 settings**: 4 of M4a, 8 of M4b, 36 of M4c. The list is `configurations()` in `fusion_study.py`.

## Choice

As in protocol 5.1 and 5.2: for outer fold *k*, the setting with the best average of printed and hand-drawn F1 at 2% on the four other folds. For a page of fold *j*, the settings of M0+ and M1, the references and the choice of M3 are those of Sprint 1.5 for the pair (*j*, *k*). None of them has met fold *k*.

- **M4c** is the best setting within its family. It is the method that is judged.
- M4a and M4b are chosen in the same way, to compare.
- **M4** is the best of the simplest family; a richer family needs 0.005 more.
- **Second choice rule,** reported beside: the same with whole structure instead of F1.

Remaining exposure inside the training folds: the choice of router for fold *k* was made with all four inner folds, as in Sprint 1.5.

## Judgement

| Question | Comparison | Rule |
|---|---|---|
| **Gate**, set in the roadmap before this sprint | M4c minus M2-5, printed, whole structure | At least +3 points, interval above 0 |
| Better than M3? | M4c minus M3, printed: structure, and F1 at 2% | Interval |
| Safe on hand-drawn pages | M4c minus M3, hand-drawn, F1 | Lower one-sided 95% limit above −0.02 |
| Are global constraints worth it? | M4c minus M4b, all pages, F1 and structure | At least 0.005 F1, interval above 0 |
| Unexplored folds | The first two on folds 3 and 4 alone | Same direction |

Intervals resample source groups. Every row is exploratory, without correction for their number.

Reported in any case: F1 at 1%, 2% and 3%; column counts; missing and additional lines; pages corrected and broken, against M3 and M2-5; results by known, rare and absent form; what is left up to the ceiling; time and memory. Ablations are listed in `ablations()` and choose nothing.

## Analysis of errors

Seven questions of the brief, in `fusion_oracle.py`, which nothing may import. Run on all training pages **after** the settings were frozen. It uses annotations and is `oracle` or `post-hoc`.

## Development split

Scored once with M4c, after everything else. No change follows.
