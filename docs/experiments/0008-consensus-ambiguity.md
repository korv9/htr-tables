# Experiment 0008: independent votes, and pages annotated in different ways

**Label:** `post-hoc` and `exploratory`. Development data, protocol v1. Run 2026-12-23. Uses the runs of [0007](0007-m2.md). Forms and true patterns are used to judge, never to predict.

## Do votes from one source count too much?

Pages of the query's own source group and fold never vote; that rule is unchanged. The question here is whether the *references* are independent of each other.

| Five nearest references | Printed | Hand-drawn |
|---|---:|---:|
| Distinct volumes, mean | 4.6 | 4.8 |
| Distinct source groups, mean | 4.4 | 4.6 |
| Effective number of source groups (Kish), mean | 4.2 | 4.5 |
| Pages with two or more votes from one group | 44% | 33% |
| Rank correlation of the effective number with structure right | +0.11 | – |
| Rank correlation of the effective number with F1 | +0.07 | +0.13 |

| One vote per source group instead of free votes, printed | F1 | Structure right |
|---|---:|---:|
| 3 references | +0.002 [0.000, 0.005] | −0.001 [−0.008, 0.006] |
| 5 references | +0.001 [−0.002, 0.004] | +0.002 [−0.003, 0.008] |
| 7 references | 0.000 [−0.002, 0.003] | +0.001 [−0.008, 0.012] |

One vote per volume gives the same picture. With five references, a limit per group changes the winning pattern on 41 printed pages: 6 become right and 3 become wrong.

- **No measurable effect.** The nearest references are already spread over about four groups, so there is little to correct.
- On 41 printed pages a single group won against another pattern. On 7 of them the right pattern was among the losers. **Artificial majorities exist but are rare.**
- Structure is right more often when the five come from more groups (19% at two groups, 54% at five). M1 shows the same rise (19% to 51%), so this follows how common the form is and is not an effect of the vote.

![Diversity](../figures/m2_diversity.png)

**Decision:** free votes. A limit per group costs nothing and may matter in a collection where one volume dominates, so the option stays in the code.

## How do pages of one form differ?

18 printed forms with at least five pages, 792 pages. **71.5% have the commonest pattern of their form.** 17 of the 18 forms have more than one pattern, and in 7 forms the commonest has under 70%. 6% of the pages have a pattern that occurs once in their form.

A page with the commonest pattern was placed on each deviating page, and the annotated boundaries were compared. "Visible" means a ruling with support above 0.4 within 1% of the image width.

| How the 226 others differ | Pages | Structure right: M1 / five votes |
|---|---:|---:|
| A visible ruling is annotated on one page and not on the other | **86** | 9% / 7% |
| Many boundaries differ | 27 | 33% / 33% |
| A doubled boundary more or less | 24 | 17% / 13% |
| Mixed | 23 | 17% / 13% |
| A ruling of the form is not visible here, and not annotated | 23 | 22% / 22% |
| Same lines, another number of tables | 20 | **0% / 0%** |
| Could not be compared: no other source group has the usual pattern | 14 | 0% / 0% |
| Other lines and another number of tables | 9 | 22% / 11% |

![Kinds](../figures/m2_disagreements.png)

| Two pages of the same form: how often is the pattern identical? | Pairs | Identical |
|---|---:|---:|
| Same volume | 808 | 65% |
| Same source group, other volume | 1,010 | 43% |
| Different source groups | 34,072 | 61% |

**Observation:** pages of one bound volume, printed in one run, are annotated alike only 65% of the time, hardly more than pages from different places. The variation therefore sits mostly **between single pages**, not between volumes or printings.

### What this does and does not show

24 deviating pages were viewed by one viewer, three per kind, drawn at random. They stay local, in `runs/1.4/pages/`.

| Possible cause | What was seen | Confidence |
|---|---|---|
| Different conventions | Narrow sub-columns that are printed on every page have a boundary on some pages and none on others, with the same headings. Largest kind | Likely for most of the 86 |
| Another reading of an opening | One form runs across the fold. Some annotations end a table there, others continue. All lines agree, F1 falls to about 0.5 | Clear on the 3 viewed of 20 |
| Missing or worn rulings | The annotation leaves out a sub-column whose ruling is too faint to detect | Plausible for the 23; faint and absent cannot be told apart by the measure |
| Another form in the same volume | The form is catalogued per volume, but the page seems to show another layout, and M1 finds references that fit it exactly | 2 of the 3 viewed pages with many differences |
| A covered or empty half | One half is blank or hidden by a slip, and only the other is annotated. The references put a table on both | All 3 viewed pages with other lines and another number of tables |
| Annotation error | Cannot be told from a different convention without the annotators' instructions. **None is claimed** | Unknown |

The ground truth is unchanged, and every page is scored as annotated.

## What it does to M1 and M2

| Structure right | Pages | M1 | Five votes | Difference |
|---|---:|---:|---:|---:|
| Page has the commonest pattern | 566 | 62.0% | 69.6% | **+0.076 [0.046, 0.111]** |
| Page has another pattern | 226 | 11.5% | 9.3% | −0.022 [−0.057, 0.008] |

**Consensus answers "how is this form usually annotated?"** It gains where the page is ordinary and gains nothing where it is not. That also limits it: a perfect vote on the commonest pattern could be right on about 71% of these pages, before errors of position.

| The true pattern is somewhere among the first… | 1 | 3 | 5 | 10 |
|---|---:|---:|---:|---:|
| Printed | 57% | 70% | 73% | 77% |
| Hand-drawn | 13% | 23% | 32% | 44% |

The references do hold useful alternatives: the vote picks the right pattern on 64% of the printed pages, and it is present among five on 73%. **The list of patterns with their votes describes the uncertainty better than one answer.** Evidence from the page itself, such as whether the disputed ruling is visible, could choose between them. That belongs to M3 or later.

## Failure taxonomy

Added to the [taxonomy of Sprint 1.3](0005-m1-limits.md#failure-taxonomy), which stays as written:

| Cause | What happens | Hurts |
|---|---|---|
| United but wrong majority | The nearest reference is clearly better than the rest, which show another layout | M2, not M1 |
| Page deviates from its form | All references agree on something the annotation does not have | M1 and M2 |
| Convention of the annotation | A visible ruling is counted on one page and ignored on another | All methods, and the metric |
| One table or two over the fold | Every line is right and half of them belong to the "wrong" table | All methods, and the metric |
| Blank or covered half | The references have two tables, the page one. M0+ avoids it only sometimes | M1 and M2 |
| Accidental agreement in counts | Two layouts have equally many columns for different reasons | M2 without "tight" |
| Wrong catalogue entry | The analysis expects another form. The methods are not affected | Analysis only |

## Limitations

- The kinds come from thresholds, and a kind is not a cause.
- Forms are catalogued per volume and are sometimes wrong for a page.
- One viewer, 24 pages at reduced size, without the annotators' instructions.
