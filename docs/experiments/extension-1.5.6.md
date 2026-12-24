# Exploratory Extension 1.5.6

**Status:** written and hashed on 2026-12-24, before R4 was trained and before any new score on outer fold 3 or on repaired columns. Hashes: [0029](0029-neural-rows.md#record).

Protocol v1 and the earlier extensions are unchanged. Scores: [cell-evaluation.md](../cell-evaluation.md), unchanged. The test split stays sealed and the development split is not scored.

## A. R4, a neural row detector: pilot on one fold

**Question:** does a network on single tables give more correct cells than R3?

| | |
|---|---|
| Outer fold | 3, as in the pilot of M6b: 250 pages |
| Inner fold | 4. Half of its pages stop the training; all of them choose the settings |
| Training | Folds 0 to 2, **annotated** tables of at least three rows. No predicted table is used, so nothing that saw fold 3 can leak in |
| Columns at evaluation | M6b-P4 of outer fold 3. Its network saw folds 0 to 2 and was stopped on fold 4; its regression was fitted on fold 4. Neither saw a source group of fold 3 |
| Input | One table, straightened with 6% margin above and below, turned a quarter, 1,024 pixels down the rows and 640 across. Channels as in M6b |
| Targets | Three maps: any row line, first line, last line. Soft, spread 2 pixels. The annotated line, not the ruling. Silent in undivided parts |
| Network and recipe | Those of M6b: U-Net on ResNet-18, 10 epochs, batch 8, seed 0. Augmentation without mirroring, since writing hangs below its ruling |
| Two starts | ImageNet weights, and the weights of the M6b column network of this fold |
| From maps to rows | Best chain of lines, each with its own fall from side to side |
| Settings | Price 0.2, 0.3, 0.4, 0.5; spacing 0, 0.15, 0.3; ends 0, 0.5. With two starts 48 |
| Choice | On fold 4, columns of M6b-P4: highest mean of the shares of correct and of linked cells, averaged over printed and hand-drawn. A tie goes to the first listed, ImageNet first |

R3 is used as stored from 1.5.5, on the same pages and the same columns. It was chosen by row F1 and not by cells; R4 chosen by row F1 is reported beside the main result.

**Configurations:** A annotated rows and columns (`oracle`); B annotated rows, P4 columns (`oracle`); C R3 and P4; D R4 and P4; E R4 and annotated columns (`oracle`); also R3 and annotated columns (`oracle`).

**Acceptance.** Differences D − C, macro, averaged over printed and hand-drawn, paired bootstrap over source groups:

1. Correct cells: at least +10 points, interval above 0.
2. Linked cells: at least +5 points, interval above 0.
3. Neither material falls in correct or in linked cells.
4. Wrong person rises by at most 1 point on either material.
5. At least a quarter of the distance from C to B in linked cells is closed.

All five: five folds are worth proposing. Only 1 and 2: the owner decides. Otherwise not.

**Known before:** maps drawn from the annotation and read again give 99% recovered rows, on 16 pages of folds 0 to 2, with lines of any width from 1.5 to 3 pixels. A first reading let a line begin in one row and end in the next; this was repaired on those pages. Learning nine tables by heart failed in 120 steps (row F1 0.04) and worked in 400 (0.99): row lines take longer to learn than column lines.

**Where a gain comes from** is reported apart: place (recovered cells), number of rows, and row number (correct against linked).

## B. Number of columns against similar pages

**Question:** can the agreement of retrieved references find and repair lost or extra columns?

The five nearest annotated pages, as M6b-P4 finds them, vote on the number of columns per table. Form names are not used. If enough agree and the best score is high enough, the page has an *expected* pattern. Otherwise the answer of P4 stands.

- **Flag:** P4 has another pattern than expected.
- **Repair:** the best path through the lines of M6b with exactly the expected numbers, if it is worth at most `loss` less than the path of P4.

Settings: votes 3, 4, 5; score 0.5, 0.6; loss 1, 3, any: 18. Chosen for each outer fold on the four others by correct cells with annotated rows (`oracle`), averaged; a tie goes to the first listed. All five folds, 1,252 pages.

The path and the network of a page are those of its own outer fold, so the pages that choose for one fold were read by networks that had seen that fold. With 18 settings this is a small leak, and it is reported.

**Rules:**

1. The flag is useful if, with the chosen settings, at least 60% of flagged pages have a wrong pattern and at least 30% of the pages with a wrong pattern are flagged, on printed pages.
2. The repair replaces P4 only if correct cells rise by at least 1 point averaged, with an interval above 0, and neither material falls.

**Known before:** counts of annotated forms from 1.4, and that 29% of printed pages deviate from the usual annotation of their form. No score of this check has been computed.

## C. Transcribed cells

Counts only, no model. Nothing is chosen, so nothing is frozen.
