# Experiments

For results by research question, see the [report](../research/report.md). For comparisons by model, see the [registry](../models/README.md). The chronological record below preserves rejected methods and protocol deviations.

**Reading note, 2026-12-24.** In 0041 and 0048, “by eye” and “right” against the ledger readings denote agreement with an AI assistant. In 0045 “unread” refers to prior project evaluation. Pretraining exposure remains uncertain. See the [audit](../research/review.md).

| Document | Status |
|---|---|
| [Protocol v1](protocol-v1.md), with [evaluation definitions](../evaluation.md) | **Frozen** in Sprint 1.1. Hashes in `benchmark/v1/freeze.json` |
| [0001: M0](0001-m0.md) | Done, `exploratory`, reproduced. F1 0.47 printed, 0.50 hand-drawn |
| [0002: M0+](0002-m0-plus.md) | Done, `exploratory`, reproduced. F1 0.83 printed, 0.79 hand-drawn; whole structure right on 9% and 11% |
| [0003: outline study](0003-outline-study.md) | Done, `oracle`, reproduced. **Gate missed:** a copied layout loses 0.30 F1 with automatic outlines, limit 0.05 |

| [0004: M1](0004-m1.md) | Done, `exploratory`. Printed: F1 0.88, structure 46%, better than M0+. Hand-drawn: F1 0.59, structure 0%, **worse than M0+** |
| [0005: limits of M1](0005-m1-limits.md) | Done, `oracle`. Cost of an unknown outline 0.04 on printed pages |
| [0006: complementarity](0006-complementarity.md) | Done, `exploratory` and `oracle`. The retrieval score tells well when M1 is better than M0+ |
| [0007: M2](0007-m2.md) | Done, `exploratory`. Consensus raises whole structure on printed pages from 46% to 49% (50% with five equal votes). No help on hand-drawn pages |
| [0008: ambiguity](0008-consensus-ambiguity.md) | Done, `post-hoc`. Limits per source group change nothing. 29% of printed pages deviate from the usual annotation of their form |
| [0009: choosing, unknown forms](0009-choosing-and-unknown-forms.md) | Done, `exploratory` and `oracle`. Choosing between M0+ and M2 could add up to 0.036 F1 on printed pages |
| [Tuning and budgets](tuning-and-budgets.md) | Count of what was tried; rule for M3, approved by the owner |
| [Extension 1.5](extension-1.5.md) | **Frozen** before the first router was scored. Exploratory; does not change protocol v1 |
| [0010: M3](0010-m3-router.md) | Done, `exploratory`. F1 0.867 over all pages, hand-drawn protected. **On known printed forms worse than always M2-5.** Learning not clearly better than one threshold |
| [0011: quality, unknown forms](0011-quality-and-unknown-forms.md) | Done, `exploratory`. 10% review finds 66% of the severe failures; wrong structures are too common to rank |
| [0012: boundary oracle](0012-boundary-oracle.md) | Done, `oracle`. Ceiling for combining lines: structure 73% on printed pages |
| [0013: Modal](0013-modal-backend.md) | Done, `exploratory`, synthetic. Same answers as here; slower than four local processes for work of this size |
| [Extension 1.5.1](extension-1.5.1.md) | **Frozen** before M4 was scored on folds 3 and 4. Exploratory; does not change protocol v1 |
| [0014: M4](0014-m4-fusion.md) | Done, `exploratory`. **Gate missed.** Printed F1 0.920, the best so far, but whole structure 49.6% against 50.2% for M2-5 |
| [0015: line errors](0015-line-errors.md) | Done, `oracle` and `post-hoc`. The ceiling of 73% holds when lines are really drawn; part of it is chance |
| [Extension 1.5.2](extension-1.5.2.md) | **Frozen** before the outer fold of M5 and M6 was read. Exploratory; does not change protocol v1 |
| [0016: M5](0016-m5-learned-lines.md) | Done, `exploratory`. Right about 81% of disputed printed lines (M3 67%); printed F1 0.922, **no more whole pages** |
| [0017: M6 pilot](0017-m6-pilot.md) | Done, `exploratory`, **one fold, one seed. Go.** F1 0.965 printed and 0.909 hand-drawn; whole structure 62.6% and 39.2%. References add nothing on top |
| [Extension 1.5.3](extension-1.5.3.md) | **Frozen** before M6b was trained for the four other folds. Exploratory; does not change protocol v1 |
| [0018: M6b on five folds](0018-m6-five-folds.md) | Done, `exploratory`, one seed. **Five of six conditions met, the sixth on 1,000 of 1,002 pages:** averaged F1 +0.064 over M3 on four new folds, structure +18.5 points. Number of tables right less often |
| [0019: weaker augmentation](0019-weaker-augmentation.md) | Done, `exploratory`, inner fold. **No gain** (0.900 against 0.914) |
| [0020: where errors arise](0020-where-errors-arise.md) | Done, `oracle` and `post-hoc`. Resolution of the maps costs nothing. **Corrected by 0022:** the division into tables costs about three points of structure, not ten |
| [Extension 1.5.4](extension-1.5.4.md) | **Frozen** before any variant was scored on an outer fold. Exploratory; does not change protocol v1 |
| [0021: dividing lines into tables](0021-table-division.md) | Done, `exploratory`. **P2, P3 and P4 meet all five conditions.** P4: whole pages +2.6 points, F1 +0.031, number of tables +7.3 points. References help with the number of tables |
| [0022: why tables are divided wrongly](0022-division-errors.md) | Done, `oracle` and `post-hoc`. Corrects 0020. Ceiling +2.8 points with the true number of tables |
| [0023: bands](0023-bands.md) | Done, `exploratory`. **No gain** with 8, 16, 32 or 64 bands |
| [0024: GPU and CPU](0024-gpu-and-cpu.md) | Done, `post-hoc`. Half precision on one page, 8-bit rounding on the other. Explained, not resolved |
| [Extension 1.5.5](extension-1.5.5.md), with [cell evaluation](../cell-evaluation.md) | **Frozen** before any row method was scored on an outer fold. Exploratory; does not change protocol v1 |
| [0025: cells with annotated rows](0025-cells-with-annotated-rows.md) | Done, `oracle`. 81.9% / 75.9% of the cells correct with M6b-P4; 61% on pages that are not whole |
| [0026: automatic rows](0026-automatic-rows.md) | Done, `exploratory`. End to end 45.1% / 37.2% of the cells have the right person and variable. **Rows are the weak part** |
| [0027: what one error costs](0027-what-one-error-costs.md) | Done, `simulated` and `oracle`. A lost column line spoils four cells in ten, almost silently; a lost row line hardly any |
| [0028: can cells be trusted?](0028-can-cells-be-trusted.md) | Done, `exploratory`. **Rule failed:** no cell can skip review |
| [Extension 1.5.6](extension-1.5.6.md) | **Frozen** before R4 was trained and before repaired columns were scored. Exploratory; does not change protocol v1 |
| [0029: a network for rows](0029-neural-rows.md) | Done, `exploratory`, **one fold, one seed. Three of five rules failed.** Linked cells +3.2 points over R3 [0.5, 5.7], 8% of the distance to annotated rows. R3 stays |
| [0030: number of columns](0030-number-of-columns.md) | Done, `exploratory`. Similar pages can **flag** printed pages with a wrong number of columns (62% right). The **repair is rejected** |
| [0031: audit of cell scores](0031-audit-of-cell-scores.md) | Done, audit. The 53.1 points and the 207,765 cells of 1.5.5 hold |
| [Reading of cells](handwriting-design.md) | Proposal of 1.5.6. Done for dates in 0033 |
| [Extension 1.5.7](extension-1.5.7.md) | **Frozen** before the evaluation folds were read. Exploratory; does not change protocol v1 |
| [0032: cutting cells](0032-cutting-cells.md) | Done, `development`. White outside the polygon and no margin, as HTRflow does, is as good as anything for large readers. Margins from 20% harm |
| [0033: reading dates](0033-reading-dates.md) | Done, `exploratory`. `fin` reads 64.1% of the dates right on annotated cells and delivers 51.8% through the automatic chain. The reader causes 55% of the losses, and columns cost more than rows |
| [0034: confidence and review](0034-confidence-and-review.md) | Done, `exploratory`. **Two rules failed:** hardly any record can skip review at 95% right, and a vote of three is worse than the best reader |
| [0035: dates across datasets](0035-dates-across-datasets.md) | Done, `exploratory`. Rules in [extension 1.5.10](extension-1.5.10.md). `fin` reads 78.0% of Swedish dates in DARE right, `lion` 72.6%, `ctc` 56.5%. Room for training about 15 points at most; no safe way to skip review |
| [0036: quality of date cells](0036-quality-of-date-cells.md) | Done, `exploratory`. Blank, shifted or cut pictures and doubtful labels in about 10% of the Swedish cells, a sixth or more of the errors of `fin`. Flags for four faults hold, one was rejected |
| [0037: dates written by the calendar](0037-dates-written-by-the-calendar.md) | Done, `exploratory`, [rules frozen first](extension-1.5.10.2.md). Guided writing +8.1 points on Swedish and +6.8 on Finnish dates. Fields apart, cleaning, tighter cuts and a vote rejected |
| [0038: groups of alike cells](0038-groups-of-alike-cells.md) | Done, `exploratory`, [rules frozen first](extension-1.5.10.3.md). Negative: groups are unstable and add nothing to confidence. Distances find faulty pictures |
| [0039: learning from Finnish dates](0039-learning-from-finnish-dates.md) | Done, `exploratory`, [rules frozen first](extension-1.5.11.md). Training: +5.5 points on Finnish, −12.4 on Swedish dates. Rejected |
| [0040: what the reader forgets](0040-what-the-reader-forgets.md) | Done, `exploratory`, [rules frozen first](extension-1.5.12.md). Half-way weights: +6.2 on Finnish, +1.7 on Swedish dates, +0.5 points of letter errors in text. Proposed |
| [0041: the chain on a Swedish ledger](0041-the-chain-on-a-swedish-ledger.md) | Done, `exploratory`, [rules frozen first](extension-1.5.14.md). No truth by people. Finnish networks do not carry over by themselves; dates of birth go through HTRflow to records |
| [0042: which cells to annotate](0042-which-cells-to-annotate.md) | Done, `exploratory`, [rules frozen first](extension-1.5.13.md), cut short. No way of choosing beats chance |
| [0043: which dates to check first](0043-which-dates-to-check.md) | Done, `exploratory`, [rules frozen first](extension-1.5.15.md). A second reader is the best alarm; single cells before whole pages |
| [0044: rehearsal of the final test](0044-rehearsal-of-the-final-test.md) | Done, `validation`, development pages only, by [protocol v2](protocol-v2.md) (`PROPOSED`). M6b-P4 57% whole pages, M3 32%. The test set stays sealed |
| [0045: weights on the way](0045-weights-on-the-way.md) | Done, `exploratory`, [rules frozen first](extension-1.5.17.md). On 31 new volumes half-way weights gain nothing on Swedish dates (+0.3), a quarter of the fully trained ones +1.5, the guide +8.8 |
| [0046: names, occupations and places in tables](0046-names-occupations-places.md) | Done, `exploratory`, [rules frozen first](extension-1.5.18.md). `fin` best, 11.1% of the letters wrong. Lists mend closed columns and never names |
| [0047: occupations to codes](0047-occupations-to-codes.md) | Done, `exploratory`, [rules frozen first](extension-1.5.19.md). OccCANINE bears one wrong letter in ten; 79.7% on correct text, just under the limit |
| [0048: names in the ward ledger](0048-names-in-the-ward-ledger.md) | Done, `exploratory`, [rules frozen first](extension-1.5.20.md). 80 of 101 words in names agree with one reading by eye, 14 of 27 in occupations |
| [0049: one reading, many cells](0049-finding-the-same-word.md) | Done, `exploratory`, [rules frozen first](extension-1.5.21.md). Search in the reader's text beats pictures. 17 readings settle 112 of 113 occupations |
| [Fine-tuning a reader on dates](fine-tuning-design.md) | Proposal after 0035, with rules for gain, forgetting and annotation. Nothing trained |
| [Adapting a reader to dates](date-adaptation-design.md) | Proposal with an annotation study. Nothing trained |
| [A digit classifier against general readers](specialised-reader-design.md) | Feasibility. Nothing run |
| [Swedish validation, protocol v1](swedish-validation-protocol-v1.md) | Written in Sprint 1.5.8, **not frozen, nothing run**. Replaces the [first design](swedish-validation-design.md) |
| [Annotation study](annotation-efficiency-design.md) | Proposal. Nothing run |
| [Design of M7](m7-design.md) | Proposal: references as input channels, with protection against wrong ones. Nothing built |
| [Plan for M5 to M7](learned-methods-plan.md) | The plan before Sprint 1.5.2. M5 and the pilot of M6 are done |
| [Summary of M3](summary-m3.md) | Performance, limits and kinds of errors, for planning. Counts are `post-hoc` |
| [M3 proposal](m3-proposal.md) | Carried out in Sprint 1.5, with the changes in the extension |

Numbers are in `benchmark/results-1.2.json`, `results-1.3.json`, `results-1.4.json`, `results-1.5.json`, `results-1.5.1.json`, `results-1.5.2.json`, `results-1.5.3.json`, `results-1.5.4.json`, `results-1.5.5.json` and `results-1.5.6.json`; counts of transcribed cells in `text-1.5.6.json`. Reading, Sprint 1.5.7: `reading-1.5.7.json` and the other `reading-*` files. Models side by side: [docs/models](../models/README.md). `benchmark/v1/study.json` measures the metric and the intervals on altered training annotations; it says nothing about any method.

Results recovered from the owner's earlier project, on ARDIS and ledger 07393, are in `recovered-1.5.8.json` and [previous research](../research/previous-research.md). They are not experiments of this project.

## What a label can claim

| Kind of evidence | Which results | What it supports |
|---|---|---|
| Reproduced | 0001 to 0003 from commit `8262ea1`; 0004 to 0006 from `1e97775`; the predictions of 0007 from `87108d2` | The numbers follow from the code and data |
| Exploratory development | 0001, 0002, 0004, 0006, 0007, 0009, 0010, 0011 | Out-of-fold estimates on data that shaped the design |
| Post-hoc diagnostics | Joint search in 0003; parts of 0005; 0008; marked parts of 0010 | Ideas for the next step |
| Independent confirmation | **None yet** | Needs the sealed test split under a frozen method |

## Reproductions

| Date | Commit | Result |
|---|---|---|
| 2026-12-23 | `8262ea1` (Sprint 1.2) | Clean clone, all steps from raw images. Selection and the out-of-fold predictions of M0 and M0+ identical on all 1,252 pages. Every number in `results-1.2.json` identical except time and memory (25 values), which are higher because another job was running |
| 2026-12-23 | `1e97775` (Sprint 1.3) | Clean clone, page descriptions rebuilt from raw images, stored runs of 1.2 as input. All 57 stored files identical: grid, selection, predictions, controls and oracles. 3,226 of 3,233 values in `results-1.3.json` identical; the other 7 are time and memory. **In a clean clone the parallel start fails on Windows,** because the workers write one cache file at once. The file was made first with `load()`; the code was not changed. Repaired in Sprint 1.4 |
| 2026-12-23 | `87108d2` (Sprint 1.4) | **Full recomputation:** clean clone, no stored runs, all steps of 1.2, 1.3 and 1.4 from raw images up to the out-of-fold predictions of M2. All 54 files identical apart from recorded seconds: grids, selections, neighbours, votes and predictions. The controls, oracles and development scores were not computed again in this chain |
| 2026-12-23 | Sprint 1.4 before its commit | **Cached reproduction:** clean copy, stored runs of 1.2 and 1.3 as input. All 15 files, figures and reported values identical |

Records 0001 to 0009 are left as written. Reproduction does not make them confirmatory: the data had already shaped the methods, and the deviations below stand.

## Deviations from a frozen protocol

| Date | Protocol | Deviation, reason and effect |
|---|---|---|
| 2026-12-23 | v1, 5.3 | **M0+ got more tuning than 50 configurations.** While it was being designed, about 90 variants were scored on 251 pages of folds 0 to 2. The formal run then chose among 48 listed ones. Known at the time: the scores of that sample. Likely effect: scores on folds 0 to 2 slightly too high. They are in fact lower than on folds 3 and 4, and the development split agrees. M3 should be allowed the same exploration |
| 2026-12-23 | v1, 5.1 | Error statistics behind the design, such as how often a true boundary has a visible line, were computed on all training folds. Inspection is allowed (5.5); it is noted because folds 3 and 4 are therefore not untouched |
| 2026-12-23 | v1, 5.3 | **Informal exploration of M1:** 32 variants scored on the same 251 pages before the formal run of 30 listed configurations. The protocol does not say how to count such exploration. Folds 3 and 4 were not scored, and show a gain of the same size |
| 2026-12-23 | v1, 5.5 | The idea behind M2, five votes, was measured on all training folds in Sprint 1.3. M2 itself had no informal variants: 40 listed settings, all reported |
| 2026-12-23 | v1, 5.5 | The idea behind M1, joint search and whole openings, came from errors measured on all training folds in Sprint 1.2 |
| 2026-12-23 | v1, 4 | **M3 chooses a whole answer instead of combining lines,** and uses M2 with five equal votes, fixed after seeing Sprint 1.4. The original M2 keeps its results. Of the ablations of M3 listed in v1, fallback always, never and by confidence is reported; random and most frequent references inside M3 are not |

| 2026-12-23 | v1, 4 | **M4 of Sprint 1.5.1 is not in protocol v1.** It has 48 listed settings and 79 informal variants on the 251-page sample. The sample promised +3.5 points over M2-5 in printed structure; folds 3 and 4, unseen until the formal run, gave −3.5. The exploration was too hopeful |
| 2026-12-23 | Extension 1.5.2 | **The interval of the averaged difference** in 0017 came from a bootstrap with fixed weights. Corrected: [+0.040, +0.098] instead of [+0.039, +0.106]. The decision is the same |
| 2026-12-23 | Extension 1.5.4 | **The order of the candidates had a flaw.** P3 was put after P4 because it needs an index, but P4 needs one too. With equal treatment P3 could have won; the two are level. Settings chosen for whole pages ("S") could not differ from the others, so that test was empty |
| 2026-12-23 | v1, 5.5 | The variants of Sprint 1.5.4 came from errors studied on all outer folds of M6b, and stored maps were used again. About 90 informal variants on 752 inner pages of folds 0 to 2, bands on 377 |
| 2026-12-23 | Extension 1.5.5 | **Two repairs of the scoring code after the freeze:** pages without scored cells stopped the program, and the overlap of very thin cells was computed wrongly by OpenCV (4 of 424,741 pairs). All scores were computed again. No method or rule changed ([0025](0025-cells-with-annotated-rows.md#record)) |
| 2026-12-24 | Extension 1.5.5 | **Post-hoc measures added after the results:** crops with a margin (0026) and trust at an overlap of 0.50 (0028). Marked as such; the frozen rules are judged without them |
| 2026-12-24 | Extension 1.5.6 | **Code changed after the freeze, not the method:** the maps of R4 are read a few at a time, since both networks at once took more memory than the computer had; a missing import. Added after the result was seen: what right places or right counts would give, shared mistakes and crops with a margin. Marked `post-hoc`; no rule uses them ([0029](0029-neural-rows.md#record)) |
| 2026-12-24 | Extension 1.5.7 | **Code changed after the first hash, no rule:** a repair in `reading_results.py` before any score, and the export for HTRflow in `reading_study.py`. The results of `fin` were seen before the other two had read; recipes were frozen. Development used 467 of 1,920 cells to save money. Tables that are wholly off, R4 judged by reading, years, sure errors and the second try with `lion` are `post-hoc` ([0033](0033-reading-dates.md#record)) |
| 2026-12-24 | Extension 1.5.10 | **Code changed after the freeze, no rule:** two files were rearranged to undo a circle of imports. The code of rules 2, 4, 6 and 7, frozen in words, was written after the main scores had been seen ([0035](0035-dates-across-datasets.md#record)) |
| 2026-12-24 | Extension 1.5.11 | **One of two strategies lost:** Modal moved the machine in the fourth epoch and the time had run out. No weights, no result. Another try would book more than $2 ([0039](0039-learning-from-finnish-dates.md)) |
| 2026-12-24 | Extension 1.5.13 | **16 of 29 sets trained:** a run with old code was refused after its cost had been booked. Rule 1 is judged on the mean of 5 and 10% instead of four shares ([0042](0042-which-cells-to-annotate.md#deviations)) |
| 2026-12-24 | Extension 1.5.15 | **A wrong link mended after the hash,** no rule changed. A limit set on development cells was added after the results and is marked so ([0043](0043-which-dates-to-check.md)) |
| 2026-12-24 | Extension 1.5.11 | **The lost arm trained again** by the owner's leave, same settings, now saved after each epoch ([0039](0039-learning-from-finnish-dates.md#addendum-2026-12-24-the-arm-whole-trained-again)) |
| 2026-12-24 | Extension 1.5.17 | **Amended before any reserve cell was read:** the arm `whole` is mixed too. Two runs of the sweep ended without a result, for lack of memory; the mixing was rewritten and tested equal |
| 2026-12-24 | Extension 1.5.18 | **`lion` read twice:** a limit of 32 tokens cut off its long texts. No list for villages, found in one volume only. Distances to list words computed faster, tested equal ([0046](0046-names-occupations-places.md#deviations-and-limits)) |

## Scorings of the development split

| Date | Method | Led to a change? |
|---|---|---|
| 2026-12-23 | M0 and M0+ of Sprint 1.2, once each | No |
| 2026-12-23 | The same methods again, while reproducing from the commit. Same output, no new information | No |
| 2026-12-23 | M1 of Sprint 1.3, once, after the method was fixed | No |
| 2026-12-23 | M1 again, while reproducing from the commit | No |
| 2026-12-23 | M2 of Sprint 1.4, once: the selected setting and five equal votes | No |
| 2026-12-23 | M3 of Sprint 1.5, once, after the method was fixed | No |
| 2026-12-23 | M4c of Sprint 1.5.1, once, after the method was fixed | No |
| 2026-12-24 | M6b-P2 and M6b-P4, mean of five networks, once ([0044](0044-rehearsal-of-the-final-test.md)). The older methods gave the same answers again | No |
| 2026-12-24 | Not a method for columns: four readers on 695 annotated text cells of the development pages ([0046](0046-names-occupations-places.md)) | No |

## Openings of the test split

An opening is any evaluation, viewing or content summary. Integrity checks by code do not count; see the [dataset audit](../datasets/finnish-migration.md).

| Date | Protocol | Approved by |
|---|---|---|
| None: never viewed or evaluated | – | – |
