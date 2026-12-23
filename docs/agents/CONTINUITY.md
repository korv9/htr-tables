# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** find out whether retrieved reference pages improve column reconstruction on unseen volumes.
- **Sprint:** [1.5](../sprints/tables/1.5-algorithm-selection.md), done and waiting for the owner's review. No sprint is active.
- **Branch and commit:** `sprint/1.5-algorithm-selection`, from `87108d2` (Sprint 1.4). Sprint 1.5 is uncommitted. No remote. `[TOOL]`
- **Completed:** Sprints 1.0 to 1.5 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** None.
- **Results so far:** F1 all / printed / hand-drawn: M0+ 0.815 / 0.825 / 0.793, M2-5 0.796 / 0.892 / 0.588, M3 0.867 / 0.901 / 0.792. Structure printed 9%, 50%, 48%. On known printed forms M2-5 beats M3. All on development data.
- **Pending experiments:** rerun 0010 to 0012 from a commit. 0001 to 0006 and the predictions of 0007 are reproduced from commits.
- **Checkpoints:** `runs/1.5/`: `near.pkl` and `plus.pkl` carry keys; the rest takes minutes. At most three workers in all.
- **Outstanding decisions:** commit of Sprint 1.5; test split now or later; M4 as [rules within a page](../experiments/0012-boundary-oracle.md). `[USER-PENDING]`
- **Blockers:** None.
- **Next authorised action:** none. M4 is proposed, not authorised. Sprint 1.6 is not started.
- **Read first:** [protocol](../experiments/protocol-v1.md) and [evaluation](../evaluation.md), both **frozen**, [experiments](../experiments/README.md), [architecture](../architecture.md).
- **Data restrictions:** `data/` and `runs/` hold images that may not be redistributed or uploaded. The test split is sealed: read by integrity checks only, never viewed or evaluated.

Owner decisions `[USER]`:
- 2026-12-22: main direction is retrieval-augmented column reconstruction. Active learning on GPU is deferred, and cost-based selection is rejected.
- 2026-12-22: Apache-2.0. Suitable owner code from `swedish-historical-htr` may be reused.
- 2026-12-23: commit Sprint 1.2; build 1.3 by joint search on whole openings; M0+ stays the main baseline; no larger formal budget for M3 without a new protocol version; leave 1.3 uncommitted.
- 2026-12-23: commit Sprint 1.3; build M2 as 1.4; at most 50 formal settings per method and fold; up to 100 logged informal variants for M3, never tuned on outer folds; leave 1.4 uncommitted.
- 2026-12-23: commit Sprint 1.4; M3 chooses between M0+ and M2-5 (five equal votes); scikit-learn, no XGBoost; at least 0.005 F1 for a more complex model; leave 1.5 uncommitted; do not start 1.6.
- No remote, commit, push, GPU run, pretrained weights or M4 without separate approval.
