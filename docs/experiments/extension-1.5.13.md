# Exploratory Extension 1.5.13

**Status:** written on 2026-12-24, after a speed test with one set and before any other set was trained. Hash: [0042](0042-which-cells-to-annotate.md).

**Question:** if only some cells of a new register can be annotated, does it matter which?

Annotation is **simulated**: the labels exist, are hidden while cells are chosen, and shown for the chosen ones. No time of any annotator is measured, so nothing is said about hours saved. Readers are really trained; nothing here is a proxy.

| Part | Fixed as |
|---|---|
| Pool | All dated-column cells of Finnish folds 2 and 3, those with an unread digit too. Such a cell costs one annotation and teaches nothing |
| Shares annotated | 5, 10, 25, 50 and 100% |
| Training | As arm `decoder` of [1.5.11](extension-1.5.11.md): frozen encoder, rate 5e-5, batches of 16. **300 steps for every set**, last weights kept, no check set, no variation of the pictures (the encoder's output is stored once) |
| Judged on | The 1,073 Finnish cells of folds 0 and 1, read freely; the 744 Swedish cells beside them, to see whether forgetting depends on the choice. Both have judged 1.5.11 |

## Ways of choosing

| Way | Cells chosen |
|---|---|
| `random` | Evenly from the pool; three draws, to show how much luck there is |
| `spread` | As equal a number as possible from every source group, at random inside |
| `unsure` | Lowest confidence of the published reader |
| `varied` | K-means on the encoder's output with as many groups as cells wanted; the cell nearest each middle |
| `both` | The same groups; the least sure cell of each |

None uses a label. Margin and entropy are left out: only the confidence of whole answers is stored. K-center and TypiClust are left out as near relatives of `varied`.

## Rules

1. **Better than chance:** mean share of whole dates right over 5, 10, 25 and 50%, minus the mean of the three random draws, has an interval above 0 (10,000 draws of source groups) **and** lies above the best random draw.
2. **Enough:** the smallest share whose result is within 1 point of 100%, for random and for the best way.
3. If no way meets rule 1, random choice stays the advice.
4. Reported: letter error rate, hand-drawn tables, rare formats, new groups (all judging cells are), Swedish cells, share of chosen cells with an unread digit.

**Limit:** $2 booked, for speed test and all sets together.
