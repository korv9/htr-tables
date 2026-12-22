# ADR 0008: How column boundaries are scored

- **Status:** Accepted, 2026-12-22
- **Context:** The primary metric decides what counts as an improvement. It must handle slanted lines and several tables, and must not reward too many lines.
- **Decision:** Pair tables one to one by overlap. Within a pair, match boundaries one to one in the frame of the reference table, using the largest distance along the line. The primary metric is F1 at 2% of table width, averaged over all pages, with structural correctness reported beside it.
- **Alternatives considered:** Matching lines over the whole page (a merged or split table would cost almost nothing). Refusing pairs with IoU below 0.5 (two merged halves would drop to zero). Comparing midpoints only (hides slant). 1% of page width, as in the earlier draft (about 2% of a table that fills half an opening, but stricter for wide tables). GriTS (needs cells and rows, which are out of scope).
- **Evidence:** [Evaluation](../evaluation.md), sections 4 and 6; `benchmark/v1/study.json`.
- **Consequences:** Scores are comparable between image sizes and under tilt. A merged or split table costs about half the page.
- **Limitations:** Two false lines per table still give an F1 of 0.91, so F1 is never reported alone. Curved lines and row structure are not scored.
