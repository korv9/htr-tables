# 0049: One reading, many cells

**Label:** `exploratory`, rules frozen first in [extension 1.5.21](extension-1.5.21.md) (SHA-256 `447554c02160b8d9aded31ae2c7545b1f9152746c313d3765b63609c74424561`). Numbers: `benchmark/spotting-v1.json`. Sprint 1.5.21.

**In short:** to find a word again, search in what the reader wrote, wrong as it is. Looking for similar pictures is worse everywhere and adds nothing. When a person reads each different occupation once, 112 of 113 other cells get the right text, against 71 by the reader alone.

![Search and spread](../figures/spotting.png)

| mAP, % | Cells / words | S: string | T: reading | E: picture, `fin` | E: picture, `lion` | E+T |
|---|---|---|---|---|---|---|
| Occupations | 241 / 17 | 98.8 | 98.5 | 97.2 | 92.9 | 98.8 |
| Villages | 770 / 60 | 97.4 | 95.9 | 89.7 | 84.1 | 95.7 |
| Parishes | 1,820 / 93 | 96.2 | 95.1 | 89.7 | 87.4 | 94.9 |
| Names | 301 / 119 | 97.6 | 95.6 | 69.3 | 45.1 | 85.1 |

Two to four cells in ten are read wrong, yet the search is right 95 times in 100: a word that is misread by one letter still lies nearer to its own kind than to anything else. Other volumes only: the same order (96 to 99.7 for T).

**Rule 1: search in the text is enough.** T beats E in all four columns by 1.3 to 26 points, and E+T never beats T.

## A person reads each word once

| | Read by a person | Judged | Get a text | Right | The reader alone |
|---|---|---|---|---|---|
| Occupations | 17 | 113 | 113 | **112** | 71 |
| Villages | 60 | 492 | 488 | **469** | 368 |
| Names that repeat | 119 | 90 | 90 | **84** | 58 |
| Parishes | 93 | 955 | 596 | 523 | **711** |

**Rule 2: useful** for occupations, villages and names that repeat; **not for parishes**, where the limit chosen on one half of the pages let 87.8% through on the other, below the 90% asked for. Parishes lie close to each other in letters, and one bad example spoils many cells.

For occupations that is a saving of six readings in seven. For names it is none: more were read than were won.

## Limits

- **Favourable by design:** only words that occur twice or more were kept, and it was the truth that said which words are the same. A real tool must also find out that a word is new. That was not tested.
- One parish, two or three volumes, few hands. The two encoders were trained to read, not to compare; a network trained for search ([PHOCNet](https://arxiv.org/abs/1604.00187)) could do better with pictures. Its 96.7 on Washington's letters is another task and stands here only as a scale.
- Our earlier pictures of dates gave the same answer: groups by look did not beat the reader ([0038](0038-groups-of-alike-cells.md)).

**What it means for work by hand:** sort the cells of a closed column by what the reader wrote, let a person settle each group, not each cell. It costs no new network.

**Cost:** about $0.10 of GPU time.
