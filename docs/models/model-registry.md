# Model registry

One row per model. The table is written by `python -m htr_tables.model_docs write` from `MODELS` in that module and the stored results. Do not edit it by hand.

"Nested folds" are five outer folds of the training split, 855 printed and 397 hand-drawn pages. "One fold" is a pilot and cannot be compared with the others. No model has been scored on the sealed test split.

<!-- generated: registry -->
| Model | Idea | Sprint, commit | Evidence | F1, printed / hand-drawn | Whole pages | Status |
|---|---|---|---|---|---|---|
| [M0](cards/m0.md) | Connected rulings are tables | 1.2, 8262ea1 | nested folds | 0.470 / 0.504 | 0.0% / 1.3% | Superseded by M0+ |
| [M0+](cards/m0-plus.md) | Slanted lines over 32 bands, with rules | 1.2, 8262ea1 | nested folds | 0.825 / 0.793 | 8.8% / 11.1% | Baseline |
| [M1](cards/m1.md) | Copy the best annotated reference | 1.3, 1e97775 | nested folds | 0.882 / 0.591 | 45.6% / 0.0% | Superseded by M2-5 |
| [M2](cards/m2.md) | Let the best references vote | 1.4, 87108d2 | nested folds | 0.890 / 0.594 | 48.8% / 0.0% | Superseded by M2-5 |
| [M2-5](cards/m2.md) | Five equal votes | 1.4, 87108d2 | nested folds | 0.892 / 0.588 | 50.2% / 0.0% | Part of M3 and M6b-P4 |
| [M3](cards/m3.md) | Choose M0+ or M2-5 per page | 1.5, 7a2948e | nested folds | 0.901 / 0.792 | 47.9% / 11.1% | Best method without a network |
| [M4a](cards/m4.md) | Union of lines | 1.5.1, 35d05e5 | nested folds | 0.895 / 0.685 | 36.0% / 0.0% | Rejected |
| [M4b](cards/m4.md) | Each line judged alone | 1.5.1, 35d05e5 | nested folds | 0.910 / 0.794 | 34.6% / 11.6% | Rejected |
| [M4c](cards/m4.md) | Best path through the lines | 1.5.1, 35d05e5 | nested folds | 0.920 / 0.795 | 49.6% / 10.6% | Gate missed; its search is used by M6 |
| [M5](cards/m5.md) | Learned values for the lines of M4 | 1.5.2, b30af5e | nested folds | 0.922 / 0.799 | 46.2% / 11.6% | Rejected |
| [M6a](cards/m6a.md) | U-Net from scratch | 1.5.2, b30af5e | one fold | 0.965 / 0.894 | 58.5% / 36.7% | Pilot only |
| [M6b](cards/m6b.md) | U-Net on a pretrained encoder | 1.5.3, 2f48893 | nested folds | 0.941 / 0.882 | 59.5% / 37.8% | Network of the incumbent |
| [M6b-P1](cards/m6b-p1.md) | Rule for dividing tables | 1.5.4, 6fb8493 | nested folds | 0.911 / 0.893 | 55.9% / 39.6% | Rejected |
| [M6b-P2](cards/m6b-p2.md) | Whole hypotheses, geometry | 1.5.4, 6fb8493 | nested folds | 0.956 / 0.904 | 61.8% / 39.0% | Fallback without references |
| [M6b-P3](cards/m6b-p3.md) | P2 with votes of references | 1.5.4, 6fb8493 | nested folds | 0.963 / 0.918 | 62.6% / 39.6% | Alternative, level with P4 |
| [M6b-P4](cards/m6b-p4.md) | Regression: one table or two | 1.5.4, 6fb8493 | nested folds | 0.960 / 0.925 | 62.2% / 40.3% | **Incumbent** (experimental) |
| [M6b-bands](cards/m6b-bands.md) | Second look in 8 to 64 bands | 1.5.4, 6fb8493 | nested folds | 0.941 / 0.883 | 59.5% / 37.5% | Rejected |
<!-- end -->

**In use:** M6b-P4, the experimental incumbent by the owner's decision ([ADR 0020](../adr/0020-divide-by-whole-hypotheses.md)). Without references: M6b-P2. M6b-P3 is an alternative that is level with P4.

## Rows and trust

Parts that work on the columns of M6b-P4, end to end and without annotations. Same pages and folds. *Linked* cells have the right person and variable ([definitions](../cell-evaluation.md)).

<!-- generated: rows -->
| Rows | Idea | Row F1 at 0.50 | Row F1 at 0.75 | Correct cells | Linked cells | Status |
|---|---|---|---|---|---|---|
| [R0](cards/rows-rules.md) | Every clear ruling is a row line | 0.776 / 0.703 | 0.553 / 0.446 | 1.4% / 8.0% | 33.4% / 24.2% | Reference |
| [R1](cards/rows-rules.md) | Best chain of rulings with even spacing | 0.788 / 0.711 | 0.570 / 0.457 | 7.3% / 8.1% | 33.8% / 24.1% | Rejected |
| [R2](cards/rows-rules.md) | R1, and no writing across a row line | 0.803 / 0.719 | 0.602 / 0.505 | 14.8% / 9.7% | 35.6% / 26.8% | Fallback without training data |
| [R3](cards/rows-r3.md) | The same chain, evidence weighed by boosted trees | 0.862 / 0.812 | 0.742 / 0.663 | 34.5% / 17.1% | 45.1% / 37.2% | **Baseline for rows** |
<!-- end -->

### Pilot of a network for rows

One outer fold, 248 pages, one seed. **Do not compare with the table above,** which has five folds. R3 is shown on the same pages.

<!-- generated: rows-pilot -->
| Rows | Row F1 at 0.50 | Row F1 at 0.75 | Row number right | Correct cells | Linked cells | Wrong person |
|---|---|---|---|---|---|---|
| [R3](cards/rows-r3.md) | 0.867 / 0.805 | 0.754 / 0.655 | 63.0% / 38.0% | 35.1% / 19.1% | 46.0% / 35.1% | 0.0% / 0.9% |
| [R4](cards/rows-r4.md) | 0.852 / 0.812 | 0.742 / 0.685 | 64.5% / 44.7% | 36.1% / 24.9% | 47.0% / 40.6% | 0.0% / 1.0% |
| Annotated rows (`oracle`) | 0.996 / 0.982 | 0.996 / 0.982 | 100.0% / 98.6% | 85.9% / 75.1% | 85.9% / 74.5% | 0.0% / 0.9% |
<!-- end -->

R4 is **not adopted**: three of five frozen rules failed ([0029](../experiments/0029-neural-rows.md)).

A check of the number of columns against similar pages was tried too ([0030](../experiments/0030-number-of-columns.md)). Its repair is **rejected**, its flag met its rule on printed pages. It is a rule on top of M6b-P4 and has no card.

[Cell trust](cards/cell-trust.md) judges how sure each cell is. **Rejected** for skipping review: no cell is safe enough by the frozen rule.

[Review risk](cards/review-risk.md) orders dates for checking by meaning and place. **Not adopted** over a one-line rule; kept as an option for silent errors.

## Readers of handwriting

Published models, **not trained by us**. Dates only: 4,063 cells of evaluation folds 2 and 3. The first two scores use annotated cells and say what the reader can do; *delivered* is the automatic chain with the right person and variable ([0033](../experiments/0033-reading-dates.md)).

<!-- generated: readers -->
| Reader | Idea | Digits right, annotated cells (`oracle`) | Date right, same cells | Digit error rate, same cells | Delivered, automatic chain | $ per 1,000 cells, L4 | Status |
|---|---|---|---|---|---|---:|---|
| [fin](cards/read-fin.md) | TrOCR of the National Archives of Finland | 64.1% [58.0, 68.8] | 60.7% | 14.1% | 51.8% [45.0, 57.2] | 0.0082 | **Proposed reader** |
| [lion](cards/read-lion.md) | TrOCR of Riksarkivet, letter by letter | 48.8% [42.7, 54.4] | 40.0% | 19.2% | 39.0% [32.9, 44.4] | 0.0090 | Not chosen |
| [ctc](cards/read-ctc.md) | PP-OCRv6 medium, a small CTC model | 25.1% [19.3, 30.0] | 20.4% | 28.4% | 21.9% [16.6, 26.5] | 0.0025 | Not chosen |
<!-- end -->

Whole dates of two datasets, with the cuts frozen for each ([0035](../experiments/0035-dates-across-datasets.md)):

<!-- generated: dates -->
| Reader | Swedish dates right (DARE) | Characters / digits wrong | Finnish dates right (folds 2 and 3, `oracle` cells) | Characters / digits wrong | $ per 1,000 Swedish cells, L4, loading left out |
|---|---|---|---|---|---:|
| [fin](cards/read-fin.md) | 78.0% [71.8, 83.1] | 7.5% / 7.2% | 61.0% [54.5, 66.1] | 15.1% / 13.8% | 0.0082 |
| [lion](cards/read-lion.md) | 72.6% [66.5, 78.0] | 8.7% / 8.6% | 40.4% [33.3, 47.5] | 22.6% / 19.0% | 0.0068 |
| [ctc](cards/read-ctc.md) | 56.5% [50.9, 61.5] | 12.5% / 10.6% | 20.5% [15.0, 25.3] | 30.8% / 28.2% | 0.0018 |
<!-- end -->

Readers that may only write what is a date in the order of the form ([0037](../experiments/0037-dates-written-by-the-calendar.md)). [tab](cards/read-tab.md), a reader for table cells, was added here. The Finnish cells are 964 of the same folds:

<!-- generated: guided -->
| Reader | Swedish, as published | Swedish, guided | Finnish, as published | Finnish, guided |
|---|---|---|---|---|
| [fin](cards/read-fin.md) | 78.0% [71.8, 83.1] | 86.0% [80.1, 90.6] | 57.5% [52.0, 62.0] | 64.3% [58.8, 68.8] |
| [lion](cards/read-lion.md) | 72.6% [66.5, 78.0] | 84.4% [78.7, 89.1] | 39.2% [32.6, 45.6] | not read |
| [tab](cards/read-tab.md) | not read | 78.8% [71.9, 84.3] | not read | not read |
<!-- end -->

**Trained by us**, on Finnish dates only ([0039](../experiments/0039-learning-from-finnish-dates.md), [0040](../experiments/0040-what-the-reader-forgets.md)). 1,073 Finnish cells of source groups that no reader had met here, and the Swedish cells above:

<!-- generated: tuned -->
| Reader | Finnish, plain | Finnish, guided | Swedish, plain | Swedish, guided |
|---|---|---|---|---|
| [fin](cards/read-fin.md), as published | 58.4% [53.6, 63.1] | 66.0% [61.5, 70.9] | 78.0% [71.8, 83.1] | 86.0% [80.1, 90.6] |
| [fin-dates](cards/read-fin-dates.md), trained | 71.9% [67.5, 76.5] | 71.5% [66.8, 76.5] | 32.4% [27.9, 36.8] | 73.7% [67.1, 79.4] |
| [fin-dates](cards/read-fin-dates.md), half-way | 72.4% [68.2, 77.0] | 72.2% [67.9, 77.1] | 70.4% [64.7, 75.5] | 87.8% [82.6, 91.9] |
| [fin-dates](cards/read-fin-dates.md), all weights trained | 80.7% [77.1, 84.3] | 80.2% [76.5, 84.0] | 15.3% [12.2, 18.6] | 58.1% [50.7, 65.1] |
<!-- end -->

Whether the makers trained on these pages is unknown.

## Made for one source

[ledger-v3](cards/ledger-v3.md) finds columns 1 to 7 of the Stockholm ward ledger by rules that know the form. Ported in Sprint 1.5.8 with the same results as before. It is the upper reference S0 of the [Swedish protocol](../experiments/swedish-validation-protocol-v1.md) and is compared with no other model here.

The three networks for years of the earlier project (`ardis-m0` to `ardis-m2`) were not taken over. What they showed: [previous research](../research/previous-research.md). They have nothing to do with M0 to M2.

Planned, not built: M7, references as input to the network ([design](../experiments/m7-design.md)). It gets a card when it exists.

## Words, not dates

Names, places and occupations in 695 Finnish development cells of 38 volumes, letters wrong: `fin` 11.1%, `lion` 13.9%, `tab` 14.4%, `ctc` 33.3% ([0046](../experiments/0046-names-occupations-places.md)). `fin` is also nearest to a reading by eye of names in the Swedish ward ledger, with 14.7% ([0048](../experiments/0048-names-in-the-ward-ledger.md)).

## Text to codes

| Model | Idea | Result | Status |
|---|---|---|---|
| [OccCANINE](cards/occ-canine.md) | Published model, letter by letter, title to HISCO code | 79.7% [70.1, 86.9] of Swedish strikes on correct text, 76.4% with one letter in ten wrong | Suggestion beside the text |
