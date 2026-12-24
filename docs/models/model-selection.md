# Model selection

## How a model replaces another

1. **Write the rule first.** An extension in `docs/experiments/` lists the settings, the conditions and the order between candidates. It is hashed before any outer fold is scored.
2. **Whole pages first,** with F1 and hand-drawn pages protected: neither may get worse.
3. **Choose inside, judge outside.** Settings come from inner folds.
4. **Simplest wins** unless the richer one is better by a step set beforehand.
5. **Failed conditions stay failed.** The owner may still accept a model; that is an exception with a record of its own.
6. The owner decides what is in use. A record can only propose.

Costs count when results are level. An index of references, a GPU or foreign weights are costs too.

## Decisions so far

| Date | Decision | Why | Record |
|---|---|---|---|
| 2026-12-23 | M0+ is the baseline, not M0 | +0.35 and +0.29 F1 | [0002](../experiments/0002-m0-plus.md) |
| 2026-12-23 | Five equal votes for new work, M2 kept as selected | Simplest and as good | [0010](../experiments/0010-m3-router.md) |
| 2026-12-23 | M3 is the main method | Conditions of protocol v1 that can be tested without the test split | [ADR 0013](../adr/0013-router.md) |
| 2026-12-23 | M4 and M5 do not replace M3 | No more whole pages; gate missed | [0014](../experiments/0014-m4-fusion.md), [0016](../experiments/0016-m5-learned-lines.md) |
| 2026-12-23 | M6b is the main method | Five of six conditions; **exception by the owner** for the sixth | [ADR 0019](../adr/0019-m6b-replaces-m3.md) |
| 2026-12-23 | Bands and P1 rejected | No gain; harm on printed pages | [0023](../experiments/0023-bands.md), [0021](../experiments/0021-table-division.md) |
| 2026-12-23 | M6b-P4 is the incumbent, P2 the fallback without references, P3 an alternative | All five conditions. **P4 is not shown to beat P3**; the order between them had a flaw | [ADR 0020](../adr/0020-divide-by-whole-hypotheses.md) |
| 2026-12-24 | Rows by R3, with R2 where no annotated rows exist. Accepted by the owner | Frozen rule 1: +13.6 points of correct cells over R2 | [0026](../experiments/0026-automatic-rows.md), [ADR 0021](../adr/0021-cells-from-crossed-lines.md) |
| 2026-12-24 | Cell trust rejected for skipping review | Frozen rule 4 failed | [0028](../experiments/0028-can-cells-be-trusted.md) |
| 2026-12-24 | R4 does not replace R3; no five folds. Accepted by the owner | Three of five frozen rules failed: linked +3.2 points of 5, correct +3.4 of 10, 8% of the gap of 25% | [0029](../experiments/0029-neural-rows.md), [ADR 0022](../adr/0022-keep-r3-for-rows.md) |
| 2026-12-24 | Repair of the number of columns rejected | +0.4 points of correct cells, 1 asked for | [0030](../experiments/0030-number-of-columns.md) |
| 2026-12-24 | `fin` proposed as reader for dates. **Waits for the owner** | +15.3 points over `lion` [12.1, 18.6], +39.0 over `ctc` [35.3, 42.6] | [0033](../experiments/0033-reading-dates.md), [ADR 0023](../adr/0023-reader-for-dates.md) |
| 2026-12-24 | Vote of three readers rejected | −2.0 points against `fin` [−2.7, −1.3] | [0034](../experiments/0034-confidence-and-review.md) |

## Lessons for the next rule

- An order between candidates needs a reason that holds for all of them. In 1.5.4, P3 was put last for needing references, and P4 needs them too.
- Check that a planned test can come out differently. The "S" rows of 1.5.4 could not.
- "The same answer" needs a tolerance, written down before the run.
