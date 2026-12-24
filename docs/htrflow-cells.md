# Table Cells in HTRflow

How cells from this project can be handed to [HTRflow](https://github.com/AI-Riksarkivet/htrflow) and what each file format keeps. Tried on 2026-12-23 with a local clone at `ad686f5`, on an invented page: `scripts/htrflow_example.py`. HTRflow was not changed and is not a dependency. This is an adapter and a trial, not the integration.

## Adapter

`cell_export.py`:

| Function | Does |
|---|---|
| `attach(page, document, Region, Polygon)` | Adds one region per table and one child region per cell. The caller passes HTRflow's classes |
| `register(steps)` | Adds the steps `TableCells` and `GuidedDates` to HTRflow's list of steps |
| `page_xml(page)` | PAGE 2019 with `TableRegion` and `TableCellRole`, made here |
| `records(page, run_id)` | One flat JSON row per cell |

Input is a `CellPage` (`cells.py`), stored as JSON. The records keep apart: where geometry came from (`predicted`, `oracle`, `annotated`), predicted and annotated texts (`readings`, each with its source), and what a register says (`registered`), which is never the text of the cell.

## Proposed configuration

```yaml
steps:
- step: TableCells            # ours; reads <cells>/<image name>.json
  settings:
    cells: outputs/cells
    least_confidence: 0.9     # cells below stay in the document but are not read
- step: TextRecognition       # HTRflow's own; reads every active leaf, that is every cell
  settings:
    model: TrOCR
    model_settings:
      model: <name of a model>
- step: Export
  settings:
    format: json
    dest: outputs/json
```

HTRflow builds its list of steps on import. A small program must therefore call `register(htrflow.pipeline.steps)` before the pipeline is read. `TextRecognition` has been run on real cells, see below.

## What survives

An invented page with 15 cells, of which 5 were sure enough to be read. Pipeline, text recognition step and formats are HTRflow's; the reader is pretended, so no weights are needed. The table is compared with a real run by `tests/test_htrflow.py`.

<!-- checked by tests/test_htrflow.py -->
| | HTRflow JSON | HTRflow PAGE | HTRflow ALTO | our PAGE 2019 | our JSON rows |
|---|---|---|---|---|---|
| document | Yes | **No** | **No** | **No** | Yes |
| page | Yes | Yes | Yes | Yes | Yes |
| table | Yes | **No** | **No** | Yes | Yes |
| row | Yes | **No** | **No** | Yes | Yes |
| column | Yes | **No** | **No** | Yes | Yes |
| exact polygon | Yes | **No** | **No** | **No** | Yes |
| transcription | Yes | Yes | Yes | Yes | Yes |
| confidence of the text | Yes | Yes | **No** | Yes | Yes |
| confidence of the place | Yes | **No** | **No** | Yes | Yes |
| structure model | Yes | **No** | **No** | Yes | Yes |
| reader | **No** | **No** | Yes | Yes | Yes |
| origin of the geometry | Yes | **No** | **No** | Yes | Yes |

Row and column spans follow the row and column numbers. Corners are whole pixels everywhere except in `page_polygon` and our JSON. Both PAGE files are valid against PAGE 2019; ALTO was not checked. No format keeps the history of the coordinates; the `CellPage` does.

### The optional test

HTRflow pins other versions of packages than this project, so it lives in an environment of its own:

```sh
uv venv <folder>
uv pip install --python <folder> "htrflow @ git+https://github.com/AI-Riksarkivet/htrflow@ad686f5"
HTRFLOW_PYTHON=<python of that folder> uv run python scripts/verify.py htrflow
```

Run on 2026-12-24 with HTRflow 0.2.7 from the clone at `ad686f5`. PyPI had 0.2.6, so the test installs from the commit. It is not part of `quick`, `full` or CI.

**JSON is the only one of HTRflow's formats that keeps a table.** PAGE and ALTO turn cells into lines of text without a place in a grid.

## Reading real cells

Sprint 1.5.7, 2026-12-24: `python -m htr_tables.reading_study handover`, then `scripts/htrflow_reading.py` with the Python of HTRflow. Three development pages, 23 automatic cells (M6b-P4 and R3) that belong to transcribed dates, read by [Swedish Lion](models/cards/read-lion.md) with HTRflow's own `TextRecognition` on a processor. `cell_export.collect` takes the texts back to the `CellPage`.

- All 23 cells came back with text, 3.8 s each. **19 texts equal those from Modal.** The other four differ because HTRflow works in whole pixels and the GPU ran in half precision. Largest difference in confidence: 0.17.
- Each cell was found again by its `cell_id`, so table, row and column came through.

| After reading | HTRflow JSON | HTRflow PAGE | HTRflow ALTO | Our PAGE 2019 | Our JSON rows |
|---|---|---|---|---|---|
| Document id | Yes | No | No | **No** | Yes |
| Page id | Yes | Yes | Yes | Yes | Yes |
| Table, row and column | Yes | **No** | **No** | Yes | Yes |
| Exact polygon | Yes | No | No | No | Yes |
| Text | Yes | Yes | Yes | Yes | Yes |
| Confidence of the text | Yes | Yes | No | Yes | Yes |
| Which reader | **No** | No | Yes | Yes | Yes |
| Which structure model | Yes | No | No | Yes | Yes |
| Flags of geometry | Yes | No | No | Yes | Yes |
| Flags of the text | No | No | No | Yes | Yes |

**What works:** place, text and confidence, end to end on real pages, through HTRflow's JSON or our own two formats. **What does not:** no format of HTRflow keeps both the place and the name of the reader. This is a proof of concept on 23 cells, not an integration.

## A whole ledger

Sprint 1.5.14, 2026-12-24: 15 folios of ledger 07393, 405 rows, one date of birth each ([results](experiments/0041-the-chain-on-a-swedish-ledger.md)).

```yaml
steps:
- step: TableCells
  settings:
    cells: runs/1.5.14/htrflow
- step: GuidedDates            # ours; the reader may write only dates of this layout
  settings:
    reader: lion
    layout: year month day
```

```sh
uv run python -m htr_tables.experiments.ledger_dates prepare
PYTHONPATH=src <python of that folder> scripts/htrflow_ledger.py
uv run python -m htr_tables.experiments.review_page review
```

The first needs the ledger ([where](datasets/registry.md)), the second the weights of Swedish Lion. Each folio gives `.records.jsonl` with everything, `.page.xml` and HTRflow's own JSON. `GuidedDates` cuts the box around a cell itself, without HTRflow's mask, and leaves cells flagged as blank unread. An interrupted run goes on with the next folio.

## Traps

- HTRflow looks up a model by its name on Hugging Face and fails on a folder. The script lays the files out as the hub's cache does and sets `HF_HUB_OFFLINE`.
- `fin` was not run in HTRflow. It needs its picture size set, which was not tried.

- A child polygon counts from the box of its parent. `attach` does this and rounds to whole pixels; the largest difference on the invented page was 0.49.
- HTRflow masks everything outside a polygon before cutting. Writing that crosses a row line is then lost, and in this material writing often hangs below the line ([0026](experiments/0026-automatic-rows.md)). **A margin does not help:** on dates, HTRflow's way of cutting was as good as any, and wide margins harmed ([0032](experiments/0032-cutting-cells.md)).
- Doubtful cells are made inactive. They stay in JSON, but JSON does not say that they were inactive. The confidence does.
- Geometry cannot tell an empty cell from a full one. `cell_state` is `unknown` until something has read the cell.
- A cell with several lines must be divided into lines before a line reader sees it.
- The list of steps is a variable in HTRflow, not a promised interface. Pin the version.

## Not done

Reading of anything but dates, runs in htrflow-batch (which refuses other exports than its own), Workbench or Rask, and any agreement with Riksarkivet about formats. The names of the fields follow a proposal in this workspace, not a standard.
