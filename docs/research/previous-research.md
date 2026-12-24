# Previous Research: Years on ARDIS and Ledger 07393

What the owner's earlier project `swedish-historical-htr` found, and what of it was checked here. Source: branch `sprint/1.6-year-recognition-generalisation` on `b791713`. Code and reports of its Sprint 1.6 are **uncommitted** there, so no commit can be cited for them. That repository was read and not changed.

**Checked on 2026-12-24** means: computed again by our own scripts from its stored predictions, weights or geometry. Numbers: `benchmark/recovered-1.5.8.json`. These are results of that project, on other data and with other rules. They belong in no table with results of this one.

## In short

| Claim | Checked how | Holds? |
|---|---|---|
| 27 of 27 trainings on ARDIS finished | Run files | Yes |
| Accuracies, intervals and paired differences | Computed again from stored predictions | Yes, all |
| Nine stored networks give those predictions | Inference run again on 1,495 test pictures each | Yes, every text equal |
| Split by parish and volume does not leak | Groups compared | Yes, none shared |
| Ledger geometry, v1 to v3 | Computed again from stored lines and references | Yes, all |
| Ledger reader v3 | Ported here and run again on the PDF | Yes: 405 of 405 cells equal, corners within 0.05 pixels, which is the rounding of the stored file |
| 91.10% of the first ARDIS network (its Sprint 1.2) | – | **Cannot be checked:** its weights are gone |
| Robustness to noise and lines | – | **Not relied on:** that project itself notes two faults in it |
| Two overlapping scans per folio | Looked at the pictures | **Differs,** see [below](#two-openings-not-one) |

## Reading of years on ARDIS

Three small networks, about 0.4 to 0.5 million parameters, trained on 10,000 ready-cut years from 1891 to 1978. Called `ardis-m0` to `ardis-m2` here, since M0 to M2 mean other things in this project.

![Years](../figures/ardis_years.png)

| Whole year right, % | `ardis-m0`: four classifiers | `ardis-m1`: one shared classifier | `ardis-m2`: recurrent, CTC |
|---|---|---|---|
| Other parishes, mean of 3 seeds ± sd (n = 1,495, 36 groups) | 90.90 ± 0.35 | **93.38 ± 0.81** | 92.20 ± 0.50 |
| Difference from `ardis-m0`, by seed | – | +1.9, +3.6, +1.9; every interval above 0 | +1.1, +1.3, +1.5; every interval includes 0 |
| Trained on two parts, tested on the third (n = 1,520) | 88.3 | 88.8 | 86.9 |
| Years never seen, each digit known in its place (n = 1,418) | 30.8 [27.8, 34.0] | **69.5** [66.0, 72.7] | 37.1 [34.1, 40.0] |
| 1890s or 1930s left out | 0 | 0 | 0 |
| Errors among the 10% least sure | 57 to 63 | 62 to 64 | 36 to 42 |
| Calibration error, by seed | 0.023, 0.015, 0.015 | 0.011, 0.017, 0.010 | 0.197, 0.069, 0.080 |

- **What it shows:** accuracy on familiar years says little about other years. A digit that never stood in a place in training is never read there. A shared classifier helps with new combinations, not with new digits.
- **What it does not show:** anything about reading whole dates, cells cut from tables, or years before 1891.
- **A detail to correct in quoting:** the earlier report gives the calibration error 0.197 for `ardis-m2`. That is seed 1; the other two have 0.069 and 0.080.
- The test part had been looked at in an earlier sprint of that project. Nothing was tuned on it, by its own account.

### On the ledger

The networks were tried on birth years of ledger 07393. Many of their answers are years 19xx, which cannot stand in a book that ends in 1884. **They do not carry over.** No figures are given: those outputs were made beside register data and are restricted.

### What it means for dates

1. **Coverage first.** Before `fin` is adapted, count which digits stand in which place in the learning material, and report results for years inside and outside that range apart.
2. **Order of comparison.** A specialised classifier can be compared on years alone, after the year has been cut out ([design](../experiments/specialised-reader-design.md)). It is a side question: `fin` already ends with the right year in 88% of the dates with a full year, and days and months are the weak part.
3. **Confidence.** It ranked errors well on familiar years and badly on new ones. Confidence learned on Finnish dates should not be trusted on Swedish pages before it has been checked there.

ARDIS may not be passed on. Its pictures, file names, weights trained on it and predictions per picture stay on the owner's computer.

## Finding cells in ledger 07393

![Versions](../figures/ledger_versions.png)

| | v1 | v2 | v3 |
|---|---|---|---|
| Idea | Column template, chain over row rulings | The same, repaired after a failure | Printed row numbers say where rulings must lie; three bands; flags |
| Folios read, cells | 14, 378 | 15, 405 | 15, 405 |
| Row numbers right, on folios 2, 4, 8 and 9 | 76 of 81; folio 2 failed whole | 99 of 108 | 101 of 108, but v3 uses those numbers itself |
| Mean error of row lines, folios 10 and 13 (55 lines) | 2.3 pixels, 16 over 4 | the same | 0.7, none over 4 |
| Mean error, folios 11, 12 and 14 (61 lines) | 1.8, 12 over 4 | the same | 0.5, 2 over 4 |
| Kind of evidence | Row numbers **held out**; lines measured later | Development | Development. The second set of references was made after v3 was fixed, but the folios had been seen |

- Failures that drove the changes: strokes through entries are stronger than dotted rulings and lie 4 to 9 pixels above them; a header lost in a shadow; two persons on one row; the last row at the edge of the picture.
- v3 marks 380 of 405 cells as consistent. One wrong cell of 57 was among them. **Consistent is not correct.**
- 63 cells look empty and 42 may hold a second person. No person has checked these flags.
- Rendering the PDF at a higher resolution adds nothing: it holds one JPEG of 100 pixels per inch.
- **All references were made by an agent.** No cell has been transcribed or checked by a person. A blind sample of 100 cells was drawn and never reviewed.

### Two openings, not one

The earlier notes describe a folio as one spread, stitched from overlapping scans with a title that is cut and doubled. Looking at folios 1, 4, 5, 8, 9, 12 and 15 gives another reading:

![Anatomy](../figures/ledger_anatomy.jpg)

- There are **four panels:** columns 1 to 9, 10 to 21, 22 to 28 and 29 to 41. Between the first two and the last two lies a fold with binding thread.
- Between columns 21 and 22 two photographs meet: the ruling and the lower edge jump, and row numbers are printed on both sides.
- The title is printed twice because it stands once on each opening. On some folios it is cut at the fold as well, so the two pages of one opening may also be separate pictures.

This is **our reading of the pictures**, not confirmed by the archive. The consequence is practical: one logical table of 41 columns lies on four pages of a book, and rows must be joined by number, not by following a line.

## What was not finished there

| Matter | State |
|---|---|
| Sprint 1.6: code, reports and figures | Done, waiting for review, uncommitted |
| Blind review of 100 ledger cells | Tool made, never used |
| Request to the city archive for more volumes | Drafted, **not sent** |
| Publication review of register statistics | Open. Until then they are restricted |
| Active learning for years | Design only; moved to this project |
| DIDA, digits from 1800 to 1940 | Found, never checked |
