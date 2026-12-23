# Architecture

**Built:** dataset reader, records, transforms, scoring, splits, statistics, M0 and M0+. **Planned:** M1 to M3.

```mermaid
flowchart LR
  A[Raw image] --> B[Ruling masks]
  B --> C[Table localisation]
  C --> D[Column profile]
  B --> E[Direct lines, M0 and M0+]
  D --> F[Nearest reference pages]
  R[(Reference index)] --> F
  F --> G[Alignment to page]
  G --> H[Template, M1 or M2]
  E --> I[Combine and check, M3]
  H --> I
  I -->|confident| J[Hybrid columns]
  I -->|not confident| K[M0+ columns, with reason]
```

All methods share masks and output record. M0+ takes the outline from its lines; its outer sides are often a page margin too wide, so M1 to M3 must not trust them ([experiment 0003](experiments/0003-outline-study.md)).

## Methods

| Method | Does | Sprint |
|---|---|---|
| [M0](experiments/0001-m0.md) | Connected rulings are tables; peaks of vertical cover are columns | 1.2, built |
| [M0+](experiments/0002-m0-plus.md) | Slanted line search over 32 bands, line fit, rejection rules, cut at the fold. The fair baseline | 1.2, built |
| M1 | Copies boundaries from the nearest reference and aligns them | 1.3 |
| M2 | Uses several neighbours: weighted vote on count, weighted median of positions | 1.4 |
| M3 | Combines M0 lines with retrieved structure, checks the result, falls back to M0+ | 1.5 |
| M4 | Learnt visual embeddings | Not planned; needs separate approval |

## Which parts are unsupervised

| Part | Uses labels? | Role |
|---|---|---|
| Layout representation (column profiles) | No | Describes a page from its pixels |
| Similarity search | No | Finds pages with similar profiles |
| Reference boundaries copied by M1 to M3 | **Yes** | Annotated by people |
| Structural clustering | No | Explores which forms recur. Clusters were unstable, so no method depends on them |
| Template discovery from unlabelled pages (setting U) | No | Consensus over lines detected on neighbours |
| Out-of-distribution detection | Distance: no. Threshold: **yes** | Warns that no reference is close |
| Coverage analysis | No for distances; **yes** to know which pages are annotated | Shows layouts with few references |
| Confidence model of M3 | **Yes** | Calibrated on training folds |

The pipeline as a whole is therefore **not** unsupervised. Setting U is the only one without annotated references, and even there thresholds are tuned with labels.

## Interfaces

- A method takes an image and an index. It never receives a form name, a true box, a column count or the page's own source.
- The evaluation code, not the method, removes the query's own source group and fold from the index before the search, and afterwards checks which references were used.
- Predictions, ground truth and their coordinates are defined in [evaluation](evaluation.md).
- Reference record, for Sprint 1.3: `page_id`, `group_id`, `vector`, `boundaries`, `feature_version`.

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
| `oracle_study` | **Oracle.** The only module that hands out true outlines; nothing may import it |

## HTRflow

One step, `TableColumns(PipelineStep)`, in a module of its own that alone imports HTRflow. It registers itself in HTRflow's `STEPS`. Rows and columns survive only in the JSON export; PAGE and ALTO drop them. Checked at HTRflow `ad686f5`.

## Lance and Rask

Not needed. About 1,250 vectors fit in memory and exact search is instant. A vector with `page_id` and `feature_version` can later become a Lance column without change. Rask's own README says it is not ready for use.
