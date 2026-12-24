# Register Linkage and Data Lineage

How a value on a page, a reading and a record in a register are brought together without being mixed up. Code: `fields.py`, `roteman.py`, `profiles.py`. All examples are invented.

## Five kinds of value

| | What | Field in `FieldRecord` | Who can change it |
|---|---|---|---|
| 1 | What is written on the page | – | Nobody. Known only through a careful reader |
| 2 | What a model reads | `predicted_text`; by rule from it `normalized_value` | Nobody afterwards |
| 3 | What a register records | `reference_value` with kind `registered` | Nobody here |
| 4 | What a database has harmonised | `reference_value` with kind `harmonised` | Nobody here |
| 5 | What a person has verified | `verified_text`, with every review in `reviews` | A person, by adding a review |

SwedPop gives kind 4. **A register value never becomes verified text.** The code enforces it:

- Comparing with a register leaves reading and status alone, also when they agree.
- Only a review can verify, and only a **blind** one: a person who had seen the reading or the register beforehand verifies nothing.
- A reading that a person corrects stays in the record.
- Two persons on one row give no comparison. Picking the one that fits would turn doubt into agreement.

## Lineage

```mermaid
flowchart TD
  S[Scan, with source, licence and SHA-256] --> G[Grid: tables, columns, rows]
  G --> C[Cell: outline in pixels of the scan, flags, confidence]
  C --> R[Reading: raw text, reader, confidence]
  P[Source profile: names of columns, kinds of dates] --> F
  R --> F[Field record: raw text and normalised value]
  E[(Register extract, this computer only)] --> I[Id: ledger, page, suffix, row, sub-row]
  I --> L{Page and row on the form and found?}
  L -->|one record| A[linked]
  L -->|several, or no ink| B[ambiguous]
  L -->|no| U[unmatched, with reason]
  A --> F
  B --> F
  F --> V[Blind review by a person]
  V --> T[Verified text]
  F --> X[Export]
  T --> X
  classDef restricted fill:#fff4e5,stroke:#b54708
  class E,I,L,A,B,U restricted
```

Orange parts are restricted. A field record with a `reference_value` or a `reference_agreement` is restricted as a whole. Clear both, and `reference_status` and `register`, before sharing.

## Linking

A record belongs to a **printed row number**, never to the n-th line found. If a page has other rows than the form, its rows get no number and nothing is linked.

| Record | Result |
|---|---|
| One record, row found | `linked` |
| Several records on the row (sub-rows) | `ambiguous`: which line of writing is whose is unknown |
| The row looks empty | `ambiguous` |
| Page suffix that no picture has | `unmatched` |
| Page 0 or a page without a picture | `unmatched` |
| Row 0 or above 27 | `unmatched` |
| Row not found in the picture | `unmatched` |
| Estimated birth date | Linked; only the year is compared |
| Impossible date | Linked; month and day are not compared |
| Writing without a record | Listed as `unregistered`. Expected, since not every line was registered |

A person in several ledgers has the same birth date everywhere. Agreement on several pages is therefore not independent evidence.

## A record

```json
{"source": "synthetic_register", "volume_id": "synthetic_volume", "page": 5, "row": 12, "column": 4,
 "field": "birth_year", "cell_id": "synthetic/t0/r11/c3",
 "polygon": [[655, 731], [703, 731], [703, 777], [655, 777]],
 "predicted_text": "1849", "normalized_value": "1849",
 "reference_value": "1849", "reference_kind": "harmonised", "reference_status": "linked",
 "reference_agreement": true, "geometry_confidence": null, "recognition_confidence": null,
 "verification_status": "unverified", "requires_review": true}
```

Fields for origin are left out: document, hash of the scan, structure model, reader, register and run. `cell_id` and `polygon` lead back to the pixels.

| Level | Type |
|---|---|
| Collection | `SourceProfile`, and the entry in the [registry](datasets/registry.md) |
| Volume, folio, row, column, field | `FieldRecord` |
| Table and grid | `cells.Grid`, `contracts.Table` |
| Cell, readings, flags | `cells.ExtractedCell`, in a `CellPage` with its origin |
| Review by a person | `fields.HumanReview` |

`CellPage` holds the geometry and stays the format for exchange with HTRflow. `FieldRecord` is a flat view of it for tables, registers and review.

## Agreement is not accuracy

If reading and register differ, either may be wrong, or both right: the clerk wrote one thing and the database settled on another. If they agree, the reader may still have been helped by nothing but common years. So agreement is reported apart, with the number of cells that could not be compared, and only on a computer where it may be. Whether it can be published at all is [open](datasets/swedpop.md#open).
