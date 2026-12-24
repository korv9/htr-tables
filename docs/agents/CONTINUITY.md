# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** Nordic population registers to structured, traceable data; Rotemansarkivet is the Swedish application ([ADR 0024](../adr/0024-swedish-register-as-application.md), [questions](../research/project-objectives.md)).
- **Sprint:** [1.5.9](../sprints/tables/1.5.9-simpler-architecture.md), simpler architecture and dataset integration, is done and approved. 1.5.10, reading dates across datasets, is ordered.
- **Branch and commit:** `sprint/1.5.9-simpler-architecture`, pushed for a pull request; **the owner merges**. Public is `main` at [korv9/htr-tables](https://github.com/korv9/htr-tables). Local branches from before publication: **never push them** ([history](../history.md)). `[TOOL]`
- **Completed:** Sprints 1.0 to 1.5.9 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** none here and no container on Modal. The deployed app has the code from before 1.5.9: **deploy again before the next cloud run** ([cloud](../cloud.md)).
- **Results so far:** F1 printed / hand-drawn: M3 0.901 / 0.792, M6b 0.941 / 0.882, **M6b-P4 0.960 / 0.925**. All models: [docs/models](../models/README.md). Rows R3: 45.1% / 37.2% of cells linked end to end. **Dates, folds 2 and 3:** `fin` 64.1% on annotated cells (`oracle`), 51.8% delivered by the automatic chain; `lion` 48.8% and 39.0%, `ctc` 25.1% and 22.0% ([0033](../experiments/0033-reading-dates.md)). Skipping review and the vote of three failed ([0034](../experiments/0034-confidence-and-review.md)).
- **Pending experiments:** none approved. Proposed first: reading dates across Finnish cells and DARE with the published readers, split by volume; then adapting `fin` ([order](../sprints/ROADMAP.md#order-from-2026-12-24)).
- **Checkpoints:** `runs/1.5/near.pkl` and `plus.pkl` feed 1.5.1 to 1.5.4; `runs/1.5.4/` holds its caches. `runs/1.5.5/` to `runs/1.5.7/` hold rows, links, scores and `frozen.txt`; readings in `runs/cloud/read-*`. Readers in `models/readers/` (`lion`, `ctc`) and on the private volume (all three). R4 in `runs/cloud/rows-pilot-modal-gpu-b4f439e5/files/`. Weights of M6 in `runs/cloud/pilot-modal-gpu-48a737e8/files/`, `runs/cloud/folds-modal-gpu-15c6cad8/files/` and the private volume.
- **Outstanding decisions:** merge of 1.5.9; [ADR 0023](../adr/0023-reader-for-dates.md); training of `fin`; the Swedish protocol and who annotates; 37 pages from volumes after 1926; ask the rights holder to confirm cloud use. `[USER-PENDING]`
- **Blockers:** none. $11.75 of $25 is left after booking.
- **Next authorised action:** Sprint 1.5.10, at most $2, no training. M6b-P4 is the incumbent ([ADR 0020](../adr/0020-divide-by-whole-hypotheses.md)).
- **Read first:** [protocol](../experiments/protocol-v1.md) and [evaluation](../evaluation.md), both **frozen**, [experiments](../experiments/README.md), [architecture](../architecture.md).
- **Data restrictions:** `data/` and `runs/` hold images that may not be redistributed. Only private Modal volumes, by [approved list](../cloud.md#restricted-images). The test split is sealed: read by integrity checks only, never viewed or evaluated. SwedPop, ARDIS and Swedish scans: this computer only.

Owner decisions `[USER]`:
- 2026-12-22: main direction is retrieval-augmented column reconstruction. Active learning on GPU is deferred, and cost-based selection is rejected.
- 2026-12-22: Apache-2.0. Suitable owner code from `swedish-historical-htr` may be reused.
- 2026-12-23: commit Sprint 1.2; build 1.3 by joint search on whole openings; M0+ stays the main baseline; no larger formal budget for M3 without a new protocol version; leave 1.3 uncommitted.
- 2026-12-23: commit Sprint 1.3; build M2 as 1.4; at most 50 formal settings per method and fold; up to 100 logged informal variants for M3, never tuned on outer folds; leave 1.4 uncommitted.
- 2026-12-23: commit Sprint 1.4; M3 chooses between M0+ and M2-5 (five equal votes); scikit-learn, no XGBoost; at least 0.005 F1 for a more complex model; leave 1.5 uncommitted; do not start 1.6.
- 2026-12-23: Modal as optional backend, at most $2 of free credit, no out-of-pocket cost, synthetic runs only; CC BY annotations may be uploaded; no SwedPop, no ARDIS. Same day: 1.5 and 1.4.1 committed; $30 credit and spend limit $0 confirmed; $0.20 for the validation.
- 2026-12-23: [budget](../cloud.md#budget) for Modal $25 in all, $2 per experiment, $5 of the credit kept, estimates doubled; CPU and GPU (T4, L4, A10) within it. Small CPU work stays local. Replaces the earlier limits.
- 2026-12-23: training and development images and their features may be processed in private on Modal, in Europe where possible; never the test set, SwedPop or ARDIS. Budget commit approved.
- 2026-12-23: 1.5.1 committed. M6 is the primary direction, M5 its CPU control. Licensed pretrained weights approved. Images in private cloud approved, storage in the United States included. At most $2 for the first GPU experiment. No five-fold training yet; M7 to be designed, not built.
- 2026-12-23: 1.5.2 committed. Five folds of M6b approved, $6 for the sprint, pilots included. The aim is robust reconstruction of tables; retrieval findings are kept. M7 deferred. M3 stays until validation is complete.
- 2026-12-23: 1.5.3 committed. M6b is the main method, as an exception: frozen condition 6 stays failed. 1.5.4 (division into tables, bands, reproducibility, model documentation) started; no retraining, no M7, no annotation study.
- 2026-12-23: 1.5.4 committed. ADR 0020: M6b-P4 incumbent, P2 fallback, P3 alternative, no claim that P4 beats P3. 1.5.5 (cells and their use) started; no training, no test set, no Swedish validation run.
- 2026-12-24: 1.5.5 committed. ADR 0021 accepted: R3 baseline for rows, R2 fallback. Row network approved as a pilot on one fold, about $0.64; no five folds before review, no reading of text. 1.5.6 started.
- 2026-12-24: 1.5.6 committed. ADR 0022 accepted. Three published readers approved for private use, $2 for 1.5.7, no training, folds and splits kept for later. Same day: runs that ended by themselves free what they did not use.
- 2026-12-24: Sprint 1.5.8 ordered: Rotemansarkivet primary Swedish application, Finnish records main dataset, ARDIS and SwedPop references. No training, Swedish evaluation, Modal spending or outside contact in it.
- 2026-12-24: publication of the repository approved: only `main`, only what passes the publication check, noreply address. 1.5.7 and 1.5.8 committed with it.
- 2026-12-24: Sprint 1.5.9 ordered: simplify, integrate datasets, safe cleaning, new order of the roadmap. Dataset work committed locally; the refactoring stays uncommitted; no push, training or Modal cost.
- 2026-12-24: 1.5.9 and ADR 0025 approved; push of its branch and a pull request approved, merge by the owner only. Sprint 1.5.10 ordered: published readers on Finnish and Swedish dates, protocol frozen first, at most $2, no training; no further work on architecture.
- No push of other branches, training of readers, M7 or opening of the test set without separate approval.
