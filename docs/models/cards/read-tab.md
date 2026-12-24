# tab: TrOCR of the National Archives of Finland for table cells

`Kansallisarkisto/tablecell-htr`, revision `ff3b401a`. `fin` or a near relative, trained further on cells of Finnish tables from the 1930s.

**Evidence:** exploratory. Compared on development cells, then read once on the Swedish evaluation cells, guided only. Held-out test: **not evaluated**, the split is sealed.

- **Research hypothesis:** A reader made for table cells reads dates better than a general one.
- **Problem addressed:** Small cells with short text.
- **Architecture or algorithm:** TrOCR large: ViT with 24 layers, decoder with 12, byte pairs as output. 558 million weights, 2.2 GB.
- **Design rationale:** The only published reader for Nordic table cells that was found. [Candidates](../../research/handwriting-models.md).
- **Inputs and outputs:** The picture of one cell in; one line of text and a confidence out.
- **Dataset and splits:** Read here: 355 and 457 development cells, 744 Swedish evaluation cells. Its makers used 6,704 lines of death and census records of the 1930s. Our Finnish records are older migration records; overlap is unlikely and not excluded.
- **Training procedure:** None by us. By its makers: 15 epochs, batches of 16, AdamW.
- **Hyperparameters:** None chosen here. It takes the cuts of `fin`.
- **Preprocessing and postprocessing:** The cell is stretched to 384 × 384. The text is never corrected.
- **Evaluation methodology:** [Extension 1.5.10.2](../../experiments/extension-1.5.10.2.md).
- **Quantitative results:** Worse than `fin` nearly everywhere. Words in Finnish cells: 14.4% of the letters wrong against 11.1%; better only on marital status ([0046](../../experiments/0046-names-occupations-places.md)). Names in the Swedish ledger: 24.9% against 14.7% ([0048](../../experiments/0048-names-in-the-ward-ledger.md)).

<!-- generated: results -->
| Reader | Swedish, as published | Swedish, guided | Finnish, as published | Finnish, guided |
|---|---|---|---|---|
| [fin](read-fin.md) | 78.0% [71.8, 83.1] | 86.0% [80.1, 90.6] | 57.5% [52.0, 62.0] | 64.3% [58.8, 68.8] |
| [lion](read-lion.md) | 72.6% [66.5, 78.0] | 84.4% [78.7, 89.1] | 39.2% [32.6, 45.6] | not read |
| [tab](read-tab.md) | not read | 78.8% [71.9, 84.3] | not read | not read |
<!-- end -->

- **Statistical uncertainty:** 95% intervals from 10,000 draws of volumes.
- **Baseline comparisons:** On development cells as published: 58.0% against 71.8% of `fin` on Swedish dates, 53.6% against 56.5% on Finnish ones.
- **Ablations:** Guided, development: 74.4% and 63.0%. Nine ways in [0037](../../experiments/0037-dates-written-by-the-calendar.md).
- **Failure analysis:** Weak on dates of death with month words. Turns Swedish words into Finnish ones.
- **Known limitations:** Its makers warn that it may not generalise. That holds here.
- **Generalization evidence:** Poor on Swedish cells.
- **Training and inference cost:** Reading: 54 cells per second on an L4, 28 to 33 guided.
- **Hardware requirements:** As `fin`.
- **Reproducibility:** Revision and hashes pinned in `readers.py`.
- **Licensing:** Weights MIT. Weights are not in this repository.
- **Experiment and commit references:** [0037](../../experiments/0037-dates-written-by-the-calendar.md). Sprint 1.5.10.2.
- **Model-selection decision:** **Not chosen.**
- **Lessons learned:** Training on table cells of one kind did not carry over to cells of another. A warning for fine-tuning.
