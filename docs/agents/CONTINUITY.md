# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** robust reconstruction of historical tables ([ADR 0018](../adr/0018-robust-reconstruction.md)); the retrieval question keeps its protocol and findings.
- **Sprint:** [1.5.6](../sprints/tables/1.5.6-row-segmentation.md), a network for rows and readiness for reading text, is done, verified and waits for the owner's review. No sprint is active.
- **Branch and commit:** `sprint/1.5.6-row-segmentation` from `0db8b75` (1.5.5). 1.5.6 is **uncommitted**. No remote. `[TOOL]`
- **Completed:** Sprints 1.0 to 1.5.6 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** none here and no container on Modal. The app `htr-tables` is deployed and idle, at no cost.
- **Results so far:** all folds, F1 printed / hand-drawn: M2-5 0.892 / 0.588, M3 0.901 / 0.792, M4c 0.920 / 0.795, M5 0.922 / 0.799, M6b 0.941 / 0.882, **M6b-P4 0.960 / 0.925**; whole structure M3 47.9% / 11.1%, M6b 59.5% / 37.8%, M6b-P4 62.2% / 40.3%. All models: [docs/models](../models/README.md). Cells with M6b-P4: 81.9% / 75.9% correct with annotated rows (`oracle`), 45.1% / 37.2% linked end to end with rows R3. R4, one fold: 47.0% / 40.6% against 46.0% / 35.1% for R3, three of five rules failed ([0029](../experiments/0029-neural-rows.md)).
- **Pending experiments:** none approved. Proposed: a [reading test](../experiments/handwriting-design.md) on transcribed cells (at most $2, needs weights), rows annotated twice on some training pages, the [annotation study](../experiments/annotation-efficiency-design.md).
- **Checkpoints:** `runs/1.5/near.pkl` and `plus.pkl` feed 1.5.1 to 1.5.4; `runs/1.5.4/` holds its caches. `runs/1.5.5/` and `runs/1.5.6/` hold rows, scores and `frozen.txt`. R4 in `runs/cloud/rows-pilot-modal-gpu-b4f439e5/files/`. Weights of M6 in `runs/cloud/pilot-modal-gpu-48a737e8/files/`, `runs/cloud/folds-modal-gpu-15c6cad8/files/` and the private volume.
- **Outstanding decisions:** commit of 1.5.6; [ADR 0022](../adr/0022-keep-r3-for-rows.md), R3 stays and no five folds of R4; weights of up to three readers; ask the rights holder to confirm cloud use. `[USER-PENDING]`
- **Blockers:** none. $13.90 of $25 is left after booking.
- **Next authorised action:** none. Wait for the owner. M6b-P4 is the incumbent ([ADR 0020](../adr/0020-divide-by-whole-hypotheses.md)).
- **Read first:** [protocol](../experiments/protocol-v1.md) and [evaluation](../evaluation.md), both **frozen**, [experiments](../experiments/README.md), [architecture](../architecture.md).
- **Data restrictions:** `data/` and `runs/` hold images that may not be redistributed. Only private Modal volumes, by [approved list](../cloud.md#restricted-images). The test split is sealed: read by integrity checks only, never viewed or evaluated.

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
- No remote, commit, push, M7 or opening of the test set without separate approval.
