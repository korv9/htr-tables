# Finnish Migration Records: Cells and Rows

Audit for Sprint 1.5.5, 2026-12-23, of the annotated training pages. General facts, rights and splits: [finnish-migration.md](finnish-migration.md). Quality of tables and columns: [finnish-migration-quality.md](finnish-migration-quality.md). The sealed test pages were not read, nor the folder of pages annotated twice, since those are test pages.

## How much there is

| Training split | Printed | Hand-drawn | Together |
|---|---:|---:|---:|
| Pages | 855 | 397 | 1,252 |
| Data tables | 1,491 | 751 | 2,242 |
| Rows | 33,884 | 18,099 | 51,983 |
| Columns | 14,450 | 5,747 | 20,197 |
| **Cells** | **332,383** | **142,515** | **474,898** |
| Cells with a transcription | 7,715 | 1,730 | 9,445 (2.0%) |
| Tables with any transcription | 327 | 83 | 410 |
| Tables where cell types were marked | 172 | 236 | 408 |

The development split has 67,428 more cells in 329 tables. It was counted and not used.

**An annotated cell is a place, not a text.** Only one in fifty is transcribed.

## What the annotation has

| Question | Finding |
|---|---|
| Row and column number | On every cell |
| Corners | Four per cell |
| Merged cells, spans | **None.** Every table is a full grid: rows times columns equals cells |
| Two cells in one place | None |
| Gaps between cells | None found between neighbours in a sample of every seventh cell |
| Headings | Separate table objects of one cell, without rows. Not used here |
| Empty cells | Marked as a type, only in typed tables: 13,909 printed, 7,158 hand-drawn. An unmarked cell may be empty |
| Ditto marks | Type `same-as`: 6,285 and 4,334 |
| Several lines | Type `multi-line`: 585 and 2,230 |
| Cells partly outside the image | 24 and 617. Kept |
| Cells without area | 8 and 15. Ignored |
| Columns of no width | Two, on one page. Kept, and hard to score |
| Wrong image size in the file | 6 pages. The size of the image is used |

## Rows are not what one might think

The guidelines tell annotators to follow persons, not lines. Three things follow.

1. **One person, one row**, over as many ruled lines as the entry takes.
2. **Empty ends are not divided.** What is left is one tall row: heights over 3 times the median of the table occur in 194 last rows of printed tables and 124 of hand-drawn. Some tables have one single row (78 and 15).
3. **The row line is placed so that writing is not cut.** Writing stands on the ruling and hangs below it, so the annotated line lies below the ruling: by a median of about 0.27 rows on 240 pages looked at.

Row lines are straight: corners lie within 0.02 row heights of a fitted line for 95% of printed cells and 0.04 for hand-drawn. Tables side by side have the same number of rows on only 249 of 632 printed openings and 59 of 355 hand-drawn. Rows must be found per table.

## Rows, measured for a network

Added 2026-12-24 for Sprint 1.5.6. Annotated training tables of at least three rows: 1,406 printed and 734 hand-drawn.

| | Printed | Hand-drawn |
|---|---:|---:|
| Rows per table, median (largest 1%) | 27 (35) | 26 (46) |
| Row height, pixels, median (5 to 95%) | 70 (38 to 230) | 55 (35 to 206) |
| – at 1,024 pixels per page height, median (lowest 5%) | 26.7 (22) | 30.9 (21.8) |
| Rows over 1.5 times the median of their table | 3.5% | 6.7% |
| Rows under 0.6 times | 1.2% | 1.6% |
| First divided row to median height | 1.27 | 1.23 |
| Worst line against one common slope, at the side of the table, in rows: median (95%) | 0.09 (0.38) | 0.19 (0.47) |
| A ruling within reach of the annotated line | 97.8% | 96.7% |

- **What the lines stand for:** logical rows, one per person, laid in the gap between lines of writing. Neither physical rulings nor pure guesses: nearly always a ruling is near, but near a dense set of rulings that is a weak test, and it was not compared with random places.
- **Lines are straight but not parallel.** One slope for the whole table puts the worst line off by 0.4 rows or more in one table of twenty. Each line needs its own fall.
- Leans are mostly under one degree.
- Every row crosses all columns of its table. There are no merged cells and no rows that stop half-way.
- Headings are not part of the data tables. The top edge of a predicted table (M6b-P4) lies between 0.7 rows above and 0.2 below the first line in 98% of printed tables; 2.9 above to 1.0 below in hand-drawn ones.
- Pages without any visible row line were not counted: there is no annotation for that.
- Invented pictures: `docs/figures/rows_maps_invented.png`. Pictures of real pages stay in ignored folders.

Cells with text are counted in [finnish-migration-text.md](finnish-migration-text.md#the-dates-audited-for-reading).

## Can cells be rebuilt?

Yes. Crossing a straight line per annotated row and per annotated column gives back 99.8% of the cells at an overlap of 0.75 ([0025](../experiments/0025-cells-with-annotated-rows.md)).

## Rules used

- Not scored: first and last rows over 3 times the median height, tables of fewer than 3 rows, cells without area. The limit of 3 is a choice; heights between 2 and 3 times are often real entries of several lines.
- Scored: everything else, empty cells included. Whether a cell is empty is unknown for most.
- Corners are compared as annotated, never fitted.

## Unknown

How much two annotators differ. The pages annotated twice belong to the sealed test set. A row model cannot be expected to agree with one annotator better than another annotator would, and that limit is not known here.
