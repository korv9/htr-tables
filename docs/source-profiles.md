# Source Profiles and the Whole Chain

One chain for several collections. What is general is code that knows no source; what is special is a **profile**, which is data.

## Stages

```mermaid
flowchart LR
  A[1 Ingest] --> B[3 Prepare] --> C[4 Tables] --> D[5 Columns] --> E[6 Rows] --> F[7 Cells]
  F --> H[9 Read] --> K[8 Name fields] --> L[10 Link] --> Q[11 Check] --> R[12 Review] --> X[13 Export]
  P[(2 Profile and registry)] -.-> K
  P -.->|source-adapted only| C
  P -.->|source-adapted only| E
  P -.-> L
```

| | Stage | General | For the ward ledger | State |
|---|---|---|---|---|
| 1 | Ingest | `dataset`, `registry` | `ledger.embedded_images` | Works |
| 2 | Metadata | `benchmark/datasets.json` | `profiles.WARD_LEDGER` | Works |
| 3 | Prepare | `rulings`, `separators` | `ledger.ink_of` | Works |
| 4 | Tables | M6b with P2 or P4 | Known: one table on four panels | General: measured on Finnish pages, **not run on Swedish** |
| 5 | Columns | M6b | Template, columns 1 to 7 | As above; template repeated |
| 6 | Rows | R3, or R2 | Printed row numbers | As above |
| 7 | Cells | `cells.build` | the same | Works |
| 8 | Name fields | `fields.columns_of` | 41 names | Works for the ledger. No Finnish form has names yet |
| 9 | Read | `readers`, `reading` | the same readers | Dates on Finnish cells. **Nothing read on Swedish ones** |
| 10 | Link | `roteman` | Rotemannen | Tested on invented records |
| 11 | Check | Flags, confidence, agreement | more flags | No cell may skip review ([0028](experiments/0028-can-cells-be-trusted.md), [0034](experiments/0034-confidence-and-review.md)) |
| 12 | Review | `review` draws a weighted sample | the same | No tool for the answer |
| 13 | Export | `cell_export`, `fields.to_json` | the same | Works |
| 14 | Origin | `Provenance`, hash of the scan, run id | the same | Works |

The two ways through stages 4 to 6 give the same type, `CellPage`, so everything after is shared.

## The two profiles

| | `finnish-migration` | `stockholm-ward-ledger` |
|---|---|---|
| Fields | None: dozens of forms, meanings not annotated | 41, with heading and kind |
| Rows | Vary | 27, numbered in print |
| Panels | Vary | Columns 1–9, 10–21, 22–28, 29–41 |
| Period, for years of two digits | Years of the volume; the collection is too wide | 1878 to 1884 |
| Dates | Day before month | Birth in three columns; moves with the year first |
| Coordinates | Pixels of the picture; the sizes in the XML are wrong on six pages | Pixels of the JPEG in the PDF |

## Rules

1. **General methods may not import `profiles` or `ledger`.** `tests/test_fields.py` checks it. So a zero-shot run cannot look up the form.
2. A run that uses a profile to find lines is *source-adapted* and is reported apart.
3. Names are given only when the grid fits the form: all 41 columns, or a reader that knew where it began. Otherwise fields stay unnamed. A wrong name is worse than none.
4. A date becomes a value only if the rule is sure. Years of two digits need a period with one such year; birth years are never completed; ditto marks stay ditto marks.

## A new source

Add an entry to `benchmark/datasets.json` (rights first), a page by the `dataset-audit` skill, and a `SourceProfile` if its columns are known. Write new detection code only if the general methods have been measured and fall short.
