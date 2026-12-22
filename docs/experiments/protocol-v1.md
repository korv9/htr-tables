# Protocol v1: columns from retrieved references

**Status: FROZEN in Sprint 1.1.** SHA-256 and settings: `benchmark/v1/freeze.json`; a test fails if this file changes. Any change needs a new version. Definitions of objects, matching and scores: [evaluation](../evaluation.md), frozen together with this file.

**Primary question:** can automatically retrieved reference documents improve column reconstruction in historical forms from previously unseen archival volumes?

**Primary hypothesis:** on printed pages, M3 has higher boundary F1 than M0+ when no reference page comes from the source group of the query.

**Secondary question:** can structural similarity and retrieval uncertainty identify underrepresented layouts and prioritise future annotation?

## 1. What "unseen" means

| Term | Definition | Can we establish it? |
|---|---|---|
| Unseen page | Neither a reference nor used for tuning | Yes |
| Unseen reference volume | No page of the volume, or of a second scan of it, is in the index for this query | Yes, by exclusion for every query |
| Unseen training volume | The volume was not used for **any** fitting, scaling, threshold or model choice | Inside the training folds, yes. In the test split, only for 74 pages |
| Unseen parish | As above, for every volume of the parish | For references, yes. For the whole process, only 19 test pages |
| Unseen template | The form is absent from the index | Only in the analyses of section 7, for catalogued forms |
| Unseen handwriting | The writer is absent | **No.** There are no writer labels |
| Unseen collection | Another archive or record type | **No.** Needs another dataset |

Leaving out the query's group from the index does **not** make the page independent of the whole process.

## 2. Data

| Role | Pages | Printed | Hand-drawn | Groups | Label |
|---|---:|---:|---:|---:|---|
| Training split, five folds | 1,252 | 855 | 397 | 340 | `development` |
| Official development split | 188 | 93 | 95 | 127 | `validation` |
| Official test split | 192 | 96 | 96 | 125 | `held-out` |
| – no training volume | 74 | 23 | 51 | 64 | `held-out` |
| – no training or development volume | 64 | 22 | 42 | 56 | `held-out` |
| – parish not in training | 19 | 4 | 15 | 17 | `held-out` |

The indented sets are parts of the test split, not further pages. The manifest is `benchmark/v1/pages.csv`.

**Source groups** are connected components over parish, place and volumes photographed twice. **Folds** keep groups whole and balance printed and hand-drawn pages; seed 0.

**Results are never pooled** across training folds, validation and test, and never share a table row. Results on all 192 pages are described as "unseen reference volumes", never as "unseen volumes".

### Reference pools

Only training pages may be references. The evaluation code removes the query's source group, and for a training query also its whole fold. It checks afterwards that every reference used was allowed. The method is not told the page's name, parish or form.

## 3. Settings

| Setting | References | Input at test time |
|---|---|---|
| **R, principal** | Annotated pages, for methods that retrieve. M0 and M0+ use none | Raw image |
| U | Unlabelled pages, templates by consensus over detected lines | Raw image |
| O-box, oracle | Annotated | Image and true table outlines |
| O-form, oracle | Annotated, of the true form only | Image and true form identity |

In R and U a method never receives true coordinates, form identity, column counts or layout labels of the query. Before a run is reported, it is repeated on 20 pages with the query annotations out of reach, and the predictions must be identical.

Oracle results have their own tables. O-form covers only pages whose form is known and present in the pool; every method compared there is scored on the same pages.

## 4. Methods, controls and ablations

| Method | Description |
|---|---|
| M0 | Direct line detection with OpenCV |
| M0+ | M0 with removal of false lines. **Baseline** |
| M1 | Columns of the nearest reference, aligned |
| M2 | Robust consensus of several references |
| M3 | Lines and retrieved structure combined, with checks, confidence and fallback to M0+ |

**Equivalent conditions:** same images, folds, reference pools, table localisation, line masks and scoring. A method that needs its own localisation is reported as a separate method.

| Control | Definition |
|---|---|
| Most frequent template | Take the commonest column pattern in the pool, meaning the column counts of a page's tables from left to right. Use the page of that pattern with the highest mean boundary F1 against the others, in table shares |
| Random reference | A page drawn evenly from the same pool; mean score over seeds 0 to 4 |
| Oracle localisation | Setting O-box |
| Oracle form | Setting O-form |

| Ablation | Comparison |
|---|---|
| Localisation | R against O-box, per method |
| Retrieval | M3 with nearest, random and most frequent reference; R against O-form |
| Alignment | M1 and M2 with and without |
| Consensus | 1, 3, 5 and 10 neighbours |
| Target-image evidence | M3 against M2 |
| Confidence and fallback | M3 with fallback, never and always falling back |
| Annotated references | R against U |

Each ablation changes one part and keeps the rest as tuned.

## 5. Tuning

**Frozen here:** everything in this file and in [evaluation](../evaluation.md).

**Open, and tuned later:** method parameters such as thresholds, kernel sizes, distance limits, number of neighbours, features, weights and the confidence model.

1. For each held-out fold, parameters are chosen on the other four only, by leaving out one of those four at a time. The held-out fold is absent from pools, scaling and fitting.
2. The criterion is boundary F1 at 2%: the average of the printed mean and the hand-drawn mean. Ties go to the configuration listed first.
3. Each method may try at most 50 configurations per held-out fold. M0+ gets as many as M3. The list is written down before the run, and the number tried is reported.
4. For validation and test, parameters are chosen the same way on all five folds, once.
5. Training pages may be inspected freely. The development split is scored once per frozen method, to find faults. If it leads to a change, that is reported and the split is then `development`.

## 6. Primary comparison

**M3 minus M0+; printed pages; setting R; complete system; out-of-fold predictions on all five training folds.**

*d* is the mean paired difference in boundary F1 at 2%, and [L, U] its 95% interval over source groups. The target of +0.03 is the smallest gain judged worth the added machinery. It is a practical threshold, not a statistical one.

| Interpretation | Rule | Say |
|---|---|---|
| **Practical improvement** | L > 0 and *d* ≥ 0.03 | Improvement, estimated at or above target. If also L ≥ 0.03, the target itself is established |
| **Positive, below target** | L > 0 and *d* < 0.03 | A real but smaller gain. If U < 0.03, a target-size gain is excluded |
| **Inconclusive** | L ≤ 0 ≤ U | The sign is unknown. If U < 0.03, add that a target-size gain is excluded. Not evidence of harm |
| **Degradation** | U < 0 | M3 is worse |

### Conditions for recommending M3

All must hold, in addition to one of the two positive outcomes. Each is reported whatever the outcome.

| Condition | Rule |
|---|---|
| Retrieval matters | L > 0 for M3 minus the random reference **and** for M3 minus the most frequent template |
| Structure, not only F1 | M3 minus M0+ in structural correctness on printed pages has L > 0 |
| Safe on hand-drawn pages | Lower one-sided 95% limit of M3 minus M0+ in F1 is above −0.02 |
| Held-out agreement | *d* on the 96 printed test pages is above 0 |

All conditions must hold together, so no correction for several tests is needed. Every other comparison is exploratory and is labelled so.

## 7. Further analyses

- **Sensitivity of the primary result:** equal weight per group; fold seeds 1 to 5; tolerances 1% and 3%; a random 80% of the pool, seed 0.
- **Unseen templates:** (a) the 92 of 835 catalogued training queries whose form is naturally absent from their pool; (b) the other 743 with their form removed. The catalogue builds the condition; the method is not told.
- **Secondary question:** rank correlation of retrieval distance and of neighbour disagreement with M3's error; AUROC for pages with F1 below 0.8; and whether they add to M0+'s own error signals. Adding flagged pages to the index is compared with adding random and TypiClust-selected pages. No claim about annotation time.
- **Abstention:** acceptance and fallback rates by reason, conditional and complete accuracy, and the risk–coverage curve.

## 8. Limits of the evidence

- Simulation with the real group sizes gives 80% power on printed training pages at a difference of 0.015 to 0.037, depending on how alike pages of one group are.
- On the 96 printed test pages the figure is 0.05 to 0.06. The test checks direction and rough size. It probably cannot establish +0.03 alone.
- The 74, 64 and 19-page sets hold only 23, 22 and 4 printed pages. **They get numbers and no verdict**, like any set below 30 groups.
- Design choices were made after exploratory work on training pages and, for one sampling simulation, on the development split.
- All catalogued forms in the test split also occur in training.
- Published test results of the Finnish project have been read.

## 9. Access to the test split

1. The owner approves the opening in writing, after the method, its parameters and its commit are fixed.
2. Predictions for M0, M0+, M1, M2, M3 and the two controls are made in one run, from images only. Their SHA-256 is recorded **before** any test annotation is read.
3. They are scored once. All cohorts and metrics are reported, whatever they show.
4. The opening is logged in the [experiment index](README.md).
5. A test page whose ground truth cannot be derived is left out for all methods and counted.
6. If the run fails for technical reasons before scoring, it may be repeated. After scoring, nothing is changed and rerun under this protocol.

Until then code may read test files for checksums and names only.

## 10. Deviations

A frozen file is never edited. A departure is logged in the [experiment index](README.md) with date, reason, what was known at the time and its likely effect. If it changes a definition, a fold or a success rule, it becomes protocol v2, and results made under v1 stay reported as v1. A fault in the scoring code is treated the same way: every earlier result is computed again, and both values are shown.
