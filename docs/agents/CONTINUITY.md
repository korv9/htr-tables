# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** find out whether retrieved reference pages improve column reconstruction on unseen volumes.
- **Sprint:** [1.5.1](../sprints/tables/1.5.1-line-fusion.md), choosing single lines (M4), is done; its gate was missed. No sprint is active.
- **Branch and commit:** `sprint/1.5.1-line-fusion`, started at `8ecf35b` (budget, GPU, checkpoints). The sprint is uncommitted. No remote. `[TOOL]`
- **Completed:** Sprints 1.0 to 1.5.1 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** none here and no container on Modal. The app `htr-tables` is deployed and idle, at no cost.
- **Results so far:** F1 printed / hand-drawn: M0+ 0.825 / 0.793, M2-5 0.892 / 0.588, M3 0.901 / 0.792, M4c 0.920 / 0.795. Printed structure 9%, 50.2%, 47.9%, 49.6%. M3 stays the main method. All on development data.
- **Pending experiments:** rerun 0010 to 0012 from `7a2948e`, and 0014 and 0015 once committed.
- **Checkpoints:** `runs/1.5/near.pkl` and `plus.pkl` feed `runs/1.5.1/`; the rest takes minutes.
- **Outstanding decisions:** commit of 1.5.1; [M6 pilot with M5 as a control](../experiments/learned-methods-plan.md) or 1.6 with M3; ask the rights holder to confirm cloud use. `[USER-PENDING]`
- **Blockers:** none. The way for images to Modal is open and tried with 20; the full 2.3 GB waits for an approved GPU experiment.
- **Next authorised action:** none. M5, M6, M7 and Sprint 1.6 each need approval.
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
- No remote, commit, push, pretrained weights or M5 to M7 without separate approval.
