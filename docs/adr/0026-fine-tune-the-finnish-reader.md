# ADR 0026: Fine-tune `fin` for dates, and judge it on two countries

- **Status:** Accepted by the owner, 2026-12-24. Carried out in Sprint 1.5.11: the reader as trained was rejected by its own rule, and [ADR 0028](0028-half-way-weights-for-dates.md) follows from it.
- **Context:** [ADR 0023](0023-reader-for-dates.md) proposed `fin` from Finnish cells only. The Swedish application could have asked for Swedish Lion instead.
- **Decision:** `fin` is the model to fine-tune. It learns from Finnish folds 2 to 4 first and is judged on Finnish folds 0 and 1 and on reserve volumes of DARE. Full fine-tuning is the main arm, LoRA the rival. Forgetting is measured on lines of text before and after, with a limit frozen in advance. The original `fin` stays in use for everything but dates.
- **Alternatives considered:** `lion`: 5 points worse on Swedish dates, 21 on Finnish ones. `ctc`: cheapest, 22 points worse. `tablecell-htr` as a start: relevant, not run, needs approval of its weights. A list of months instead of training: at most 3 points for `fin`. No training: the room is large enough by the frozen rule.
- **Evidence:** Whole dates right, Swedish 78.0% [71.8, 83.1] against 72.6% and 56.5%; Finnish 61.0% [54.5, 66.1] against 40.4% and 20.5%. Room about 15 points on Swedish cells ([0035](../experiments/0035-dates-across-datasets.md)).
- **Consequences:** The next sprint needs $5 booked, a higher limit per experiment and one new dependency ([design](../experiments/fine-tuning-design.md)). A specialised reader must be kept to date columns.
- **Limitations:** Nothing was trained, so no gain is shown. What `fin` was trained on is not stated. One kind of Swedish form, no page of Rotemansarkivet.
