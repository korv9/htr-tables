# Experiment 0015: which lines are wrong, and how high is the ceiling?

**Label:** `oracle` and `post-hoc`. Uses the annotation of the page being read. Run 2026-12-23 on all 1,252 training pages, after the settings of M4 were frozen; it changed nothing in M4. Continues [0012](0012-boundary-oracle.md). Code: `fusion_oracle.py`. Numbers: `benchmark/results-1.5.1.json` under `oracle`.

A line is *found* if another lies within 2% of the table width. *Ruled* means support of at least 0.7 of what is usual on the page.

## 1. How do M0+ and M2-5 complement each other?

Share of true lines found:

| | Lines | Both | Only M0+ | Only M2-5 | Neither |
|---|---:|---:|---:|---:|---:|
| Printed | 15,941 | 86.6% | 4.8% | 5.7% | 2.9% |
| – known form | 12,950 | 89.8% | 2.9% | 5.4% | 1.9% |
| – rare | 860 | 84.8% | 4.8% | 9.0% | 1.5% |
| – absent | 1,761 | 66.7% | 18.7% | 6.0% | 8.6% |
| Hand-drawn | 6,498 | 63.6% | 23.5% | 4.7% | 8.2% |

On printed pages they add about equally much to each other. On hand-drawn pages and absent forms M0+ gives nearly everything.

## 2. Which candidates can be trusted?

Share of candidate lines that are true, inside the tables:

| Drawn by | Printed | Known | Rare | Absent | Hand-drawn |
|---|---:|---:|---:|---:|---:|
| Both | **97%** | 97% | 98% | 94% | 84% |
| Only M0+ | 47% | 31% | 62% | **83%** | 71% |
| Only M2-5 | 47% | **63%** | 58% | 15% | 10% |
| Neither, only a ruling or a reference further down | 7% | 6% | 4% | 8% | 5% |

Agreement is almost proof on printed pages. **Disagreement is a coin toss,** and which side to believe turns with how well the form is known.

## 3. Which true lines are missing from both?

| | Printed | Hand-drawn |
|---|---:|---:|
| Missing from both | 460 | 532 |
| – a clear ruling is there | 119 (26%) | 130 (24%) |
| – no clear ruling, but half of ten references have it | 61 (13%) | 36 (7%) |
| – a candidate exists, weak on both counts | 112 (24%) | 158 (30%) |
| – no candidate within 2% | 168 (37%) | 208 (39%) |

Over a third cannot be reached by any choice among candidates. They need better detection.

## 4. What separates real lines from false ones?

AUROC inside the tables. *Rulings only* leaves out candidates that exist only because a reference has them.

| Evidence | Printed, all | Printed, rulings only | Hand-drawn, all | Hand-drawn, rulings only |
|---|---:|---:|---:|---:|
| References with a line here | **0.950** | **0.955** | 0.840 | 0.815 |
| Longest unbroken piece | 0.914 | 0.873 | **0.912** | 0.773 |
| Ruling, share of height | 0.909 | 0.864 | 0.911 | 0.767 |
| Both methods drew it | 0.906 | 0.904 | 0.778 | 0.718 |
| M0+ drew it | 0.878 | 0.821 | 0.888 | 0.753 |
| M2-5 drew it | 0.867 | 0.896 | 0.697 | 0.664 |
| Slope like the page | – | 0.850 | – | **0.838** |
| Close to a reference line | 0.648 | 0.814 | 0.509 | 0.569 |
| Distance to the next candidate | 0.703 | 0.747 | 0.475 | 0.591 |
| – relative to the usual column | 0.652 | 0.686 | 0.464 | 0.433 |
| A side for most references | 0.524 | 0.533 | 0.606 | 0.576 |

*Slope* means nothing for candidates without a ruling, since they are given the slope of the page.

**Among rulings, slope is about as good a sign as support on printed pages and better on hand-drawn ones. M4 does not use it.** Spacing is weak. On hand-drawn pages the usual evidence is weak once a ruling has been seen at all.

## 5. Can the ceiling of 73% be trusted?

![Reached and possible](../figures/m4_ceiling.png)

| Whole structure right, printed | Share |
|---|---:|
| Ceiling as counted in 0012 | 72.9% [65.0, 80.4] |
| **The same lines really drawn and scored** | **72.6%** [65.3, 79.8] |
| All candidates, drawn and scored | 80.7% [75.4, 85.9] |
| Only removing lines from M2-5 | 59.0% [50.9, 66.8] |
| Only removing lines from M0+ | 28.8% [23.9, 34.1] |
| M0+ with an answer for an unrelated page instead of M2-5 | 36.6% [31.4, 42.2] |

- **The number is right:** drawing the lines gives the same.
- **It is uncertain** by 7 to 8 points either way, since pages of one source resemble each other.
- **Part of it is luck.** Lines of an unrelated page raise M0+ from 28.8% to 36.6%. An oracle that may pick from more lines finds more by chance. The ceiling measures what is in the pool, not what a method could know.
- **It depends on the annotation.** On pages with the usual number of lines for their form the drawn ceiling is 78.2% and M2-5 reaches 67.7%. On the 210 pages with another number it is 65.2%, and M2-5 reaches 12.9%, M4c 13.8%.

Ceilings for hand-drawn pages, drawn: 43.6% from both methods, **69.8% from all candidates**, against 10.6% reached. Absent forms: 23.9% and 48.9%, against 4.3%.

## 6. What if one or two errors per page were corrected?

| Whole structure right | Now | One error corrected | Two | Three | Five |
|---|---:|---:|---:|---:|---:|
| M2-5, printed | 50.2% | 59.4% | 68.9% | 71.6% | 75.4% |
| M3, printed | 47.9% | 56.8% | 67.4% | 71.3% | 78.4% |
| **M4c, printed** | 49.6% | **59.9%** | **71.3%** | 76.7% | 83.3% |
| M4c, known / rare / absent | 56.4 / 42.9 / 4.3% | 67.8 / 54.8 / 7.6% | 79.6 / 66.7 / 15.2% | 83.9 / 69.0 / 29.3% | 88.5 / 73.8 / 52.2% |
| M4c, hand-drawn | 10.6% | 20.4% | 33.8% | 45.6% | 61.0% |

An error is a missing or an additional line; a misplaced line is both. M4c has 186 printed pages with at most two errors, and 77 of them have one of each. If lines counted as right within 3% instead of 2%, M4c would have 56.7% and M2-5 57.9%.

For a person who corrects pages this matters more than the gate: two clicks bring M4c to 71%.

## 7. Unusual layout or inconsistent annotation?

**Partly.** 699 printed pages have good references (mean score at least 0.6). Lines where the annotation goes against nearly all of them:

| | Clearly ruled | Faint | Not ruled |
|---|---:|---:|---:|
| Annotated, at most 20% of the references have it | 164 lines, 109 pages | 19 | 45 |
| Not annotated, at least 80% of the references have it | 155 lines, 134 pages | 46 | 90 |

| Case | Likely reading |
|---|---|
| Annotated, ruled, not in references | The page really is different: another variant of the form, or a line added by hand |
| Not annotated, but ruled and in the references | **Inconsistent annotation is likely:** the line is there, and others mark it |
| Not annotated, not ruled, in the references | Another variant, or a misplaced reference |
| Annotated, not ruled, not in references | Judgement of the annotator, for example a column seen from the writing |

A second sign: of 187 groups of pages from the same document and form, 82 have pages with different numbers of lines.

These readings are inferred from counts. **No page was looked at,** so the share of real annotation errors is not known. Checking the 134 pages by eye would settle it. For hand-drawn pages the question cannot be asked this way: only 10 have good references.

## What this means for the next step

- Choosing better among the present candidates can at most reach 73% to 81% on printed pages, and part of that is luck.
- Where most is missing, on hand-drawn pages and absent forms, references do not help and the ruling filter is a weak judge. That calls for a better eye rather than a better vote.
- Plans: [M5 to M7](learned-methods-plan.md).

## Limitations

Cohorts are defined with annotated forms, for judging only. Question 3 counts a candidate once per true line. The unrelated page in question 5 has another source group, another form and the same number of tables; one draw per page.
