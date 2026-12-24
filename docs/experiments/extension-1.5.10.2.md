# Exploratory Extension 1.5.10.2

**Status:** written on 2026-12-24, after ten ways were compared on development cells and before any of them read an evaluation cell. Hash: [0037](0037-dates-written-by-the-calendar.md). Nothing is trained. The frozen rules of [1.5.10](extension-1.5.10.md) for cells, measures and intervals hold.

**Question:** can what is known about the form and the calendar make a published reader better at dates?

## Chosen on development cells

355 cells of DARE (24 volumes) and 457 Finnish cells (fold 4), read by `fin`, `lion` and `tab` ([numbers](0037-dates-written-by-the-calendar.md#development)).

| Idea | Verdict |
|---|---|
| **Guided writing:** the reader may only write what is a date in the order of the form, day by day of the calendar, or nothing | **Kept.** Best for all three readers |
| Printed rules painted over | Dropped, worse in 11 of 12 pairs |
| Cut close to the ink | Dropped, no gain |
| Fields cut apart by the printed rule that was found, and joined in order | Dropped, worse for two of three |
| Parser that knows `1829 14 nov` and nearly spelled months | Kept as a cheap alternative that needs no change of the reader |

## Read once

| Set | Way | Readers |
|---|---|---|
| DARE, 744 evaluation cells, 41 volumes | `guided`: order of the form known | `fin`, `lion`, `tab` |
| | `any`: guided, all three orders allowed at once | `fin` |
| | `free`: searched as widely (four beams, repeats allowed), not guided | `fin` |
| Finnish folds 2 and 3, evenly drawn over every page, 964 cells, 69 source groups | `guided` | `fin`; the others only if the limit of $2 for these runs allows |

Beside them stand the answers of 1.5.10. These cells have been read before with other ways, so **they are not fresh**. No choice here used them.

## Rules

1. **Guiding helps** if the paired interval of `date`, guided minus plain, lies above 0 on each dataset by itself.
2. **The guide and not the search** is the reason if guided minus `free` lies above 0.
3. **The form need not be known** if `any` minus `guided` has an interval above −2 points.
4. **Vote** (what two of three guided readers write, else the surest) replaces `fin` alone only if its interval against guided `fin` lies above 0.
5. **Harm:** for every pair the cells mended and broken are given. So is the share of wrong answers that look like a real date: a guided reader can no longer betray itself by nonsense, which matters for review.
6. **Review:** AUROC of the confidence before and after.

What the reader wrote (`raw`) and the date made of it (`normalised`) stay separate, and a century is never added.
