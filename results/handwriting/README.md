# Handwriting: What the Readers Wrote

Published readers of handwriting on cells and lines. Records: [0033](../../docs/experiments/0033-reading-dates.md) to [0038](../../docs/experiments/0038-groups-of-alike-cells.md), [0040](../../docs/experiments/0040-what-the-reader-forgets.md), [0043](../../docs/experiments/0043-which-dates-to-check.md), [0046](../../docs/experiments/0046-names-occupations-places.md), [0047](../../docs/experiments/0047-occupations-to-codes.md).

| File | One row is | Source |
|---|---|---|
| [swedish-dates-by-reader.csv](swedish-dates-by-reader.csv) | One of 744 cells, read in nine ways | DARE, CC BY 4.0 |
| [occupations-in-court-records.csv](occupations-in-court-records.csv) | One of 175 lines with an occupation, as transcribed and as read by `fin` | Finnish Court Records, CC BY 4.0 |
| [court-lines-by-mixture.csv](court-lines-by-mixture.csv) | One of 50 lines, read by `fin` before and after training on dates | The same |
| [occupation-codes.csv](occupation-codes.csv) | One of 307 Swedish titles with codes by researchers and by OccCANINE | Swedish strikes, CC0 |
| [occupation-codes-with-simulated-errors.csv](occupation-codes-with-simulated-errors.csv) | One title spoiled **by a program**, and the code it then gets | The same. Simulated |
| [occupation-codes-summary.csv](occupation-codes-summary.csv) | A total | |
| [words-in-finnish-tables.csv](words-in-finnish-tables.csv) | A total: letters and words wrong for each reader and field | Finnish migration records, totals only |
| [word-search.csv](word-search.csv) | A total: finding words without reading them | The same |
| [date-errors-and-review.csv](date-errors-and-review.csv) | A total: why dates are misread, the guide, which to check | Both countries |

## Readers

`fin`: National Archives of Finland. `lion`: Swedish Lion of Riksarkivet. `ctc` and `tab`: also of the National Archives of Finland, a line reader of another kind and one made for table cells. Repositories and revisions: [model cards](../../docs/models/README.md). None of them is ours.

## Columns

| Column | Meaning |
|---|---|
| `cell` | Path in DARE, by which the picture can be found there |
| `label` | Transcription by DARE, day-month-year as given there |
| `fin_lower_guided_raw` and so on | Reader, cut, and guide. `plain` is the reader as published; `free` a lower cut without guide; `any order` and `guided` allow only possible dates; the vote takes the answer of most readers |
| `…_raw`, `…_confidence` | As the reader wrote it, and its mean confidence. For `ctc` the two are on another scale than for the others |
| `…_right` | Every part of the label is met. How a label is compared: [0035](../../docs/experiments/0035-dates-across-datasets.md) |
| `codes_by_researchers` | HISCO code and number of strikes, `;` between |
| `strikes_right`, `right_for_strikes` | Strikes with that title whose code by researchers is the predicted one |
| `<name>_raw` in the court lines | Reader by trained part and share of trained weights; `published_raw` is untouched, `decoder_raw` and `whole_raw` fully trained |

## Limits

- The 744 cells have been used for choices. For a check on new volumes see [domain-adaptation](../domain-adaptation/README.md).
- DARE has ready-cut cells: nothing here says how a whole page would fare.
- 175 of the 300 lines with occupations are shown. The other 125 have no stated licence, so shares computed here differ from those in [0047](../../docs/experiments/0047-occupations-to-codes.md).
- Finnish cells are not shown one by one ([why](../README.md#what-is-not-here-and-why)).

Made by `date_study`, `date_layout`, `text_study`, `spotting`, `occupation_study` and `forgetting`; exported by `publish handwriting`.
