# Impact-Aware Review

Which records should a person check first, when time does not suffice for all? Protocol frozen first: [IR-1](../../docs/research/impact-review/protocol-IR-1.md). [Results](../../docs/research/impact-review/results.md), [report in Swedish](../../docs/research/impact-review/rapport.md), [demonstration](../../docs/research/impact-review/demo.html).

**Answer:** first those without a usable value, then the least sure. On the Finnish records, a quarter of which have no usable value, that rule equals the best possible order up to 20% review. More refined orders did not beat it on all records.

| File | One row is |
|---|---|
| [strategies.csv](strategies.csv) | An order of checking at one budget: errors found, with 95% interval |
| [swedish-queue.csv](swedish-queue.csv) | One of 743 Swedish cells in the order a person would get them, with the reason |
| [research-questions.csv](research-questions.csv) | A total: how far ten research questions are off after review |
| [common-causes.csv](common-causes.csv) | A total: errors shared by whole columns and pages |

## Columns

| Column | Meaning |
|---|---|
| `records` | `register`: 3,868 Finnish dates placed by the chain. `register, silent`: those that delivered a value. `swedish`: 743 cells of DARE |
| `strategy` | B0 random, B1 confidence, B1+ with the rule, B2 text, B3 disagreement, B4 place, B5 meaning, B6 meaning and place, B7 learned, B8 oracle. [Exact rules](../../docs/research/impact-review/protocol-IR-1.md) |
| `budget` | Share of the records that is checked |
| `share_found` | Share of the errors that matter for research among those checked. A plain number without interval for orders and budgets where none was computed |
| `wanted` | The part of the date that research asks for: year of birth, month of death |
| `value_normalized`, `chance_of_value`, `alternatives` | Delivered value, how likely it is by several readers, and what else they saw |
| `risk` | 1 minus the chance; the queue is sorted by it |
| `verified` | `False` everywhere: no person has checked |

## Limits

Review is simulated with known answers. The main measure was poorly chosen: a quarter of the records show their own error. Finnish records are given as totals; their queue names cells of restricted images and stays local. Labels of the Swedish cells: DARE, CC BY 4.0.

Made by `impact_data` and `impact_study`; exported by `publish impact-review`.
