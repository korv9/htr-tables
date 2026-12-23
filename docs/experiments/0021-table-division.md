# Experiment 0021: dividing the lines of M6b into tables

**Label:** `exploratory`. Out of fold on 1,252 training pages, 855 printed and 397 hand-drawn. Rules: [extension 1.5.4](extension-1.5.4.md), frozen before any variant was scored on an outer fold. Run 2026-12-23, [Sprint 1.5.4](../sprints/tables/1.5.4-table-reconstruction.md). Numbers: `benchmark/results-1.5.4.json`.

## Short answer

1. **Yes, the same lines can be divided better.** P4, a small regression on geometry and references, gives +2.6 points of whole pages [1.4, 3.9], +0.031 F1 [0.022, 0.040] and the right number of tables on 7.3 points more pages [5.1, 9.6]. It meets all five frozen conditions. So do P2 and P3.
2. **Retrieval helps here.** On top of geometry, references give the right number of tables on 2.3 points more pages [1.0, 3.8] and +0.010 F1 [0.005, 0.016]. They beat random references and "always two". In whole pages the gain is small: +0.7 points [0.1, 1.5].
3. **Without references most of the gain is still there.** P2 needs no index and gives +1.7 points [0.8, 2.8].
4. **The gain is modest.** 62.2% of printed and 40.3% of hand-drawn pages are whole, from 59.5% and 37.8%. The roadmap had hoped for 3 points; [0020](0020-where-errors-arise.md) had suggested ten, wrongly ([0022](0022-division-errors.md)).

![Variants](../figures/m6_division.png)

## Results

Printed / hand-drawn. All variants read the same lines from the same maps.

| | F1 0.5% | F1 1% | F1 2% | F1 3% | Whole pages | Number of tables | Column counts | Overlap of tables |
|---|---|---|---|---|---|---|---|---|
| P0, M6b as reported | 0.517 / 0.440 | 0.843 / 0.787 | 0.941 / 0.882 | 0.946 / 0.894 | 59.5% / 37.8% | 91.9% / 84.6% | 68.4% / 47.1% | 0.912 / 0.855 |
| P1, rule | 0.504 / 0.444 | 0.815 / 0.796 | 0.911 / 0.893 | 0.917 / 0.906 | 55.9% / 39.6% | 85.9% / 89.2% | 64.1% / 49.4% | 0.863 / 0.880 |
| P2, geometry | 0.523 / 0.449 | 0.854 / 0.805 | 0.956 / 0.904 | 0.962 / 0.917 | 61.8% / 39.0% | 95.1% / 90.7% | 71.1% / 49.1% | 0.936 / 0.895 |
| P3, geometry and references | 0.527 / 0.457 | 0.860 / 0.819 | **0.963** / 0.918 | 0.969 / 0.931 | **62.6%** / 39.6% | **96.5%** / 94.0% | 71.8% / 49.4% | 0.945 / 0.915 |
| **P4, regression** | 0.524 / 0.460 | 0.857 / 0.824 | 0.960 / **0.925** | 0.966 / 0.938 | 62.2% / **40.3%** | 96.0% / **95.2%** | 71.5% / 50.4% | 0.943 / 0.924 |
| P3, references only | – | – | 0.953 / 0.914 | – | 60.2% / 39.8% | 94.6% / 91.9% | – | – |
| Control: usual number | – | – | 0.950 / 0.915 | – | 59.5% / 39.3% | 94.0% / 91.2% | – | – |
| Control: random references | 0.520 / 0.454 | 0.852 / 0.815 | 0.954 / 0.914 | 0.960 / 0.928 | 61.3% / 39.2% | 94.6% / 92.4% | 70.6% / 49.3% | 0.937 / 0.912 |
| Control: one central cut | – | – | 0.828 / 0.887 | – | 6.8% / 10.6% | 73.9% / 89.4% | – | – |

| Per page, P0 to P4 | Printed | Hand-drawn |
|---|---:|---:|
| Missing lines | 0.97 to 0.63 | 1.90 to 1.13 |
| Extra lines | 1.13 to 0.76 | 1.83 to 1.09 |
| Whole pages corrected / broken | 34 / 11 | 11 / 1 |
| Number of tables corrected / broken | 42 / 7 | 50 / 8 |
| Displacement of matched lines, median | 0.47% to 0.48% | 0.51% to 0.51% |

![Merged and split](../figures/m6_division_counts.png)

**Merging is largely repaired, splitting is not.** Pages with too few tables fall from 50 to 14 (printed) and from 50 to 9 (hand-drawn). Pages with too many stay at about 20 and 10.

### Differences, printed and hand-drawn averaged

| | Whole pages, points | F1 | Number of tables, points |
|---|---|---|---|
| P1 − P0 | −0.9 [−2.4, +0.5] | −0.009 [−0.025, +0.005] | −0.8 [−4.2, +2.5] |
| P2 − P0 | +1.7 [+0.8, +2.8] | +0.018 [+0.012, +0.026] | +4.6 [+2.8, +6.5] |
| P3 − P0 | +2.4 [+1.3, +3.6] | +0.029 [+0.021, +0.037] | +6.9 [+4.8, +9.1] |
| **P4 − P0** | **+2.6 [+1.4, +3.9]** | **+0.031 [+0.022, +0.040]** | **+7.3 [+5.1, +9.6]** |
| – printed | +2.7 [+1.0, +4.5] | +0.019 [+0.008, +0.032] | +4.1 [+1.3, +7.1] |
| – hand-drawn | +2.5 [+0.8, +4.4] | +0.043 [+0.029, +0.057] | +10.6 [+6.9, +14.3] |
| – folds 3 and 4 only | +3.5 [+1.4, +5.8] | | |
| P4 − P2 | +0.9 [+0.1, +1.7] | +0.013 [+0.007, +0.019] | +2.7 [+1.3, +4.3] |
| P3 − P4 | −0.2 [−0.9, +0.4] | −0.002 [−0.006, +0.001] | −0.4 [−1.6, +0.8] |
| P3 − P2 | +0.7 [+0.1, +1.5] | +0.010 [+0.005, +0.016] | +2.3 [+1.0, +3.8] |
| P3 − random references | +0.8 [+0.2, +1.6] | +0.006 [+0.002, +0.011] | +1.7 [+0.6, +2.9] |
| P3 − usual number | +1.7 [+0.5, +2.9] | +0.008 [+0.003, +0.014] | +2.6 [+1.2, +4.2] |
| P4 with bands − P4 | −0.1 [−0.6, +0.3] | +0.001 [0.000, +0.002] | 0 |

### Printed pages by form

| References with the form | Pages | F1: P0, P2, P4 | Whole pages: P0, P2, P4 |
|---|---:|---|---|
| More than 20 | 701 | 0.948, 0.959, 0.963 | 64.2%, 66.6%, 67.0% |
| 1 to 20 | 42 | 0.959, 0.970, 0.983 | 59.5%, 59.5%, 61.9% |
| None | 92 | 0.897, 0.932, 0.932 | 28.3%, 30.4%, 30.4% |

On forms without references every variant ends at the same place, so geometry does the work there.

## Conditions

| | Condition | P1 | P2 | P4 | P3 |
|---|---|---|---|---|---|
| 1 | Whole pages at least +1.0 point, interval above 0 | No | Yes | Yes | Yes |
| 2 | F1, lower end above −0.005 | No | Yes | Yes | Yes |
| 3 | Neither material loses | No | Yes | Yes | Yes |
| 4 | Number of tables, interval above 0 | No | Yes | Yes | Yes |
| 5 | Folds 3 and 4 not lower | No | Yes | Yes | Yes |

P4 is 0.9 points over P2 with an interval above 0, which is more than the 0.5 asked for. P3 is not over P4. By the frozen order the division of choice is **P4**.

**The order had a flaw.** It put P3 last because P3 needs an index of annotated pages. P4 needs one too, since three of its eight inputs come from references. Had both been judged alike, P3 could have stood before P4 and would then have won, as P4 is not 0.5 points better. The two are level. What is established is that using references beats not using them, and that either form will do.

## How the variants work

For every page the search of M6b is run three times, for exactly one, two and three tables. That gives the best page under each hypothesis and its value. The variants differ in how they compare them.

- **P0** takes the highest value. It divides when the marks for a right side and a left side at the fold add up to more than one. Nothing else counts.
- **P2** adds how much the halves look alike, and charges for a very thin column at the fold. Such a sliver is mostly the fold itself.
- **P3** also adds the share of the five best references with that number of tables.
- **P4** weighs: difference in value, distance of the division from the usual fold, likeness, difference in number of lines, lines under one table, share of references with two tables, distance to their divisions, and retrieval score.

The number of tables is not fixed: one to three are compared by P2 and P3. P4 only decides between one and two; the data has two pages with three tables.

### What P4 leans on (`post-hoc`)

| Inputs | F1 | Whole pages | Number of tables |
|---|---|---|---|
| All eight | 0.960 / 0.925 | 62.2% / 40.3% | 96.0% / 95.2% |
| Geometry only | 0.949 / 0.918 | 60.2% / 39.8% | 93.8% / 94.5% |
| References and nothing else | 0.950 / 0.920 | 60.6% / 39.3% | 93.5% / 93.5% |

All eight against geometry only: +1.3 points [0.4, 2.3]. Each kind of evidence alone does about as well as the other. Without references, P2 is the better choice.

## What did not work

- **P1, a fixed rule,** harms printed pages. Likeness of halves alone cannot tell two tables from one table with similar halves.
- **Abstention.** The least retrieval score was chosen as 0 in three of five folds, so ignoring poor references rarely mattered.
- **Places of the references' divisions** were given weight 0 in every fold for P3.
- **Settings chosen for whole pages** instead of F1 (rows "S" in the file) are identical to the others. That test was empty by construction: the rule that F1 may not fall below P0 leaves only P0's own setting, which was chosen for F1.

## Time and cost

Dividing takes 0.001 s per page for P0 and P2 and 0.003 s for P3 and P4, once lines and references are there. Finding the references takes about 0.17 s ([0010](0010-m3-router.md)), the network 1.6 s on two cores ([0017](0017-m6-pilot.md)). That is an estimated $0.079 per 1,000 pages for M6b and P2, and $0.087 for P3 and P4. The process peaked at 0.32 GB with all annotations loaded, without the network. Everything ran on the owner's computer; the study took under four minutes, so Modal would have been slower and dearer.

## Limits

- **The ideas came from errors on these same outer folds.** Settings were chosen on inner folds, but the design was not blind. Folds 3 and 4, not used while trying variants, show a gain at least as large.
- About 90 informal variants on 752 pages, on top of the listed ones. Intervals are not corrected for the number of comparisons.
- One network per fold, one seed. A new training could change which divisions fail.
- For hand-drawn pages references help with the number of tables although no form is shared. They then mostly say that such books have two tables per opening. That is knowledge of this collection.
- The place of the fold, 0.49 of the width, is a constant of this material.
- Not a claim of production readiness. The sealed test pages were not used.

## Record

| | |
|---|---|
| Frozen 2026-12-23 22:28 | Extension `b0b6ad3f…`, `partition.py` `12bf462e…`, `partition_study.py` `12d87d8d…`, `bands.py` `a221a3ff…`, `separators.py` `533eb5f0…`, `fusion.py` `e3d6fe14…` (SHA-256, first 8 digits) |
| Networks | `pilot-modal-gpu-48a737e8`, `folds-modal-gpu-15c6cad8`, unchanged |
| Check | P0 gives the F1 of M6b on all 1,252 pages |
| Reproduce | `python -m htr_tables.partition_study cache`, `run`; `partition_oracle`; `numerics precision`, `tremble`; `partition_report` |

| Outer fold | P2 | P3 |
|---|---|---|
| 0 | Alike 0, sliver 1 | Same, votes 2 |
| 1 | Alike 8, sliver 0.5 | Alike 4, sliver 0.5, votes 2 |
| 2 | Alike 4, sliver 1 | Same, votes 2, trust 0.6 |
| 3 | Alike 4, sliver 0.5 | Same, votes 2, trust 0.6 |
| 4 | Alike 2, sliver 0.5 | Alike 4, sliver 0.5, votes 2 |

## Deviations

- The flaw in the order of P3 and P4, and the empty test "S", as described above.
- F1 at 0.5% is computed from the distances of pairs matched at 3%, since the frozen metric has no such tolerance. It can differ slightly from a matching of its own.
