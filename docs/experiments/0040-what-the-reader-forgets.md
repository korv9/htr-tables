# Experiment 0040: what the reader forgets, and how to keep it

**Label:** `exploratory`, rules frozen first in [extension 1.5.12](extension-1.5.12.md) (SHA-256 `79c2f336…2332ac`). Sprint 1.5.12, 2026-12-24. Numbers: `benchmark/tuning-v1.json` and `benchmark/forgetting-v1.json`.

## Short answer

*Later, 2026-12-24: on 31 volumes that nobody had read the +1.7 below was not confirmed, +0.3 [−0.5, 1.1] ([0045](0045-weights-on-the-way.md)).*

**Go half-way.** The reader trained on Finnish dates makes twice as many mistakes in running Swedish text and loses Swedish dates. The plain mean of its weights and the published ones keeps the whole gain on Finnish dates (+6.2 points), loses nothing on Swedish dates (+1.7) and nearly nothing on text (+0.5 points of letter errors). It costs no training and no annotation.

## Against the frozen rules

| | `decoder` (trained) | Half-way | Rule |
|---|---|---|---|
| Finnish dates, guided, against published | +5.5 [2.7, 8.3] | **+6.2** [4.2, 8.7] | interval above 0 |
| Swedish dates, guided | −12.4 [−15.5, −9.5] | **+1.7** [0.4, 3.3] | interval above −2 |
| Letter error rate on text, points | +7.2 [3.3, 11.1] | **+0.5** [0.1, 1.0] | less than 1 |
| Verdict | **Forgets**, rejected (rule 1) | **Can replace `published`** (rule 2) | |

Without the guide half-way still loses 7.5 points on Swedish dates [5.2, 9.6]. **Its strength holds only together with the guide.**

## Running text

180 lines of 33 volumes and courts; Älvsborgs lösen apart.

| Letter errors / word errors, % | Lines | Published | Half-way | Trained |
|---|---:|---|---|---|
| Riksarkivet, 1887 to 1892 | 40 | 7.8 / 31.0 | 7.8 / 33.6 | 17.3 / 42.0 |
| Riksarkivet, 18 other volumes, 1654 to 1899 | 90 | 8.3 / 26.9 | 9.2 / 29.5 | 17.1 / 36.5 |
| Finnish Court Records, 1850s to 1870s | 50 | 1.3 / 6.6 | 1.4 / 7.0 | 3.5 / 10.1 |
| **Together** | 180 | **6.3 / 22.4** | **6.8 / 24.4** | **13.5 / 30.7** |
| Älvsborgs lösen, described only | 20 | 17.2 / 51.8 | 20.7 / 52.5 | 44.8 / 71.2 |

The trained reader mostly fails on some lines and not on all: the median line has 4.9% errors against 3.4%. 101 digits are too few to say anything about digits in text (2, 2 and 7 wrong). `fin` may have seen the court records during its own training; 1.3% suggests it.

Half-way does forget a little by rule 1 as well: the interval of its rise lies just above 0.

## What to use

| Field | Reader |
|---|---|
| Columns of dates, any country | Half-way weights with the guide. **Proposed** ([ADR 0028](../adr/0028-half-way-weights-for-dates.md)) |
| Everything else | `published`, since it is never worse there |

This is a choice by kind of column, known from the form, and never by looking at answers. If one set of weights must do for everything, half-way is the one.

## Limits

- **The date cells had judged 1.5.11 before**, and the idea of going half-way was written down after the loss was known. The share 0.5 was fixed beforehand and is the only one tried. The 31 unread volumes of DARE are kept for a real confirmation.
- One training run, one seed. Averaging is known from image classifiers ([Wortsman 2022](https://arxiv.org/abs/2109.01903)) and is no idea of ours.
- 40 lines near the time of the registers are few. No page of Rotemansarkivet was read by these weights: they are kept in the cloud, where its scans may not go, and are larger than the free space here.

**Cost:** half-way reading $0.05 upper estimate. Text was read on this computer, 2.5 seconds a line, with the weights streamed into memory.
