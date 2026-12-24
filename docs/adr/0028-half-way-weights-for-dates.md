# ADR 0028: Half-way weights for columns of dates

- **Status:** Proposed; preliminary by decision of the owner, 2026-12-24, until interpolated weights have been judged on the 31 unread volumes of DARE.
- **Context:** [ADR 0026](0026-fine-tune-the-finnish-reader.md) proposed to train `fin` on dates. Trained, it reads Finnish dates better and forgets Swedish ones and running text ([0039](../experiments/0039-learning-from-finnish-dates.md)).
- **Decision:** Columns of dates are read by the mean of the published weights and those trained on Finnish dates, always with the guide of [ADR 0027](0027-guided-reading-of-dates.md). All other text stays with the published reader.
- **Alternatives considered:** The trained weights: rejected, −12.4 points on Swedish dates. The published reader with the guide: simplest, needs no weights of our own, 6 points worse on Finnish dates; it stays the fallback and what others can use. A router between readers by country: not needed. LoRA or old lines mixed into the training: not tried.
- **Evidence:** Finnish dates +6.2 [4.2, 8.7], Swedish +1.7 [0.4, 3.3], letter errors in text +0.5 [0.1, 1.0] points ([0040](../experiments/0040-what-the-reader-forgets.md)).
- **Consequences:** Weights of 1.1 GB in the private volume, never published. Two readers instead of one if text is read too.
- **Limitations:** One seed, one share, cells that had been used for judging once. To be confirmed on the unread volumes of DARE before any claim.
