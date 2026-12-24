# Exploratory Extension 1.5.12

**Status:** written on 2026-12-24, after the arm `decoder` of [1.5.11](extension-1.5.11.md) was scored on dates and before any trained reader had read running text or any half-way weights had read anything. Hash: [0040](0040-what-the-reader-forgets.md).

**Question:** what does a reader lose on other writing by learning from Finnish dates, and can one reader serve both, or must the kind of field decide which reader is used?

Known beforehand: `decoder` gains 5.5 points on Finnish dates and loses 12.4 on Swedish ones, both with the guide.

## Part A: running text

On this computer, since two of the three sources may not leave it and the third has no list approved for the cloud. Lines are drawn by a hash of their name, equally per volume, before reading.

| Source | Lines | Note |
|---|---|---|
| Riksarkivet, lines outside the makers' domain | 40 of volume A0002409 (1887 to 1892), 5 of each of the other 18 volumes | Years nearest the registers weigh most |
| Finnish Court Records | 50 from 20 pages, 1850s to 1870s | `fin` may have seen them |
| Älvsborgs lösen | 20 | Described only: the volume of a line is not stated |

Readers: `published`; the trained arm with most Finnish dates right under the guide; its half-way weights (part B). All read freely, as published. Scores: letter error rate (sum of edits by sum of letters), per line and per source, word error rate, digits read wrong, confidence.

## Part B: half-way weights

The mean of published and trained weights, share **0.5**, for each arm. No training and no search for a share. Averaging with the starting point is known to keep more of what a model knew ([Wortsman 2022](https://arxiv.org/abs/2109.01903)). Read on the cells that judged 1.5.11, which are therefore no longer untouched for this comparison.

## Rules

1. **Forgets:** letter error rate on the first two sources together rises and the interval of the rise, over whole volumes or courts, lies above 0.
2. **One reader for all:** half-way weights replace `published` only if, with the guide, the gain on Finnish dates has an interval above 0, the change on Swedish dates an interval above −2 points, and the letter error rate on text rises by less than 1 point.
3. **By kind of field:** if rule 2 fails and a trained arm met the gain rule of 1.5.11, that arm is an option for Finnish date columns only, chosen by source and column, never by looking at answers. It is not a result for Swedish registers.
4. Otherwise `published` with the guide stays for everything.

Intervals: 10,000 draws of whole volumes, courts or source groups. The sample of text is small; it can show a large loss, not rule out a small one.

**Limit:** part B is booked under the $2 of 1.5.11, since it uses the same weights and cells.
