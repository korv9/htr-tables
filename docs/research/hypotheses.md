# Hypotheses and what became of them

Status after Sprint 1.5.15. Success rules are those written before each test and are not changed afterwards. All results are exploratory, on training folds; none is confirmed on the sealed test split.

## The original line: retrieval

| | Hypothesis | Status | Evidence |
|---|---|---|---|
| R1 | Retrieved references give better columns than line detection on printed forms from unseen volumes | **Supported** | [0004](../experiments/0004-m1.md), [0007](../experiments/0007-m2.md) |
| R2 | The same for hand-drawn tables | **Refuted**: F1 falls by about 0.2 | 0004, 0007 |
| R3 | A router protects against bad references and gains over M0+ on printed pages (protocol v1) | **Supported**, but on known forms worse than always M2-5 | [0010](../experiments/0010-m3-router.md) |
| R4 | Votes among references add much over the best one | **Weak**: about 3 points of structure | 0007 |
| R5 | Combining single lines gives more whole pages than copying | **Refuted** for rules and for learning on the same evidence | [0014](../experiments/0014-m4-fusion.md), [0016](../experiments/0016-m5-learned-lines.md) |
| R6 | References still help once a network reads the page | **Not supported** for votes on lines | [0017](../experiments/0017-m6-pilot.md) |

## The wider line: robust reconstruction

| | Hypothesis | Status | Evidence |
|---|---|---|---|
| N1 | A network trained on lines beats M3 on unseen volumes, on both materials | **Supported** on four new folds, one seed | [0018](../experiments/0018-m6-five-folds.md) |
| N2 | It depends less on whether the form is known | **Supported**; few pages with absent forms | 0018 |
| N3 | Weaker, more realistic augmentation helps | **Not supported** | [0019](../experiments/0019-weaker-augmentation.md) |
| N4 | Resolution limits the reading of lines | **Refuted** for the maps; open for the input | [0020](../experiments/0020-where-errors-arise.md) |
| N5 | Better division into tables, with the same network, gives at least 3 points of structure | **Not reached:** +2.6 points [1.4, 3.9] with P4. A real gain, below the 3 that were hoped for; the ceiling is about 3, not 10 | [0021](../experiments/0021-table-division.md), [0022](../experiments/0022-division-errors.md) |
| N6 | References help M6b choose the number and the ends of tables on known printed forms | **Supported for the number,** +2.3 points of pages [1.0, 3.8] on top of geometry, both materials together. **Not for the ends:** their places got weight 0 | 0021 |
| N9 | A second look in horizontal bands places lines better | **Refuted** for M6b | [0023](../experiments/0023-bands.md) |
| N7 | Pretrained weights matter more with few annotated pages | **Open** | [Design](../experiments/annotation-efficiency-design.md) |
| N8 | A quarter of the pages is enough for nearly the same result | **Open** | Same |
| N10 | At least half of the cells are right on pages whose structure is not whole | **Supported with annotated rows,** 61.0% [57.8, 64.5]. **Not end to end:** 30.0% linked | [0025](../experiments/0025-cells-with-annotated-rows.md), [0026](../experiments/0026-automatic-rows.md) |
| N11 | Learning weighs the evidence for rows better than rules | **Supported,** +13.6 points of correct cells | 0026 |
| N12 | Unsure cells can be found without annotations, so that the rest skip review | **Refuted** for this set of measures | [0028](../experiments/0028-can-cells-be-trusted.md) |
| N13 | A network finds rows clearly better than R3 | **Not supported** by the pilot: +3.2 points of linked cells [0.5, 5.7], 5 asked for; one fold, one seed | [0029](../experiments/0029-neural-rows.md) |
| N14 | Checking the number of columns against a known form repairs shifted variables | **Refuted** as a repair, +0.4 points [0.0, 0.8], 1 asked for. **Supported** as a flag on printed pages: 62% of flagged pages are wrong, 28% of all | [0030](../experiments/0030-number-of-columns.md) |
| N15 | Much of what is left in rows is choice of the annotator, not error of the method | **Open.** R3 and R4 share three quarters of their extra lines | Idea from 0029 (`post-hoc`) |
| N16 | Poor crops cost more text than the reader does | **Refuted** for dates: the reader causes 55% of the losses, crops 21%, wrong places 16% | [0033](../experiments/0033-reading-dates.md) |
| N17 | Rows cost more delivered text than columns do | **Refuted** for dates: rows −3.4 points, columns −8.3 | 0033 |
| N18 | Overlap tells whether the crop spoils the reading | **Supported,** AUROC 0.757, 0.70 asked for. The limit of 0.75 is too strict | 0033 |
| N19 | Sure readings can skip review | **Refuted:** at most 3% of the records at 95% right, 20% asked for | [0034](../experiments/0034-confidence-and-review.md) |
| N20 | Three readers together beat the best one | **Refuted** for a vote, −2.0 points [−2.7, −1.3]. A better way to choose could give up to 8 | 0034 |
| N21 | Adapting `fin` to dates gives at least 5 points | **Supported for Finnish dates as an estimate,** +5.5 [2.7, 8.3] against the guided reader; the interval reaches below 5. **Refuted for Swedish,** −12.4 | [0039](../experiments/0039-learning-from-finnish-dates.md) |
| N22 | A reader that may only write what the column can hold reads better without training | **Supported** in both countries, +8.1 and +6.8 points | [0037](../experiments/0037-dates-written-by-the-calendar.md) |
| N23 | Weights half-way keep the gain of training and lose nothing elsewhere | **Supported,** on cells that had been used for judging once | [0040](../experiments/0040-what-the-reader-forgets.md) |
| N24 | Cells chosen by doubt or variety teach more than random ones | **Not supported** by any of four ways | [0042](../experiments/0042-which-cells-to-annotate.md) |
| N25 | A second reader finds errors that confidence misses | **Supported** in both countries | [0043](../experiments/0043-which-dates-to-check.md) |
| N26 | Checking whole pages finds as many errors as checking single cells | **Not supported:** 19% against 24% of the errors at 10% checked | 0043 |
| N27 | Groups of alike cells are formats of use | **Refuted** | [0038](../experiments/0038-groups-of-alike-cells.md) |

Hypotheses for the Swedish part, S-H1 to S-H5, are in [objectives](project-objectives.md#hypotheses-for-the-swedish-part). None is tested.

N7 and N8 need their success rules frozen before they are tested. N15 has none yet; those for N21 to N27 were frozen in the extensions from [1.5.10.2](../experiments/extension-1.5.10.2.md) to [1.5.15](../experiments/extension-1.5.15.md), and N21's 5 points were a hope, not a rule. N16 and N17 were questions without a rule; the rules for N18 to N20 were frozen in [extension 1.5.7](../experiments/extension-1.5.7.md). The rules for N13 and N14 were frozen in [extension 1.5.6](../experiments/extension-1.5.6.md). The rules for N10 to N12 were frozen in [extension 1.5.5](../experiments/extension-1.5.5.md), those for N5, N6 and N9 in [extension 1.5.4](../experiments/extension-1.5.4.md); it asked for 1 point.
