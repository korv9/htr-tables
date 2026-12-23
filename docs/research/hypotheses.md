# Hypotheses and what became of them

Status after Sprint 1.5.3. Success rules are those written before each test and are not changed afterwards. All results are exploratory, on training folds; none is confirmed on the sealed test split.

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

N7 and N8 need their success rules frozen before they are tested. The rules for N5, N6 and N9 were frozen in [extension 1.5.4](../experiments/extension-1.5.4.md); it asked for 1 point.
