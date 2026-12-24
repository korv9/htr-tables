# Evaluation methodology

A guide to reading the numbers. The definitions themselves are in the frozen [evaluation](../evaluation.md) and [protocol v1](../experiments/protocol-v1.md); if this page disagrees, they are right.

## Scores

| Score | Means |
|---|---|
| Boundary F1 at 2% | A line is right if it lies within 2% of the table's width from a true line of the same table. Also given at 1% and 3%, and since Sprint 1.5.4 at 0.5% as a descriptive extra |
| Whole pages (structure right) | Right number of tables, right number of columns in each, every line within 2% |
| Number of tables, column counts | Right on the page, whatever the places |
| Overlap of tables | Mean intersection over union with the true tables |
| Merged, split | Fewer or more tables than annotated |

Tables are paired first and lines compared inside each pair. **One wrong division therefore costs every line of a table.** That is why the number of tables moves F1 so much.

## Cells

Since Sprint 1.5.5, by [cell evaluation](../cell-evaluation.md). The page score asks if anything is wrong; the cell scores ask how much is left. Show both.

| Score | Means |
|---|---|
| Correct cell | Overlap at least 0.75, right table, row and column number |
| Linked cell | The same, but the row may be numbered differently: right person, right variable |
| Wrong variable, wrong person | The crop is good and the value would be filed in the wrong place. **Silent** |
| Recovered | The place was found, whatever its number |

"With annotated rows" is an oracle. Only results with rows R0 to R4 on predicted columns are end to end. R4 has one fold and is compared with R3 on that fold only. Text is scored apart, on dates, by the rules of [extension 1.5.7](../experiments/extension-1.5.7.md).

## Pages

- 1,252 training pages in five folds. Pages from one source (village, parish, volume) are always in the same fold.
- **Printed and hand-drawn pages are always shown apart.** "Averaged" means the mean of the two means, so that the larger group does not decide.
- Settings are chosen inside the other folds, and the outer fold is scored with that choice.
- Intervals: paired bootstrap over source groups, 95%.

## Kinds of evidence

| Kind | Which results here | Can it be quoted as performance? |
|---|---|---|
| Exploratory finding | Informal variants on folds 0 to 2 | No. It guides the design |
| Pilot | M6a, and M6b on fold 3 | Only as "one fold" |
| Nested cross-validation | The comparison tables | Yes, as out-of-fold estimates on data that shaped the design |
| Development split | M0+ to M5, once per method | As support; it has been used several times |
| Held-out test | **None.** The split is sealed | – |
| Oracle | Records that say `oracle` | Never. It uses the truth |
| Protocol deviation | [Listed](../experiments/README.md#deviations-from-a-frozen-protocol), and in each record | The number stands together with its deviation |

Folds 3 and 4 were kept out of informal exploration and are often shown apart for that reason. The pages are no longer unknown to the project: errors on all folds have been studied.

## Same answer again

Three levels are kept apart ([0024](../experiments/0024-gpu-and-cpu.md)): **equal bits**, **equal within a stated tolerance**, and **equal scores**. Say which one is meant.
