# lion: Swedish Lion, TrOCR of Riksarkivet

`Riksarkivet/swedish-lion-trocr-large-handwritten-char`, revision `211e6b9c`. Writes letter by letter. Runs in HTRflow as it is.

**Evidence:** exploratory, frozen recipes, evaluation folds 2 and 3 of the training pages. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** A reader that works letter by letter suits digits better than one that works with pieces of words.
- **Problem addressed:** Cells had a place but no text.
- **Architecture or algorithm:** TrOCR large with single letters as output. 2.0 GB.
- **Design rationale:** The reader that Riksarkivet itself publishes for HTRflow.
- **Inputs and outputs:** The picture of one cell in; one line of text and a confidence out. No references, no form, no list of dates.
- **Dataset and splits:** Read here: 4,063 cells, 126 pages, 69 source groups. Its makers name about 1.7 million Swedish lines, mostly 17th to 19th century. Overlap is unlikely and not excluded.
- **Training procedure:** None by us. Used as published.
- **Hyperparameters:** Fifteen cuts and changes compared on fold 4. Chosen: as HTRflow cuts, greedy.
- **Preprocessing and postprocessing:** Everything outside the polygon is made white; the crop is stretched to 192 × 1,024. The text is never corrected.
- **Evaluation methodology:** [Extension 1.5.7](../../experiments/extension-1.5.7.md), frozen before the evaluation folds were read.
- **Quantitative results:** Second of three.

<!-- generated: results -->
| Reader | Idea | Digits right, annotated cells (`oracle`) | Date right, same cells | Digit error rate, same cells | Delivered, automatic chain | $ per 1,000 cells, L4 | Status |
|---|---|---|---|---|---|---:|---|
| [fin](read-fin.md) | TrOCR of the National Archives of Finland | 64.1% [58.0, 68.8] | 60.7% | 14.1% | 51.8% [45.0, 57.2] | 0.0082 | **Proposed reader** |
| [lion](read-lion.md) | TrOCR of Riksarkivet, letter by letter | 48.8% [42.7, 54.4] | 40.0% | 19.2% | 39.0% [32.9, 44.4] | 0.0090 | Not chosen |
| [ctc](read-ctc.md) | PP-OCRv6 medium, a small CTC model | 25.1% [19.3, 30.0] | 20.4% | 28.4% | 21.9% [16.6, 26.5] | 0.0025 | Not chosen |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from 10,000 draws of source groups, which weigh as 21.5 equal ones.
- **Baseline comparisons:** −15.3 points against `fin` [−18.6, −12.1], +23.7 over `ctc` [20.0, 27.1].
- **Ablations:** 30% margin −13 points, proportions kept −18, four beams +1.7 at twice the time (development).
- **Failure analysis:** Puts letters in 247 answers. Weak on dates with a year: 43% and 37%, day and month alone 59%.
- **Known limitations:** Made for lines of Swedish text. Confidence is 0.42 too high on average.
- **Generalization evidence:** Two collections, dates only; [table](#swedish-and-finnish-dates) below. From volume to volume the share differs widely.
- **Training and inference cost:** Reading: about $0.009 per 1,000 cells on an L4; 37 cells per second. On a processor in HTRflow 3.8 s per cell.
- **Hardware requirements:** A GPU with 5 GB at a batch of 64.
- **Reproducibility:** Revision and hashes pinned in `readers.py`. In HTRflow on another computer 19 of 23 cells got the same text as on Modal; crops differ by whole pixels and the GPU ran in half precision.
- **Licensing:** Weights CC-BY-4.0: name Riksarkivet. Images may not be redistributed. Weights are not in this repository.
- **Experiment and commit references:** [0032](../../experiments/0032-cutting-cells.md), [0033](../../experiments/0033-reading-dates.md), [0034](../../experiments/0034-confidence-and-review.md). Sprint 1.5.7.
- **Model-selection decision:** **Not chosen** for dates. Used for the [trial in HTRflow](../../htrflow-cells.md), where it runs without changes.
- **Lessons learned:** Working letter by letter did not make it better at digits. The comparison is not clean, since the readers differ in much else.

## Swedish and Finnish dates

Sprint 1.5.10, frozen cut (lower three quarters of DARE cells), `exploratory` ([0035](../../experiments/0035-dates-across-datasets.md)). Second on Swedish dates, 5.4 points behind `fin` [2.6, 8.1]: far closer than on Finnish cells.

<!-- generated: dates -->
| Reader | Swedish dates right (DARE) | Characters / digits wrong | Finnish dates right (folds 2 and 3, `oracle` cells) | Characters / digits wrong | $ per 1,000 Swedish cells, L4, loading left out |
|---|---|---|---|---|---:|
| [fin](read-fin.md) | 78.0% [71.8, 83.1] | 7.5% / 7.2% | 61.0% [54.5, 66.1] | 15.1% / 13.8% | 0.0082 |
| [lion](read-lion.md) | 72.6% [66.5, 78.0] | 8.7% / 8.6% | 40.4% [33.3, 47.5] | 22.6% / 19.0% | 0.0068 |
| [ctc](read-ctc.md) | 56.5% [50.9, 61.5] | 12.5% / 10.6% | 20.5% [15.0, 25.3] | 30.8% / 28.2% | 0.0018 |
<!-- end -->

![Examples](../../figures/dates_examples.png)

## Guided by the calendar

Sprint 1.5.10.2, `exploratory` ([0037](../../experiments/0037-dates-written-by-the-calendar.md)). +11.8 points on Swedish cells [9.3, 14.5]. Guided it is nearly as good as `fin` there.

<!-- generated: guided -->
| Reader | Swedish, as published | Swedish, guided | Finnish, as published | Finnish, guided |
|---|---|---|---|---|
| [fin](read-fin.md) | 78.0% [71.8, 83.1] | 86.0% [80.1, 90.6] | 57.5% [52.0, 62.0] | 64.3% [58.8, 68.8] |
| [lion](read-lion.md) | 72.6% [66.5, 78.0] | 84.4% [78.7, 89.1] | 39.2% [32.6, 45.6] | not read |
| [tab](read-tab.md) | not read | 78.8% [71.9, 84.3] | not read | not read |
<!-- end -->
