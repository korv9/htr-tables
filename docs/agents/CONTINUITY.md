# Continuity
Active handover, at most 40 lines. Replace stale lines; history is in [the sprint index](../sprints/README.md).

- **Objective:** find out whether retrieved reference pages improve column reconstruction on unseen volumes.
- **Sprint:** [1.5.2](../sprints/tables/1.5.2-neural-separators.md), learned lines (M5) and a pilot of neural segmentation (M6), is done; its gate was met on one fold. No sprint is active.
- **Branch and commit:** `sprint/1.5.2-neural-separators`, started at `35d05e5`. The sprint is uncommitted. No remote. `[TOOL]`
- **Completed:** Sprints 1.0 to 1.5.2 here; Sprints 0.1 and 0.2 outside this repository.
- **Running processes:** none here and no container on Modal. The app `htr-tables` is deployed and idle, at no cost.
- **Results so far:** all folds, F1 printed / hand-drawn: M0+ 0.825 / 0.793, M2-5 0.892 / 0.588, M3 0.901 / 0.792, M4c 0.920 / 0.795, M5 0.922 / 0.799. **Fold 3 only: M6b 0.965 / 0.909, whole structure 62.6% / 39.2%; M3 there 46.8% / 11.4%.** M3 stays the main method until five folds agree.
- **Pending experiments:** M6b on folds 0, 1, 2 and 4; weaker augmentation on the inner fold; rerun 0010 to 0012, 0014 to 0016 from their commits.
- **Checkpoints:** `runs/1.5/near.pkl` and `plus.pkl` feed 1.5.1 and 1.5.2. Weights of M6 in `runs/cloud/pilot-modal-gpu-48a737e8/files/` and in the private volume.
- **Outstanding decisions:** commit of 1.5.2; five folds of M6b, about $1.60 expected and $3.70 booked, above the $2 per experiment; is retrieval still the main question; ask the rights holder to confirm cloud use. `[USER-PENDING]`
- **Blockers:** the booking limit of $2 stops five folds until the owner decides. $21.79 of $25 is left after booking.
- **Next authorised action:** none. Five-fold training, M7 and Sprint 1.6 each need approval.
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
- No remote, commit, push, five-fold training or M7 without separate approval.
