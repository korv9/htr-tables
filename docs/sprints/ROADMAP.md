# Roadmap

Only the owner marks work `APPROVED`. The order was accepted with Sprint 1.0; each sprint still needs its own approval to start.

| Sprint | Title | Gate before the next | Status |
|---|---|---|---|
| 1.0 | Repository foundation and research protocol | `verify.py full` passes | Done |
| 1.1 | Dataset contracts and evaluation benchmark | Metrics match hand-computed values; protocol frozen | Done |
| 1.2 | Table localisation, M0 and M0+ | On printed pages, M1 loses at most 0.05 F1 with the automatic box against the true box | Done, **gate missed** (0.30); committed |
| 1.3 | Representation, retrieval and alignment (M1) | Nearest page beats random and most common reference | Done, gate met; waiting for review |
| 1.4 | Template consensus (M2, setting U) | Number of neighbours chosen, or consensus dropped | `PROPOSED` |
| 1.5 | Hybrid and confidence (M3) | Method frozen | `PROPOSED` |
| 1.6 | Generalisation and statistical evaluation | One of the four interpretations, reported | `PROPOSED` |
| 1.7 | HTRflow integration | A pipeline runs on a page that may be shown | `PROPOSED` |
| 1.8 | Annotation sampling and data gaps | Optional | `PROPOSED` |
| 1.9 | Demonstration, report and release preparation | Owner's review | `PROPOSED` |

"F1" in the gates means boundary F1 at 2% of table width, on training folds.

The gate for 1.2 was measured with a minimal nearest-page copy and missed. The owner approved a changed design of 1.3: search over reference and frame together, on whole openings. With it the loss is 0.042 [0.025, 0.058] on printed pages.

[Sprint 1.3](tables/1.3-joint-retrieval.md#recommendation) proposes to keep 1.4 small (printed pages, vote among five references) and to give 1.5 priority.

If time is short, drop 1.8 first, then setting U in 1.4. Keep 1.6 and a thin 1.7.

## Uncommitted candidates

M4 with learnt embeddings, trainable detectors, graph-based records, cell-level active learning, Workbench integration, Lance storage, Rask, a second dataset (READ ABP Table), Swedish birth registers.

## Open decisions for the owner

| Question | Needed by |
|---|---|
| Commit of Sprint 1.3 | Before 1.4 |
| A small 1.4, or straight to 1.5 | Before 1.4 |
| Budget rule for M3: 50 formal configurations, at most 100 logged informal variants ([proposal](../experiments/tuning-and-budgets.md)) | Before 1.5 |
| Public repository, and when | 1.9 |
| May the images be processed in a cloud? The rights holder must answer | Only if GPU work is proposed |
