# Where M3 stands after Sprint 1.5

Input for planning. Details: [0010](0010-m3-router.md), [0011](0011-quality-and-unknown-forms.md), [0012](0012-boundary-oracle.md). Development data, out of fold, 1,252 pages. The test split is unopened. The counts of errors are `post-hoc`, from stored answers (`scripts/m3_errors.py`, `benchmark/m3-errors.json`); no method was run for them.

## Performance

| | M0+ | M2-5 | **M3** | Best choice per page (`oracle`) |
|---|---:|---:|---:|---:|
| F1 all | 0.815 | 0.796 | **0.867** | 0.889 |
| F1 printed | 0.825 | 0.892 | **0.901** | 0.928 |
| F1 hand-drawn | 0.793 | 0.588 | **0.792** | 0.804 |
| Whole structure, all | 9.5% | 34.3% | **36.3%** | 39.6% |
| Whole structure, printed | 8.8% | 50.2% | **47.9%** | 52.9% |
| Whole structure, hand-drawn | 11.1% | 0% | **11.1%** | 11.1% |

## What is wrong on a page

The first fault that applies, from top to bottom.

| Pages | All 1,252 | Printed 855 | – known form 701 | – absent form 92 | Hand-drawn 397 |
|---|---:|---:|---:|---:|---:|
| Whole structure right | 454 (36%) | 410 (48%) | 380 (54%) | 5 (5%) | 44 (11%) |
| Wrong number of tables | 86 (7%) | 50 (6%) | 40 (6%) | 6 (7%) | 36 (9%) |
| Outline of a table off | 13 (1%) | 1 (0%) | 0 | 0 | 12 (3%) |
| **Wrong number of columns** | **563 (45%)** | **284 (33%)** | **189 (27%)** | **72 (78%)** | **279 (70%)** |
| Counts right, a line in the wrong place | 136 (11%) | 110 (13%) | 92 (13%) | 9 (10%) | 26 (7%) |
| *F1 below 0.5* | 94 | 41 | 28 | 9 | 53 |

On **166 of the 445 wrong printed pages** the number of tables is right and only one or two line errors remain. A line in the wrong place counts as two: one missing and one additional.

## What is wrong with the lines

| Share of all line errors | Printed | Hand-drawn |
|---|---:|---:|
| Additional line | 36% | 52% |
| Missing line | 33% | 31% |
| Displaced, 2% to 5% of the width off | 18% | 10% |
| In a table without a partner | 11% | 6% |
| Duplicate | 1% | 1% |

## Limits

- M3 chooses between two whole answers. It cannot repair either, and it hardly notices when M0+ has failed.
- On known printed forms always M2-5 is better: F1 by 0.011 and structure by 3.4 points.
- Absent forms and hand-drawn pages rest on M0+, which knows only visible lines.
- Annotations of one form differ on 29% of the printed pages. Part of the error may be impossible to learn away.
- One collection, a few dominant forms. No independent confirmation.

## What this means for learning on images

Suggestions, not decisions. Nothing is approved or built.

| Finding | Suggests |
|---|---|
| Two thirds of the line errors are lines too many or too few | A model that judges **every candidate line**, or marks separators in the image, before anything that improves search |
| Hand-drawn pages: 11% of the lines are in neither answer, 4% on printed pages | New lines must come from the image. This is where learning could add what rules cannot |
| Known forms are already found | Learnt embeddings for search have little to win |
| 166 printed pages are one or two errors from right | [Rules within a page](0012-boundary-oracle.md#what-a-rule-based-method-could-try-m4-proposal-not-built) are cheap, and the fair baseline for a network |
| 1,252 pages in 340 source groups | Little data: small model, the same folds by source group, strong augmentation. Pretrained weights need approval |

**Two things must be settled first.** Images and features may not leave this computer until the rights holder agrees, so today only synthetic pages may be used on a GPU at Modal. And comparing with M3 needs a new protocol version, frozen before the first training.
