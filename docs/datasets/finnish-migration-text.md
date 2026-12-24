# Finnish Migration Records: Transcribed Text

Audit for Sprint 1.5.6, 2026-12-24. Counts: `benchmark/text-1.5.6.json`, by `python -m htr_tables.text_audit`. General facts and rights: [finnish-migration.md](finnish-migration.md). The sealed test pages were not opened.

## Short answer

1. **The 9,445 transcribed training cells are dates and parts of dates.** One single cell has a letter in it. There are no names, places or occupations.
2. They can test whether *digits* are read from right and wrong crops. They cannot tell how well handwriting in general is read, and they cannot teach it.
3. The same release has 25,331 more transcribed cells in **three volumes from Pielavesi**, with names, parishes, occupations and numbers. One parish, so many cells but few hands.
4. The development split has 1,947 mixed cells from 40 volumes: the best sample of the real task, and small.

## The three parts

| | Training | Development | Pielavesi |
|---|---:|---:|---:|
| Pages with text | 300 | 41 | 89 |
| Volumes | 227 | 40 | 3 |
| Source groups | 149 | 33 | 1 |
| **Cells with text** | **9,445** | **1,947** | **25,331** |
| Printed / hand-drawn pages, cells | 7,715 / 1,730 | 1,140 / 807 | not catalogued |
| Characters | 63,348 | 17,230 | 178,597 |
| Different characters | 20 | 73 | 78 |
| Different strings | 6,546 | 1,257 | 6,896 |
| Share of the 100 most common strings | 16% | 36% | 59% |
| Dates | 8,925 | 216 | 2,821 |
| Numbers | 519 | 857 | 7,097 |
| Words | 0 | 760 | 8,015 |
| Words and digits | 1 | 36 | 475 |
| Ditto marks alone | 0 | 0 | 6,286 |
| Dash alone | 0 | 44 | 527 |
| Unreadable, only `?` | 0 | 34 | 110 |
| Some letter unsure, `?` in it | 333 | 115 | 186 |
| Several lines | 24 | 92 | 1,130 |
| **Readable and not a mark** | **9,112** | **1,788** | **18,332** |
| Same place or same pixels twice | 0 | 0 | 0 |

Classes come from the characters in the text, by rule. "Words" include names, places, titles and headings.

## The dates in the training split

| Form | Cells |
|---|---:|
| Day, month and two digits of the year | 3,810 |
| Day and month | 2,881 |
| With a whole year | 2,020 |
| With a ditto mark for the year | 177 |
| Other | 37 |

- The 519 "numbers" are dates as well, or parts of dates: 284 have a `?` where a digit could not be read, 47 are a year alone, and most others have a full stop where the rule looks for a slash.
- About 42 begin with three to five digits in a row, such as `14711 1894`. That looks like a slash typed as `7` or `1`: **typing errors in the ground truth.** Left as they are.
- 46 dates cannot be day and month in that order. Some are written the other way, some are errors. Not corrected.
- The text is meant to be literal: the guidelines ask for what is written, without normalising. A `?` marks a letter that cannot be read. A reader that gives the right letter there would be scored as wrong, so such cells are counted apart.
- The century is often missing. A literal reading is not a date that can be linked.

## Pielavesi

Three volumes, 1875 to 1887. By column in the ruled parts, without headings:

| Variable | Cells | Readable and not a mark | Different strings |
|---|---:|---:|---:|
| Name, often with title | 2,614 | 2,583 | 2,437 |
| Number | 8,001 | 6,877 | 854 |
| Date | 3,500 | 3,059 | 2,687 |
| Parish | 4,135 | 2,123 | 276 |
| Village | 933 | 826 | 102 |
| Marital status | 1,560 | 675 | 34 |
| Occupation | 1,543 | 333 | 83 |
| Month | 997 | 194 | 23 |
| Remark | 66 | 24 | 28 |

- Finnish and Swedish are mixed, often in one cell. The oldest volume has Swedish titles (`Drg`, `Pig`), the others Finnish (`Renki`, `Piika`). Language was not labelled, so no shares are given.
- Printed headings are transcribed too, in the same way as handwriting: about 1,000 cells of several lines. Take them out before measuring handwriting.
- **Ditto marks fill a quarter of all cells.** Reading `"` right gives a character and no value. The value stands further up in the column, so the *row and column* must be right.
- The parish belongs to source group `pielavesi`, in outer fold 3. Networks of fold 3 have not seen it. The volumes themselves are in no split.
- The files are said to come from Transkribus. How they were checked is not stated.

## The dates, audited for reading

Sprint 1.5.7, 2026-12-24. All 9,445 training cells, `benchmark/reading-audit-v1.json` by `python -m htr_tables.reading_study audit`; one line per cell, without text, in `benchmark/reading-v1.csv`.

| Written as | Cells | | Property | Cells |
|---|---:|---|---|---:|
| Day, month, year of two digits | 3,988 | | Can be compared as text and as digits | 9,445 |
| Day and month | 2,935 | | Can be compared as a date | 9,304 |
| Day, month, year of four digits | 2,200 | | Fully read, no `?` | 9,112 |
| Day, month and ditto mark | 181 | | With a year of four digits | 2,250 |
| Year alone | 50 | | Impossible as day and month | 52 |
| Other | 91 | | Of several lines | 24 |

![Forms](../figures/read_formats.png)

- **Literal text.** The guidelines ask for what is written. Yet the layout is not kept: a day above a month becomes `28/8`. So a slash in the text is often a line on the page.
- `?` stands for one unreadable sign (333 cells). Full stops are kept in 1,605 cells and left out in others that look alike.
- 5,303 texts occur once. 1 is 28% of all digits, 4 and 5 are 5% each.
- 1,444 cells share their digits with another date, such as `1/11` and `11/1`. Hence dates are scored by parts as well.
- Years such as 1489, 2981 and 3034 are slips by the annotators. They were left as they are.
- Material: 7,715 cells on printed forms, 1,730 in hand-drawn tables. **What is written is always handwriting.**
- How often two annotators agree is unknown; the pages that would tell are sealed.

Roles by source group: development 1,920, evaluation 4,063, reserve 3,462 ([extension 1.5.7](../experiments/extension-1.5.7.md)).

## Bias

- Only 495 columns in 410 tables have text in the training split, almost always one date column per table. Which pages were chosen, and how, is not stated.
- Ten of 149 source groups hold a third of the cells. Weighed by size, the 149 count as about 54 equal groups, and the 33 of the development split as about 22.
- Writers are not named. Volumes are the nearest substitute, and one volume may have several hands.
- Cells that were not transcribed are not known to be empty.

## What can be used for what

| Purpose | Training dates | Development | Pielavesi |
|---|---|---|---|
| Compare annotated and automatic crops | **Yes**, 149 groups | Yes, small | Yes, one group |
| Error rate for general handwriting | No | **Yes**, with wide intervals | Only for that parish |
| Names, parishes, occupations | No | Few | **Yes**, for that parish |
| Train a reader of dates | Yes: about as many cells as the Finnish archives used for their [cell model](../research/handwriting-models.md) | No, keep for choosing | Yes |
| Train a general reader | No | No | Not alone: three volumes |

## Rights

Annotations are CC-BY 4.0; images may not be redistributed. Crops are images and stay private. Counts may be published. Names of persons are in the text, so examples are not printed here beyond single dates and titles.
