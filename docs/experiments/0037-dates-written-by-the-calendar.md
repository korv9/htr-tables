# Experiment 0037: a reader that may only write dates

**Label:** `exploratory`, rules frozen first in [extension 1.5.10.2](extension-1.5.10.2.md) (SHA-256 `3ff8e7cb…7b27`). Sprint 1.5.10.2, 2026-12-24. Numbers: `benchmark/dates-layout-v1.json`. The evaluation cells had been read before in other ways, so they are not fresh.

## Short answer

**Yes, knowledge of the form helps, without any training, but in the writing and not in the cutting.** If `fin` may only write real dates in the order of the printed columns, it gets 86.0% of the Swedish dates right instead of 78.0%, and 64.3% of the Finnish ones instead of 57.5%. Cutting the fields apart, painting over printed rules and cutting closer to the ink did not help.

![Results](../figures/dates_layout.png)

![Examples](../figures/dates_layout_examples.png)

## How it works

At every step the network gives a score to each next piece of text. A tree of all allowed texts, made from the calendar and the order of the columns, takes away the pieces that cannot become a date. The four best beginnings are followed. No label, register or list of known people is used. The tree holds 3,567 texts for a date of death, 91,500 for a date of birth and 184,464 for a Finnish date, years 1780 to 1929.

## Against the frozen rules

| Rule | Points [95%] | Mended / broken | Verdict |
|---|---|---:|---|
| 1. Guiding helps, Swedish, `fin` | +8.1 [5.8, 10.6] | 60 / 0 | **Holds** |
| 1. Swedish, `lion` | +11.8 [9.3, 14.5] | 88 / 0 | **Holds** |
| 1. Finnish, `fin` | +6.8 [4.4, 8.9] | 74 / 8 | **Holds** |
| 2. The guide and not the wider search | +8.2 [5.9, 10.8] | 61 / 0 | **Holds** |
| 3. The form need not be known | −1.1 [−1.9, −0.4] | 0 / 8 | **Holds**, barely |
| 4. Vote of three guided readers | +0.8 [−0.7, 2.4] | 18 / 12 | **Fails**, `fin` alone stays |

That nothing broke among 744 Swedish cells looked too good and was checked. A right answer is nearly always a date already, so the guide has no reason to change it. On development cells one of 355 broke, and three of 457 Finnish ones. No label is sent with the pictures.

## Harm and review

| `fin`, Swedish cells | As published | Guided |
|---|---:|---:|
| Wrong | 164 | 104 |
| Of these, looks like a real date | 94 (57%) | 90 (87%) |
| AUROC of confidence | 0.770 | 0.795 |

- On Finnish cells all 344 wrong answers look like dates (before: 191 of 410), and the AUROC rises from 0.764 to 0.808.
- **It invents dates.** Both blank pictures got `11 2/2`, with confidence 0.43 and 0.46. Of the 28 blank or shifted cells 16 got a whole date. Such pictures must be sorted out first ([0036](0036-quality-of-date-cells.md)).

## Development

Dates right, 355 Swedish and 457 Finnish cells.

| Way | `fin` | `lion` | `tab` |
|---|---:|---:|---:|
| As in 1.5.10: lower three quarters | 71.8% | 68.7% | 58.0% |
| Printed rules painted over | 68.7% | 67.3% | 54.4% |
| Close to the ink | 71.3% | 65.4% | 58.9% |
| Close to the ink, no rules | 68.5% | 61.7% | 54.6% |
| Fields read apart, joined in order | 65.9% | 54.4% | 59.7% |
| **Guided** | **82.3%** | **79.4%** | **74.4%** |
| Guided, no rules | 81.4% | 77.5% | 73.0% |
| Guided, close to the ink, no rules | 79.7% | 74.6% | 69.3% |
| Wider search only | 72.7% | – | – |
| Guided, form not known | 82.0% | – | – |
| Finnish, as in 1.5.7 / guided | 56.5 / **64.3%** | 35.2 / **54.5%** | 53.6 / **63.0%** |

Dates of death gain most (78.2 to 97.0% with `fin`): month words are few. Dates of birth go from 66.3 to 69.5%, since nearly every wrong digit gives another real date.

## What was asked in the programme

| Step | Effect |
|---|---|
| Identify the layout | From the text alone, guided with all orders allowed: 718 of 744 right |
| Divide into fields, order of reading | Harmful. The reader needs the whole line, and the order was never wrong |
| Normalise months, better parser | +2.7 points [1.6, 3.8] alone, part of what the guide gives |
| Check against the calendar | The guide: +8.1 |
| Remove background and rules | Harmful, probably because the readers know printed rules from training |
| Direct from picture to date (E) | Not tried. DARE's makers did it with a million cells; there are no such labels for Swedish ledgers |

`date_norm.record` keeps raw text, parts, order and source of the year apart. The date is written as EDTF: `46 31/3` becomes `XX46-03-31`, never 1846.

## Deviations and limits

- `ctc` was left out after 41 of 45 development jobs: it ran out of memory beside the others, cannot be guided in this way, and is the weakest.
- A cancelled run stays booked in full, so $2 for all runs on dates was nearly used up. Finnish evaluation cells were therefore read guided by `fin` only, 964 instead of 4,016, and `tab` was not read as published there.
- One register form in Sweden. Ditto marks occur in development cells only.
- Constrained decoding is [well known](https://arxiv.org/abs/2010.00904); only its use here is ours.
