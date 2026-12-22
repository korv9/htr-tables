# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** find out whether retrieved reference pages improve column reconstruction on unseen volumes.
- **Sprint:** [1.0](../sprints/tables/1.0-repository-foundation.md), verified locally. No sprint is active.
- **Branch and commit:** `main`, no commits yet. Everything is uncommitted. `[TOOL]`
- **Completed:** Sprint 1.0 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** None.
- **Pending experiments:** None. No experiment has been run here.
- **Checkpoints:** None.
- **Outstanding decisions:** first local commit; start of Sprint 1.1. `[USER-PENDING]`
- **Blockers:** None.
- **Next authorised action:** none. Sprint 1.1 is proposed, not authorised.
- **Read first:** [protocol](../experiments/protocol-v1.md), [prior findings](../research/prior-findings.md), [architecture](../architecture.md).
- **Data restrictions:** `data/` holds images that may not be redistributed or uploaded. The test split is sealed: read by integrity checks only, never viewed or evaluated.

Owner decisions of 2026-12-22 `[USER]`:
- Main direction is retrieval-augmented column reconstruction. Active learning on GPU is deferred, and cost-based selection is rejected.
- Apache-2.0. Suitable owner code from `swedish-historical-htr` may be reused.
- No remote, commit, push, GPU run, pretrained weights or M4 without separate approval.
