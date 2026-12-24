# From Finnish Records to a Swedish Register

What can be expected to carry over, and why. **Hypotheses unless marked.** Nothing trained here has been run on a Swedish page.

| | Finnish migration records | Ledger 07393 | Consequence |
|---|---|---|---|
| Unit | One opening, one or two tables | Two openings side by side, **one logical table on four pages** | Counting tables is not the same question. Truth must be written per panel and joined by row number |
| Columns | 6 to 14 per table, at most 21 | 9, 12, 7 and 13 per panel; 41 together | Each panel lies within what the network has seen; the whole does not |
| Column width after scaling to 1,200 pixels | Median 34; a quarter under 22, one in twenty under 15 (20,197 columns, training split) | About 29 on average. Birth year, month and day: 17, 16 and 9; column 7: 9 | Average width is familiar. **The columns for birth are as narrow as the narrowest twentieth, or narrower** |
| Rows | By person, 38 to 80 pixels | 27 printed, 45 to 46 pixels, first 58 | R3 may work; it has not met printed numbers |
| Row rulings | Printed, drawn or none | Dotted and solid | Strokes through entries look like rulings |
| Strokes through entries | Not counted | On most rows of many folios | Known to break rules for rows. A crossed-out entry is still a record |
| Resolution | 1,900 to 8,000 pixels wide for one opening | About 1,750 for one opening | Digits are 10 to 15 pixels high. More cannot be had from this file |
| Dates | `28/8`, `28/8 74`, day above month | Birth: `1849`, `Jan`, `22` in three cells. Moves: `80 16/10`, year first | Adapting to Finnish dates should help moves, hardly births |
| Marks | Ditto in about a quarter of the cells in one parish | `d:o`, ditto marks, braces over several rows | The value stands elsewhere. A right reading gives no value |
| Two persons on a row | Not measured | Happens | One printed row is not always one record |
| Language | Finnish and Swedish | Swedish | `lion` and `fin` have both seen Swedish |
| Hands | Many parishes | Few clerks | One volume says little about hands |
| Rights | Images private | CC BY | Swedish results can be shown |

## Three levels, never mixed

| Level | Knows about the Swedish form | May be called |
|---|---|---|
| **Zero-shot** | Nothing. Same code, weights and settings as on Finnish pages | Transfer |
| **Source-adapted** | Folds, number of columns, row numbers, or settings chosen on Swedish pages | Adapted; an upper reference |
| **Trained** | Swedish annotations | Domain adaptation |

`profiles.py` and `ledger.py` hold what is known about the form. The general methods may not import them; a test checks that. A profile may name the columns of a table **after** it was found, and only if the table has exactly as many columns as the form.

## What is measured about transfer

- Within Finnish records, unseen volumes and parishes: all results in [the experiments](../experiments/README.md).
- Reading years: networks from ARDIS fail on the ledger ([previous research](previous-research.md)). Different years, resolution, crops and hands all changed at once, so the cause cannot be named.

## Separating the causes later

One change at a time, on the same folios: whole picture against single panels (layout); Finnish pages scaled down to the size of the ledger's digits (resolution); annotated against automatic cells (grid); `lion` against `fin` on the same cells (reader). The first two need no Swedish transcriptions.
