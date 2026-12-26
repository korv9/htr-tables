# Architecture

Start with [the public API](api.md) for software use and [the documentation index](README.md) for navigation. The model descriptions below explain the research behind the library.

The [library](../src/htr_tables) provides page geometry, matching, field records and export. The [studies](../src/htr_tables/experiments) assemble datasets, run comparisons and produce reports from a checkout. Only the library ships in the wheel ([decision](adr/0025-library-and-studies.md)).

For a concrete path through the software, follow [one ledger row](person-records.md). Its form-specific rules differ from the Finnish models below. [Model cards](models/README.md) document training, inference costs and limitations.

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

## Code

```mermaid
flowchart LR
  E["htr_tables.experiments<br>studies, reports, oracles, jobs"] --> L["htr_tables<br>methods, records, metrics, export"]
  E -.->|only cloud_data, modal_app| M[Modal]
  L -.->|only segmenter, readers| T[PyTorch, transformers]
  L -.->|cell_export.attach and register| H[HTRflow]
  L -.->|writer| A[PyArrow]
```

Arrows point at what is imported; dotted ones are optional. The library never imports a study ([ADR 0025](adr/0025-library-and-studies.md)), and `tests/test_boundaries.py` checks it.

### Library, `src/htr_tables/`

| Module | Holds |
|---|---|
| `__init__`, `api`, `batch` | [Public operations](api.md), CPU detection and restartable volume processing |
| `writer`, `cell_export`, `redact` | [Typed projections and file modes](exchange.md), optional Arrow, prediction attachment, HTRflow registration and [personal data redaction](redaction.md) |
| `contracts`, `geometry`, `cells`, `fields` | Typed records; frames and transforms; cells, JSON and PAGE 2019; [field records](register-linkage.md) with reading, register value and review apart |
| `rulings`, `baselines` | Masks and line evidence; M0 and M0+. May import only `contracts` from this package |
| `layouts`, `joint_retrieval`, `consensus` | Page description; index, search, matching and transfer of M1; votes of M2 |
| `routing`, `fusion`, `learned` | Inputs and models of M3; candidates and best path of M4; models of M5 |
| `separators`, `segmenter` | Lines and tables read from maps, without PyTorch; networks and training of M6 and R4. **`segmenter` alone trains with PyTorch** |
| `partition`, `bands` | Division into tables; second look at lines in bands |
| `rows`, `row_maps`, `forms` | R0 to R3; R4 without PyTorch; expected number of columns by votes |
| `crops`, `readers`, `dates`, `date_norm` | Ways of cutting a cell; pinned readers, also guided to write dates only; comparison of dates; from text to day, month and year |
| `cell_layout` | Printed rules, writing and faults in the picture of one cell |
| `truth`, `cell_truth`, `metrics`, `cell_metrics`, `bootstrap` | Annotated boundaries and cells; [scores](cell-evaluation.md); grouped, paired intervals |
| `splits`, `benchmark` | Source groups, folds, pools, cohorts; manifest, study and freeze |
| `registry`, `acquire`, `dataset`, `catalogue`, `page2013`, `outside` | [Datasets](datasets/registry.md): rights and place; pinned downloads; readers of their files. No model knows them |
| `profiles`, `ledger`, `roteman` | What is known about one source. **General methods may not import them** |
| `review`, `drawn`, `files` | Weighted samples for people; an invented page; hashes and safe writing |

### Studies, `src/htr_tables/experiments/`

| Names | Hold |
|---|---|
| `*_study` | Selection, nested evaluation and runs of one question |
| `*_report`, `*_results`, `*_posthoc`, `quality`, `text_audit` | Numbers |
| `*_figures`, `*_views`, `gallery`, `outside_gallery`, `model_docs` | Figures; local pictures; tables of [docs/models](models/README.md) |
| `*_oracle`, `oracle_study`, `nearest_reference` | **Oracle.** Only these may use true outlines, forms or lines of the page being read; nothing may import them, except each other |
| `common`, `worker`, `jobs` | What studies share; files, checkpoints and cache of a job; resumable experiments. Know nothing about Modal |
| `neural`, `reading` | Jobs that prepare, train and predict, and that read cells. Run here or on Modal |
| `cloud`, `cloud_data`, `cloud_cost`, `modal_app` | Commands; allowlists and storage; spending gate; the functions that run on Modal ([guide](cloud.md)) |

## HTRflow

Use `ht.attach_cells` directly or register `TableCells` and `GuidedDates` with `ht.register_htrflow()`. HTRflow JSON retains cell annotations. Use our PAGE writer for row and column roles. Checked at `ad686f5` by an [optional test](htrflow-cells.md#the-optional-test). How Riksarkivet builds its own tools: [comparison](research/engineering-comparison.md).

## Lance and Rask

The original retrieval index fits in memory. About 1,250 references take about 0.1 s per page for exact search. Structured outputs use [Arrow schemas](exchange.md) suitable for Lance. Catalog registration and storage policy belong to the consuming application.
