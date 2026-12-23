# ADR 0010: Baselines from rulings, with the oracle in a module of its own

- **Status:** Accepted, 2026-12-23; pending the owner's review of Sprint 1.2
- **Context:** Retrieval must be compared with a strong method that uses no references, and both need table outlines from the raw image.
- **Decision:** M0 and M0+ share `rulings.py`, which turns an image into masks and 32 bands of evidence. M0+ finds lines first and takes the outline from them. `predict(path, page_id, params)` is the whole automatic path; `rulings` and `baselines` may import only `contracts` from this package. True outlines are handed out only by `oracle_study.py`, which nothing imports. `opencv-python-headless` becomes a dependency.
- **Alternatives considered:** Hough, LSD, chains and hidden Markov models (more code or randomness for the same evidence). A switch between printed and hand-drawn pages (needs the material type, which a method may not receive). The tool taulu (needs an annotated header per form). See [methods considered](../research/localisation-methods.md).
- **Evidence:** [Experiment 0002](../experiments/0002-m0-plus.md) and [experiment 0003](../experiments/0003-outline-study.md).
- **Consequences:** M0+ is the baseline M3 must beat: F1 0.825 on printed training pages. Its outline is not good enough for a method that trusts it, so retrieval must tolerate outer sides up to a page margin too wide.
- **Limitations:** Straight, near-vertical rulings and at most two tables per page.
