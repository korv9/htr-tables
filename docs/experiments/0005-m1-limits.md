# Experiment 0005: what limits M1?

**Label:** `oracle` and `exploratory`. Development data, protocol v1. Run 2026-12-23. Parts marked post-hoc were decided after seeing results.

Oracle conditions use annotations and are never available in practice. They live in `retrieval_oracle.py`, which nothing imports.

## The cost of not knowing the outline

Mean F1 at 2%, true outline minus automatic, paired:

| | Printed | Hand-drawn |
|---|---:|---:|
| Simple copy, Sprint 1.2 | 0.300 [0.268, 0.330] | 0.129 [0.108, 0.150] |
| Joint search per table, 1.2, post-hoc | 0.142 [0.117, 0.171] | 0.076 [0.056, 0.096] |
| **M1** | **0.042** [0.025, 0.058] | **0.036** [0.024, 0.049] |

The Sprint 1.2 target was at most 0.05 on printed pages. The estimate is now below it, but the interval reaches 0.058, so **the target is met by the estimate and not established**. The missed gate of Sprint 1.2 stands as recorded; it was set for another method.

Alternative C therefore addressed the mechanism it was meant for: the loss fell by about 85% on printed pages.

![Gap](../figures/m1_outline_gap.png)

## Where the rest comes from

Change against automatic M1 when one thing is taken from the annotation. **The rows are not additive**, and do not sum to the gap.

| Taken from the annotation | Printed F1 | Printed structure | Hand-drawn F1 |
|---|---:|---:|---:|
| Outlines, to choose and to place | +0.042 [0.025, 0.058] | +0.049 [0.020, 0.077] | +0.036 [0.024, 0.049] |
| Number of tables only | +0.025 [0.013, 0.038] | +0.027 [0.012, 0.046] | +0.014 [0.006, 0.024] |
| Outlines, to choose only | +0.003 [−0.012, 0.018] | +0.004 [−0.030, 0.035] | −0.038 [−0.052, −0.024] |
| Outlines, to place only | **−0.020** [−0.031, −0.010] | −0.025 [−0.049, −0.003] | **−0.068** [−0.081, −0.054] |

- With the right number of tables the mean gap is 0.017 on printed pages; with the wrong number (63 pages) it is 0.36.
- **M1 places columns better than the true outline does.** Stretching a reference between two true sides ignores the inner rulings.

| Other causes | Printed | Hand-drawn |
|---|---:|---:|
| Best of the ten references M1 ranked highest: F1 | 0.928 | 0.672 |
| – a right structure among the ten | 62.0% | 0.0% |
| Missed boundaries without any visible ruling | 26% | 15% |

On hand-drawn pages even the best of ten references gives 0.672, below M0+ (0.793). **The reference pool is the limit there, not the ranking.**

## Knowing the form does not help

743 pages whose catalogued form is in the pool:

| | Automatic M1 | Restricted to the true form (oracle) | M0+ |
|---|---:|---:|---:|
| Boundary F1 | 0.913 | 0.916 | 0.828 |
| Structure right | 51.6% | 50.1% | 9.2% |
| Table count right | 92.2% | 92.5% | 86.1% |

**Observation:** 71% of the pages of a form carry the commonest column pattern of that form, and 96% the commonest number of tables. The median form has five annotated patterns (18 forms with at least five pages, 792 pages).

| Reference of the right form against the page | Pages |
|---|---:|
| Same number of boundaries in every table | 425 |
| One or two boundaries more or less | 164 |
| Another number of tables | 44 |
| Three or more boundaries off | 10 |

**Interpretation:** much of what remains on printed pages is variation in how the same form was annotated, or used, and no single reference can settle it. Some of it may be annotation error; that was not checked page by page.

## One table or two (post-hoc)

M1 always examines the best reference with one table and the best with two.

| Printed, 855 pages | |
|---|---:|
| Count wrong with M0+, right with M1 | 82 |
| Count right with M0+, wrong with M1 | 34 |
| Wrong with both | 29 |
| F1 if M1 must use the count of M0+ | 0.861 instead of 0.882 |

| Score margin between the two hypotheses, printed | Pages | Count wrong |
|---|---:|---:|
| Below 0.02 | 106 | 33 (31%) |
| 0.02 to 0.05 | 114 | 12 (11%) |
| 0.05 to 0.10 | 149 | 12 (8%) |
| 0.10 or more | 486 | 6 (1%) |

A small margin means doubt. On some pages both hypotheses put the same lines in the same places and differ only in whether the fold separates two tables. The annotation then decides, not the picture. On hand-drawn pages 24 counts were repaired and 20 broken: no clear gain.

## Would several references help? (post-hoc)

Vote on the number of columns per table among the best references. Counts only; no template was built.

| References voting | Printed, pattern right | Printed, minus one reference | Hand-drawn, pattern right |
|---|---:|---:|---:|
| 1 | 57.4% | – | 12.9% |
| 3 | 61.6% | +0.042 [0.020, 0.065] | 11.8% |
| 5 | 64.1% | +0.067 [0.037, 0.098] | 12.6% |
| 10 | 64.2% | +0.068 [0.037, 0.099] | 14.4% |

This is the case for consensus in Sprint 1.4: worthwhile on printed pages, pointless on hand-drawn ones.

## Failure taxonomy

Automatic categories, share of pages, M1:

| Category | Printed | Hand-drawn |
|---|---:|---:|
| Duplicate column line | 33% | 91% |
| Missing inner column | 26% | 88% |
| Extra outer border | 14% | 50% |
| Stray line inside a table | 14% | 72% |
| Missing outer border | 12% | 63% |
| Header inside the table | 10% | 15% |
| Severe slant or curvature | 6% | 4% |
| Tables split wrongly | 4% | 6% |
| Tables merged wrongly | 3% | 3% |

Causes seen in 14 weak pages, drawn at random within groups and judged by one viewer. The examples stay local, in `runs/1.3/pages/`:

| Cause | What happens |
|---|---|
| No such layout in the pool | A foreign template matches most rulings by chance, and wrong columns look well supported |
| Same form, annotated differently | All boundaries match, but the page has one column more or less |
| Same lines, one table or two | Both hypotheses have the same score |
| Empty half | One page is blank, and the reference has tables on both. The missing rulings cost less than they should |
| Many page edges | Edges of the pages below look like rulings and pull at the outer columns |
| Dense handwriting | Strokes give many weak candidates, and any template finds support |

## Limitations

- Categories overlap, and causes were judged from few pages.
- Oracle outlines are placed by stretching; a better oracle method would show a larger gap.
- Catalogue names cover 835 of 1,252 pages and are themselves imperfect.
