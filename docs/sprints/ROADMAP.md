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
| 1.5.4 | Division into tables, bands, reproducibility, model documentation | At least 3 points of structure, chosen on inner folds | Done, **gate narrowly missed** (+2.6 [1.4, 3.9]); the frozen conditions, 1 point among them, are met; committed. M6b-P4 is the incumbent ([ADR 0020](../adr/0020-divide-by-whole-hypotheses.md)) |
| 1.5.5 | Cells, rows and what errors do downstream | Four rules frozen before scoring | Done, **three met, one failed** (trust per cell). Rows are the weak part ([0026](../experiments/0026-automatic-rows.md)); committed |
| 1.5.6 | A network for rows, pilot; what the transcribed cells hold | Five rules frozen before scoring | Done, **three of five failed.** R3 stays ([0029](../experiments/0029-neural-rows.md)); committed |
| 1.5.7 | Reading dates with published readers; what the grid costs in text | Eight rules frozen before scoring | Done: 64% read on annotated cells, 52% delivered. **Two rules failed** (skipping review, vote) ([0033](../experiments/0033-reading-dates.md)); uncommitted |
| 1.5.8 | Swedish register, knowledge transfer and roadmap | Knowledge recovered and checked; linking tested on invented data; Swedish protocol written, not run | Done; uncommitted. The first item of the [plan below](#toward-the-swedish-demonstration) |
| 1.5.9 | Adapt `fin` to dates, stage 1 ([design](../experiments/date-adaptation-design.md)) | +5 points on annotated cells, interval above 0 | `PROPOSED`. Extension |
| 1.5.10 | Ledger 07393, tables zero-shot ([protocol](../experiments/swedish-validation-protocol-v1.md)) | Scores 1 to 3 for S0 to S3, on folios annotated by people | `PROPOSED`. **Essential** |
| 1.5.11 | Ledger 07393, cells and reading | Scores 4, 6 and 7 on cells read blind by people | `PROPOSED`. **Essential** |
| 1.5.12 | Agreement with the register | Every record has a status; numbers stay local | `PROPOSED`. Extension |
| 1.5.13 | Quality of whole tables | A flag per table finds shifted columns better than chance on both collections | `PROPOSED`. Extension |
| – | Segmentation with references (M7, [design](../experiments/m7-design.md)) | If 1.5.4 leaves errors on known forms that references could correct | Deferred by the owner |
| 1.6 | Generalisation and statistical evaluation: the frozen final test | One of the four interpretations, reported | `PROPOSED`. **Essential** |
| 1.7 | HTRflow integration | A pipeline runs on a page that may be shown | `PROPOSED`. Extension, thin |
| 1.8 | How many annotated pages are needed ([design](../experiments/annotation-efficiency-design.md)) | Stage 0: spread between seeds below 0.01 | `PROPOSED`, needs about $6.4 for stages 0 and A |
| 1.9 | Interactive demonstration from scan to structured data | Every value leads back to its pixels, with its status | `PROPOSED`. **Essential** |
| 1.10 | Final report and portfolio | Owner's review. Split off from 1.9 on 2026-12-24 | `PROPOSED`. **Essential** |

"F1" in the gates means boundary F1 at 2% of table width, on training folds.

The gate for 1.2 was measured with a minimal nearest-page copy and missed. The owner approved a changed design of 1.3: search over reference and frame together, on whole openings. With it the loss is 0.042 [0.025, 0.058] on printed pages.

Setting U, consensus over lines detected without annotations, was not part of the approved Sprint 1.4 and has not been tried.

If time is short, drop 1.8 first, then setting U. Keep 1.6 and a thin 1.7. *Added 2026-12-24:* see the order below.

## Toward the Swedish demonstration

Written in Sprint 1.5.8 after the owner's brief ([ADR 0024](../adr/0024-swedish-register-as-application.md)). Everything is proposed. **Order by need, not by number:** a thin 1.9 on the open ledger can begin as soon as 1.5.10 has cells, and grows with each sprint.

```mermaid
flowchart LR
  A[1.5.8 Consolidation] --> C[1.5.10 Tables, zero-shot] --> D[1.5.11 Reading] --> I[1.9 Demonstration] --> J[1.10 Report]
  B[1.5.9 Adapt to dates] -.-> D
  D -.-> E[1.5.12 Register]
  D -.-> F[1.5.13 Quality of tables]
  A --> H[1.6 Final test] --> J
  I -.-> G[1.7 HTRflow]
  F -.-> K[1.8 Annotation study]
```

Solid: essential. Dotted: extension.

| Sprint | Purpose, question | Data | Needs first | Work | Measured by | Cost | Main risk | Delivers |
|---|---|---|---|---|---|---|---|---|
| 1.5.9 | Teach `fin` the form of dates. RQ3 | Finnish dates | Approval of training and money | Speed test, then three seeds | Digits right, folds 0 and 1 | $1.60, booked $3.20 | May help moves only, not births in the ledger | Adapted reader, or a refuted idea |
| 1.5.10 | Does the Finnish system find Swedish cells? RQ1, RQ4 | Ledger | Approval of the protocol; **four folios annotated by a person** | Freeze; run S1, S2, S0, S3 | Column and row F1, linked cells | $0, local | One table over four panels; annotation takes longer than thought | First Swedish result; map of failures |
| 1.5.11 | What do readers make of the cells? RQ2, RQ8 | Ledger | 1.5.10; **400 cells read by two people** | Page for blind reading; `fin` and `lion` on annotated and automatic cells | Digits and dates right, delivered | $0, local; some hours of processor time | Low resolution; two readers needed | Structured records with verified sample |
| 1.5.12 | Can a register check readings? RQ5 | Ledger, SwedPop | 1.5.11; answer on publication | Link, compare, sort the differences | Share comparable, share agreeing | $0, local only | Results may not be shown | Method in public, numbers local |
| 1.5.13 | Which tables are wrong as a whole? RQ1, RQ8 | Finnish, ledger | 1.5.10 | Checks of columns, dates and ranges per table | Wrong tables found per table looked at | $0 | Earlier flags per cell failed | A list for review |
| 1.8 | How much must be annotated? RQ6 | Finnish | Money | [Design](../experiments/annotation-efficiency-design.md); after it, Swedish pages | F1 by number of pages | $6.40 for two stages | Too few groups to see small gains | Curve, or an honest "not shown" |
| 1.7 | Does it run where archives work? RQ7 | A ledger folio | 1.5.10 | Pipeline with `TableCells` and a reader | Same cells and texts as outside | $0 | HTRflow changes | Example that anyone can run |
| 1.6 | Final test, once | Sealed Finnish test set | Choice of methods; new protocol version | One run | Frozen measures | Under $1, or local | A bad result must stand | The only confirmed numbers |
| 1.9 | Show it: scan, cells, text, status, export | Ledger, CC BY | 1.5.10; better with 1.5.11 | One command to JSON lines, then a page to look at | Every value traced to its pixels | $0 | Polishing before results exist | Demonstration without restricted data |
| 1.10 | Tell it | All public results | 1.6, 1.9 | Report and portfolio text | Owner's review | $0 | Claiming too much | Report |

**Recommended next: 1.5.10.** It is the first answer about Swedish registers, costs nothing and is what the demonstration stands on. It needs a day of annotation from the owner, so 1.5.9 can run while the folios are being annotated, if training is approved. 1.5.9 is the better-founded gain for Finnish dates, but births in the ledger are not written as such dates.

## What next, by evidence

Ordered by scientific value, use to an archive and cost. $11.75 of $25 is left after booking; nothing below is approved. Revised after Sprint 1.5.7, which did C. Sprint 1.5.8 added the [Swedish plan](#toward-the-swedish-demonstration), which goes first.

| | Step | Evidence for it | Cost on Modal | Judgement |
|---|---|---|---:|---|
| – | Better division into tables | Done in 1.5.4: +2.6 points. Little is left to win from the number of tables ([0022](../experiments/0022-division-errors.md)) | $0 | **Done** |
| A | A network for rows, pilot on one fold | Done in 1.5.6: +3.2 points of linked cells, 8% of the gap. Four more folds would cost about $1.40 and are not justified ([0029](../experiments/0029-neural-rows.md)) | $0.78 | **Done, not adopted** |
| B | Number of columns checked against similar pages | Done in 1.5.6: the repair adds 0.4 points and is rejected; the flag is right on 62% of flagged printed pages ([0030](../experiments/0030-number-of-columns.md)) | $0 | **Done.** The flag can guide review |
| C | Handwriting recognition, first test on dates | Done in 1.5.7: the reader causes 55% of the losses, crops 21%, wrong places 16% ([0033](../experiments/0033-reading-dates.md)) | $0.95 | **Done** |
| D | Adapt `fin` to dates, stage 1 ([design](../experiments/date-adaptation-design.md)) | The largest loss, and both conditions frozen for proposing it are met. Its stage 2 is an annotation study on text | About $1.60, booked $3.20 | **Proposed first.** Needs approval of training |
| E | Column numbers of whole tables | 20 of 174 tables hold four fifths of the wrong variables. The flag of 0030 or a person can look at one number per table | $0 | **With D** |
| 1 | Rules for annotation at the fold and between rows, and a small set of pages annotated twice | R3 and R4 fail in the same places; whether those are errors or choices is unknown. Printed forms are annotated in two ways at the fold (57 of 130 pages against 73). Says how much of the remaining error is no error, and gives the ceiling for every later step | $0, some hours of the owner | After D and E. Rows cost dates only 3 points |
| 2 | Annotation study, stages 0 and A | An archive must know how much to annotate. Stage 0 also gives the missing spread between seeds | About $6.4 | Later. D's stage 2 asks the same question about text, for the part that now costs most |
| 3 | Rows and cells | Done in 1.5.5 with rules and trees: 45% / 37% of the cells have the right person and variable | $0 | **Done**; goes on as A |
| 4 | HTRflow integration, thin | Makes the work usable where Riksarkivet already works. Teaches little about methods | $0 | With 3, or before the deadline of the demonstration |
| 5 | Reading names, places and occupations | 1.5.7 covers dates only. Needs the development split or three volumes from one parish | Under $0.50 | After D |
| 6 | Higher resolution | The maps can hold the lines at this size; whether the network sees more is untested | About $1 for one fold | After 2. 140 of 604 missing lines are not in the map, most of them in hand-drawn books |
| 7 | M7 | References know the number and ends of tables on printed forms. Votes on lines gave nothing | $1 to $4 | Wait. P3 and P4 took the gain in the number of tables; forms without references gain nothing from references |
| 8 | More training of M6a | Same errors as M6b; hand-drawn F1 lower | $1.3 | Only if the origin of the weights becomes a question |

## Uncommitted candidates

Learnt embeddings, graph-based records, cell-level active learning, Workbench integration, Lance storage, Rask, a second dataset (READ ABP Table), Swedish birth registers.

## Open decisions for the owner

| Question | Needed by |
|---|---|
| Approve the [Swedish protocol](../experiments/swedish-validation-protocol-v1.md), and who annotates and reads? | 1.5.10 |
| Training of `fin`, $3.20 booked; [ADR 0023](../adr/0023-reader-for-dates.md) | 1.5.9 |
| May totals computed from SwedPop be published? | 1.5.12 |
| Send the letter about more volumes to the city archive? | A claim beyond one ledger |
| 37 Finnish pages come from volumes that end after 1926: keep them in the cloud? [Correction](../datasets/finnish-migration.md#cloud-processing) | Next use of the images |
| Budget for the annotation study, about $6.4 for stages 0 and A | 1.8 |
| Which method the sealed test split is opened for, and a protocol v2 for M6b | 1.6 |
| Public repository, and when | 1.9 |
| Ask the Family History Association to confirm private cloud processing? [Uncertainties](../datasets/finnish-migration.md#cloud-processing) | Open; the images were uploaded in private on 2026-12-23 |
