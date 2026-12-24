# ADR 0023: Read dates with the Finnish TrOCR, cut as HTRflow cuts, and let people check

- **Status:** Proposed 2026-12-24. Waits for the owner.
- **Context:** Three published readers were compared on the same 4,063 cells, with recipes frozen in advance. Nothing was trained.
- **Decision:** `fin` is the reader for dates. Cells are cut at the polygon with white outside and no margin. Readings are kept as they are, with confidence and flags, and every record is reviewed. No vote. Next, propose to adapt `fin` to dates before more work on rows.
- **Alternatives considered:** `lion`, which runs in HTRflow as it is: 15 points worse. `ctc`, three times cheaper: 39 points worse. Vote of three: 2 points worse than `fin`. Margins around the cell: no gain, and harm from 20%. Accepting sure records without review: at most 3% of them reach 95%.
- **Evidence:** All digits right 64.1% [58.0, 68.8] on annotated cells, 51.8% [45.0, 57.2] delivered by the automatic chain; 55% of the losses are the reader's ([0032](../experiments/0032-cutting-cells.md), [0033](../experiments/0033-reading-dates.md), [0034](../experiments/0034-confidence-and-review.md)).
- **Consequences:** R3 and M6b-P4 stay. Column numbers of whole tables deserve a check by people, since 20 tables hold four fifths of the wrong variables. Overlap of 0.75 is no longer read as the limit of a usable cell. `fin` has not been run inside HTRflow.
- **Limitations:** Dates from one collection. Unknown whether `fin` was trained on these pages. No test set opened.
