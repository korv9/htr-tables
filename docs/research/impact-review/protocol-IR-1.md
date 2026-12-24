# Protocol IR-1: impact-aware review

**Status:** written on 2026-12-24, after the forms of the signals had been compared on development records and before any strategy, statistic or top-20 list had been scored on evaluation records. Hash and date: [results](results.md#record).

**What was known before.** The evaluation records are not new to the project. Sprints 1.5.7 and 1.5.15 published error rates, the AUROC of confidence and the gain of a second reader on them. Nobody had scored a semantic signal, a research question or a corrected page on them. All results are therefore `exploratory`; none is held-out. The sealed test pages, the 31 reserve volumes of DARE, folds 0 and 1, SwedPop and ARDIS are not used.

## Material

| Set | Development | Evaluation | Groups | Chain |
|---|---|---|---|---|
| `register`: Finnish migration records | fold 4, 8 records of a page | folds 2 and 3, all transcribed records | parish | automatic: M6b-P4, R3, reader `fin` |
| `swedish`: DARE date cells, 1918 to 1920 | volumes seen first | other volumes | volume | ready-cut cells, `fin` guided by the calendar |

**Kept:** records whose annotation is a whole date without `?` and holds the part that research asks for. The others are counted and left out.

**What a column means.** Birth dates and dates of move stand in different columns, known from the heading. Here a column is `birth` if its annotated years spread over more than 5 years (10th to 90th percentile) or their median lies more than 5 years before the volume; else `moved`. This uses annotation in place of the heading, for every strategy alike.

**Years of two digits** become the latest such year before the end of the volume (Finnish) or 1920 (DARE), in truth and reading alike. An assumption, wrong for births more than a century before.

## Errors, by level

| Level | Wrong means | Truth needed |
|---|---|---|
| 1 Characters | edits over letters written, separators as spaces | transcription |
| 2 Field | the date as numbers differs | transcription |
| 3 Meaning | year (birth) or month (move, death) differs after normalising. Decade also | transcription, order of the form |
| 4 Record | the cell is missing, under another variable, or in another person's row | annotated table |
| 5 Research | a statistic differs from the one computed from the annotation | all of the above |

**Consequential error**, the main one: level 3 or level 4 wrong. **Silent:** consequential although a value was delivered. HISCO codes, places and names are not scored: there is no truth of our own for them.

## Strategies

Every strategy orders the same records; the first *b* are checked. Ties: lower confidence of `fin`, then the order of the list. Beliefs (chance that a reading is right, chance that a cell is in the right place) are logistic regressions fitted on development records only. A checked record becomes right (idealised; imperfect checking below).

| | Strategy | Rule |
|---|---|---|
| B0 | Random | mean of 1,000 draws |
| B1 | Confidence | lowest confidence of `fin` first |
| B1+ | Confidence with one rule | records without a usable value first, then as B1 |
| B2 | Text uncertainty | 1 − pooled chance of the *text* that is delivered |
| B3 | Disagreement | number of other readers with another text |
| B4 | Geometry | 1 − chance that the cell is in the right place |
| B5 | Semantic uncertainty | 1 − share of readers that give the *value* that is delivered |
| B6 | Semantic and geometric | 1 − chance of the value × chance of the place |
| B7 | Learned risk | logistic regression on all signals |
| B8 | Oracle | errors first. Upper limit, diagnostic |

The forms of B2 and B5 were chosen on development records by the highest mean AUROC over both sets, among entropy, support, variation ratio, margin and Jensen-Shannon divergence, with learned and even weights. **Entropy itself did badly on development records** (Finnish AUROC 0.30): when no reader gives a date, all mass is on "something else" and entropy is zero. It is reported all the same.

With a loss of 0 or 1 for each record, expected loss is the chance of an error, so B6 is also the expected-loss rule. It differs only when a research question gives records different weight (below).

## Hypotheses and rules

Main budget 10%. Intervals: 95%, 10,000 draws of whole groups, selection held fixed. "Above" means that the interval lies above 0.

| | Claim | Rule |
|---|---|---|
| **P1** (H4) | Main: B6 finds more consequential errors than B1 | `register`, share found at 10%, B6 − B1 above 0 |
| **P2** (H7) | A one-line rule is not enough | the same, B6 − B1+ above 0. If not, B1+ is the recommendation |
| P3 (H3) | Geometry adds to meaning, and meaning to geometry | silent errors at 10% of the records that delivered a value: B6 − B5 and B6 − B4 both above 0 |
| P4 | Meaning helps where geometry plays no part | `swedish`, B5 − B1 above 0 |
| **P5** (H2) | Semantic entropy tells errors of meaning better than text entropy | one reader (`ctc`), its 20 likeliest texts, AUROC difference above 0 in both sets |
| P6 (H1) | Confidence cannot see what matters | AUROC of B1 for records read rightly but misplaced, interval below 0.60; and B1 finds less than half of the silent errors that the oracle finds at 10% |
| P7 (H7) | Learning adds little | B7 − B6 at 10%: "as good" if the upper end is below +2 points |

Beside them, without rules: all budgets (0, 1, 2, 5, 10, 20, 30, 50, 100%), precision, area under the risk-coverage curve, letters still wrong, records that reach the quality of 20% random checking.

**Imperfect checking:** a checked wrong record is repaired with chance 0.95, 0.9, 0.7 and a checked right one spoiled with chance 0, 0.01, 0.05. The Norwegian study measured 86% agreement between reviewers.

## Research questions

Fixed now. A record counts in a statistic if its cell stands under the right variable; a wrong person does no harm to a total. Dates without a usable value are missing. The annotation gives the reference. **They describe these records, not a population.**

| | Set | Question | Used to aim B7q? |
|---|---|---|---|
| Q1 | register, birth | How many were born 1870 to 1879? | yes |
| Q2 | register, birth | How many were born 1840 to 1849? | yes |
| Q3 | register, birth | Mean year of birth | no |
| Q4 | register, birth | Births by decade (total variation, Wasserstein) | no |
| Q5 | register, moved | How many moved October to December? | yes |
| Q6 | register, moved | Moves by month (total variation, Jensen-Shannon) | no |
| Q7 | swedish, birth | How many were born 1879 to 1898, about 20 to 40 in the influenza of 1918? | yes |
| Q8 | swedish, birth | Mean year of birth | no |
| Q9 | swedish, death | How many died in October and November? | yes |
| Q10 | swedish, death | Deaths by month | no |

**B7q, aimed at a question:** priority is the expected change of the count, sum over y of P(y) · |counted(delivered) − counted(y)|, with P from the pooled readings, misplaced cells counted as absent, and what no reader says spread as the readings of the same group are. Baselines B0, B1, B1+, B5, B6 inside the same kind of column, with the same budget. **Rule Q:** aimed review helps if the mean absolute error of the five aimed counts at 10%, relative to no review, is lower than with B6, interval above 0. **Side effect:** the same comparison on the questions it was not aimed at.

**Estimates instead of repairs.** Checked records can also be used to correct the total statistically: active inference (Zrnic and Candès 2024) with even chances and with chances in proportion to the risk of B6 mixed half and half with even ones. 1,000 draws, root mean square error for Q1, Q2, Q3, Q5, Q7, Q8, Q9 at 5, 10 and 20%, against repairing alone. Rule E: estimation beats repair if its error is lower for most of the seven at 10%.

**H6:** at 10 and 20%, letters still wrong and error of a statistic, each relative to no review. Supported if they differ by at least 10 points for at least half of the ten questions under B6.

## Common causes

One action puts the annotated columns into a whole page (configuration C of Sprint 1.5.7). The records are then the ones that were really cut and read in those columns, right or wrong, and all annotated cells of the page are counted, repaired and broken ones. Pages are taken by the share of other pages of the volume with the same numbers of columns, lowest first, then by mean trust; a page without others counts as one half. Compared with random pages, trust alone and an oracle.

**Rule S (H5):** gain per action is higher if, at equal cost, flagged pages repair more consequential errors than B6 on cells. The time for a page was never measured, so cost is a scenario: a page equals 1, 5, 10, 20 or 40 cells. The break-even cost is reported. A plan with both (flagged pages first, then B6) is described.

## Not covered

Cells that the chain invents outside annotated records; other fields than dates; time; other archives. Finnish images stay on this computer.
