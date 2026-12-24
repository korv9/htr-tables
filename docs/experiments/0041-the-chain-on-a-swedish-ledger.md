# Experiment 0041: the chain on a Swedish ledger

**Label:** `exploratory`, rules frozen first in [extension 1.5.14](extension-1.5.14.md) (SHA-256 `2f7f2537…e932591`). Sprint 1.5.14, 2026-12-24. Numbers: `benchmark/ledger-chain-v1.json`.

## Short answer

**The chain runs on ledger 07393 of Rotemansarkivet, inside HTRflow, from scan to traceable records. How right it is remains unknown,** since nobody has transcribed the ledger. Two weak yardsticks:

- 44 of 46 dates of birth agree with one reading by eye, made by the assistant before any reader had seen the strips.
- Without knowing the form, networks trained on Finnish pages find only 22 to 26% of the cells that rules made for the form find.

## Part A: cells without knowing the form

M6b, P2 and R3 as trained on Finnish pages, five networks, 15 folios. Against [ledger-v3](../models/cards/ledger-v3.md), columns 1 to 7. **Agreement of two programs, not accuracy.**

![Cells by Finnish networks](../figures/ledger_zero_shot.jpg)

| | Range over five networks |
|---|---|
| Tables per folio (the form has four panels) | 2 to 3 |
| Columns per folio (the form has 41) | 32 to 43 |
| Cells met, overlap at least 0.5 | **22.5 to 26.2%** |
| Met and with the right row and column number | 7.5 to 21.1% |

By the frozen levels: *find the stage that fails*.

- **Columns 1 to 5 carry over.** Their lines lie within 8 pixels of those of ledger-v3 on 87 to 100% of the folios. The line between columns 5 and 6 is found on 60 to 87%, and that between 6 and 7 on 7 to 13%. Those columns are the narrowest on the page.
- **Rows lie about 14 pixels lower.** The network's rows follow the writing, while ledger-v3 follows the printed lines, and the clerks wrote on the line. With ledger-v3's cells moved to the writing, 51.6 to 56.7% are met (`post-hoc`), mostly 70 to 85% in columns 1 to 4 and nearly none in columns 6 and 7.
- **Division into tables fails** at the folds, as expected in hypothesis S-H2.

So a new form needs its own rules or some annotated pages. Parts B and C use ledger-v3, which is **adapted to this form**.

## Part B: dates of birth

Year, month and day stand in three printed columns, cut as one strip and read by Swedish Lion, which may write only `year month day`.

| Beside 60 strips read by eye | Free | Guided |
|---|---:|---:|
| Whole date the same, of 46 | 43 | 44 |
| Blank strips that got a date, of 14, every strip read | – | 4 |
| Blank strips that got a date, with the rule for blanks | – | **2** |

One date more is no evidence that the guide helps here. Where the two differ, the reader wrote 1840 for 1842 and 29 for 27. The eye was unsure of the first.

![Strips and records](../figures/ledger_records.jpg)

**Both differing dates have a confidence of 0.99.** Confidence would not have sent them to a person. The two invented ones have 0.59 and 0.71.

## Part C: handing over

| 15 folios through HTRflow | |
|---|---:|
| Records, one per printed row | 405 |
| With a date | 347 |
| Not read, blank by the rule | 52 |
| Read as empty | 6 |
| Confidence at least 0.9 | 322 of 347 |
| Time, on a laptop shared with other work | About 85 s per folio |

Every date read is a possible one, because the guide allows no other; that says nothing about its being right. Each record holds document, folio, table, row, columns, polygon, raw text, value, confidence, flags, both models and the status `unverified`. **Passed:** all 405 have different cell ids, and every reading was found again by the id of its cell ([how it runs](../htrflow-cells.md#a-whole-ledger)).

## Part D: for people

`review_page blind` makes a local page with 120 strips and no suggestion; `review_page review` shows the most doubtful records first. Two people reading the same strips blind would give the first real yardstick.

## Not answered

| Asked for | Why not |
|---|---|
| Accuracy on the Swedish ledger | No truth by people |
| Dates of moves, columns 29 and 35 | ledger-v3 cuts the first panel only, and the general networks do not divide the others well enough |
| Two persons on one row | Flagged by rule in some rows, the first entry is read. Not checked |
| Strokes through entries | 69 rows flagged by rule, unchecked. Some strips read rightly have a stroke |
| Right person, right variable | Row and column number only; follows from ledger-v3, not measured |
| DARE's division into fields | Made for another form with other columns. Reading a date as one strip was also better there ([0037](0037-dates-written-by-the-calendar.md)) |
| The half-way weights of [0040](0040-what-the-reader-forgets.md) | They are kept in the cloud, where these scans may not go |

**Limits:** one volume, seen in full before. The reader by eye is a language model and no palaeographer; it and the reader may share mistakes. The register was not used.

**Cost:** nothing outside this computer.
