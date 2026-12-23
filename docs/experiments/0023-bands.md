# Experiment 0023: a second look at each line in horizontal bands

**Label:** `exploratory`. Out of fold on 1,252 training pages. Rules: [extension 1.5.4](extension-1.5.4.md), frozen before the run. Run 2026-12-23, [Sprint 1.5.4](../sprints/tables/1.5.4-table-reconstruction.md). Module: `bands`. Numbers: `benchmark/results-1.5.4.json`.

## Short answer

**No gain, with any number of bands.** F1 at 0.5% and at 1% changes by −0.005 to +0.001, where +0.010 was asked for. Whole pages change by −0.4 to 0.0 points. The idea was sound, but **M6b already uses it**: it reads each line from 32 bands, as M0+ does, and fits a straight line through their centres.

![Bands](../figures/m6_bands.png)

## What was tried

The question was the owner's: can the 32 bands of M0+ place the lines of M6b better? After a line has been chosen, it is placed again:

1. Look only between its own ends, at the map's full width of 1,024 pixels, 6 pixels to each side.
2. Divide its height into 8, 16, 32 or 64 bands.
3. Find its place in every band, in one of two ways: the **weighted centre** of the marks, or a **bending path** by dynamic programming, which may move sideways at a price.
4. Lay a straight line through the bands. Bands far off lose weight (Huber).
5. **Keep the old line** if fewer than half of the bands have marks, or if it would move more than 6 pixels.

The networks were not trained again.

## Results

Difference from M6b as reported, printed and hand-drawn averaged, times 100.

| Way, bands | F1 at 0.5% | F1 at 1% | F1 at 2% | Whole pages |
|---|---|---|---|---|
| Path, 8 | +0.1 [−0.1, +0.3] | −0.1 [−0.3, 0.0] | 0.0 | −0.2 [−0.6, +0.2] |
| Path, 16 | +0.1 [−0.2, +0.3] | −0.1 [−0.3, 0.0] | 0.0 | −0.2 [−0.7, +0.2] |
| Path, 32 | 0.0 [−0.3, +0.3] | **−0.2 [−0.4, 0.0]** | 0.0 | **−0.4 [−0.9, −0.1]** |
| Path, 64 | 0.0 [−0.3, +0.3] | −0.2 [−0.4, 0.0] | 0.0 | −0.4 [−1.0, +0.1] |
| Centre, 8 | **−0.5 [−0.9, −0.1]** | **−0.3 [−0.6, −0.1]** | +0.1 | −0.1 [−0.5, +0.3] |
| Centre, 16 | **−0.5 [−0.9, −0.1]** | **−0.3 [−0.5, 0.0]** | +0.1 | 0.0 [−0.4, +0.4] |
| Centre, 32 | **−0.5 [−0.9, −0.1]** | **−0.3 [−0.6, 0.0]** | +0.1 | 0.0 [−0.4, +0.4] |
| Centre, 64 | **−0.5 [−0.8, −0.1]** | **−0.3 [−0.6, 0.0]** | +0.1 | 0.0 [−0.4, +0.4] |
| Chosen on the inner fold | −0.1 [−0.5, +0.2] | −0.2 [−0.4, 0.0] | +0.1 | −0.1 [−0.6, +0.3] |
| – on top of P4 | −0.1 [−0.5, +0.2] | −0.3 [−0.5, 0.0] | +0.1 | −0.1 [−0.6, +0.3] |

Bold: the interval excludes 0 before rounding. The median displacement stays at 0.47 to 0.48% of the table width on printed pages and 0.51% on hand-drawn ones. The combination with the new division of [0021](0021-table-division.md) gives no more than the division alone.

## Why not

- **The error left is not in the reading.** Earlier, lines read from error-free maps were 0.02% off in the median, and the ridge of the network runs within 3.5 pixels of the annotation in 90% of cases ([0020](0020-where-errors-arise.md)). Of the lines 2 to 4% away, about half lie nearer to the visible ruling than the annotation does. A finer reading cannot move a ridge that lies elsewhere.
- **Curved lines are not the problem.** The path bends by 0.2 to 0.6 map pixels on printed pages in the exploration, and by 0.3 to 1.3 on hand-drawn ones, where 2% of a table is 9 to 10 pixels. The annotation has straight lines, so a bend could not be rewarded anyway.
- **Searching wider does harm.** With 10 pixels to each side whole printed pages fell from 60% to 48% on 377 inner pages: the line jumps to its neighbour.
- Keeping the old line was hardly ever needed: under 1% of lines.

## Cost

0.02 s per page for 8 bands and 0.05 s for 64, on one core. Under $0.002 per 1,000 pages.

## Limits

- Only the reading was changed. A network with a finer output or another target could place lines better.
- The benchmark cannot show a gain below the accuracy of its annotation, about 0.5% of the table width.

## Record

Frozen with 0021, where the hashes are. Reach, price of bending and least evidence were set by hand on 377 inner pages, and only the number of bands and the way were listed. Nothing was chosen on outer folds.
