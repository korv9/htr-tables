# ledger-v3: rules for the Stockholm ward ledger

Classical image processing made for one printed form. **Not comparable with any other model here:** other material, other truth, and it knows the form.

**Evidence:** development, on folios that had all been seen. References by an agent, not by people. Held-out test: **not evaluated**.

- **Research hypothesis:** Printed row numbers give rows that strokes through entries cannot move.
- **Problem addressed:** Strokes 4 to 9 pixels above dotted rulings were taken for rulings.
- **Architecture or algorithm:** Column template over rulings in four bands; double rule above the header; one chain for 27 rows, drawn towards places predicted from the numbers; straight lines fitted over three bands. No learning.
- **Design rationale:** The form is known, so its measures can carry what the picture does not show.
- **Inputs and outputs:** The JPEG of a folio and a `LedgerForm` in; a `CellPage` with columns 1 to 7, 27 rows, confidence and flags out.
- **Dataset and splits:** Ledger 07393, 15 folios. Made on folios 10 and 13, measured on 11, 12 and 14 after the geometry was fixed.
- **Training procedure:** None. Settings were chosen by hand on this ledger.
- **Hyperparameters:** In `ledger.WARD_LEDGER` and at the functions that use them. The offset between number and ruling was changed twice after looking at references.
- **Preprocessing and postprocessing:** Adaptive threshold, gaps of 9 pixels closed. The picture is not rescaled.
- **Evaluation methodology:** Distance between found and referenced row lines at the birth-year column; "wrong" is over 4 pixels.
- **Quantitative results:** Two of 61 row lines wrong on folios 11, 12 and 14, the largest error 5.1 pixels.

<!-- generated: results -->
| Version | Folios read | Cells with consistent lines | Row lines, folios 10 and 13: mean error, over 4 pixels | Row lines, folios 11, 12 and 14: the same |
|---|---|---|---|---|
| v1 | 14 of 15 | 362 of 378 | 2.3 pixels, 16 of 55 | 1.8 pixels, 12 of 61 |
| v2 | 15 of 15 | 386 of 405 | 2.3 pixels, 16 of 55 | 1.8 pixels, 12 of 61 |
| v3 | 15 of 15 | 380 of 405 | 0.7 pixels, 0 of 55 | 0.5 pixels, 2 of 61 |
<!-- end -->

- **Statistical uncertainty:** One volume, so no interval has a meaning beyond it.
- **Baseline comparisons:** Versions v1 and v2, in the table.
- **Ablations:** In the earlier project: median and strongest line as offsets each failed on one folio.
- **Failure analysis:** One wrong cell of 57 was marked consistent. The last row can lie at the edge of the picture.
- **Known limitations:** One form, one resolution, columns 1 to 7 of 41. Flags for a second person, cut writing, strokes and little ink have not been checked by a person.
- **Generalization evidence:** **None.** A page of another form should be refused, which is tested on empty pictures only.
- **Training and inference cost:** About 2.4 s per folio on this processor, reading of flags for all seven columns included.
- **Hardware requirements:** None.
- **Reproducibility:** The port gives 405 of 405 stored cells: corners within 0.05 pixels, same confidence and same flags. Run three times.
- **Licensing:** Own code, Apache-2.0. Scans CC BY, Stockholms stadsarkiv via Stockholmskällan.
- **Experiment and commit references:** `swedish-historical-htr`, Sprints 1.4 and 1.5, `606b862`. Ported in Sprint 1.5.8. [Previous research](../../research/previous-research.md).
- **Model-selection decision:** Special tool for the Swedish demonstration and upper reference S0 in the [Swedish protocol](../../experiments/swedish-validation-protocol-v1.md). Not a candidate for incumbent.
- **Lessons learned:** Printed numbers are safer anchors than rulings. Lines that agree with each other can still be wrong together.
