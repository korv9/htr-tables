# Roadmap

Only the owner marks work `APPROVED`. The order was accepted with Sprint 1.0; each sprint still needs its own approval to start.

| Sprint | Title | Gate before the next | Status |
|---|---|---|---|
| 1.0 | Repository foundation and research protocol | `verify.py full` passes | Done |
| 1.1 | Dataset contracts and evaluation benchmark | Metrics match hand-computed values; protocol frozen | Done |
| 1.2 | Table localisation, M0 and M0+ | On printed pages, M1 loses at most 0.05 F1 with the automatic box against the true box | Done, **gate missed** (0.30); waiting for review |
| 1.3 | Representation, retrieval and alignment (M1) | Nearest page beats random and most common reference | `PROPOSED` |
| 1.4 | Template consensus (M2, setting U) | Number of neighbours chosen, or consensus dropped | `PROPOSED` |
| 1.5 | Hybrid and confidence (M3) | Method frozen | `PROPOSED` |
| 1.6 | Generalisation and statistical evaluation | One of the four interpretations, reported | `PROPOSED` |
| 1.7 | HTRflow integration | A pipeline runs on a page that may be shown | `PROPOSED` |
| 1.8 | Annotation sampling and data gaps | Optional | `PROPOSED` |
| 1.9 | Demonstration, report and release preparation | Owner's review | `PROPOSED` |

"F1" in the gates means boundary F1 at 2% of table width, on training folds.

The gate for 1.2 was measured with a minimal nearest-page copy. Because it was missed, [Sprint 1.2](tables/1.2-localisation-baselines.md#recommendation) proposes to change the design of 1.3: search over reference and frame together, and retrieve whole openings.

If time is short, drop 1.8 first, then setting U in 1.4. Keep 1.6 and a thin 1.7.

## Uncommitted candidates

M4 with learnt embeddings, trainable detectors, graph-based records, cell-level active learning, Workbench integration, Lance storage, Rask, a second dataset (READ ABP Table), Swedish birth registers.

## Open decisions for the owner

| Question | Needed by |
|---|---|
| Commit of Sprint 1.2 | Before its results lose the label `exploratory` |
| Changed design of Sprint 1.3 after the missed gate | Before 1.3 |
| Same exploration allowance for M3 as M0+ had | Before 1.5 |
| Public repository, and when | 1.9 |
| May the images be processed in a cloud? The rights holder must answer | Only if GPU work is proposed |
