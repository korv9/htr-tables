# 0048: Names in the ward ledger

**Label:** `exploratory`, rules frozen first in [extension 1.5.20](extension-1.5.20.md) (SHA-256 `9ffeb5053794768c79851504f255bfbb9cd475cc5a3a4f3e9199afc4737ab4bc`). Numbers: `benchmark/ledger-text-v1.json`. Sprint 1.5.20. On this computer.

**In short:** `fin`, never trained on such a book, gets 80 of 101 words in names right in ledger 07393, although nearly every row is struck through. Occupations are harder: 14 of 27 words. **The yardstick is one reading by the assistant, who is no expert**, so these are figures of agreement, not of accuracy.

![Strips and readings](../figures/ledger_text.jpg)

60 rows of 405 drawn by hash and read by eye before any reader saw them: 11 are blank, 36 were read whole, and 13 have a word that was not sure. The 36:

| | `fin` | `lion` | `tab` |
|---|---|---|---|
| Letters wrong | **14.7%** [8.8, 22.2] | 20.8% [16.2, 25.8] | 24.9% [19.3, 30.4] |
| Whole rows as by eye | **11** | 2 | 2 |
| Words of names, of 101 | **80** | 68 | 56 |
| Words of occupations, of 27 | **14** | 10 | 1 |
| Relation (*hustru*, *dotter*), of 9 | 6 | 6 | 2 |
| Every field right after splitting by rule | 4 | 1 | 1 |
| Blank rows given text, of 11 | **0** | 3 | 1 |

By the frozen rule no field is *usable as a suggestion* (80% of the words): names stand at 79.2%. **All need to be read by a person.**

## What goes wrong

- **The stroke through the row costs most.** `fin` has every word of the names right in the five rows without a stroke, 14 of 14, and 66 of 87 in the others. It finds *nothing at all* in four of the 31 struck rows, where the other two still read names. An empty answer is thus not a blank row.
- **Occupations are written small** at the end of the row and vary: *skräddaremästare*, *smedsarbetare*, *Xylograf*. Common ones (*Bokhållare*, *Piga*, *Dräng*) are right.
- `lion` adds numbers that are not there (*— 18*), and invents a line on three blank rows. `tab` reads Swedish with Finnish ears: *Smästeläinen* for a schoolmistress.
- **Splitting by rule fails** where the clerk left out the comma, *Johansson Emanuel Uppassare*, so that few persons are right in every field even where the text is.

## Limits

One book, few hands, 36 rows, one reader of the truth who may be wrong in the same way as the models. Rows with an unsure word are left out, which favours the readers. The limit of 32 tokens was found here, in the answers of `lion`, and lifted before the figures above ([0046](0046-names-occupations-places.md#deviations-and-limits)).

**Next step, for a person:** `python -m htr_tables.experiments.review_page names` makes a local page with 120 rows, pictures only, no suggestions. The first 49 are the same rows as here, so that two people can be compared. A few hours of reading would turn agreement into accuracy.

The whole column, read by `fin`, is joined with the dates of birth of [0041](0041-the-chain-on-a-swedish-ledger.md) to [one record per person](../person-records.md).
