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
| 1.5.7 | Reading dates with published readers; what the grid costs in text | Eight rules frozen before scoring | Done: 64% read on annotated cells, 52% delivered. **Two rules failed** (skipping review, vote) ([0033](../experiments/0033-reading-dates.md)) |
| 1.5.8 | Swedish register, knowledge transfer and roadmap | Knowledge recovered and checked; linking tested on invented data; Swedish protocol written, not run | Done. The first item of the [plan below](#toward-the-swedish-demonstration) |
| 1.5.9 | Simpler architecture, dataset integration, verification and resources | `quick` below 10 s, `full` below 60 s, results unchanged | Done, approved ([record](tables/1.5.9-simpler-architecture.md)) |
| 1.5.10 | Dates across datasets, published readers, no training | Protocol frozen first; a number per reader and dataset | Done, gate met: `fin` best on both, 78.0% Swedish and 61.0% Finnish ([0035](../experiments/0035-dates-across-datasets.md)) |
| 1.5.10.1 to 1.5.10.3 | Quality of cells, guided reading, groups | Rules frozen first | Done: guided reading +8.1 and +6.8 points |
| 1.5.11 | Training on Finnish dates | Better on Finnish, not worse on Swedish dates | Done, **gate missed** (Swedish −12.4) |
| 1.5.12 | What is forgotten | Letter errors in text rise by less than 1 point | Done, **met by half-way weights** ([ADR 0028](../adr/0028-half-way-weights-for-dates.md)) |
| 1.5.13 | Annotation efficiency | A way of choosing beats chance | Done, **gate missed**; cut short |
| 1.5.14 | Rotemansarkivet and HTRflow | Every record leads back to its cell | Done; accuracy unknown |
| 1.5.15 | Which dates to check | More than confidence alone | Done, **gate met** by a second reader |
| 1.5.16 | Demonstration and [report](../research/report.md) | Runs without data; whole ledger through HTRflow | Done. Covers 1.7, 1.9 and most of 1.10 |
| – | Steps 2 to 7 [below](#order-from-2026-12-24) | – | Done in Sprints 1.5.11 to 1.5.16, except annotation of Swedish folios by people. Step 8 is `PROPOSED` |
| – | Segmentation with references (M7, [design](../experiments/m7-design.md)) | If 1.5.4 leaves errors on known forms that references could correct | Deferred by the owner |
| 1.6 | The frozen final test | One of the interpretations, reported | **Prepared and rehearsed,** [protocol v2](../experiments/protocol-v2.md) `PROPOSED`. Opening needs the owner |
| 1.7 | HTRflow integration | A pipeline runs on a page that may be shown | `PROPOSED`. Extension, thin |
| 1.8 | How many annotated pages are needed ([design](../experiments/annotation-efficiency-design.md)) | Stage 0: spread between seeds below 0.01 | `PROPOSED`, needs about $6.4 for stages 0 and A |
| 1.9 | Interactive demonstration from scan to structured data | Every value leads back to its pixels, with its status | `PROPOSED`. **Essential** |
| 1.10 | Final report and portfolio | Owner's review. Split off from 1.9 on 2026-12-24 | `PROPOSED`. **Essential** |

"F1" in the gates means boundary F1 at 2% of table width, on training folds.

The gate for 1.2 was measured with a minimal nearest-page copy and missed. The owner approved a changed design of 1.3: search over reference and frame together, on whole openings. With it the loss is 0.042 [0.025, 0.058] on printed pages.

Setting U, consensus over lines detected without annotations, was not part of the approved Sprint 1.4 and has not been tried.

If time is short, drop 1.8 first, then setting U. Keep 1.6 and a thin 1.7. *Added 2026-12-24:* see the order below.

## Order from 2026-12-24

The owner's order, from the brief for Sprint 1.5.9. **It goes before the plans below, which are kept for their details.** A step gets its sprint number when it starts; numbers from 1.5.9 up in older documents mean the plans below.

| | Step | Data | Called before | First gate | Cost |
|---|---|---|---|---|---|
| 1, **done** (1.5.10) | **Read dates across datasets**, with the published readers as they are | Finnish folds, `dare-swedish` split by volume. ARDIS as a local reference for years | New | A frozen protocol; a number per reader and dataset, never averaged over datasets | $0 here; about 5,000 cells |
| 2 | Fine-tune `fin` on historical dates | Finnish training folds, then DARE training volumes | 1.5.9 | +5 points on annotated cells, interval above 0 ([design](../experiments/fine-tuning-design.md)) | $2.50, booked $5.00 |
| 3 | What does it forget? Ordinary handwriting before and after step 2 | `ra-ood-lines`, 19 volumes, evaluation only, on this computer | New | Change in character errors per volume; limit frozen before training | $0 |
| 4 | External validation on Swedish archive material | Ledger 07393, folios annotated by people | 1.5.10, 1.5.11 | [Swedish protocol](../experiments/swedish-validation-protocol-v1.md) approved | $0; a day of annotation |
| 5 | HTRflow from document to structured records | A page that may be shown | 1.7 | The [optional test](../htrflow-cells.md#the-optional-test), with a real reader | $0 |
| 6 | Rotemansarkivet as the final Swedish demonstration | Ledger 07393, CC BY | 1.9 | Every value leads back to its pixels, with its status | $0 |
| 7 | Annotation efficiency and choice of what to review | Finnish | 1.8 | Spread between seeds below 0.01 | $6.40 for two stages |
| 8 | Linking to registers, weak supervision | SHIBR in the open, SwedPop here only | 1.5.12 | Wrong links made on purpose are found | $0 |

The frozen final test (1.6) and the report (1.10) stay, after step 6.

### DARE as a bridge

DARE's Swedish part holds dates in cells of tables from 1918 to 1920. Its cells are short dates with ditto marks and empty cells, like the Finnish ones, and they are written much like the dates of Rotemansarkivet: `50 14/4`, `Jan 22` ([looked at](../datasets/acquisitions.md)). No other dataset here lies between the two. What is known, from the 2,444 cells fetched:

| | |
|---|---|
| Use | 1,290 cells with digits, 104 ditto marks and 1,154 empty ones: three tasks, reading, ditto and empty, scored apart |
| **The makers' split** | **Not to be used.** Its training and test lists share 20,453 pages |
| Our split | By volume, which is in the file name. 98 volumes in the lists, 26 in the pieces here. A volume lies on one side only |
| Weight | Volumes weigh the same, as source groups do in [evaluation](../evaluation.md) |
| Too few | 26 volumes give wide intervals. A power estimate comes first; more pieces can be fetched within the limits if it asks for them |
| Contamination | Whether `fin`, `lion` or `ctc` was trained on these pages is unknown. Compare readers with it said, and trust the *change* from step 2 more than the level |
| What it cannot show | Tables and rows, since the pages answer 401. Births divided over three columns, as in the ledger |
| Rights | CC BY 4.0. Private cloud is allowed by the licence; 2,034 cells were sent in 1.5.10 with the owner's approval |

**A result on DARE is no result on Rotemansarkivet.** It says whether a gain on Finnish dates survives a change of country and decade.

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

*Superseded by the [order above](#order-from-2026-12-24).* **Recommended then: 1.5.10.** It is the first answer about Swedish registers, costs nothing and is what the demonstration stands on. It needs a day of annotation from the owner, so 1.5.9 can run while the folios are being annotated, if training is approved. 1.5.9 is the better-founded gain for Finnish dates, but births in the ledger are not written as such dates.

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
| Review and merge the pull request of Sprint 1.5.9 | Publication on `main` |
| Approve a protocol for reading dates on Finnish cells and DARE, no training | Step 1 |
| Approve the [Swedish protocol](../experiments/swedish-validation-protocol-v1.md), and who annotates and reads? | 1.5.10 |
| Training of `fin`, $3.20 booked; [ADR 0023](../adr/0023-reader-for-dates.md) | 1.5.9 |
| May totals computed from SwedPop be published? | 1.5.12 |
| Send the letter about more volumes to the city archive? | A claim beyond one ledger |
| 37 Finnish pages come from volumes that end after 1926: keep them in the cloud? [Correction](../datasets/finnish-migration.md#cloud-processing) | Next use of the images |
| Budget for the annotation study, about $6.4 for stages 0 and A | 1.8 |
| Which method the sealed test split is opened for, and a protocol v2 for M6b | 1.6 |
| Ask the Family History Association to confirm private cloud processing? [Uncertainties](../datasets/finnish-migration.md#cloud-processing) | Open; the images were uploaded in private on 2026-12-23 |
