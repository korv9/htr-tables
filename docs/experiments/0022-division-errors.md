# Experiment 0022: why tables are divided wrongly

**Label:** `oracle` and `post-hoc`. True tables explain errors here; they never make an answer. All five outer folds, 1,252 pages, M6b as reported. Module: `partition_oracle`. Run 2026-12-23. Numbers: `benchmark/results-1.5.4.json`, "anatomy".

## Correction to experiment 0020

0020 says that on 128 pages every line is right and only the division is wrong, and that right divisions would give about ten points of whole pages. **That was too strong.** Its test asked whether every line found lies near a true line, and every true line near a found one. It did not ask whether they are equally many. **On 73 of the 128 pages the number of tables is right**, and a line is doubled, missing or shared. Only 55 pages have the wrong number of tables.

| | Printed | Hand-drawn |
|---|---:|---:|
| Pages in the 128 | 92 | 36 |
| Two tables read as one | 19 | 14 |
| One table read as two | 15 | 6 |
| None read as one | 0 | 1 |
| Right number, one line too many | 44 | 13 |
| Right number, a line too few or shared | 14 | 2 |

## The ten questions

| | Question | Answer |
|---|---|---|
| 1 | Two tables merged? | 33 of the 128. Over all pages 98, and 2 pages with three tables read as two |
| 2 | One table split? | 21 of the 128. Over all pages 29 |
| 3 | Missing outer sides? | On 24 of the 128 the first or last line of the page is more than 2% from the true one: it is found, but as a neighbour or a double |
| 4 | Inconsistent annotation? | At least 16 of the 92 printed pages are annotated with another number of tables than most pages of their form. Another 29 differ only in a narrow column at the fold. See below |
| 5 | Can lines alone give the division? | The right number on 95.1% of printed and 90.7% of hand-drawn pages with geometry (P2, [0021](0021-table-division.md)); 91.9% and 84.6% as M6b does it |
| 6 | Can references give the number? | Yes, on 95.3% and 92.2% of pages. On the pages that M6b gets wrong: 44 of 69 and 53 of 61. Always "two" would be right on 73.9% and 89.4% |
| 7 | Does the fold or its whitespace settle it? | Partly. Place and darkness of the fold separate one from two tables with AUROC 0.91 and 0.71 on printed pages. The likeness of halves (0.97) and the value of the path (0.97) say more |
| 8 | Do horizontal rulings help? | On printed pages somewhat (AUROC 0.84 for rulings that cross the fold), on hand-drawn ones hardly (0.57). They added nothing to the other signs and are not used |
| 9 | Linked to source, layout or scan? | To source on printed pages, weakly to scan. See below |
| 10 | Ceiling from division alone? | **+2.8 points on both materials** with the true number of tables; +5.3 and +11.8 with the true sides as well |

The AUROC values are informal: 752 pages of folds 0 to 2 as inner folds, from scripts that are not kept in the repository.

## Ceilings (`oracle`)

The frozen decoder is told something true and does the rest itself.

| Told | F1 | Whole pages | Number of tables |
|---|---|---|---|
| Nothing (M6b) | 0.941 / 0.882 | 59.5% / 37.8% | 91.9% / 84.6% |
| Number of tables of M2-5 (**not** an oracle) | 0.959 / 0.914 | 60.5% / 39.0% | 95.3% / 92.2% |
| **True number of tables** | 0.973 / 0.930 | **62.3% / 40.6%** | 100% |
| True left and right sides | 0.978 / 0.946 | 64.8% / 49.6% | 100% |

P4 reaches 62.2% and 40.3% whole pages, which is as good as knowing the true number of tables. It can do so without being perfect because it also charges for slivers at the fold. **There is little left to win from the number of tables.** What remains is which lines are sides, and single extra lines.

## The narrow column at the fold

Many printed forms are one table across the whole opening. On some pages the annotator made the fold a narrow column of its own, on others not. Among 130 such pages in the inner folds, 57 have it and 73 do not. The largest group, forms with 15 lines, is split 46 to 43. Nothing visible decides it. In the 128 pages, 24 have the column only in the answer and 9 only in the annotation (of these, 21 and 8 printed). **No method can be right on all of them,** and a method that is right gets no credit for the others.

## Where the errors lie

| Pages with a wrong number of tables | Printed | Hand-drawn |
|---|---:|---:|
| All | 8.1% | 15.4% |
| Form with more than 20, 1 to 20, no references | 7.7%, 7.1%, 8.7% | – |
| Darkest to brightest quarter of the pages | 8.9%, 7.9%, 7.0%, 8.5% | 9.0%, 12.1%, 16.2%, **24.2%** |
| Least to most uneven brightness | 4.7%, 7.9%, 7.5%, **12.1%** | 10.0%, 21.2%, 17.2%, 13.1% |
| Share of the errors in the tenth of source groups with most | **84%** | 46% |
| – if errors fell at random: mean, 95% | 59%, 67% | 45%, 53% |

- **Printed errors gather in few volumes**, more than chance would give. Known and unknown forms fail equally often.
- **Hand-drawn errors are spread**, and more common on bright pages, where drawn lines are probably fainter. This was not tested further.
- These are associations found by looking at many of them.

## Limits

- "Annotated with another number than most" compares with the majority of the form. The majority need not be right.
- A page can have more than one of the problems.
- The rule behind "128 pages" is kept, to explain the old number. It is not a useful category.
