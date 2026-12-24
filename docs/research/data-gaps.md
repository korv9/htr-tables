# Data Gaps

What is missing, how we know, and what it would take. *Observed* rests on something counted or seen here; *read* on a public source; *assumed* on neither. How hard something is to get is a judgement.

## Overview

| | Gap | Evidence | Priority |
|---|---|---|---|
| 1 | No verified transcription of any Swedish cell | Observed: none exists | **1** |
| 2 | No truth by people for Swedish table structure | Observed: agent annotations only | **1** |
| 3 | One Swedish volume, all of it seen | Observed | **1** |
| 4 | Column meanings are not annotated | Observed: no field in the Finnish release | 2 |
| 5 | Years before 1891, and the 1880s, are missing in ARDIS | Observed: third digit is never 8 | 2 |
| 6 | Resolution of the ledger | Observed: 100 per inch | 2 |
| 7 | Names, places and occupations hardly transcribed | Observed: training cells are dates only | 2 |
| 8 | Two annotators on the same page | Observed: only in the sealed part | 2 |
| 9 | Harmonised values are not what is written | Read: SwedPop's own description | 2 |
| 10 | Ditto marks, braces, strokes and second persons have no labels | Observed: rule-based flags, unchecked | 3 |
| 11 | Hand-drawn layouts are rare and vary | Observed: whole pages 40% against 62% | 3 |
| 12 | A few source groups dominate | Observed: ten hold a third of the cells | 3 |
| 13 | Writers are unknown | Observed: no field, in any dataset | 3 |
| 14 | What published readers were trained on | Read: model cards do not list pages | 3 |

## Each gap

| | In practice | For the science | Mitigation now | Data that would help | Worth | Hard to get |
|---|---|---|---|---|---|---|
| 1 | No error rate for Swedish handwriting in ledgers | RQ4 cannot be answered | Report outputs without accuracy; 60 strips read by a language model as a weak check | 300 to 500 cells, read blind by two people. **The page for it exists** ([0041](../experiments/0041-the-chain-on-a-swedish-ledger.md#part-d-for-people)) | High | Low: scans are open, needs a reader of the script |
| 2 | No cell score on the ledger | RQ4 cannot be answered | Agent references for finding faults only | 4 folios annotated by hand, one twice | High | Low: about a day, not measured |
| 3 | Everything shown is development | No claim about Swedish registers | Say so | At least five unseen volumes, reserved before anyone looks | High | Medium: the city archive sells copies at 300 per inch; price of whole volumes and licence not stated |
| 4 | Values without a field name | RQ8 is measured by column number only | Profile for one form | Headings of the 37 known forms, once each | Medium | Low |
| 5 | Networks from ARDIS answer 19xx | Years outside coverage score 0% | Do not use them on older books | Years 1700 to 1890 with labels. DIDA (1800 to 1940) is a lead, terms unread | Medium | Medium |
| 6 | Digits 10 to 15 pixels high | Cannot tell a poor reader from a poor scan | Use the JPEG as it is | The same folios at 300 per inch | Medium | Medium, see 3 |
| 7 | Results hold for dates only | RQ2 is narrow | Say *dates* in every claim | Transcribed names and places from many parishes | High | High |
| 8 | Unknown how much of our error is choice | No ceiling for any score | Tolerances in the metrics | 20 training pages annotated again | High | Low: some hours |
| 9 | Disagreement may be the register's | Agreement is not accuracy | Five kinds of value [kept apart](../register-linkage.md) | Written text beside harmonised value, for a sample | High | Medium: needs 1 |
| 10 | Wrong persons and empty values | Not counted in any score | Flags for review | Labels on the pages of 2 | Medium | Low, together with 2 |
| 11 | Hand-drawn pages need review | Wide intervals | Separate rows in every table | More volumes from before 1850 | Medium | Medium |
| 12 | Averages follow a few parishes | Fewer effective groups: 54 of 149 | Bootstrap over groups; averages by group | Cells spread over parishes | Medium | Medium |
| 13 | Cannot test on unseen hands | "New writer" is not a claim we can make | Groups by parish | Mark changes of hand on a page | Low | Medium |
| 14 | A pretrained reader may know the page | Possible overlap in RQ2 | Stated on every card | Lists of pages from the makers | Medium | Unknown: needs a question to them |

## Openings for archives

**Our ideas from public material. Not needs that Riksarkivet, Stockholms stadsarkiv or SwedPop have confirmed.**

1. **Cells with a place.** Public Swedish training sets are lines of running text. We found no public Swedish set of whole tables with the text of their cells. Nearest comes [DARE](../datasets/acquisitions.md#dare-dates-in-swedish-tables), found on 2026-12-24: over a million labelled cells for dates from Swedish tables of 1918 to 1920, without the pages. The search was not exhaustive.
2. **A few pages twice.** Two annotators on a small share of pages would give every table method a ceiling to be judged against.
3. **What is written, beside what is registered.** Registers were often made from the same pages that are now scanned. Keeping page, row and written text with the harmonised value would make errors on both sides visible.
4. **Forms once, volumes many times.** One description of a printed form, with headings and columns, serves every book that uses it. For Finnish records, 37 forms cover most printed pages.
5. **Coverage before quantity.** Digits that never occur in a place are never read there. Counting this before annotation costs nothing.
6. **Places where a page is hard:** strokes, second persons, ditto marks. A label for them costs little while someone is already reading the page. Its worth is untested.

What such data would *save* has not been measured, and no saving is claimed.
