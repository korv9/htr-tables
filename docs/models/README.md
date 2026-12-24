# Models

What was built, how good it is, what it costs and why the next one was made. Start here; the evidence is in [the experiments](../experiments/README.md).

| Document | Answers |
|---|---|
| [Registry](model-registry.md) | Which models exist, and which is in use? |
| [Comparison](model-comparison.md) | How do they compare, on the same pages? |
| [Evaluation methodology](evaluation-methodology.md) | What do the numbers mean, and how strong is the evidence? |
| [Failure taxonomy](failure-taxonomy.md) | What kinds of errors are there, and how are they counted? |
| [Model selection](model-selection.md) | How is it decided that one model replaces another? |
| [Card template](model-card-template.md) | What must be written about a new model? |
| [Cards](cards/) | Everything about one model |

## The story in one page

The task: find every column line of tables in archive books that the system has never seen. Two scores are followed. **F1** counts single lines. **Whole pages** counts pages where every table and every line is right, which is what an archive needs.

![Evolution](../figures/models_evolution.png)

1. **M0, M0+: read the rulings.** Classical image processing finds most lines (F1 about 0.8), but only one page in ten is whole. One false line is enough to spoil a page.
2. **M1, M2: borrow from similar pages.** Printed forms return in hundreds of volumes. Copying the columns of an annotated page with the same form lifts whole printed pages from 9% to 50%. Hand-drawn tables have no form in common, and there it fails completely.
3. **M3: choose per page.** A router keeps the gain and avoids the harm. It cannot be better than the better of two answers.
4. **M4, M5: choose per line.** Combining lines from all sources by rules (M4) or learning (M5) gave better lines and **no more whole pages**. Three ways to combine the same evidence ended at the same 50%. The hypothesis that a better combination was missing was wrong. The evidence was missing.
5. **M6: new evidence.** A small neural network reads the lines from the image. Whole pages rise to 60% printed and 38% hand-drawn, without any references. It was worse than M3 at one thing: saying how many tables there are.
6. **M6b-P1 to P4: put the page together.** With the network frozen, whole hypotheses of one, two or three tables are compared. References come back, for the number of tables only. That gives 62% and 40%.
7. **R0 to R3: rows, and so cells.** With annotated rows, 82% and 76% of the cells are right, 61% even on pages that are not whole. With automatic rows 45% and 37% get the right person and variable. Rows are now the weakest part ([0026](../experiments/0026-automatic-rows.md)).
8. **R4: a network for rows.** The step that worked for columns did little here: 3 points more linked cells on one fold, and mostly the same mistakes as R3 ([0029](../experiments/0029-neural-rows.md)). Not adopted.
9. **`fin`, `lion`, `ctc`: reading.** Three published readers met the cells, dates only. The best reads 64% right on annotated cells; the automatic chain delivers 52%. Now the reader is the largest cause of loss, and columns cost more than rows ([0033](../experiments/0033-reading-dates.md)). On Swedish dates the order is the same, 78, 73 and 56% ([0035](../experiments/0035-dates-across-datasets.md)). Allowed to write dates only, `fin` gets 86% there ([0037](../experiments/0037-dates-written-by-the-calendar.md)).

   **Reading with knowledge, then with training.** Allowed to write dates only, `fin` gains 7 to 8 points in both countries. Trained on 3,927 Finnish dates it gains there and forgets Swedish dates; mixed with the published weights it keeps the gain and forgets nearly nothing. On new Swedish volumes the mixture adds little, the guide much ([0045](../experiments/0045-weights-on-the-way.md), [0037](../experiments/0037-dates-written-by-the-calendar.md), [0040](../experiments/0040-what-the-reader-forgets.md), [card](cards/read-fin-dates.md)).

10. **`ledger-v3`: a special tool.** Rules made for one Swedish form, taken over from an earlier project. Not a rival to the models above: the [Swedish test](../experiments/swedish-validation-protocol-v1.md) will use it as an upper reference.

**Ideas that did not hold:** votes of references on lines (M6b+R), weaker augmentation, a second look in horizontal bands, a fixed rule for dividing tables, a network for rows, repairing the number of columns from similar pages, margins around cells, a vote of three readers, cells kept in proportion, columns of a date read apart. Each has a record. An earlier claim, that dividing tables better could give ten points of whole pages, was also wrong; it is about three ([0022](../experiments/0022-division-errors.md)).

**What limits the result now:** table sides that annotators place differently, a narrow column at the fold that is sometimes annotated and sometimes not, single extra lines, and faint lines in hand-drawn books.

**What limits the text:** a reader that loses digits of small stacked dates, and tables whose column numbers are off by one.

**What has not been shown:** nothing is confirmed on the sealed test pages, every network was trained once, and all material comes from one collection.
