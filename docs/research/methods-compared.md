# Methods Compared

Ours and earlier research in one place, 2026-12-24. **Numbers in different rows are never to be ranked** unless they share a test; the column "Same test?" says so. Shares in per cent. Sources for others: [six earlier works](earlier-text-research.md).

## Reading

| Method | Needs | Test | Result | Same test? |
|---|---|---|---|---|
| `fin`, published | Nothing | Swedish dates, DARE, 41 volumes | 78.0 whole dates | A |
| `fin` with calendar guide (ours) | Order of the date in the form | as above | **86.0** | A |
| `fin`, decoder half-way (ours, after WiSE-FT), guided | 3,927 Finnish dates | as above | **87.8** | A |
| `fin`, a quarter of all weights trained, guided | 3,927 Finnish dates | as above | 86.4 | A |
| `fin`, all weights trained, guided | 3,927 Finnish dates | as above | 58.1 | A |
| `fin`, published | Nothing | Swedish dates, DARE, **31 volumes read once** | 78.0 | A2 |
| `fin` with guide | Order of the date | as above | 86.8 | A2 |
| `fin`, decoder half-way, guided | 3,927 Finnish dates | as above | 87.0 | A2 |
| `fin`, a quarter of all weights trained, guided | 3,927 Finnish dates | as above | **88.2** | A2 |
| DARE's own network | About 600,000 Swedish dates | Its makers' split, pages shared with training | 94.5 to 94.7 | **No** |
| `fin`, published | Nothing | Finnish dates, unseen source groups | 58.4 | B |
| `fin` with guide | as above | as above | 66.0 | B |
| `fin`, decoder half-way, guided | 3,927 Finnish dates | as above | 72.2 | B |
| `fin`, a quarter of all weights trained, guided | 3,927 Finnish dates | as above | 78.4 | B |
| `fin`, half of all weights trained, guided | 3,927 Finnish dates | as above | **82.0** | B |
| `fin`, all weights trained, guided | 3,927 Finnish dates | as above | 80.2 | B |
| `fin` | Nothing | Words in Finnish cells, 38 volumes | **11.1** letters wrong | C |
| `lion` (Riksarkivet) | Nothing | as above | 13.9 | C |
| `tab` (Kansallisarkisto, for table cells) | Nothing | as above | 14.4 | C |
| `tab` | – | Its makers' validation part, 1930s | 10.7 | **No** |
| Census pipeline of Lausanne | 34,913 segments of the same city | Same city | 3.4 after mending | **No** |

## After reading

| Method | Task | Result | Beside |
|---|---|---|---|
| List of known words, careful (known idea, our test) | Closed columns, one parish | +12 to +24 points of whole cells | Names: +0.1 |
| OccCANINE | Swedish strikes to HISCO, correct text | 79.7 at five digits (its makers: 89.6, counted their way) | 76.4 with one letter in ten wrong, simulated |
| Search by letter edits in readings (known idea, our test) | The same word in a column | 95 to 99 mAP | Pictures, encoder of `fin`: 69 to 97 |
| PHOCNet | Washington's letters / IAM, by picture | 96.7 / 72.5 mAP | Another test |
| Second reader as alarm (known idea, our test) | Wrong Swedish dates in the first 10% checked | 55 of them found | Chance: 10 |

## Structure

| Method | Test | Whole pages, printed / hand-drawn |
|---|---|---|
| M3, borrowed columns | 1,252 Finnish pages, unseen volumes, five folds | 48 / 11 |
| **M6b-P4** (ours: network for lines, then whole hypotheses) | as above | **62 / 40** |
| [Vesalainen 2025](https://doi.org/10.5334/johd.345), form known | 192 test pages of the same release | Tables and column counts right on 100 of 192. **Another measure, and pages we have not opened** |

## What earlier research had already solved

- That averaging weights saves old skill (WiSE-FT), that dates are better read with a built-in structure (DARE), that occupations can be coded by a character model (OccCANINE), that words can be searched for without being read (PHOCNet), that whole censuses can be turned into data when one trains for them (Lausanne).
- Consensus templates and correction from a known form ([related work](related-work.md)).

## What may be ours

By what we found, which is no proof that nobody did it before:

1. **A calendar as a constraint on a published reader, without training**, measured on two countries: +8 points each, and +8.8 [7.4, 10.3] on 31 volumes nobody had read, with 160 cells mended and 4 broken ([0037](../experiments/0037-dates-written-by-the-calendar.md)). Constrained decoding as such is well known.
2. **Weights on the way for a handwriting reader**, with the whole curve, two countries, two depths of training and running text as control, and one test on volumes nobody had read, which **refuted** the expected gain of the half-way point ([0045](../experiments/0045-weights-on-the-way.md)).
3. **How reading errors reach the occupation code**, for Swedish: the curve, and the kind of error that does the harm ([0047](../experiments/0047-occupations-to-codes.md)).
4. **When a word list helps**: the share of cells whose word is already known decides ([0046](../experiments/0046-names-occupations-places.md)).

The first is the best defended: the largest gain, no training, the same in two countries, and held on untouched volumes.
