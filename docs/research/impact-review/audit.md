# What the Material Can Answer

State of 2026-12-24. Everything was read from the main working copy and nothing was written there. Built by `python -m htr_tables.experiments.impact_data bench`; the resulting file stays on this computer.

## By dataset

| | Finnish registers | DARE dates | Ledger 07393 | SwedPop | Pielavesi | SHIBR | ARDIS | RA out of domain |
|---|---|---|---|---|---|---|---|---|
| Image | yes, restricted | yes, CC BY 4.0 | yes, restricted | no | not used | yes | yes, restricted | yes |
| Human transcription | dates | labels of the makers | **no** | no | – | text | years | lines |
| Predictions of three readers | 4,063 evaluation, 467 development | 1,099 cells | dates of birth | – | – | – | some | – |
| Likeliest texts with chances | made here, sample | made here, all | no | – | – | – | no | no |
| Confidence | mean and least sure letter | same | same | – | – | – | – | – |
| Geometry | full, with truth | ready-cut | no truth | – | – | – | – | – |
| Row, column, person | yes | no | row | yes | – | – | – | – |
| Register value | no | no | through SwedPop, never as truth | yes | – | – | – | – |
| Group | parish | volume | one volume | – | – | volume | – | – |
| **Used here** | **yes** | **yes** | no: nothing to score against | no | no | no | no | no |

Predictions are out-of-fold: the line network of each Finnish page (M6b) never saw its parish, and the readers were not trained by us. The published Finnish reader may have seen pages of the same archive; that cannot be excluded.

## Kinds of truth, kept apart

| Kind | Here |
|---|---|
| Checked by a person | Finnish transcription and tables of the annotators. Not checked again by us |
| Label of the dataset | DARE. [One cell in ten](../../sprints/tables/1.5.10.1-quality-of-date-cells.md) cannot give its label (Sprint 1.5.10.1) |
| Harmonised register value | SwedPop, **not used** |
| Weak label | none |
| Prediction | readers, tables, trust |
| Invented error | none in the main results. Checkers that err are calculated |

## What was left out

| | Finnish | DARE |
|---|---|---|
| Evaluation records | 4,063 | 744 |
| Kept | 3,868 | 743 |
| Why | `?` in the annotation, or no year (birth) or month (move) | a ditto mark for the month |

## Which questions can be answered

| Question | Answerable? |
|---|---|
| Wrong year or month, wrong row or column | Yes |
| Order of checking, budgets, effect on counts and means of these records | Yes |
| Columns of a whole page put right | Yes, with cells that were really cut and read again |
| Wrong occupation or birthplace | Not with our material. For occupations the parallel programme used strikes coded by researchers: [results](results.md#occupations) |
| Records that the chain invents | No: only cells linked to an annotated record were read |
| Rows put right by a person | Not measured |
| Time | No: never measured |
| Swedish registers with layout | **No truth exists** for 07393. The Swedish evidence is about ready-cut cells |
| The populations themselves | No |

**New results of the parallel programme** are read through the same function (`impact_data.bench`) once they are stored in the same format. None was used: its Sprints 1.5.17 to 1.5.22 were running.
