# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** find out whether retrieved reference pages improve column reconstruction on unseen volumes.
- **Sprint:** [1.4](../sprints/tables/1.4-structural-consensus.md), done and waiting for the owner's review. No sprint is active.
- **Branch and commit:** `sprint/1.4-structural-consensus`, from `1e97775` (Sprint 1.3). Sprint 1.4 is uncommitted. No remote. `[TOOL]`
- **Completed:** Sprints 1.0 to 1.4 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** None.
- **Results so far:** printed F1 0.825 (M0+), 0.882 (M1), 0.890 (M2); structure 9%, 46%, 49%. Hand-drawn F1 0.793, 0.591, 0.594: retrieval is worse. All on development data.
- **Pending experiments:** rerun 0007 to 0009 from a commit. 0001 to 0006 are reproduced from commits.
- **Checkpoints:** `runs/1.4/neighbours-*.pkl` and `grid.pkl`. Two or three workers; five made the computer run short of memory.
- **Outstanding decisions:** commit of Sprint 1.4; M2 fixed as five equal votes; scope, inputs, models and scikit-learn for M3 ([proposal](../experiments/m3-proposal.md)). `[USER-PENDING]`
- **Blockers:** None.
- **Next authorised action:** none. M3 is proposed, not authorised.
- **Read first:** [protocol](../experiments/protocol-v1.md) and [evaluation](../evaluation.md), both **frozen**, [experiments](../experiments/README.md), [architecture](../architecture.md).
- **Data restrictions:** `data/` and `runs/` hold images that may not be redistributed or uploaded. The test split is sealed: read by integrity checks only, never viewed or evaluated.

Owner decisions `[USER]`:
- 2026-12-22: main direction is retrieval-augmented column reconstruction. Active learning on GPU is deferred, and cost-based selection is rejected.
- 2026-12-22: Apache-2.0. Suitable owner code from `swedish-historical-htr` may be reused.
- 2026-12-23: commit Sprint 1.2; build 1.3 by joint search on whole openings; M0+ stays the main baseline; no larger formal budget for M3 without a new protocol version; leave 1.3 uncommitted.
- 2026-12-23: commit Sprint 1.3; build M2 as 1.4; at most 50 formal settings per method and fold; up to 100 logged informal variants for M3, never tuned on outer folds; leave 1.4 uncommitted.
- No remote, commit, push, GPU run, pretrained weights or M4 without separate approval.
