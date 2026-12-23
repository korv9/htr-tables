# Experiment 0020: where the errors of M6b arise

**Label:** `oracle` and `post-hoc`. True lines are used to explain errors, never to make an answer. All five folds, 1,252 pages. Module: `validation_oracle`.

> **Correction, 2026-12-23 (Sprint 1.5.4).** The number of tables is right on 73 of the "128 pages where every line is right but the division is wrong"; there a line is doubled, missing or shared. Knowing the true number of tables is worth about 3 points of whole pages, not ten: [0022](0022-division-errors.md). The text below is unchanged.

![Origin of errors](../figures/m6_error_origin.png)

## Short answers

| Question | Answer |
|---|---|
| Why are lines 2 to 4% out of place? | Mostly because network and annotation choose different places, near table ends above all. On most of these lines (296 of 362) there is a visible ruling. **On printed pages the answer is nearer to it than the annotation in 86 of 152 cases, on hand-drawn in 82 of 144.** About even, so neither side is simply wrong |
| Does resolution limit the result? | Not for *writing down* lines: an error-free map at this size gives 99.5% whole pages. Whether a larger image lets the network *see* more was not tested |
| Are the maps too thick or imprecise? | No. A ridge is 7 pixels wide, and its centre lies within 3.5 pixels of the annotation in 90% of cases. 2% of a table is 9 to 10 pixels. No general shift (median −0.2 and 0.0 pixels) |
| Does resizing move lines? | No. Error-free maps give a median displacement of 0.02%, and 0.2 to 0.4% at the 99th percentile |
| Are table sides represented wrongly? | Not in the targets. But sides are where people disagree: 117 of 239 missing printed lines are sides, and 87 of these have an answer 2 to 4% away |
| Network or postprocessing? | **Lines:** the network, for 83% of missing printed and 65% of missing hand-drawn lines. **Whole pages:** both; see below |

## Where a missing line was lost

| | Printed | Hand-drawn |
|---|---:|---:|
| True lines / missing | 15,941 / 239 (1.5%) | 6,498 / 365 (5.6%) |
| Not in the map | 57 | 83 |
| In the map, but read out of place | 141 | 154 |
| Read rightly, then not chosen | 41 | 128 |
| Extra lines | 415 | 339 |
| – strong in the map | 349 | 259 |
| – on a visible ruling | 323 | 303 |

These counts compare lines over the whole page. The official score compares table by table. It therefore also counts every line of a table that was merged or split, and gives 1,790 and 1,481 errors.

## The largest single cause: division into tables

| | Printed | Hand-drawn |
|---|---:|---:|
| Pages with the wrong number of tables | 69 of 855 | 61 of 397 |
| Two tables read as one / one read as two | 48 / 19 | 50 / 10 |
| Share of the official line errors on these pages | **67%** | **64%** |
| Pages where every line is right but the division is wrong | **92** | **36** |
| Whole structure now | 59.5% | 37.8% |
| – with these divided rightly (oracle) | 70.3% | 46.9% |
| – best choice among all lines read (oracle) | 82.3% | 63.5% |
| – error-free map (oracle) | 99.5% | 99.5% |

**Ten points of structure are lost although all lines are found.** This needs no new network. The oracle with the best choice of lines is a ceiling that no method will reach, since part of it is luck.

On fold 3 only 5 printed pages had a wrong number of tables. The pilot therefore missed this problem.

## Kinds of errors, pages

| | Printed | Hand-drawn |
|---|---:|---:|
| Right | 509 | 150 |
| One or two line errors | 157 | 78 |
| A line out of place, nothing else | 76 | 37 |
| Wrong number of tables | 69 | 61 |
| More line errors | 44 | 71 |

![Lines 2 to 4% away](../figures/m6_near_misses.png)

Each point is a missing line with an answer nearby. Points on the diagonal: the answer is on the ruling and the annotation is not. Points on the horizontal: the reverse. On fold 3 alone, 38 of 49 printed lines favoured the answer; on the four new folds 48 of 103. **The first impression, that the annotation was mostly at fault, did not hold.** "Visible ruling" comes from the line detector of M0+ and is itself uncertain.

## What M6a and M6b share

Only for fold 3, where both exist ([0017](0017-m6-pilot.md)): 55 of the 63 printed lines missing in M6b are missing in M6a too, and 57 of its 68 extra lines are drawn by both. Different starts lead to the same errors. That speaks against more epochs or another start as a cure.

## What retrieval could still correct

| M6b's failures that M2-5 has right | Printed | Hand-drawn |
|---|---:|---:|
| Missing lines | 110 of 239 | 116 of 365 |
| – sides of tables | 44 of 117 | 57 of 178 |
| Whole pages | **81 of 346** | **0 of 247** |
| Number of tables | 44 of 69 | 53 of 61 |
| Structure with a perfect choice between the two (oracle) | 69.0% (now 59.5%) | 37.8% (no change) |

References know how many tables a form has and where they end. That is what M6b is worst at. For hand-drawn pages the number may help, but never the columns. A small, targeted use of retrieval is therefore better motivated than before, mainly for printed forms. In 0017, letting references vote on *lines* gave nothing.

## Limits

- The oracles are ceilings, not expected gains.
- The division into tables was examined after the results were known. A rule for it must be chosen on inner folds.
- 12 crops of fold 3 were viewed here to understand near misses. They hold restricted images and stay in the ignored `runs/1.5.3/look`.
