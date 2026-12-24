# Exploratory Extension 1.5.21

**Status:** written on 2026-12-24, before any search had been scored. Hash: [0049](0049-finding-the-same-word.md).

**Question:** can one word that a person has read find the other cells where the same word stands, and is a picture search better at it than searching what a reader wrote?

Word spotting is old: [PHOCNet](https://arxiv.org/abs/1604.00187) finds a word by picture (QbE) or by string (QbS), with 96.7 and 92.6 mAP on the Washington letters after training on them, and 72.5 and 83.0 on IAM. Its published weights are for Washington's hand. Training one here is not planned; what is asked is whether the readers we already have do the job.

**Material.** Cells of Pielavesi (text study 1.5.18): occupation, village, parish, name. Kept: words that occur at least twice in their column. Occupation, parish and name come from more than one volume, village from one. All from one parish and few hands, so easier than mixed volumes.

**Searches.** Within one kind of column. Each cell is a query once.

| | Query | Ranks the other cells by |
|---|---|---|
| E | picture | cosine between the mean outputs of the picture encoder of `fin` or `lion`, whitened on other cells |
| T | picture | letter edits between the *readings* of the two cells, by the length of the longer |
| E+T | picture | mean of the two ranks |
| S | string | letter edits between the true string and the readings |

Right is a cell with the same text without case and punctuation. Average precision, mean over queries; equal distances count as their average order. Also over queries of other volumes only.

**One reading for many.** For each different word one cell, drawn by hash, is "read by a person". Its text is given to every cell of the column whose nearest read cell is within a limit. The limit is chosen on half of the pages for 95% right among those given, and judged on the other half. Compared: share of cells that get a text, share right, with E, T and E+T, and what the reader has right by itself.

**Rules.**

1. Search in the reader's text is *enough* if T is at least as good as E for all four kinds; pictures *add* something if E+T beats T by an interval above 0 for at least two kinds.
2. One reading for many is *useful* if, on the judged half, at least 90% of the texts given are right and more cells are right than by the reader alone.

Intervals: 10,000 draws of pages.
