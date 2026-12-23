# Exploratory Extension 1.5.4

**Status:** written and hashed on 2026-12-23, before any variant was scored on an outer fold. Hashes: [0021](0021-table-division.md#record).

Not part of protocol v1, which is unchanged, as are the earlier extensions. The networks, their maps and the reported results of [0018](0018-m6-five-folds.md) are frozen. The test split stays sealed and the development split is not scored.

## Questions

1. Can the lines that M6b has read be divided into tables better, with the same network?
2. Do retrieved references help with the number and the place of tables, more than geometry does?
3. Does a second look in 8, 16, 32 or 64 horizontal bands place the lines better?

## What was known when this was written

- P0 on all outer pages, from Sprint 1.5.3, and an analysis of its errors on them. The oracles of [0020](0020-where-errors-arise.md) and new ones on the true number of tables and the true sides.
- About 90 informal variants on 752 pages of folds 0 to 2, read by networks for which these pages were the *inner* fold (log: ignored `runs/1.5.4/exploration.jsonl`). Bands on 377 of these.
- **No variant had been scored on an outer fold.** Pages of folds 3 and 4 were not used in the exploration of variants. They are reported apart.
- Expected from the exploration: about +2 points of structure and +0.01 to +0.03 F1 for P2 and P3; nothing for bands.

## Variants

All read the same lines from the same maps, with the price and the weight of sides chosen in 1.5.3.

| Variant | Adds | Settings |
|---|---|---:|
| P0 | Nothing: M6b as reported | 1 |
| P1 | Rule: two tables if the halves look alike and the division is near the usual fold | 5 |
| P2 | Best path for 1, 2 and 3 tables, compared by value + likeness of the halves − price of a sliver at the fold | 12 |
| P3 | P2 + share of five references with that number of tables + their divisions near ours; asked only above a retrieval score | 48 |
| P3, references only | P3 without likeness and sliver | 12 |
| P4 | Logistic regression, one table or two, on eight features of geometry and retrieval; trained on the inner fold | 1 |
| Bands | 8, 16, 32, 64 bands × weighted centre or bending path; robust straight line; the old line is kept without evidence | 8 |
| P0, P2, P3, P4 + bands | Both, with the bands chosen on the inner fold | – |
| S: P0, P2, P3 | Price and sides of a line chosen again, for whole structure instead of F1. Apart, because it is not about division | 12 |

**Controls:** always two tables in the vote (the usual number); one cut nearest the usual fold on every page; five random allowed references, mean of five draws.

**Choice,** in each outer fold, on its inner fold only: most whole pages, as the mean of printed and hand-drawn, among settings with averaged F1 not below P0. A tie goes to the first listed, which is the simplest. P0 is not a choice among settings.

## When a variant replaces the division of M6b

On all five outer folds, averaged as in [extension 1.5.3](extension-1.5.3.md#measures), paired intervals over source groups. All must hold:

1. Whole structure at least 1.0 point over P0, interval above 0.
2. Averaged F1 at 2%: lower end of the interval above −0.005.
3. Neither printed nor hand-drawn pages lose structure or F1 (difference at least 0).
4. The right number of tables on more pages, interval above 0.
5. On the pages of folds 3 and 4, structure not lower.

If several pass, the simplest wins, in the order P1, P2, P4, P3, unless a later one has at least 0.5 points more structure with an interval above 0. P3 needs an index of annotated pages at run time, so it comes last.

**Retrieval helps the global structure** if P3 has the right number of tables on more pages than P2, or higher averaged F1, with an interval above 0, **and** beats the usual number and random references in the same measure.

**Bands help** if averaged F1 at 0.5% or 1% rises by at least 0.01 over P0 with an interval above 0, and structure is not lower.

## Measures

F1 at 0.5, 1, 2 and 3%; whole structure; number of tables; column counts; mean overlap of tables; missing and extra lines; merges and splits; displacement; pages corrected and broken; printed, hand-drawn, known, rare and absent forms; time, memory and cost.

## Limits

- **All five outer folds have been looked at.** Error analysis on them led to this sprint. The nested choice keeps the settings clean, not the ideas.
- One network per fold and one seed.
- The usual place of the fold, 0.49, and the width of a sliver, 0.025, are constants from training pages of all folds.

## Numerical agreement, separate from the above

Three levels are reported and not mixed: **equal bits**; **equal within a tolerance** (same tables and lines, each line within 0.1% of the page width); **equal in the task** (same F1 and structure on the page). Condition 6 of 1.5.3 stays failed whatever comes out.
