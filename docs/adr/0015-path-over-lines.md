# ADR 0015: Choose lines as the best path, and keep M3 as the main method

- **Status:** Accepted, 2026-12-23, pending review by the owner.
- **Context:** M3 copies a whole answer. Two answers together hold the true lines of 73% of the printed pages, against 48% right with M3. Lines must keep their order, and a column is a pair of neighbours, not a property of one line.
- **Decision:** M4c scores candidate lines and columns by visible ruling and by votes of the references, and finds the best path exactly with dynamic programming. The number of tables comes from a whole answer. It is kept as a finished experiment. M3 stays the main method for whole structures, since M4c missed its gate.
- **Alternatives considered:** Union with deduplication (M4a) and one threshold per line (M4b): both lose over 11 points of whole printed pages. Integer programming: the same answer here, with a solver as dependency. Tuning M4c until it passes: rejected, the folds have been used often enough. Learned weights: not approved yet.
- **Evidence:** [0014](../experiments/0014-m4-fusion.md), [0015](../experiments/0015-line-errors.md).
- **Consequences:** Any source of line evidence, a neural one too, can replace the ruling array without other changes. Results can be compared line by line.
- **Limitations:** Weights are set by hand. Heights of tables and their number are inherited. Better lines did not give more whole pages.
