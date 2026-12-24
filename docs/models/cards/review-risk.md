# Review risk: which dates to check first

Two orders for checking, B6 and B7, on top of the readers and the cell trust.

**Evidence:** forms chosen on fold 4, scored on folds 2 and 3, exploratory. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** Doubt about the *value* and the place finds more errors that matter than the confidence of a reader.
- **Problem addressed:** Confidence is high for empty answers and for texts in the wrong place.
- **Architecture or algorithm:** B6: 1 − share of readers that give the delivered value × chance of the right place, from a logistic regression on two measures. B7: logistic regression on 13 signals or fewer.
- **Design rationale:** One rule first, then two numbers, then learning.
- **Inputs and outputs:** Answers of three readers, trust of the cell, column counts found on other pages of the volume in. One risk per record out.
- **Dataset and splits:** Finnish: 433 development and 3,868 evaluation dates. DARE: 341 and 743. No group on both sides.
- **Training procedure:** Fitted once on development records.
- **Hyperparameters:** Defaults. Eleven forms of the signals compared on development records; see [protocol](../../research/impact-review/protocol-IR-1.md).
- **Preprocessing and postprocessing:** Readings are turned into year or month; years of two digits get the latest century the volume can hold.
- **Evaluation methodology:** Share of consequential errors found at a budget, area under the risk-coverage curve.
- **Quantitative results:** Finnish at 10%: B6 and B7 25.3%, **the same as confidence with a rule for missing values**. Silent errors: B6 24.2%, B7 20.2%, confidence 19.9%.

<!-- generated: results -->
Consequential errors found, %.

| Order | All, 10% | All, 20% | Silent, 10% | Silent, 20% | Swedish, 10% | Swedish, 20% |
|---|---|---|---|---|---|---|
| Confidence | 21.9 | 37.9 | 19.9 | 32.6 | 47.6 | 59.5 |
| Confidence with the rule | 25.3 | 50.6 | 19.9 | 32.6 | 64.3 | 73.8 |
| B6 | 25.3 | 50.6 | 24.2 | 40.4 | – | – |
| B7 | 25.3 | 50.6 | 20.2 | 35.1 | 61.9 | 81.0 |
| Oracle | 25.3 | 50.6 | 49.1 | 98.0 | 100.0 | 100.0 |
<!-- end -->

- **Statistical uncertainty:** Silent errors, B6 − confidence: +4.3 [−2.7, 11.2] at 10%, +7.9 [1.6, 14.7] at 20%.
- **Baseline comparisons:** Random, confidence, the rule, disagreement, oracle.
- **Ablations:** Meaning alone (B5) 22.9% and geometry alone (B4) 19.4% of the silent errors at 10%; together 24.2%. Entropy instead of the chance of the value did far worse.
- **Failure analysis:** Misses errors that all readers share, and shifted columns on pages that look like the rest of their volume.
- **Known limitations:** Dates only. Tied to M6b-P4, R3 and these readers.
- **Generalization evidence:** None beyond folds 2 and 3 and the DARE cells.
- **Training and inference cost:** Seconds. Needs three readers per cell.
- **Hardware requirements:** Any computer. No GPU.
- **Reproducibility:** `python -m htr_tables.experiments.impact_study results`. No weights are stored.
- **Licensing:** Own code, Apache-2.0.
- **Experiment and commit references:** [Results of IR-1](../../research/impact-review/results.md).
- **Model-selection decision:** **Not adopted** as a replacement of the rule. B7 rejected: no gain from learning.
- **Lessons learned:** Take away the errors that show themselves before comparing clever orders.
