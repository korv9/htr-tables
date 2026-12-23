# Experiments

One record per experiment, including negative and inconclusive ones. How to define, freeze and label them: `.claude/skills/experiment/SKILL.md`.

| Document | Status |
|---|---|
| [Protocol v1](protocol-v1.md), with [evaluation definitions](../evaluation.md) | **Frozen** in Sprint 1.1. Hashes in `benchmark/v1/freeze.json` |
| [0001: M0](0001-m0.md) | Done, `exploratory`, reproduced. F1 0.47 printed, 0.50 hand-drawn |
| [0002: M0+](0002-m0-plus.md) | Done, `exploratory`, reproduced. F1 0.83 printed, 0.79 hand-drawn; whole structure right on 9% and 11% |
| [0003: outline study](0003-outline-study.md) | Done, `oracle`, reproduced. **Gate missed:** a copied layout loses 0.30 F1 with automatic outlines, limit 0.05 |

| [0004: M1](0004-m1.md) | Done, `exploratory`. Printed: F1 0.88, structure 46%, better than M0+. Hand-drawn: F1 0.59, structure 0%, **worse than M0+** |
| [0005: limits of M1](0005-m1-limits.md) | Done, `oracle`. Cost of an unknown outline 0.04 on printed pages |
| [0006: complementarity](0006-complementarity.md) | Done, `exploratory` and `oracle`. The retrieval score tells well when M1 is better than M0+ |
| [Tuning and budgets](tuning-and-budgets.md) | Note and proposal for M3 |

Numbers are in `benchmark/results-1.2.json` and `benchmark/results-1.3.json`. `benchmark/v1/study.json` measures the metric and the intervals on altered training annotations; it says nothing about any method.

## What a label can claim

| Kind of evidence | Which results | What it supports |
|---|---|---|
| Reproduced | 0001 to 0003, from commit `8262ea1` | The numbers follow from the code and data |
| Exploratory development | 0001, 0002, 0004, 0006 | Out-of-fold estimates on data that shaped the design |
| Post-hoc diagnostics | Joint search in 0003; parts of 0005 | Ideas for the next step |
| Independent confirmation | **None yet** | Needs the sealed test split under a frozen method |

## Reproductions

| Date | Commit | Result |
|---|---|---|
| 2026-12-23 | `8262ea1` (Sprint 1.2) | Clean clone, all steps from raw images. Selection and the out-of-fold predictions of M0 and M0+ identical on all 1,252 pages. Every number in `results-1.2.json` identical except time and memory (25 values), which are higher because another job was running |

Records 0001 to 0003 are left as written. Reproduction does not make them confirmatory: the data had already shaped the methods, and the deviations below stand.

## Deviations from a frozen protocol

| Date | Protocol | Deviation, reason and effect |
|---|---|---|
| 2026-12-23 | v1, 5.3 | **M0+ got more tuning than 50 configurations.** While it was being designed, about 90 variants were scored on 251 pages of folds 0 to 2. The formal run then chose among 48 listed ones. Known at the time: the scores of that sample. Likely effect: scores on folds 0 to 2 slightly too high. They are in fact lower than on folds 3 and 4, and the development split agrees. M3 should be allowed the same exploration |
| 2026-12-23 | v1, 5.1 | Error statistics behind the design, such as how often a true boundary has a visible line, were computed on all training folds. Inspection is allowed (5.5); it is noted because folds 3 and 4 are therefore not untouched |
| 2026-12-23 | v1, 5.3 | **Informal exploration of M1:** 32 variants scored on the same 251 pages before the formal run of 30 listed configurations. The protocol does not say how to count such exploration. Folds 3 and 4 were not scored, and show a gain of the same size |
| 2026-12-23 | v1, 5.5 | The idea behind M1, joint search and whole openings, came from errors measured on all training folds in Sprint 1.2 |

## Scorings of the development split

| Date | Method | Led to a change? |
|---|---|---|
| 2026-12-23 | M0 and M0+ of Sprint 1.2, once each | No |
| 2026-12-23 | The same methods again, while reproducing from the commit. Same output, no new information | No |
| 2026-12-23 | M1 of Sprint 1.3, once, after the method was fixed | No |

## Openings of the test split

An opening is any evaluation, viewing or content summary. Integrity checks by code do not count; see the [dataset audit](../datasets/finnish-migration.md).

| Date | Protocol | Approved by |
|---|---|---|
| None: never viewed or evaluated | – | – |
