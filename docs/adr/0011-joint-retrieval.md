# ADR 0011: Find the reference and its placement together, on the whole opening

- **Status:** Accepted, 2026-12-23; reviewed by the owner and committed with Sprint 1.3
- **Context:** A copied layout lost 0.30 F1 when it had to trust an automatic outline, mostly because outer sides were a margin too wide or the number of tables was wrong. The owner approved making retrieval independent of the outline.
- **Decision:** M1 describes an opening by its candidate rulings after slant is removed. Stage 1 compares every reference at every allowed scale and shift. Stage 2 matches boundaries to rulings one to one, in order, and fits a scale and shift per table, for the 30 best references with one table and the 30 best with two. The number of tables follows from the winner. Search is exact, in memory.
- **Alternatives considered:** Fixed descriptions of a page (find the right form first in at most 67%, against 87%). Stage 1 alone (0.059 lower F1). Dynamic time warping, RANSAC, geometric hashing, association graphs, two-dimensional registration, vector database: see [methods](../research/retrieval-methods.md).
- **Evidence:** [Experiment 0004](../experiments/0004-m1.md), [0005](../experiments/0005-m1-limits.md) and [0006](../experiments/0006-complementarity.md).
- **Consequences:** The loss from an unknown outline falls to 0.042. M1 must not be used alone on hand-drawn pages, so M0+ remains the fallback. The retrieval score is the main candidate signal for M3; it is not a probability.
- **Limitations:** Straight, near-vertical rulings, one or two tables, layouts that occur among the references. M1 always answers when it finds three rulings, so refusing is left to M3.
