# Failure taxonomy

Common names for errors, so that models can be compared. Share of pages with M6b as reported, all five folds, unless said.

| Error | Definition | Printed / hand-drawn | Seen in | What has been tried |
|---|---|---|---|---|
| **Tables merged** | Fewer tables than annotated | 5.8% / 12.6% | All methods | P2 to P4: 1.6% / 2.3% |
| **Tables split** | More tables than annotated | 2.2% / 2.8% | All methods | No real change so far |
| **Doubled line** | Right number of tables, one line too many beside a true one | At least 44 / 13 pages | M0+, M6b | Price of a sliver at the fold (P2) |
| **Narrow column at the fold** | One table across the opening; the fold is a column in the answer or the annotation, not in both | At least 29 / 4 pages | M6b | Cannot be solved without a rule for annotators |
| **Side missing or misplaced** | First or last line of a table | About half of the missing lines | All | True sides would give +5 / +12 points of whole pages (`oracle`) |
| **Line 2 to 4% off** | Right line, wrong place | 152 / 144 lines | M6b | Bands: no gain. About half lie nearer the ruling than the annotation does |
| **Faint line missing** | Nothing in the map | 57 / 83 lines | M6b, mostly hand-drawn | Nothing yet |
| **Line read, not chosen** | In the list, left out by the path | 41 / 128 lines | M6b | In part by better division |
| **Wrong reference** | Copied columns of another form | – | M1, M2 | Router (M3); M6b does not copy |
| **Header, margin or paper edge as line** | Line outside the table | 54% of printed pages with M0+ | M0, M0+ | M6b seldom does this |

Sources: [0002](../experiments/0002-m0-plus.md), [0020](../experiments/0020-where-errors-arise.md), [0022](../experiments/0022-division-errors.md).

## Errors in rows and cells

Share of cells with M6b-P4 and rows from R3, end to end, printed / hand-drawn ([0026](../experiments/0026-automatic-rows.md)).

| Error | Definition | Share | Visible in the crop? |
|---|---|---|---|
| **Wrong variable** | Filed under another column | 8.7% / 11.7% | **No** |
| **Wrong person** | In a row that mostly holds another person | 0.5% / 0.7% | **No** |
| **Row number shifted** | Right person, but another row number | 36.8% / 67.1% of the rows not at their number, missing rows included | No; harmless unless the number is used |
| **Merged** | One crop holds two or more cells | 5.6% / 9.9% | Often |
| **Split** | One cell in two or more crops | 8.9% / 10.5% | Often |
| **Missing** | Nothing there | 6.8% / 12.7% | – |
| **A few pixels off** | Found at an overlap of 0.50, not at 0.75 | 32% / 30% | Writing may be cut |

What one error costs a page, `simulated`: an outer side missed 68% / 58% of the cells, one column line missing 41% / 35%, one row line missing 7% / 6% ([0027](../experiments/0027-what-one-error-costs.md)). **Errors in the number of columns come first.**

### Errors of row lines

Outer fold 3, columns of M6b-P4, printed / hand-drawn ([0029](../experiments/0029-neural-rows.md)). A line is found if it is within a quarter of a row.

| Error | R3 | R4 | Leads to |
|---|---|---|---|
| **Extra line** | 757 / 527 | 1,008 / 481 | Split cells, and wrong numbers for every row below |
| **Missing line** | 572 / 607 | 380 / 480 | Merged cells, and wrong numbers below |
| **Line in the wrong place,** median of found lines | 7% / 7% of a row | 7% / 6% | Cut writing; the cell fails at an overlap of 0.75 |

Right places would add 21 points of linked cells to R4, right counts 13 (`oracle`, `post-hoc`). Three quarters of the extra lines are made by both methods.

## Errors in text

`fin` on automatic cells, 4,063 dates of folds 2 and 3, each record once ([0033](../experiments/0033-reading-dates.md)). A failure is the crop's only if the same reader was right on the annotated cell.

| Error | Of all records | Can it be seen without annotation? |
|---|---:|---|
| **Reader loses digits** | 12.1% | Partly: too short to be a date |
| **Reader gives wrong digits** | 9.6% | Seldom |
| **Crop cuts the writing** | 8.6% | Seldom |
| **Right text, wrong variable** | 6.7% | **No.** Comes in whole tables |
| **No cell** | 3.2% | No |
| **Nothing read** | 2.8% | Yes, by rule. The confidence is high |
| **More digits than written** | 2.1% | Partly |
| **Annotation doubtful** | 1.0% | – |
| **Right text, wrong person** | 0.9% | **No** |
| **Crop holds other cells or differs otherwise** | 1.2% | Seldom |
| **Date of the neighbour** | 0.1% | No |

## Rules for counting

- Count pages for errors of division and lines for errors of place. Say which.
- A page may have several errors. Do not add up the rows.
- "Every line right but wrongly divided" is not a useful class. It mixed doubled lines with wrong divisions, and led to a wrong conclusion in 0020.
- An error against the annotation is not always an error against the page.
