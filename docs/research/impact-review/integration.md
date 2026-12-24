# A Review Queue in HTRflow, Workbench and MCP

A design with one small working part. **Nothing was changed upstream and nobody at Riksarkivet has been asked.** Read at HTRflow `ad686f5`, Workbench `36ce76c` and ra-mcp `563e4df`.

## What is handed over

One JSON line for each cell, in the order in which to check. Made by `python -m htr_tables.experiments.impact_views queue`. The example is invented:

```json
{
  "contract": "htr-tables/review-priority/1",
  "rank": 1,
  "cell": "volume_12-r07-c4", "page": "volume_12",
  "field": {"kind": "birth", "part": "year"},
  "reading": {"text": "5/3 1884", "reader": "fin", "confidence": 0.93},
  "value": 1884,
  "alternatives": [{"value": 1884, "chance": 0.55}, {"value": 1834, "chance": 0.31}],
  "chance": {"value": 0.55, "place": 0.81, "unknown": 0.14},
  "risk": 0.55,
  "reasons": ["readers disagree: 1884 or 1834"],
  "action": "check the cell",
  "verified": false
}
```

Rules: no field comes from an annotation or a register. `value` is `null` if there is no usable date. `verified` is true only after a person has looked. An answer comes back as `HumanReview` (`fields.py`), beside the reading and never over it. The place on the page is found through `cell` in the `CellPage` record. A test changes the truth and demands the same queue.

The order is by one rule and one number: records without a value first, then `risk = 1 − chance.value × chance.place`. **The rule does most of the work** ([results](results.md)).

## HTRflow

An optional last step, after reading: collect the cells of a volume, compute the queue, write it as a file of its own beside the export. It needs two things that HTRflow lacks today: more than one reader for a cell, and a whole volume at once (steps see one page). So it belongs after the run and not inside it. PAGE and ALTO lose the confidence of the place; our own JSON lines keep it.

## Workbench

**Fits without any change.** Its queue can be ordered by a column of the dataset that holds a model's confidence; doubt is one less that number (its ADR 0034). Write `1 − risk` there and the queue follows our order.

| Workbench has | Use |
|---|---|
| Queue ordered by a score column | `1 − risk` |
| A judge that flags and decides nothing (ADR 0026) | `reasons` as the text of the flag |
| Automatic acceptance with a random share checked, off by default (ADR 0031) | The random share is what makes corrected totals possible. Keep it even if a clever order exists |
| No cell or table as an item | One picture per cell, place as attributes |

## MCP

ra-mcp has search and view tools only. Proposed, **not built**, reading only, all answers from stored queues:

| Tool | Takes | Gives |
|---|---|---|
| `prioritize_review` | volume, budget, perhaps a question | first cells of the queue |
| `explain_review_priority` | cell | reasons, alternatives, chances |
| `get_cell_evidence` | cell | reading, place, link to the image |
| `estimate_query_uncertainty` | question, checked sample | corrected total and interval, **only from a random sample**. Refuses if records were chosen by risk without known chances |
| `detect_systematic_errors` | volume | pages whose columns differ from the others of the volume |

Every answer must say `verified: false` where nobody has looked, since a language model will otherwise repeat a guess as a fact.
