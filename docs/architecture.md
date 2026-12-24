# Architecture

Models side by side, with cards, costs and decisions: [docs/models](models/README.md).

**Built:** dataset reader, records, transforms, scoring, splits, statistics and M0 to M6, M6 with one seed on five folds.

```mermaid
flowchart LR
  A[Raw opening] --> B[Ruling masks]
  B --> E[Direct lines and outline, M0 and M0+]
  B --> D[Candidate rulings and slant]
  D --> F[Stage 1: every reference, scale and shift]
  R[(Annotated openings)] --> F
  F --> G[Stage 2: match and fit the best 30 with one and with two tables]
  G --> H[Best reference, M1, or vote among five, M2]
  E --> I[Router, M3: which answer?]
  H --> I
  I -->|references fit| J[Columns of M2-5]
  I -->|they do not| K[M0+ columns, with reason]
  I --> L[Expected quality, for the order of review]
```

All methods share masks and output record. M0+ takes the outline from its lines; its outer sides are often a page margin too wide, so M1 does not use them ([experiment 0003](experiments/0003-outline-study.md), [ADR 0011](adr/0011-joint-retrieval.md)). The number of tables and the outer sides come from the reference; slant and vertical extent come from the page.

## Methods

| Method | Does | Sprint |
|---|---|---|
| [M0](experiments/0001-m0.md) | Connected rulings are tables; peaks of vertical cover are columns | 1.2, built |
| [M0+](experiments/0002-m0-plus.md) | Slanted line search over 32 bands, line fit, rejection rules, cut at the fold. The fair baseline | 1.2, built |
| [M1](experiments/0004-m1.md) | Finds the reference and its place on the whole opening together, then copies its tables and columns. Better than M0+ on printed pages, worse on hand-drawn ones | 1.3, built |
| [M2](experiments/0007-m2.md) | Takes M1's best references as votes: first on the number of tables, then on the column pattern. Copies the best-ranked reference that agrees ([ADR 0012](adr/0012-consensus-by-structure.md)) | 1.4, built |
| [M3](experiments/0010-m3-router.md) | Runs M0+ and M2-5 (five equal votes) and copies one answer whole, chosen from the inputs of the [feature contract](feature-contract.md). Falls back to M0+ ([ADR 0013](adr/0013-router.md)) | 1.5, built |
| [M4](experiments/0014-m4-fusion.md) | Chooses single lines from rulings, M0+ and up to ten references, as the best path through the page ([ADR 0015](adr/0015-path-over-lines.md)). Better lines, no more whole pages than M2-5 | 1.5.1, built, gate missed |
| [M5](experiments/0016-m5-learned-lines.md) | Gives the candidates of M4 learned values; same path search. Judges lines better, no more whole pages | 1.5.2, built |
| [M6](experiments/0017-m6-pilot.md) | A U-Net marks column lines and table sides; the path search of M4 chooses among the lines read from its maps. No references ([ADR 0017](adr/0017-neural-segmentation.md)). Better than M3 on [four new folds](experiments/0018-m6-five-folds.md); accepted on 2026-12-23 by an exception ([ADR 0019](adr/0019-m6b-replaces-m3.md)) | 1.5.2 and 1.5.3, built |
| [M6b-P2, P3, P4](experiments/0021-table-division.md) | Divide the lines of M6b by comparing whole pages with one, two and three tables. P3 and P4 ask references for the number of tables | 1.5.4, built. **P4 is the incumbent**, P2 the fallback without references ([ADR 0020](adr/0020-divide-by-whole-hypotheses.md)) |
| [Rows R0 to R3](experiments/0026-automatic-rows.md) | Find rows inside each table of M6b-P4 and cross them with the columns to make cells ([ADR 0021](adr/0021-cells-from-crossed-lines.md)) | 1.5.5, built. R3 is the baseline, R2 the fallback |
| [Rows R4](experiments/0029-neural-rows.md) | The network of M6 on single tables turned a quarter, and a chain of lines read from its maps | 1.5.6, pilot on one fold, not adopted |
| [Check of the number of columns](experiments/0030-number-of-columns.md) | Five similar annotated pages vote on how many columns each table has. No form name is used | 1.5.6. The flag met its rule, the repair is rejected |
| [Readers `fin`, `lion`, `ctc`](experiments/0033-reading-dates.md) | Published readers of handwriting on single cells. Not trained here | 1.5.7. `fin` is proposed for dates ([ADR 0023](adr/0023-reader-for-dates.md)) |
| M7 | Segmentation with references as input ([design](experiments/m7-design.md)) | Proposed; needs separate approval |

## From page to record

![Whole chain](figures/read_whole.png)

Text is measured on dates only. The last two steps are tried and not ready for use ([0034](experiments/0034-confidence-and-review.md), [HTRflow](htrflow-cells.md)).

How the chain meets other sources, by name of field: [source profiles](source-profiles.md). How values meet a register: [register linkage](register-linkage.md).

## Which parts are unsupervised

| Part | Uses labels? | Role |
|---|---|---|
| Layout representation (candidate rulings with support) | No | Describes a page from its pixels |
| Similarity search in M1 | **Yes** | Compares rulings of the query with annotated boundaries of the references |
| Votes of M2 | **Yes** | Counts of annotated boundaries |
| Reference boundaries copied by M1 to M3 | **Yes** | Annotated by people |
| Structural clustering | No | Explores which forms recur. Clusters were unstable, so no method depends on them |
| Template discovery from unlabelled pages (setting U) | No | Consensus over lines detected on neighbours |
| Out-of-distribution detection | Distance: no. Threshold: **yes** | Warns that no reference is close |
| Coverage analysis | No for distances; **yes** to know which pages are annotated | Shows layouts with few references |
| Router and quality models of M3 | **Yes** | Fitted on scores of annotated training pages |
| Division P1, P2 | Settings only | Chosen on annotated pages |
| Division P3, P4 | **Yes** | Number of tables of annotated references; P4 is also fitted on annotated pages |
| M5 and M6 | **Yes** | Trained on annotated lines. M6 uses pretrained weights from photographs |
| Rows R0 to R2 | Settings only | Chosen on annotated pages |
| Rows R3, cell trust | **Yes** | Boosted trees fitted on annotated rows and cells |
| Rows R4 | **Yes** | Trained on annotated rows, from weights made on photographs |
| Check of the number of columns | **Yes** | Counts of annotated references |
| Readers of handwriting | **Yes**, by their makers | Used as published. The combined confidence is fitted on 467 annotated cells |

The pipeline as a whole is therefore **not** unsupervised. Setting U is the only one without annotated references, and even there thresholds are tuned with labels.

## Interfaces

- A method takes an image and an index. It never receives a form name, a true box, a column count or the page's own source.
- The evaluation code, not the method, removes the query's own source group and fold from the index before the search, and afterwards checks which references were used.
- Predictions, ground truth and their coordinates are defined in [evaluation](evaluation.md).
- Reference record: `layouts.ReferenceLayout`, flat numbers per page (rulings, support, slant, boundaries per table). It could be written to Arrow or Lance as it is; no export exists.

| Module | Holds |
|---|---|
| `dataset`, `catalogue` | Pinned downloads and checks |
| `page2013`, `truth` | PAGE XML to cells; cells to straight boundaries |
| `contracts`, `geometry` | Typed records; frames and transforms |
| `metrics`, `bootstrap` | Scores; grouped, paired intervals |
| `splits`, `benchmark` | Source groups, folds, pools, cohorts; manifest, study and freeze |
| `quality` | Dataset quality report |
| `rulings`, `baselines` | Masks and line evidence; M0 and M0+. May import only `contracts` from this package |
| `baseline_study`, `baseline_report`, `page_views` | Selection and runs; numbers and figures; local page pictures |
| `nearest_reference` | Minimal copied layout, a measuring tool |
| `layouts`, `joint_retrieval` | Page description; index, search, matching and transfer of M1 |
| `retrieval_study`, `retrieval_report`, `retrieval_views` | Selection, runs and controls; numbers and figures; local page pictures |
| `consensus` | Vote, representative and optional median of M2 |
| `consensus_study`, `consensus_report`, `consensus_views` | Selection and runs; numbers and figures; local page pictures |
| `cells`, `cell_truth`, `cell_metrics` | Records, building and cutting of cells; annotated cells; [scores](cell-evaluation.md) |
| `rows`, `cell_study`, `cell_report` | R0 to R3; stages of the study; numbers and figures |
| `row_maps`, `row_study`, `row_report`, `row_figures` | R4: crops, targets and chains without PyTorch; stages of the study; numbers; figures |
| `forms` | Expected number of columns by votes, and the repair |
| `text_audit` | Counts of the transcribed cells |
| `dates`, `crops` | Comparison of dates; ways of cutting a cell. No model |
| `readers`, `reading` | Pinned weights and the two kinds of reader; jobs that read cells, here or on Modal |
| `reading_study`, `reading_results`, `reading_posthoc`, `reading_figures` | Manifest and links between annotated and found cells; frozen analyses; later questions; figures |
| `registry` | [Datasets](datasets/registry.md): rights, place, readiness |
| `acquire` | [Fetched datasets](datasets/acquisitions.md): pinned versions, checksums, limits of size and disk |
| `outside`, `outside_gallery` | Readers of these datasets from their packed files; two local pages, with evaluation lines apart |
| `profiles`, `fields` | What is known about a source; [field records](register-linkage.md) with reading, register value and review apart |
| `ledger` | Cells of the Stockholm ward ledger, by rules made for its form. **General methods may not import it, `profiles` or `roteman`** |
| `roteman` | Register ids and linking of records to rows. Local only |
| `review` | Weighted samples for people to look at |
| `gallery`, `ledger_figures` | Local page of real examples; public figures of the open ledger |
| `cell_export` | JSON rows, PAGE 2019 and an optional [HTRflow step](htrflow-cells.md) |
| `routing` | Inputs, routers and quality models of M3 |
| `routing_study`, `routing_report`, `routing_views` | Nested evaluation; numbers and figures; local page pictures |
| `fusion` | Candidates, their worth and the best path of M4 |
| `fusion_study`, `fusion_report` | Nested evaluation; numbers and figures |
| `learned`, `learned_study` | Evidence per candidate and models of M5; nested evaluation |
| `separators` | Page arrays, line targets, lines and tables read from heat maps. No PyTorch |
| `segmenter` | Networks, augmentation, loss and training of M6. **The only module that imports PyTorch for training** |
| `neural` | Jobs of M6: prepare pages, train, predict. Runs here or on Modal |
| `neural_study`, `neural_report` | From maps to columns, choice on the inner fold, checks; numbers and figures |
| `validation_study`, `validation_report` | M6b on five folds: scoring, choice per inner fold, reading from the image alone; numbers, intervals and figures |
| `partition`, `bands` | Division into tables; second look at lines in bands. Work on stored lines and maps |
| `partition_study`, `partition_report` | Nested evaluation of both; numbers, intervals and figures |
| `numerics` | Precision, rounding and noise in the maps of M6b |
| `model_docs` | Tables and figures of [docs/models](models/README.md), written from stored results |
| `jobs` | Experiments as resumable jobs, local running, comparison of results, names for cached results. Knows nothing about Modal |
| `cloud`, `modal_app` | Commands, allowlists, spending gate; the functions that run on Modal ([guide](cloud.md)) |
| `oracle_study`, `retrieval_oracle`, `routing_oracle`, `fusion_oracle`, `validation_oracle`, `partition_oracle` | **Oracle.** The only modules that use true outlines, forms or lines of the page being read; nothing may import them, except each other |

## HTRflow

One step, `TableColumns(PipelineStep)`, in a module of its own that alone imports HTRflow. It registers itself in HTRflow's `STEPS`. Rows and columns survive only in the JSON export; PAGE and ALTO drop them. Checked at HTRflow `ad686f5`.

## Lance and Rask

Not needed. About 1,250 references fit in memory and exact search takes about 0.1 s per page. A vector with `page_id` and `feature_version` can later become a Lance column without change. Rask's own README says it is not ready for use.
