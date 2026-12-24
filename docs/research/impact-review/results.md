# Results of IR-1

**Label:** `exploratory`, by [protocol IR-1](protocol-IR-1.md). Post-hoc parts are marked. All numbers: `benchmark/impact-review-v1.json`. Intervals are 95% over source groups. Finnish: 3,868 dates, 69 groups. Swedish: 743 ready-cut cells, 41 volumes.

**In short.** A rule of one line does almost all the work: *check first the records that have no usable value.* Beyond it, meaning and geometry together help a little. Aiming at a question helps that question and can harm others. If only a total is wanted and errors are common, a random sample with a correction beats every order of repair.

![Errors found](../../figures/impact_budget.png)

## Verdicts

| | Claim | Result | Verdict |
|---|---|---|---|
| **P1** main | B6 above confidence at 10%, Finnish | 25.3% against 21.9% of the errors, **+3.4 points** [1.8, 5.0] | Met, **but see P2** |
| **P2** | B6 above confidence with the rule | **0.0** points. Both equal the oracle | **Not met.** The rule is the recommendation |
| P3 | Meaning and geometry add to each other, silent errors | B6 − B5 +1.3 [−5.1, 7.0]; B6 − B4 +4.8 [−3.3, 13.7] | Not met |
| P4 | Meaning above confidence, Swedish | 69.0% against 47.6%, +21.4 [0.0, 33.3] | Not met by a hair: the interval touches 0 |
| **P5** | Semantic entropy above text entropy | Finnish −10.7 [−14.9, −6.4], Swedish +10.5 [6.5, 14.7], AUROC points | **Not met** |
| P6 | Confidence cannot see misplaced records | AUROC 0.578 [0.511, 0.642]; finds 19.9% of the silent errors, oracle 49.1% | Half met: the interval passes 0.60 |
| P7 | Learning adds little | B7 − B6 0.0 [−6.1, 6.1] | Undecided: too wide. No sign of a gain |
| Q | Aimed review beats B6 on aimed counts | 10%: +11.4 [−9.4, 43.2] points of the first error. 5%: +22.2 [3.3, 43.6] | Not met at 10% |
| E | Correcting the total beats repair, most of seven | 3 of 7 | Not met; **depends on the error rate** |
| S | Pages beat cells at equal cost | Only for 30 pages at the cost of one cell each | Not met |
| H6 | Letters and statistics improve differently | 5 of 10 questions at 10%, 6 at 20% | Met |

**The main measure was badly chosen.** 932 of the 3,868 records (24%) hold no usable value, and each of them is an error. So every order that puts them first is perfect up to a budget of 24%. The development records showed the same tie, and I froze the measure without drawing the conclusion. The measure that separates methods is the one for silent errors, and there the differences are small.

## Orders of checking

Share of the consequential errors found.

| | All, 5% | 10% | 20% | Silent, 5% | 10% | 20% | Swedish, 5% | 10% | 20% |
|---|---|---|---|---|---|---|---|---|---|
| B0 random | 5.0 | 10.0 | 20.0 | 5.0 | 10.0 | 20.0 | 5.1 | 10.1 | 20.2 |
| B1 confidence | 12.2 | 21.9 | 37.9 | 10.7 | 19.9 | 32.6 | 35.7 | 47.6 | 59.5 |
| B1+ with the rule | 12.6 | 25.3 | 50.6 | 10.7 | 19.9 | 32.6 | 57.1 | 64.3 | 73.8 |
| B2 text | 12.6 | 25.3 | 50.6 | 11.2 | 20.5 | 34.7 | 61.9 | 66.7 | 71.4 |
| B3 disagreement | 10.5 | 19.2 | 33.6 | 11.2 | 20.5 | 34.7 | 40.5 | 50.0 | 61.9 |
| B4 geometry | 11.3 | 18.7 | 33.9 | 10.3 | 19.4 | 37.7 | – | – | – |
| B5 meaning | 12.6 | 25.3 | 50.6 | 12.3 | 22.9 | 38.2 | 64.3 | 69.0 | 76.2 |
| **B6 meaning, geometry** | 12.6 | 25.3 | 50.6 | 12.2 | **24.2** | **40.4** | – | – | – |
| B7 learned | 12.6 | 25.3 | 50.6 | 11.2 | 20.2 | 35.1 | 50.0 | 61.9 | 81.0 |
| B8 oracle | 12.6 | 25.3 | 50.6 | 24.5 | 49.1 | 98.0 | 88.1 | 100 | 100 |

- **Silent errors:** B6 − B1 is +4.3 [−2.7, 11.2] at 10% and **+7.9 [1.6, 14.7] at 20%**. AUROC 0.708 against 0.648. To find a fifth of them B6 needs 233 checks, confidence 297, the oracle 120.
- **What can be left alone:** among the fifth of the valued records that B6 trusts most, 3.7% are wrong; by confidence 11.2% ([curves](../../figures/impact_coverage.png)). `Post-hoc`, no threshold was set.
- **Swedish:** 42 errors only. `Post-hoc:` **26 of them lie in cells with a quality flag** of Sprint 1.5.10.1, and 20 are cut so that part of the date is missing. This set says more about bad cuts than about reading.
- `Post-hoc:` 120 Finnish records have no cell at all, and a reviewer of cells would not see that one is missing. Without them the picture is the same: B6 − B1 +6.2 [3.4, 9.2], B6 − B1+ 0.0.
- **Checkers who err** change the level and not the order. If a tenth of the errors is missed, every order loses a tenth of its gain.

![Confidence and errors](../../figures/impact_confidence.png)

At a confidence of 0.95 or more, 564 of 2,199 Finnish records are wrong; 231 of these were read rightly and stand in the wrong place.

## Letters and meaning

![Letters and meaning](../../figures/impact_meaning.png)

- Of 1,532 Finnish cells with a wrong letter, 492 (32%) still give the right year or month. Swedish: 61 of 103.
- One wrong letter spoils the value in 39% (Finnish) and 14% (Swedish) of such cells.
- **279 Finnish records have a perfect text in the wrong place.** CER cannot see them.
- Between parishes CER follows wrong values well (rank correlation 0.82) and all consequential errors less well (0.59).

**Entropy failed, and the reason is simple.** If every candidate is useless, all chance falls on the one meaning "unreadable", entropy is 0, and the worst cells look safest. What works is one less the chance of the *delivered value* (within one reader AUROC 0.949 Finnish and 0.963 Swedish, confidence 0.604 and 0.765). Most of that gain is again the rule for missing values: where the first text is a date it falls to 0.739 and 0.743, against 0.720 and 0.681.
`Post-hoc:` the 20 texts hold only 46% and 57% of the chance, which also distorts text entropy. With chances taken among the 20 texts, text entropy tells wrong years and months better than semantic entropy in both sets.

## Questions of research

![Statistics](../../figures/impact_statistics.png)

| | Annotation | Without checking | Confidence 10% | B6 10% | Aimed 10% | B6 20% | Aimed 20% |
|---|---|---|---|---|---|---|---|
| Q1 born 1870s | 321 | 214 | 237 | 246 | 251 | 275 | 274 |
| Q2 born 1840s | 53 | 23 | 29 | 30 | **42** | 37 | **46** |
| Q5 moved October to December | 1,084 | 661 | 763 | 774 | **826** | 872 | **931** |
| Q7 Swedish, born 1879 to 1898 | 58 | 60 | 60 | 59 | 58 | 60 | 58 |
| Q9 Swedish, died October, November | 84 | 82 | 83 | 84 | 83 | 84 | 84 |
| Q3 mean year of birth | 1878.4 | 1879.8 | 1878.7 | 1878.8 | – | 1878.3 | – |

- **Errors are mostly gaps.** Of 1,084 autumn moves 427 are missing and 4 are wrongly added. A raw count from automatic reading is an undercount.
- **Aiming works for the aimed question and can hurt.** Aimed at the 1870s, the mean year of birth is off by 2.3 years instead of 0.35, and the 1840s are not helped at all. At 20% the harm to the 1840s and to the distribution by decade is outside chance.
- **More checking is not always better for one statistic.** The Swedish mean year gets worse at 10% (0.33 to 0.45 years off): errors in both directions had cancelled.
- By month, confidence repairs the distribution better than B6 (Wasserstein 0.10 against 0.23 at 20%).

### Repair the riskiest, or correct the total?

Error of the answer at 10%, as a share of the records (years for means). For the samples, root mean square of 1,000 draws.

| | Repair by B6 | Corrected, even chances | Corrected, chances by risk |
|---|---|---|---|
| Q5 autumn moves | 12.9% | 2.6% | **2.3%** |
| Q1 born 1870s | 5.1% | 2.1% | **1.9%** |
| Q2 born 1840s | 1.6% | 1.1% | **1.0%** |
| Q3 mean year | **0.6** | 2.8 | 2.2 |
| Q7 Swedish 1879 to 1898 | **0.3%** | 1.7% | 2.3% |
| Q8 Swedish mean year | **0.4** | 1.4 | 1.6 |
| Q9 Swedish autumn deaths | **0.0%** | 1.4% | 0.4% |

Where automatic reading loses many records, correcting is **five times** nearer than repairing (Q5). Where it is nearly right, sampling adds more noise than it removes. Q3 is a mean whose gaps were filled with the mean, which suits this estimator badly. A corrected total repairs no record.

## Causes that many records share

![Causes](../../figures/impact_causes.png)

- 504 records stand under a wrong variable, on 23 of 126 pages. **13 pages hold 80% of them.**
- Putting the columns of all pages right repairs 611 records and **breaks 170**. Of all fields on the pages, right cells rise from 44,328 to 52,116 of 54,895.
- **The pages are hard to find.** The 20 pages least like the rest of their volume give 130 records net, random ones 70, the oracle 403.
- Break-even: a page may cost 4 to 7 cells. Its real cost was never measured. On the pages that gain, the median number of lines to change is 0: often the lines are right and only the division into tables is wrong.
- Dates alone undersell it: the same 20 pages win 2,592 cells of all fields.

## Occupations

**Answered by the parallel programme, not by us.** Its record 0047 (Sprint 1.5.19, commit `0b87c83` on `research/dates-programme`, file `benchmark/occupations-v1.json`) is cited here and was not run again. It is `exploratory` and was finished after our own results.

| Question | Its answer |
|---|---|
| Right code from correct text, 1,432 Swedish strikes coded by researchers | 79.7% [70.1, 86.9] in five digits |
| Lost at 5, 10 and 20% wrong letters (simulated) | 1.5, 3.3 and 15.7 points |
| Same code from real readings as from correct text, 302 occupations | 98.3% [96.6, 99.7]. **Stability, not correctness** |
| Mending with a list | +1.7 with the true title on it, **−26.2** without |

It agrees with what we see for dates: few wrong letters need not harm the value. The errors to fear are clean, wrong words (`rector` read as *actor*), which the confidence of the coder does not show. Only 13 real titles were misread, strikers are workers only, and rare against common titles and the distribution of codes are not reported there. **Not tested by anyone:** whether checking by meaning finds these errors.

## Pictures

![Swedish cells](../../figures/impact_examples.png)

Chosen by rule. Several "sure but wrong" cells have a **wrong label**: `1832 7/10` is labelled 23-10-56. The Finnish gallery shows the same: in at least four of its 16 surest errors the picture seems to agree with the readers against the annotation (seen by one agent who knew both, not a measurement). So some of the error is in the truth. The [demo](demo.html) shows Swedish cells; the Finnish one stays local.

## Limits

- One field, dates. Selected pages, not a population. Records invented by the chain are not seen.
- The annotation is taken as truth, and it errs.
- Known folds: exploratory. Birth or move is told from annotated years, for all orders alike.
- Beliefs rest on 433 and 341 development records. Selection is held fixed in the bootstrap.
- Time was not measured, so nothing is said about saved work.

## Deviations

| What | Effect |
|---|---|
| Random review of the questions: 300 draws, not 1,000 | None that matters |
| Two post-hoc parts were added for records without a cell and for Swedish flags, and one inside P5 | Marked. No verdict uses them |
| The private gallery first showed wrong crops (page number used for image row) | Found by looking, corrected. No number used it |

## Record

Protocol frozen 2026-12-24 19:02, SHA-256 `5b5418074e0a3202cb5851dcc05d7b56c47c0e1121956a45410fec2216755ea5`, committed in `06ef0ae` before the first score. Cost: **$0**, no Modal, no GPU. About 25 minutes of three slow processes for the 2,497 lists of texts.

```
python -m htr_tables.experiments.impact_data topk 0 1      # likeliest texts, hours on one core
python -m htr_tables.experiments.impact_data bench
python -m htr_tables.experiments.impact_study develop
python -m htr_tables.experiments.impact_study results
python -m htr_tables.experiments.impact_views figures      # also: demo, private, queue
```

Needs the stored readings of Sprints 1.5.7 and 1.5.10, which are not public.
