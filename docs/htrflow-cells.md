# Table Cells in HTRflow

How cells from this project can be handed to [HTRflow](https://github.com/AI-Riksarkivet/htrflow) and what each file format keeps. Tried on 2026-12-23 with a local clone at `ad686f5`, on an invented page: `scripts/htrflow_example.py`. HTRflow was not changed and is not a dependency. This is an adapter and a trial, not the integration.

## Adapter

`cell_export.py`:

| Function | Does |
|---|---|
| `attach(page, document, Region, Polygon)` | Adds one region per table and one child region per cell. The caller passes HTRflow's classes |
| `register(steps)` | Adds the step `TableCells` to HTRflow's list of steps |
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

HTRflow builds its list of steps on import. A small program must therefore call `register(htrflow.pipeline.steps)` before the pipeline is read. `TextRecognition` was not run: no weights were loaded.

## What survives

Checked by running it, with 15 cells of which 5 were sure enough to be read.

| | HTRflow JSON | HTRflow PAGE | HTRflow ALTO | Our PAGE 2019 | Our JSON rows |
|---|---|---|---|---|---|
| Text of the cells read | Yes | Yes | Yes | Yes | Yes |
| Table, row and column number | Yes, as annotations | **No** | **No** | Yes | Yes |
| Row and column span | Yes | No | No | Yes | Yes |
| Four corners | Whole pixels, relative to the parent | Whole pixels | Whole pixels | Whole pixels | Exact |
| Exact page coordinates | Yes, `page_polygon` | No | No | No | Yes |
| Confidence of geometry, flags | Yes | No | No | In `custom` | Yes |
| Model, version, origin | Yes | No | No | In `custom` | Yes |
| Valid against PAGE 2019 | – | Yes | Not checked | Yes | – |
| History of the coordinates | No | No | No | No | In the `CellPage` only |

**JSON is the only one of HTRflow's formats that keeps a table.** PAGE and ALTO turn cells into lines of text without a place in a grid.

## Traps

- A child polygon counts from the box of its parent. `attach` does this and rounds to whole pixels; the largest difference on the invented page was 0.49.
- HTRflow masks everything outside a polygon before cutting. Writing that crosses a row line is then lost, and in this material writing often hangs below the line ([0026](experiments/0026-automatic-rows.md)). A margin must be added to the polygon, or crops be made here with `cells.cut`.
- Doubtful cells are made inactive. They stay in JSON, but JSON does not say that they were inactive. The confidence does.
- Geometry cannot tell an empty cell from a full one. `cell_state` is `unknown` until something has read the cell.
- A cell with several lines must be divided into lines before a line reader sees it.
- The list of steps is a variable in HTRflow, not a promised interface. Pin the version.

## Not done

Reading of text, runs in htrflow-batch (which refuses other exports than its own), Workbench or Rask, and any agreement with Riksarkivet about formats. The names of the fields follow a proposal in this workspace, not a standard.
