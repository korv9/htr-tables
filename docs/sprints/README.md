# Sprint Index

Process: [METHODOLOGY.md](METHODOLOGY.md). Record format: [TEMPLATE.md](TEMPLATE.md). Planned work: [ROADMAP.md](ROADMAP.md).

## Before this repository

| Sprint | Title | Status | Summary |
|---|---|---|---|
| 0.1 | Upstream Ecosystem Research | Completed externally | HTRflow, Workbench, Rask and related repositories studied read-only |
| 0.2 | Literature Review and Dataset Feasibility | Completed externally | Direction changed from active learning to retrieval; see [prior findings](../research/prior-findings.md) |

## tables

| Sprint | Title | Status | Delivery target | Confidence | Summary |
|---|---|---|---|---|---|
| [1.0](tables/1.0-repository-foundation.md) | Repository Foundation and Research Protocol | `VERIFIED` | `local` | `VERIFIED` | Agent instructions, five skills, verification, seven ADRs, draft protocol |
| [1.1](tables/1.1-evaluation-benchmark.md) | Data Contracts, Evaluation Benchmark and Protocol | `VERIFIED` | `local` | `VERIFIED` | Scoring, source groups, folds, statistics, frozen protocol v1 |
| [1.2](tables/1.2-localisation-baselines.md) | Automatic Table Localisation and Classical Baselines | `VERIFIED` | `local` | `VERIFIED` | M0+ reaches F1 0.83 printed and 0.79 hand-drawn; the outline gate was missed |
| [1.3](tables/1.3-joint-retrieval.md) | Robust Layout Retrieval and Joint Geometric Alignment | `VERIFIED` | `local` | `VERIFIED` | M1 raises whole structure right from 9% to 46% on printed pages; worse than M0+ on hand-drawn ones |
| [1.4](tables/1.4-structural-consensus.md) | Multi-Reference Structural Consensus | `VERIFIED` | `local` | `VERIFIED` | Five votes raise whole structure on printed pages by 3 to 5 points; ambiguity, unknown forms and the M3 proposal |
| [1.4.1](tables/1.4.1-modal-infrastructure.md) | Modal Compute and Storage | `VERIFIED` | `local` | `VERIFIED` | Resumable jobs here or on Modal. Same answers, failures repaired. Budget of $25 enforced; T4, L4, A10 and checkpoints tried. Today's work stays local. Made after 1.5 |
| [1.5](tables/1.5-algorithm-selection.md) | Choosing a Method per Page | `VERIFIED` | `local` | `VERIFIED` | M3 protects hand-drawn pages and beats both methods on mixed material (F1 0.867); on known printed forms always M2-5 is better. One threshold is nearly as good as learning |
| [1.5.1](tables/1.5.1-line-fusion.md) | Line-level Structural Fusion | `VERIFIED` | `local` | `VERIFIED` | M4c draws better lines (printed F1 0.920) but no more whole pages than M2-5: gate missed. Finnish images allowed in private cloud. Plan for M5 to M7 |
| [1.5.2](tables/1.5.2-neural-separators.md) | Learned Separators and Neural Segmentation | `VERIFIED` | `local` | `VERIFIED` | Pilot on one fold: M6b (U-Net) gets 62.6% of printed and 39.2% of hand-drawn pages whole, M3 46.8% and 11.4%. **Go** for five folds. M5 judges lines better, not pages. At most $1.52 |
| [1.5.3](tables/1.5.3-neural-validation.md) | Neural Segmentation Validation and Generalization | `VERIFIED` | `local` | `VERIFIED` | M6b beats M3 on four new folds, five of six frozen conditions met and the sixth on 1,000 of 1,002 pages: averaged F1 +0.064, structure +18.5 points. Number of tables right less often. Weaker augmentation: no gain. About $1.81 |
| [1.5.4](tables/1.5.4-table-reconstruction.md) | Table Reconstruction, Separator Refinement and Model Documentation | `VERIFIED` | `local` | `VERIFIED` | Comparing whole pages with one, two and three tables: whole pages +2.6 points, F1 +0.031. References help with the number of tables. Bands: no gain. Corrects a claim of 1.5.3. Model cards and registry. $0.50 |
| [1.5.5](tables/1.5.5-cell-extraction.md) | Cell Extraction and Downstream Usability | `VERIFIED` | `local` | `VERIFIED` | With annotated rows 82% / 76% of the cells are right, 61% on pages not whole. End to end 45% / 37% have the right person and variable: rows are the weak part. No cell can skip review |
| [1.5.6](tables/1.5.6-row-segmentation.md) | Neural Row Segmentation and Handwriting Recognition Readiness | `VERIFIED` | `local` | `VERIFIED` | A network for rows (R4) gives 3 points more linked cells than R3 on one fold, 5 asked for: not adopted. Similar pages can flag a wrong number of columns, not repair it. The 9,445 transcribed training cells are all dates |
| [1.5.7](tables/1.5.7-handwriting-recognition.md) | Historical Handwriting Recognition Benchmark and Downstream Segmentation Impact | `VERIFIED` | `local` | `VERIFIED` | Three published readers on 4,063 dates: the best gets 64% right on annotated cells, 52% delivered by the automatic chain. The reader costs most, then crops; columns cost more than rows. No safe way to skip review |
| [1.5.8](tables/1.5.8-swedish-register-consolidation.md) | Rotemansarkivet, Knowledge Transfer and Research Roadmap | `VERIFIED` | `local` | `VERIFIED` | Earlier results on ARDIS and ledger 07393 computed again and confirmed; ledger reader ported with equal output; profiles, field records, register linking, dataset registry, Swedish protocol. No training, no Swedish evaluation |
| [1.5.9](tables/1.5.9-simpler-architecture.md) | Simpler Architecture and Dataset Integration | `VERIFIED` | `local` | `VERIFIED` | Library and studies apart, no circular imports; same numbers when run again. Full verification from about 95 to 45 seconds. One registry for 13 datasets, a test against a real HTRflow, CI file |
| [1.5.10](tables/1.5.10-dates-across-datasets.md) | Cross-Dataset Historical Date Recognition | `VERIFIED` | `local` | `VERIFIED` | Whole Swedish dates right: `fin` 78.0%, `lion` 72.6%, `ctc` 56.5%; same order on Finnish cells. A third of the errors of `fin` lie in cuts or labels. `fin` proposed for fine-tuning. $0.33 |
| [1.5.10.1](tables/1.5.10.1-quality-of-date-cells.md) | Dataset Quality and Label Audit | `VERIFIED` | `local` | `VERIFIED` | One Swedish cell in ten cannot give its label: cut aside, blank or labelled otherwise. Without flags `fin` gets 82.3%. Reading order is no cause |
| [1.5.10.2](tables/1.5.10.2-dates-written-by-the-calendar.md) | Layout-Aware Date Recognition | `VERIFIED` | `local` | `VERIFIED` | A reader that may only write dates: Swedish 78.0 to 86.0%, Finnish 57.5 to 64.3%, no training. Cutting and cleaning the picture did not help |
| [1.5.10.3](tables/1.5.10.3-groups-of-alike-cells.md) | Unsupervised Visual Discovery | `VERIFIED` | `local` | `VERIFIED` | Groups follow the form but are unstable and useless for review. Cells far from all others are often cut wrongly |
| [1.5.11](tables/1.5.11-learning-from-dates.md) | Domain Adaptation of the Finnish Reader | `VERIFIED` | `local` | `VERIFIED` | Trained on 4,063 dates: Finnish +5.5 points, Swedish −12.4. Rejected as trained |
| [1.5.12](tables/1.5.12-forgetting.md) | Generalisation and Forgetting | `VERIFIED` | `local` | `VERIFIED` | Twice the letter errors in text after training. Weights half-way keep the gain and forget almost nothing |
| [1.5.13](tables/1.5.13-annotation-efficiency.md) | Annotation Efficiency | `VERIFIED` | `local` | `VERIFIED` | 203 random cells give two thirds of the gain; no clever choice beats chance. 16 of 29 sets trained |
| [1.5.14](tables/1.5.14-swedish-ledger-and-htrflow.md) | Rotemansarkivet and HTRflow | `VERIFIED` | `local` | `VERIFIED` | Dates of birth of 15 folios from scan to traceable records inside HTRflow, all unverified. Finnish networks need adapting to the Swedish form |
| [1.5.15](tables/1.5.15-which-dates-to-check.md) | Quality and Human Review | `VERIFIED` | `local` | `VERIFIED` | Disagreement of two readers finds 55% of the wrong Swedish dates in 10% of the cells. Pages for checking and for blind annotation |
| [1.5.16](tables/1.5.16-demonstration-and-report.md) | Demonstration and Research Report | `VERIFIED` | `local` | `VERIFIED` | Example with PAGE XML, an open ledger through HTRflow, a report that answers the ten questions |
| [1.5.17](tables/1.5.17-weights-on-the-way.md) | Interpolated Weights on Unread Volumes | `VERIFIED` | `local` | `VERIFIED` | The earlier +1.7 is not confirmed on 31 new volumes. A quarter of the fully trained weights does better, and the guide best of all |
| [1.5.18](tables/1.5.18-words-in-tables.md) | Names, Occupations and Places in Tables | `VERIFIED` | `local` | `VERIFIED` | `fin` best with 11.1% of the letters wrong. The reader for table cells is worse. Lists mend closed columns, not names |
| [1.5.19](tables/1.5.19-occupations-to-codes.md) | Occupations and OccCANINE | `VERIFIED` | `local` | `VERIFIED` | HISCO codes bear one wrong letter in ten. 79.7% on correct text, just under the limit |
| [1.5.20](tables/1.5.20-names-in-the-ward-ledger.md) | Names and Person Records in the Ward Ledger | `VERIFIED` | `local` | `VERIFIED` | 80 of 101 words of names agree with one reading by eye. Records of persons, unverified |
| [1.5.21](tables/1.5.21-one-reading-many-cells.md) | Word Spotting | `VERIFIED` | `local` | `VERIFIED` | Search in the reader's text beats pictures. 17 readings settle 112 of 113 occupations |
| [1.6](tables/1.6-final-test-prepared.md) | Final Test Prepared | `BLOCKED` | `local` | `VERIFIED` | One command, protocol v2 proposed, rehearsed: 57% whole pages against 32% for M3. **Waits for the owner to open the test set** |

## impact

A parallel programme, written on a branch of its own and merged after sprint 1.5.21.

| Sprint | Title | Status | Delivery target | Confidence | Summary |
|---|---|---|---|---|---|
| [IR-0 to IR-10](impact/1.0-impact-aware-review.md) | Impact-Aware Human Review | `VERIFIED` | `local` | `VERIFIED` | A one-line rule (no usable value first) equals the oracle up to 20% checked. Meaning and geometry add a little for silent errors. Corrected totals beat repair where errors are common. Occupations cited from 1.5.19 |
