# Roadmap

Only the owner marks work `APPROVED`. The order was accepted with Sprint 1.0; each sprint still needs its own approval to start.

| Sprint | Title | Gate before the next | Status |
|---|---|---|---|
| 1.0 | Repository foundation and research protocol | `verify.py full` passes | Done |
| 1.1 | Dataset contracts and evaluation benchmark | Metrics match hand-computed values; protocol frozen | Done |
| 1.2 | Table localisation, M0 and M0+ | On printed pages, M1 loses at most 0.05 F1 with the automatic box against the true box | Done, **gate missed** (0.30); committed |
| 1.3 | Representation, retrieval and alignment (M1) | Nearest page beats random and most common reference | Done, gate met; committed |
| 1.4 | Template consensus (M2, setting U) | Number of neighbours chosen, or consensus dropped | Done, **five neighbours**; committed |
| 1.4.1 | Modal as an optional backend | Smoke test and equal results on Modal | Done, gate met; committed |
| 1.5 | Choice per page and confidence (M3) | Method frozen | Done, **frozen**; committed |
| 1.5.1 | Lines combined within a page, by rules (M4) | Printed structure at least 3 points over always M2-5 | Done, **gate missed** (−0.6); committed |
| 1.5.2 | Learned lines (M5) and a pilot of neural segmentation (M6) | Pilot at least 0.02 F1 over M3, structure not lower | Done, **gate met** (+0.070, one fold); uncommitted |
| 1.5.3 | M6b on five folds, one seed ([reasons](../experiments/0017-m6-pilot.md#recommendation)) | Better than M3 on all folds together, printed and hand-drawn; then the main method changes | `PROPOSED`, needs a limit above $2 |
| – | Segmentation with references (M7, [design](../experiments/m7-design.md)) | After 1.5.3, and if errors at the sides of known forms remain | `PROPOSED` |
| 1.6 | Generalisation and statistical evaluation | One of the four interpretations, reported | `PROPOSED` |
| 1.7 | HTRflow integration | A pipeline runs on a page that may be shown | `PROPOSED` |
| 1.8 | Annotation sampling and data gaps | Optional | `PROPOSED` |
| 1.9 | Demonstration, report and release preparation | Owner's review | `PROPOSED` |

"F1" in the gates means boundary F1 at 2% of table width, on training folds.

The gate for 1.2 was measured with a minimal nearest-page copy and missed. The owner approved a changed design of 1.3: search over reference and frame together, on whole openings. With it the loss is 0.042 [0.025, 0.058] on printed pages.

Setting U, consensus over lines detected without annotations, was not part of the approved Sprint 1.4 and has not been tried.

If time is short, drop 1.8 first, then setting U. Keep 1.6 and a thin 1.7.

## Uncommitted candidates

Learnt embeddings, trainable detectors, graph-based records, cell-level active learning, Workbench integration, Lance storage, Rask, a second dataset (READ ABP Table), Swedish birth registers.

## Open decisions for the owner

| Question | Needed by |
|---|---|
| Commit of Sprint 1.5.2 | Before the next sprint |
| Five folds of M6b: about $1.60 expected, $3.70 booked, above the $2 per experiment | 1.5.3 |
| The best method so far uses no references. Is the main question still retrieval, or the best reconstruction? | Before 1.6 |
| Open the test split for M3, or once for M6 after five folds | 1.6 |
| Public repository, and when | 1.9 |
| Ask the Family History Association to confirm private cloud processing? [Uncertainties](../datasets/finnish-migration.md#cloud-processing) | Open; the images were uploaded in private on 2026-12-23 |
