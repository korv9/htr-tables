# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** find out whether retrieved reference pages improve column reconstruction on unseen volumes.
- **Sprint:** [1.1](../sprints/tables/1.1-evaluation-benchmark.md), done and waiting for the owner's review. No sprint is active.
- **Branch and commit:** `sprint/1.1-evaluation-benchmark`, from `main` at `a8b8454` (Sprint 1.0). Sprint 1.1 is uncommitted. No remote. `[TOOL]`
- **Completed:** Sprints 1.0 and 1.1 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** None.
- **Pending experiments:** None. No method exists and no experiment has been run.
- **Checkpoints:** None.
- **Outstanding decisions:** review and commit of Sprint 1.1; start of Sprint 1.2. `[USER-PENDING]`
- **Blockers:** None.
- **Next authorised action:** none. Sprint 1.2 is proposed, not authorised.
- **Read first:** [protocol](../experiments/protocol-v1.md) and [evaluation](../evaluation.md), both **frozen**, [prior findings](../research/prior-findings.md), [architecture](../architecture.md).
- **Data restrictions:** `data/` holds images that may not be redistributed or uploaded. The test split is sealed: read by integrity checks only, never viewed or evaluated.

Owner decisions of 2026-12-22 `[USER]`:
- Main direction is retrieval-augmented column reconstruction. Active learning on GPU is deferred, and cost-based selection is rejected.
- Apache-2.0. Suitable owner code from `swedish-historical-htr` may be reused.
- Sprint 1.0 committed locally; Sprint 1.1 approved, to be left uncommitted for review.
- No remote, commit, push, GPU run, pretrained weights or M4 without separate approval.
