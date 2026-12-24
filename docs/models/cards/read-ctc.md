# ctc: PP-OCRv6 medium of the National Archives of Finland

`Kansallisarkisto/multicentury-ppocrv6-medium`, revision `01a6a541`. A small reader without a language part.

**Evidence:** exploratory, frozen recipes, evaluation folds 2 and 3 of the training pages. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** A small reader that leans on no language, trained partly on table cells and digit strings, does well on dates.
- **Problem addressed:** Cells had a place but no text.
- **Architecture or algorithm:** PP-OCRv6 medium with CTC, run with ONNX. 77 MB.
- **Design rationale:** The contrast to two large readers that lean on language.
- **Inputs and outputs:** The picture of one cell in; one line of text and a confidence out. No references, no form, no list of dates.
- **Dataset and splits:** Read here: 4,063 cells, 126 pages, 69 source groups. Its makers name 1.45 million lines, 6.7% of them table cells and 3.3% made digit strings. Whether its makers trained on these pages is unknown.
- **Training procedure:** None by us. Used as published.
- **Hyperparameters:** Fifteen cuts and changes compared on fold 4. Chosen: box with 10% margin, at least 320 pixels wide.
- **Preprocessing and postprocessing:** 48 pixels high, padded to the right. Written here after the published settings. The text is never corrected.
- **Evaluation methodology:** [Extension 1.5.7](../../experiments/extension-1.5.7.md), frozen before the evaluation folds were read.
- **Quantitative results:** Last of three, by far.

<!-- generated: results -->
| Reader | Idea | Digits right, annotated cells (`oracle`) | Date right, same cells | Digit error rate, same cells | Delivered, automatic chain | $ per 1,000 cells, L4 | Status |
|---|---|---|---|---|---|---:|---|
| [fin](read-fin.md) | TrOCR of the National Archives of Finland | 64.1% [58.0, 68.8] | 60.7% | 14.1% | 51.8% [45.0, 57.2] | 0.0082 | **Proposed reader** |
| [lion](read-lion.md) | TrOCR of Riksarkivet, letter by letter | 48.8% [42.7, 54.4] | 40.0% | 19.2% | 39.0% [32.9, 44.4] | 0.0090 | Not chosen |
| [ctc](read-ctc.md) | PP-OCRv6 medium, a small CTC model | 25.1% [19.3, 30.0] | 20.4% | 28.4% | 21.9% [16.6, 26.5] | 0.0025 | Not chosen |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from 10,000 draws of source groups, which weigh as 21.5 equal ones.
- **Baseline comparisons:** −39.0 points against `fin` [−42.6, −35.3].
- **Ablations:** 1,536 pixels wide as published: +1 point within the noise, four times slower (development).
- **Failure analysis:** Loses digits: 4,082 of 18,590, day ones most often. A reader that goes from left to right cannot hold a day written above its month; that is an explanation, not a test.
- **Known limitations:** Stacked fractions. Confidence is 0.46 too high on average.
- **Generalization evidence:** One collection, dates only. From volume to volume the share differs widely.
- **Training and inference cost:** Reading: about $0.0025 per 1,000 cells on an L4; 196 cells per second. On this processor 0.7 s per cell.
- **Hardware requirements:** None needed. A GPU makes it fast.
- **Reproducibility:** Revision and hashes pinned in `readers.py`. Run once.
- **Licensing:** Weights Apache-2.0. Images may not be redistributed. Weights are not in this repository.
- **Experiment and commit references:** [0032](../../experiments/0032-cutting-cells.md), [0033](../../experiments/0033-reading-dates.md), [0034](../../experiments/0034-confidence-and-review.md). Sprint 1.5.7.
- **Model-selection decision:** **Not chosen.** Rejected as a voter too.
- **Lessons learned:** Cheap and quick does not help when the form of the writing does not fit. Splitting day and month before reading was not tried.
