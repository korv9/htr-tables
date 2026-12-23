# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** find out whether retrieved reference pages improve column reconstruction on unseen volumes.
- **Sprint:** [1.3](../sprints/tables/1.3-joint-retrieval.md), done and waiting for the owner's review. No sprint is active.
- **Branch and commit:** `sprint/1.3-joint-retrieval`, from `8262ea1` (Sprint 1.2). Sprint 1.3 is uncommitted. No remote. `[TOOL]`
- **Completed:** Sprints 1.0 to 1.3 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** None.
- **Results so far:** printed F1 0.882 (M1) against 0.825 (M0+), structure 46% against 9%. Hand-drawn F1 0.591 against 0.793: M1 is worse. All on development data.
- **Pending experiments:** rerun 0004 to 0006 from a commit. 0001 to 0003 are reproduced from `8262ea1`.
- **Checkpoints:** `runs/1.3/grid/` holds the 30 configurations. The formal run resumes from there. Three workers; five made the computer run short of memory.
- **Outstanding decisions:** commit of Sprint 1.3; small Sprint 1.4 or straight to 1.5; budget rule for M3. `[USER-PENDING]`
- **Blockers:** None.
- **Next authorised action:** none. Sprint 1.4 and M3 are not authorised.
- **Read first:** [protocol](../experiments/protocol-v1.md) and [evaluation](../evaluation.md), both **frozen**, [experiments](../experiments/README.md), [architecture](../architecture.md).
- **Data restrictions:** `data/` and `runs/` hold images that may not be redistributed or uploaded. The test split is sealed: read by integrity checks only, never viewed or evaluated.

Owner decisions `[USER]`:
- 2026-12-22: main direction is retrieval-augmented column reconstruction. Active learning on GPU is deferred, and cost-based selection is rejected.
- 2026-12-22: Apache-2.0. Suitable owner code from `swedish-historical-htr` may be reused.
- 2026-12-23: commit Sprint 1.2; build 1.3 by joint search on whole openings; M0+ stays the main baseline; no larger formal budget for M3 without a new protocol version; leave 1.3 uncommitted.
- No remote, commit, push, GPU run, pretrained weights or M4 without separate approval.
