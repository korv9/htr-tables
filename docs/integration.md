# Fitting into Riksarkivet's Open Tools

From public code, read at fixed commits in Sprint 0.1. **Nobody at Riksarkivet has been asked, and nothing here is agreed.** This stays an independent package ([ADR 0001](adr/0001-external-htrflow-extension.md)); nothing was changed upstream.

| Tool, commit | What it does | Fits with us | Does not fit |
|---|---|---|---|
| HTRflow `ad686f5` | Steps from layout to text, on one page at a time | Step `TableCells`; readers run on our cells; JSON keeps the place ([tried](htrflow-cells.md)) | PAGE and ALTO lose row and column. Steps must be registered from Python |
| htrflow-batch `8903519` | HTRflow over many volumes on a cluster | Takes HTRflow's JSON export | Unknown steps are refused, so our step needs an image that contains it. The default maximum image width is 2,500 pixels. Check the configured width against the geometry |
| Workbench `36ce76c` | Annotation, queues, review | Its queue, sampling and review do what we should not rebuild. A model can be offered over its protocol | A mapping to polygon and text proposals remains untested |
| Rask `57f1dbf` | Data platform on Lance | Flat field records suit a table | Its README says that it is not ready |
| Swedish Lion | Reader of lines | Runs on cells ([Finnish digit comparison](experiments/0033-reading-dates.md)) | Trained on running text |
| SwedPop | Harmonised registers | Linked by id, here only | Terms forbid passing on |

The table records a historical comparison. For current implementation details see [HTRflow cells](htrflow-cells.md) and [Arrow, Lance and Rask](exchange.md#public-interoperability-evidence). Workbench and batch deployment are untested. The [public API](api.md) exports cell records independently of the research field schema.

## What we hand over

| For | Format | Keeps |
|---|---|---|
| HTRflow and after | `CellPage` through `cell_export.attach` | Place, exact outline, confidence, structure model |
| Archives and viewers | PAGE 2019 with tables | Place, text, reader and document ID in custom metadata |
| Databases | One JSON line per field ([record](register-linkage.md#a-record)) | Field provenance, readings and review status |
| Annotation | One picture per cell with its id | To be made. Answers come back as `HumanReview` |

## Runs of many pages

For local detection use [`ht.process_batch`](exchange.md#resuming-a-volume). Research code in `jobs.py` splits work into parts that can be resumed and compared, here or on Modal. It is ours and not a copy of htrflow-batch. For a batch in their setting, detection should run first as a job of its own, and HTRflow then read the finished cells.

## What could be useful upstream

Ideas only; no issue or pull request has been written.

1. Row and column in HTRflow's PAGE export: the 2019 schema has a place for them.
2. The name of the reader in HTRflow's JSON.
3. A way to register a step in the settings file.
4. A cell as an item type in the Workbench.

## Next, in small steps

1. ~~Through HTRflow on a page that may be shown.~~ Done for 15 ledger folios ([how](htrflow-cells.md#a-whole-ledger)).
2. The same for a form that is not known beforehand.
3. Only then batch or annotation tools.
