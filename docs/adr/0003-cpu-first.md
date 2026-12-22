# ADR 0003: CPU first

- **Status:** Accepted, 2026-12-22
- **Context:** Most open questions concern geometry and retrieval. The images may not be uploaded, and whether cloud processing is allowed is unknown.
- **Decision:** Build and evaluate M0 to M3 on a CPU. GPU runs, pretrained weights and M4 need separate approval.
- **Alternatives considered:** Train a detector first. Use learnt embeddings from the start.
- **Evidence:** Exploratory feature extraction took about 0.12 s per page and core. The closest active-learning study used about 5,760 GPU-hours ([arXiv 2607.00747](https://arxiv.org/abs/2607.00747)).
- **Consequences:** Anyone can reproduce the work on a laptop. Results cannot be compared directly with trained detectors.
- **Limitations:** Ruling-based methods cannot handle tables without lines. A trained detector may beat all of M0 to M3.
