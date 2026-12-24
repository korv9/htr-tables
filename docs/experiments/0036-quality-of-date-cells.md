# Experiment 0036: is a wrong date the fault of the reader, the picture or the label?

**Label:** `exploratory`, an audit of [0035](0035-dates-across-datasets.md). No rule was frozen, since nothing is chosen here. Sprint 1.5.10.1, 2026-12-24. Numbers: `benchmark/dates-quality-v1.json`; readings by eye: `benchmark/dates-audit-v1.json`. No cell is left out of any main result because of what is said here.

## Short answer

**About one Swedish cell in ten cannot give its label.** Of 120 cells drawn by hash and read blind, 8 lack part of the date (blank, cut one column aside, or cut off below) and 4 of the 109 clear ones have a label that says something else. Such pictures cause at least a sixth of the errors of `fin`. On cells without any flag `fin` gets 82.3% [77.3, 86.6], against 78.0% on all. **Reversed reading order, suspected before, is not a cause:** readers write what stands there from left to right, and the known order of the columns puts it right.

![Flags](../figures/dates_quality_flags.png)

## What the labels are

From the [paper](https://arxiv.org/abs/2210.00503) and the [record at Zenodo](https://zenodo.org/records/17589563):

| Question | Answer |
|---|---|
| As written, or normalised? | **Normalised:** `DD-MM-YY` for births, `DD-MM` for deaths. The page says `46 31/3` or `Juni 2`. The makers never say so in so many words |
| Made how? | By people; how for the Swedish part is not said. No link to a register is named |
| Century | Left out on purpose. Of 53 birth cells read by eye, 4 have a year of four digits, so the label loses something that is on the page |
| Same date, several ways? | Yes: `Sept`, `sept.` and `9` give the same label |
| `,-,-,` and `29-"` | An empty cell, and a ditto mark for the month. Empty cells are kept on purpose |
| Information outside the picture | The year of death is often written above the first entry and is not in the label |
| Known faults | The makers cut by matching points of the form, and say that this is not without error. For another collection of theirs they found more wrong labels than wrong answers among errors. No figure for the Swedish part |

A blank picture with a date as its label is therefore a cutting fault, not an empty cell.

## Flags from the picture alone

`cell_layout.py`: ink against paper, printed rules by morphology, long lines by the Hough transform. Limits were set on the 120 cells; precision was then looked at on others.

| Flag | Means | Precision, new cells | Found of the 120 | Development, 1,290 | Evaluation, 744 |
|---|---|---:|---:|---:|---:|
| `blank` | No writing | 3 of 3 | 1 of 1 | 2 | 2 |
| `shifted` | Cut one column aside | 19 of 20 | 5 of 5 | 29 | 26 |
| `writing above` | A year or another row in the top | 18 of 20 | 13 of 14 | 124 | 89 |
| `crossed` | A line through the writing | 14 of 20 | 13 of 16 | 251 | 98 |
| `cut by the edge` | Signs that run out of the picture | **2 of 40, rejected** | 2 of 2 | – | – |

- Descenders reach the edge in healthy cells, so cut signs cannot be told by touching it.
- `shifted` occurs almost only in dates of death, in few volumes (55 cells in all).
- Two of 2,034 pictures are nearly alike by a difference hash; they are two neighbouring forms with different dates. No copies.
- These flags know the form of DARE. On Finnish cells only the plain measures (ink, contrast, sharpness) mean anything.

## Does it matter for reading?

![Quality](../figures/dates_quality.png)

| Swedish date right | Cells | fin | lion | ctc |
|---|---:|---|---|---|
| No flag | 543 | 82.3% [77.3, 86.6] | 75.1% [69.6, 80.0] | 59.3% [53.1, 65.1] |
| `writing above` | 89 | 79.8% [70.5, 88.9] | 79.8% | 64.0% |
| `crossed` | 98 | 69.4% [54.5, 80.3] | 68.4% | 48.0% |
| `shifted` | 26 | 7.7% [0, 42.9] | 3.8% | 3.8% |
| `blank` | 2 | 0 | 0 | 0 |

Strokes through an entry cost about 13 points; a year above costs nothing once the top quarter is cut away.

## Causes

Several may hold for one answer. *By program* covers all wrong answers of `fin`, *by eye* those among the 120.

| Cause | By program, of 164 | By eye, of 25 |
|---|---:|---:|
| Signs read wrongly | 135 | 17 |
| Part of the date not in the picture | 28 | 8 |
| Label differs from the page | – | 4 |
| Not sure by eye / not legible | – | 2 / 1 |
| Right signs, not understood | 1 | 0 |
| Signs from elsewhere in the picture | 1 | 0 |
| Reading order | 0 | 0 |

**The rest is recognition.** Normalising rules can only win what is one or two letters away from a month.

## Finnish cells

60 cells of folds 2 and 3, read blind in the same way: 50 as annotated. One differs plainly (`22/7` on the page, `15/7` in the annotation); in the other nine a stacked or blurred digit can be taken two ways, and two of them have a `?` in the annotation. **No cell lacks part of its date**, so the lower score on Finnish cells is no matter of cutting. The Finnish text is transcribed as written, with century and ditto mark.

## Limits

One reader by eye, not an expert, who also wrote the program and had seen 72 other evaluation cells before. The 120 cells give wide intervals: 6.7% [3, 13] without the whole date, 3.7% [1, 9] with another label (exact binomial). Whether a label is *wrong* can only be settled on the whole page, which is not open.

Local gallery with cell, input, label, raw and normalised answer, cause, confidence and measures: `python -m htr_tables.experiments.date_quality gallery`.
