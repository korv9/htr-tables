# Exploratory Extension 1.5.15

**Status:** written on 2026-12-24, before any signal was combined or measured on evaluation cells in this form. Hash: [0043](0043-which-dates-to-check.md). Known beforehand from [0034](0034-confidence-and-review.md), [0036](0036-quality-of-date-cells.md) and [0038](0038-groups-of-alike-cells.md): how well confidence alone, flags and distance do one by one.

**Question:** which dates should a person check first, and is it better to check cells or whole tables?

The answers judged are those of `fin` under the guide, as published. Nothing is read again.

| Signal | Swedish (DARE) | Finnish |
|---|---|---|
| `confidence` of the guided answer, and its least sure sign | Yes | Yes |
| `free`: the same reader without guide says the same; its confidence | Yes | Yes |
| `other`: `lion` says the same date; its confidence | Yes, guided | Yes, as published |
| `place`: distance to known cells (encoder of `fin`) | Yes | Yes |
| `look`: contrast, sharpness, writing above, strokes, blank or shifted | Yes | No, made for that form |

Combined by logistic regression, standardised, C = 1, **fitted on development cells only** (355 of DARE, 457 Finnish), judged on cells of other volumes and source groups (744 and 964). Combinations: `confidence` (baseline), + `free`, + `other`, + `place`, + `look`, all, and all without `other` (one reader is cheaper than two).

## Rules

1. **Better than confidence:** the gain in AUROC of the full combination has an interval above 0 (whole volumes drawn 2,000 times), in **both** datasets. The same for each single addition, reported.
2. **Worth a second reader:** all against all without `other`, by the same rule.
3. **Safe to skip review:** as in 1.5.7, a share of answers counts as safe only if at least 95% of it is right by the lower end of the interval.
4. **Cells or tables:** with 10% of the cells to be checked, wrong dates found when whole pages are taken by their mean risk, against single cells by risk. Finnish cells only, as DARE has one cell per page and column. Checking a page together may be quicker per cell; this is **not measured**.

Reported: AUROC, area under precision and recall for wrong dates, expected calibration error, share of all wrong dates found at 5, 10 and 20%, and risk against coverage.

Wrong person and wrong variable cannot be seen by a reader at all: they are errors of rows and columns, counted in [0033](0033-reading-dates.md) and [0028](0028-can-cells-be-trusted.md), and stay outside these numbers.
