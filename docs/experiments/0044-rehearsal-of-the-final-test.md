# Experiment 0044: rehearsal of the final test

**Label:** `validation`, on the 188 development pages, by [protocol v2](protocol-v2.md) (`PROPOSED`; SHA-256 at the run `c24a48c9…`). Sprint 1.6, 2026-12-24. Numbers: `benchmark/v2/results-dev.json`. **The sealed test pages were not touched.**

## Short answer

**The command works, and the final method holds on pages that none of its networks learned from:** 57% of the pages are whole, against 32% for M3 and 17% for M0+.

![Whole pages](../figures/final_rehearsal.png)

## Results

| | F1, printed / hand-drawn | Whole pages, printed / hand-drawn |
|---|---|---|
| M0+ | 0.861 / 0.789 | 23% / 12% |
| M2-5 | 0.868 / 0.622 | 52% / 0% |
| M3 | 0.894 / 0.787 | 54% / 12% |
| M6b-P2, mean of five | 0.916 / 0.928 | 68% / 45% |
| **M6b-P4, mean of five** | **0.920 / 0.937** | **68% / 46%** |

| M6b-P4 minus M3 | F1 | Whole pages, points |
|---|---|---|
| All 188 pages | +0.088 [0.063, 0.114] | **+24.5** [16.8, 31.7] |
| Printed, 93 | +0.025 [0.001, 0.051] | +14.0 [2.3, 25.5] |
| Hand-drawn, 95 | +0.150 [0.111, 0.194] | +34.7 [24.7, 44.8] |
| Volumes without training pages, by name only, 90 | +0.092 [0.062, 0.125] | +31.1 [21.5, 40.6] |

- On this split rules 1 and 2 of the protocol would hold. **That is not the test:** these pages have judged earlier methods, though never this one.
- P4 and P2 are level here, +0.5 points [0.0, 1.8]. References add next to nothing, so P2 is an equally good and simpler choice.
- M3 beats M0+ on printed pages by 0.034 in F1 [0.011, 0.064], as protocol v1 expected.

## Is the command sound?

| Check | Result |
|---|---|
| M0, M0+, M1, M2, M2-5 and M3 against the answers stored when they were first scored | Same tables on 188 of 188 pages, all six |
| Predictions hashed before the annotations of the split are read | Yes, by the order of the code |
| Weights compared with the frozen hashes before the run | Yes |
| `run test` without an approval | Refused; tested |
| Time, on a laptop shared with other work | 30 minutes |

## Deviations

- After the run, two parts of the report were added or mended; no prediction changed. The pages without training volumes had been promised by the protocol and were missing. The control *random reference* used one seed, where protocol v1 asks for the mean of five.
- Eight pages, two right and two wrong of each material, first by hash, were looked at beside the truth and M3 (`final pictures`, local only). The errors seen there are missing and extra lines on faint, hand-drawn pages and at the sides of tables.
