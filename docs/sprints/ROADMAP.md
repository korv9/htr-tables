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
| 1.5.2 | Learned lines (M5) and a pilot of neural segmentation (M6) | Pilot at least 0.02 F1 over M3, structure not lower | Done, **gate met** (+0.070, one fold); committed |
| 1.5.3 | M6b on five folds, one seed | Six conditions on four new folds | Done, **five met** (+0.064), the sixth failed on 2 of 1,002 pages; committed. M6b is the main method by an exception ([ADR 0019](../adr/0019-m6b-replaces-m3.md)) |
| 1.5.4 | Division into tables, with the same networks | At least 3 points of structure, chosen on inner folds | `PROPOSED`, no GPU |
| – | Segmentation with references (M7, [design](../experiments/m7-design.md)) | If 1.5.4 leaves errors on known forms that references could correct | Deferred by the owner |
| 1.6 | Generalisation and statistical evaluation | One of the four interpretations, reported | `PROPOSED` |
| 1.7 | HTRflow integration | A pipeline runs on a page that may be shown | `PROPOSED` |
| 1.8 | How many annotated pages are needed ([design](../experiments/annotation-efficiency-design.md)) | Stage 0: spread between seeds below 0.01 | `PROPOSED`, needs about $6.4 for stages 0 and A |
| 1.9 | Demonstration, report and release preparation | Owner's review | `PROPOSED` |

"F1" in the gates means boundary F1 at 2% of table width, on training folds.

The gate for 1.2 was measured with a minimal nearest-page copy and missed. The owner approved a changed design of 1.3: search over reference and frame together, on whole openings. With it the loss is 0.042 [0.025, 0.058] on printed pages.

Setting U, consensus over lines detected without annotations, was not part of the approved Sprint 1.4 and has not been tried.

If time is short, drop 1.8 first, then setting U. Keep 1.6 and a thin 1.7.

## What next, by evidence

Ordered by scientific value, use to an archive and cost. $17.74 of $25 is left; nothing below is approved.

| | Step | Evidence for it | Cost on Modal | Judgement |
|---|---|---|---:|---|
| 1 | Better division into tables | 128 pages have every line right and only the division wrong: up to 10 points of structure. M2-5 knows the number of tables on 97 of 130 failing pages | $0 | **First** |
| 2 | Annotation study, stages 0 and A | An archive must know how much to annotate. Stage 0 also gives the missing spread between seeds | About $6.4 | **Second** |
| 3 | Rows and cells | Columns alone are not a table. Annotations exist (478,635 cells) | Not estimated | **Third**; needs its own protocol |
| 4 | HTRflow integration, thin | Makes the work usable where Riksarkivet already works. Teaches little about methods | $0 | With 3, or before the deadline of the demonstration |
| 5 | Handwriting recognition downstream | Shows whether better columns give better text. Needs cells first | Unknown | After 3 |
| 6 | Higher resolution | The maps can hold the lines at this size; whether the network sees more is untested | About $1 for one fold | Only if 1 leaves lines that are not in the map (140 of 604) |
| 7 | M7 | References know the number and ends of tables on printed forms. Votes on lines gave nothing | $1 to $4 | Wait for 1, which may take the same gain |
| 8 | More training of M6a | Same errors as M6b; hand-drawn F1 lower | $1.3 | Only if the origin of the weights becomes a question |

## Uncommitted candidates

Learnt embeddings, graph-based records, cell-level active learning, Workbench integration, Lance storage, Rask, a second dataset (READ ABP Table), Swedish birth registers.

## Open decisions for the owner

| Question | Needed by |
|---|---|
| Budget for the annotation study, about $6.4 for stages 0 and A | 1.8 |
| 1.5.4 | Division into tables, with the same networks | At least 3 points of structure, chosen on inner folds | `PROPOSED`, no GPU |
| Which method the sealed test split is opened for, and a protocol v2 for M6b | 1.6 |
| Public repository, and when | 1.9 |
| Ask the Family History Association to confirm private cloud processing? [Uncertainties](../datasets/finnish-migration.md#cloud-processing) | Open; the images were uploaded in private on 2026-12-23 |
