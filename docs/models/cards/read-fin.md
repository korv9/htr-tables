# fin: TrOCR of the National Archives of Finland

`Kansallisarkisto/multicentury-htr-model`, revision `fe70dcf3`. Reads Finnish and Swedish handwriting from several centuries.

**Evidence:** exploratory, frozen recipes, evaluation folds 2 and 3 of the training pages. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** A general reader from the same archives reads dates in table cells without adaptation.
- **Problem addressed:** Cells had a place but no text.
- **Architecture or algorithm:** TrOCR large: a picture encoder and a text decoder. 2.2 GB.
- **Design rationale:** Same country, both languages, open licence. [Candidates](../../research/handwriting-models.md).
- **Inputs and outputs:** The picture of one cell in; one line of text and a confidence out. No references, no form, no list of dates.
- **Dataset and splits:** Read here: 4,063 cells, 126 pages, 69 source groups. Its makers name over 913,000 lines from the 16th to the 20th century. Whether its makers trained on these pages is unknown. **If it has, the result is too good.**
- **Training procedure:** None by us. Used as published.
- **Hyperparameters:** Seven cuts and three other changes compared on fold 4. Chosen: as HTRflow cuts, greedy.
- **Preprocessing and postprocessing:** Everything outside the polygon is made white; the crop is stretched to 192 × 1,024. The text is never corrected.
- **Evaluation methodology:** [Extension 1.5.7](../../experiments/extension-1.5.7.md), frozen before the evaluation folds were read.
- **Quantitative results:** The best of three, on every form of date with enough cells.

<!-- generated: results -->
| Reader | Idea | Digits right, annotated cells (`oracle`) | Date right, same cells | Digit error rate, same cells | Delivered, automatic chain | $ per 1,000 cells, L4 | Status |
|---|---|---|---|---|---|---:|---|
| [fin](read-fin.md) | TrOCR of the National Archives of Finland | 64.1% [58.0, 68.8] | 60.7% | 14.1% | 51.8% [45.0, 57.2] | 0.0082 | **Proposed reader** |
| [lion](read-lion.md) | TrOCR of Riksarkivet, letter by letter | 48.8% [42.7, 54.4] | 40.0% | 19.2% | 39.0% [32.9, 44.4] | 0.0090 | Not chosen |
| [ctc](read-ctc.md) | PP-OCRv6 medium, a small CTC model | 25.1% [19.3, 30.0] | 20.4% | 28.4% | 21.9% [16.6, 26.5] | 0.0025 | Not chosen |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from 10,000 draws of source groups, which weigh as 21.5 equal ones.
- **Baseline comparisons:** +15.3 points of cells with all digits right over `lion` [12.1, 18.6], +39.0 over `ctc` [35.3, 42.6].
- **Ablations:** 20% margin −4 points, 30% −10, proportions kept −6 (development).
- **Failure analysis:** Loses digits (1,511) more often than it mistakes them (929). Days and months are weak, years strong. Drops ditto marks. Answers nothing in 155 cells, some of them clear, and is sure of it.
- **Known limitations:** Confidence is 0.31 too high on average. Two of five dates are still wrong or incomplete.
- **Generalization evidence:** Two collections, dates only; [table](#swedish-and-finnish-dates) below. From volume to volume the share differs widely.
- **Training and inference cost:** Reading: about $0.008 per 1,000 cells on an L4, start included; 41 cells per second.
- **Hardware requirements:** A GPU with 6 GB at a batch of 64. On a processor: not measured.
- **Reproducibility:** Revision and hashes pinned in `readers.py`. Two ways of decoding gave the same text on every development cell.
- **Licensing:** Weights Apache-2.0. Images may not be redistributed. Weights are not in this repository.
- **Experiment and commit references:** [0032](../../experiments/0032-cutting-cells.md), [0033](../../experiments/0033-reading-dates.md), [0034](../../experiments/0034-confidence-and-review.md). Sprint 1.5.7.
- **Model-selection decision:** **Proposed** as reader for dates ([ADR 0023](../../adr/0023-reader-for-dates.md)). Waits for the owner.
- **Lessons learned:** What the reader was trained on matters more than how the cell is cut.

## Swedish and Finnish dates

Sprint 1.5.10, frozen cut (lower three quarters of DARE cells), `exploratory` ([0035](../../experiments/0035-dates-across-datasets.md)). Best on Swedish dates as well: +5.4 points over `lion` [2.6, 8.1], +21.5 over `ctc` [17.1, 25.6]. **Proposed for fine-tuning** ([ADR 0026](../../adr/0026-fine-tune-the-finnish-reader.md)).

<!-- generated: dates -->
| Reader | Swedish dates right (DARE) | Characters / digits wrong | Finnish dates right (folds 2 and 3, `oracle` cells) | Characters / digits wrong | $ per 1,000 Swedish cells, L4, loading left out |
|---|---|---|---|---|---:|
| [fin](read-fin.md) | 78.0% [71.8, 83.1] | 7.5% / 7.2% | 61.0% [54.5, 66.1] | 15.1% / 13.8% | 0.0082 |
| [lion](read-lion.md) | 72.6% [66.5, 78.0] | 8.7% / 8.6% | 40.4% [33.3, 47.5] | 22.6% / 19.0% | 0.0068 |
| [ctc](read-ctc.md) | 56.5% [50.9, 61.5] | 12.5% / 10.6% | 20.5% [15.0, 25.3] | 30.8% / 28.2% | 0.0018 |
<!-- end -->

![Examples](../../figures/dates_examples.png)

## Guided by the calendar

Sprint 1.5.10.2, `exploratory` ([0037](../../experiments/0037-dates-written-by-the-calendar.md)). +8.1 points on Swedish cells [5.8, 10.6], +6.8 on Finnish ones [4.4, 8.9], without training. **Proposed for columns of dates** ([ADR 0027](../../adr/0027-guided-reading-of-dates.md)).

<!-- generated: guided -->
| Reader | Swedish, as published | Swedish, guided | Finnish, as published | Finnish, guided |
|---|---|---|---|---|
| [fin](read-fin.md) | 78.0% [71.8, 83.1] | 86.0% [80.1, 90.6] | 57.5% [52.0, 62.0] | 64.3% [58.8, 68.8] |
| [lion](read-lion.md) | 72.6% [66.5, 78.0] | 84.4% [78.7, 89.1] | 39.2% [32.6, 45.6] | not read |
| [tab](read-tab.md) | not read | 78.8% [71.9, 84.3] | not read | not read |
<!-- end -->
