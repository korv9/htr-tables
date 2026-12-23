# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** find out whether retrieved reference pages improve column reconstruction on unseen volumes.
- **Sprint:** [1.2](../sprints/tables/1.2-localisation-baselines.md), done and waiting for the owner's review. No sprint is active.
- **Branch and commit:** `sprint/1.2-localisation-baselines`, from `923ff2f` (Sprint 1.1). Sprint 1.2 is uncommitted. No remote. `[TOOL]`
- **Completed:** Sprints 1.0 to 1.2 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** None.
- **Pending experiments:** Rerun 0001 to 0003 from a commit. Results so far: M0+ F1 0.825 printed, 0.793 hand-drawn; outline gate missed (0.30, limit 0.05).
- **Checkpoints:** None.
- **Outstanding decisions:** review and commit of Sprint 1.2; recommendation C and start of Sprint 1.3. `[USER-PENDING]`
- **Blockers:** None.
- **Next authorised action:** none. Sprint 1.3 is proposed, not authorised.
- **Read first:** [protocol](../experiments/protocol-v1.md) and [evaluation](../evaluation.md), both **frozen**, [experiments](../experiments/README.md), [architecture](../architecture.md).
- **Data restrictions:** `data/` holds images that may not be redistributed or uploaded. The test split is sealed: read by integrity checks only, never viewed or evaluated.

Owner decisions of 2026-12-22 `[USER]`:
- Main direction is retrieval-augmented column reconstruction. Active learning on GPU is deferred, and cost-based selection is rejected.
- Apache-2.0. Suitable owner code from `swedish-historical-htr` may be reused.
- Sprint 1.0 committed locally; Sprint 1.1 committed; Sprint 1.2 to be left uncommitted for review.
- No remote, commit, push, GPU run, pretrained weights or M4 without separate approval.
