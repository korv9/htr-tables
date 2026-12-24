# 0047: Occupations to codes, when the reader makes mistakes

**Label:** `exploratory`, rules frozen first in [extension 1.5.19](extension-1.5.19.md) (SHA-256 `8dc1f5375f35c1b05441d25bba284ba94668c9ff296b62f750e2ba3450b11d39`). Numbers: `benchmark/occupations-v1.json`. Sprint 1.5.19. On this computer, no cloud cost.

**In short:** [OccCANINE](../models/cards/occ-canine.md) hardly notices the errors of a good reader. One letter in ten wrong costs 3 points of the HISCO codes; one in five costs 16. A list of known titles helps only if the right title is on it, and harms a great deal if not.

![Codes and errors](../figures/occupations.png)

## Part 1: codes given by people, simulated errors

1,432 strikes in Sweden, 1859 to 1902, 307 different titles. OccCANINE's makers kept them out of its training. Shares of strikes, first code only.

| Letters wrong (simulated, as `fin` errs) | 5 digits | 3 digits | 1 digit | Lost, 5 digits |
|---|---|---|---|---|
| None: correct text | 79.7 [70.1, 86.9] | 86.0 | 91.8 | – |
| 2.5% | 77.2 | – | 90.5 | 2.5 [0.5, 5.6] |
| 5% | 78.2 | – | 89.8 | 1.5 [0.5, 2.7] |
| 10% | 76.4 | – | 88.5 | 3.3 [1.9, 5.1] |
| 20% | 64.0 | – | 76.4 | 15.7 [9.4, 22.2] |
| 30% | 52.4 | – | 63.8 | 27.3 [20.8, 34.0] |

Random letters give the same curve within the intervals. The makers' slower decoder gives 79.8% on correct text.

| Rule | Outcome |
|---|---|
| 1. Usable on correct text: at least 80% | **Not met,** 79.7%, with an interval that covers both sides |
| 2. Robust: under 5 points lost at 5% | **Met,** 1.5 |
| 3. Lists help, also without the true title | **Not met.** With it +1.7 [−0.9, 4.0], without it **−26.2** [−35.0, −17.3] |

**Why 79.7 and not the 89.6 of the article?** We did not find out. We ask that the first code be the same in all five digits; how the article counts when several codes are given was not examined. A sixth of our misses is one title: `stenhuggare`, 50 strikes, 82000 by the researchers and 82020 by the model, both stone cutters. Of the others many are neighbours as well (`skoarb`, `järnarbetare`), some are real mistakes. The title says too little to decide which code is right.

## Part 2: real readings

302 occupations of 69 kinds in 300 lines of Swedish court and government records from 39 volumes and courts, read by `fin`. No code by people exists; what is counted is how often the text as read gets the same code as the correct text.

| | Same code |
|---|---|
| As read (1.3% of the letters wrong, 95.7% of the titles without error) | **98.3%** [96.6, 99.7] |
| Mended with a list | 98.7% |
| Simulated errors of the same size | 98.6% |

**Rule 4: met,** real errors do no more harm than simulated ones (−0.2 [−2.0, 1.2]). But only 13 titles were read wrong, so this is thin. Of the 13, five changed their code, and all five had become another word: `rector` read as *actor*, `kyrkvärden` as *kyrkoherden*, `löjtnanten` cut to *löj*.

**That is the kind of error to fear:** not the garbled word (*lobdndfae* still comes out as a bookbinder), but the clean, wrong one. No confidence of the coder tells them apart.

## What it means

- Text errors of `fin` in occupations are 7% of the letters in Pielavesi's tables and 1% in these lines. At that level the coder, not the reader, sets the limit.
- In the ward ledger about half of the occupations are read right to the letter ([0048](0048-names-in-the-ward-ledger.md)). Most of the others are a few letters off, which this model can often bear; how often there is not measured.
- Mend with a list only in columns known to be closed ([0046](0046-names-occupations-places.md)). In front of OccCANINE it is not worth the risk.

## Limits

Strikers were workers: no farmers, maids or officials. Many of the titles also occur in the other sources the model learned from, so it is the source that is new, not the words. SwedPop, on which the model was trained, was neither used nor could it be. `fin` may have seen lines like those of part 2. Finnish is not a language of the model, so the occupations of 0046 could not be coded. Twelve of the 300 lines met the reader's limit of 32 tokens and lack their end.
