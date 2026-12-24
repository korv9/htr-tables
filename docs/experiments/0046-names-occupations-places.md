# 0046: Names, occupations and places in tables

**Label:** `exploratory`, rules frozen first in [extension 1.5.18](extension-1.5.18.md) (SHA-256 `346ef711b53abb89ca5168a93feef3d03c28f4b230dd89b2de097b6919f7aaad`). Numbers: `benchmark/text-v1.json`. Sprint 1.5.18.

**In short:** the general reader `fin` reads words in tables best. The reader made for Finnish table cells is worse on these older books. A list of known words mends closed columns a great deal, and does nothing for names.

| Rule | Outcome |
|---|---|
| Best general reader | `fin`, 11.1% of the letters wrong on 695 cells from 38 volumes |
| A reader for cells is better | **No, worse:** `tab` +3.3 points [2.4, 4.4] |
| A list helps, development cells | **No:** −0.1 points [−1.3, 1.0]; taking always the nearest word costs 24 points |

![Readers and lists](../figures/text_readers.png)

| Letters wrong / whole cells right, % | `fin` | `lion` | `tab` | `ctc` |
|---|---|---|---|---|
| 38 volumes, all kinds (695) | **11.1** / 42 | 13.9 / 34 | 14.4 / 35 | 33.3 / 12 |
| Names (2,463) | **4.6** / 54 | 6.8 / 40 | 7.3 / 39 | 25.9 / 6 |
| Villages (804) | **5.8** / 73 | 8.4 / 63 | 10.6 / 57 | 21.2 / 25 |
| Parishes (1,940) | **6.6** / 73 | 9.3 / 62 | 11.7 / 54 | 29.0 / 20 |
| Marital status (615) | 8.1 / 67 | 16.6 / 46 | **7.0** / 65 | 14.0 / 42 |
| Occupations (276) | **7.1** / 63 | 14.3 / 37 | 12.3 / 50 | 41.6 / 5 |

All but the first row come from one parish, Pielavesi, whose hands are clearer than most. **The first row is the one to expect of a new volume**, and there 65.5% of names and places are right as words.

## Lists of words

| Column | True text on the list | As read | Nearest | Careful |
|---|---|---|---|---|
| Marital status | 99% | 67.2 | **92.2** | 87.5 |
| Parishes | 86% | 73.1 | 82.8 | **85.6** |
| Occupations | 84% | 63.0 | 83.0 | **86.6** |
| Names | 8% | 54.4 | 7.8 | 54.5 |
| 38 volumes, all kinds | 20% | 42.2 | 17.8 | 42.0 |

The list has the words of other volumes only. What decides is not the reader but **whether the column is closed**: where more than four cells in five hold a word already seen, a list mends 12 to 24 points; where every cell is new, it can only do harm. That can be told beforehand, from the words themselves, and it fits both the good and the bad reports about lexicons in earlier work. By our frozen rule, which is about cells of all kinds together, lists did not help; the column-wise results are described, on one parish, and wait for others.

## Seen in the pictures

Sixty cells drawn by hash, half read wrong, in a local gallery (`python -m htr_tables.experiments.text_figures gallery`; the pictures may not be shown).

- About a third of the thirty "errors" are not the reader's: the truth writes out what is shortened on the page (*Talollinen* for *Talollin*), puts V for W, or is not what stands there (*Naimaton* where the cell and the reader have *Naimatoin*). The error rates are therefore upper limits.
- Real errors are the classical ones: *n* for *u*, a P like a T, names cut off by a narrow column.
- `tab` is right in several cells where `fin` is not, and gives 1.00 as confidence for wrong answers as well.

## Deviations and limits

- **`lion` was read twice.** Our program stopped every reader after 32 tokens, a limit from the work on dates. `lion` writes one letter per token, so 471 long cells were cut off and it seemed worse than it is (16.1% of the letters wrong instead of 13.9%). This was noticed in its answers on another book, the limit was raised to 128 and all its cells were read again; the table has the second reading. `fin` and `tab` never came near the limit. No earlier result on dates is touched. Running text in [0040](0040-what-the-reader-forgets.md): 9 or 10 of 200 lines met the limit, about as many in each arm.
- Villages occur in one volume, so there is no list from other volumes; the row was left out of the lists.
- The protocol says that an [earlier work on censuses](https://doi.org/10.1007/s10032-023-00428-9) doubts lexicons. That came to us second-hand; its text could not be opened, and the sentence should be read so.
- Pielavesi lies outside our splits but in the same release as the training pages. It was sent to the private cloud on that ground, by [a list of its own](../datasets/finnish-migration.md).
- `tab` was made for the 1930s, these books are from 1800 to 1920: its loss is one of distance in time, not a verdict on it at home.
- **Nothing here is Swedish registers.** For names in the ward ledger see [0048](0048-names-in-the-ward-ledger.md).

**Cost:** about $0.20 of GPU time.
