# Rotemansarkivet: Ledger 07393

Fifteen folios of a ward ledger from Stockholm, 1878 to 1884, read by machine: **405 rows, 347 with a date of birth, 310 with text in the name column.** Source: Stockholms stadsarkiv, Rotemansarkivet, SE/SSA/0032, ledger 07393, via Stockholmskällan (post 8502), CC BY.

**Unverified.** Nobody has transcribed the ledger. The only check is one reading of 60 rows by eye, made by the assistant that also wrote the code. Do not use a record about a person without looking at the scan.

| File | One row is |
|---|---|
| [records.csv](records.csv), [records.json](records.json) | A printed row of the ledger: name, occupation, birth, confidence, flags, places on the scan |
| [cells.csv](cells.csv) | One of 2,835 cells: corners in pixels of the scan |
| [names-by-reader.csv](names-by-reader.csv) | One of 60 rows read by three readers and by eye |
| [birth-dates-by-reader.csv](birth-dates-by-reader.csv) | One of 60 dates read freely, under the calendar guide, and by eye |
| [tables-by-neural-networks.csv](tables-by-neural-networks.csv) | A table found by one of five networks trained on Finnish pages only |
| [agreement.csv](agreement.csv) | A total from the two studies |

## Columns of `records.csv`

| Column | Meaning |
|---|---|
| `record_id`, `source`, `folio`, `row` | `07393-f001-r02` is folio 1, printed row 2 |
| `name_text_raw`, `name_confidence` | First column as read by `fin`; mean confidence of its letters |
| `surname`, `given_names`, `occupation`, `relation` | Split from the raw text by rule. Spelling errors of the reader are kept |
| `birth_text_raw`, `birth_confidence` | Date as read by Swedish Lion, allowed to write only possible dates |
| `birth_date_normalized` | The same date as year-month-day |
| `birth_not_read_because` | Set when the cell held so little ink that no reader was asked |
| `cell_confidence`, `flags` | From finding the cells. `struck_through` is common: people who moved were struck out |
| `name_box_px`, `birth_box_px` | Left, top, right, bottom in pixels of the scan |
| `structure_model`, `name_model`, `birth_model` | What made the values, with revision |
| `status` | `unverified` everywhere |

In `cells.csv` the corners go clockwise from the upper left. Of the columns 1 is the name with occupation, and 4, 5 and 6 are year, month and day of birth. Columns 2, 3 and 7 were cut but not read.

In `names-by-reader.csv`, `fin` is the reader of the National Archives of Finland, `lion` Swedish Lion of Riksarkivet, `tab` a reader made for table cells.

## Models, evaluation, limits

- **Structure:** `ledger-v3`, rules made for this printed form, not general. The five networks trained on Finnish pages met only a small part of its cells ([0041](../../docs/experiments/0041-the-chain-on-a-swedish-ledger.md)).
- **Names:** 80 of 101 words agree with the reading by eye ([0048](../../docs/experiments/0048-names-in-the-ward-ledger.md)). Agreement with one pair of eyes is not accuracy.
- **Dates:** 44 of 46 agree with the reading by eye ([0041](../../docs/experiments/0041-the-chain-on-a-swedish-ledger.md)). The guide always returns a possible date, also when the cell holds something else.
- `95` of the name fields came back `(empty)`. Some rows are empty; in 40 a date shows that somebody stands there.
- Not compared here with any register.

Made by `python -m htr_tables.experiments.ledger_dates` and `ledger_text`; exported by `publish rotemansarkivet`.

## Scans

As they lie in the published PDF, 3,298 × 1,451 pixels or near it. Same credit and licence.

| File | Folio |
|---|---|
| [`07393-f001.jpg`](images/07393-f001.jpg) | 1 |
| [`07393-f002.jpg`](images/07393-f002.jpg) | 2 |
| [`07393-f003.jpg`](images/07393-f003.jpg) | 3 |
| [`07393-f004.jpg`](images/07393-f004.jpg) | 4 |
| [`07393-f005.jpg`](images/07393-f005.jpg) | 5 |
| [`07393-f006.jpg`](images/07393-f006.jpg) | 6 |
| [`07393-f007.jpg`](images/07393-f007.jpg) | 7 |
| [`07393-f008.jpg`](images/07393-f008.jpg) | 8 |
| [`07393-f009.jpg`](images/07393-f009.jpg) | 9 |
| [`07393-f010.jpg`](images/07393-f010.jpg) | 10 |
| [`07393-f011.jpg`](images/07393-f011.jpg) | 11 |
| [`07393-f012.jpg`](images/07393-f012.jpg) | 12 |
| [`07393-f013.jpg`](images/07393-f013.jpg) | 13 |
| [`07393-f014.jpg`](images/07393-f014.jpg) | 14 |
| [`07393-f015.jpg`](images/07393-f015.jpg) | 15 |

Pictures with cells and readings drawn on them: [anatomy](../../docs/figures/ledger_anatomy.jpg), [cells](../../docs/figures/ledger_cells.jpg), [records](../../docs/figures/ledger_records.jpg), [names and three readers](../../docs/figures/ledger_text.jpg), [networks without training on the form](../../docs/figures/ledger_zero_shot.jpg).
