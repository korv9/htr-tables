# Protocol v2: the final test of columns

**Status: PROPOSED, 2026-12-24. Waits for the owner.** Written before the rehearsal on development pages. The sealed test pages have not been seen, read or evaluated. [Protocol v1](protocol-v1.md) stays as it is, and its own comparison is made and reported in the same run. This version adds the method that was developed after v1.

## What is tested

| | |
|---|---|
| Main method | **M6b-P4, mean of five.** The maps of the five networks from the training folds are averaged; lines and division into tables as below |
| Compared with | M3 (main method of v1) and M0+ (its baseline) |
| Beside them | M0, M1, M2, M2-5, both controls of v1, and M6b-P2, which needs no references |
| Pages | The 192 sealed test pages: 96 printed, 96 hand-drawn, 125 source groups |
| Input | The picture and an index of the 1,252 training pages. A page of the same source group is never used as a reference |
| Scores | As [frozen for v1](../evaluation.md): F1 of column boundaries at 2%, and whole pages: every table and every column right |

**No choice is left open.** Price 0.3 and sides 4 for lines, 4 and 0.5 for P2: each the most common choice of the five folds. The regression of P4 is fitted once on the inner folds of all five networks. Everything stands with hashes in `benchmark/v2/system.json`.

**What is new and unproven:** no network was trained on all training pages, since that needs approval and money. Averaging five networks could not be judged by cross-validation, because each page has been seen by three or four of them. The development pages were seen by none and serve as the rehearsal.

**Leakage.** 118 of the 192 test pages come from volumes, or second scans of volumes, that also have training pages. References from the same source group are barred, but the networks have learned from such pages. The 74 pages without any training volume are therefore reported apart, and only they speak for unseen volumes.

## Success

| | Question | Rule |
|---|---|---|
| 1, primary | Does the main method give more whole pages than M3, all 192 pages together? | Interval of 95% over source groups above 0 |
| 2 | Is its F1 higher than that of M3? | The same |
| 3 | Do both hold for printed and for hand-drawn pages apart? | Reported with intervals, no verdict: 96 pages each |
| 4 | Protocol v1: M3 against M0+ on printed pages | By the rules of v1, unchanged |

Rule 2 is read only if rule 1 holds. The result is reported whatever it is.

## Not in this test

Rows, cells and text. Reading test cells would need the weights of a reader here or test pictures in the cloud, which is not allowed. Results about dates stay exploratory. Swedish registers: the [Swedish protocol](swedish-validation-protocol-v1.md).

## How the seal is broken

1. The owner reads this protocol and the rehearsal, and writes `benchmark/v2/approval.json` with the SHA-256 of this file. **No agent writes it.**
2. `uv run python -m htr_tables.experiments.final run test`, once. The command refuses without the approval, with another protocol, with other weights, or a second time.
3. All predictions are made from pictures and their hashes stored before any test annotation is opened.
4. The opening is logged in the [experiment index](README.md#openings-of-the-test-split). Nothing is changed and run again.
