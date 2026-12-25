# Table Cells in HTRflow

How cells from this project can be handed to [HTRflow](https://github.com/AI-Riksarkivet/htrflow) and what each file format keeps. Tried on 2026-12-23 with a local clone at `ad686f5`, on an invented page: `scripts/htrflow_example.py`. HTRflow was not changed and is not a dependency. The local adapter was later used for [birth dates in ledger 07393](experiments/0041-the-chain-on-a-swedish-ledger.md). It requires explicit registration in the calling process.

## Adapter

Use [the package interface](api.md) for new integrations. The implementation is in `cell_export.py`. The external step imports previously detected cells. A detector can run separately or you can provide your own geometry. Use one image per document tree, at the same resolution as the polygons.

| Function | Does |
|---|---|
| `attach_cells(page, document)` | Adds one region per table and one child region per cell. Explicit Region and Polygon arguments remain supported |
| `register_htrflow()` | Adds the steps `TableCells` and `GuidedDates` to HTRflow's list of steps |
| `page_xml(page)` | PAGE 2019 with `TableRegion` and `TableCellRole`, made here |
| `collect_readings(page, document, source)` | Returns a new page with predictions matched by cell ID |
| `cell_records(page, run_id)` | Yields one row per cell without linked register values |

Input is a `CellPage` (`cells.py`), stored as JSON. The full page format and legacy `cell_export.records` keep apart: where geometry came from (`predicted`, `oracle`, `annotated`), predicted and annotated texts (`readings`, each with its source), and what a register says (`registered`), which is never the text of the cell.

## Pipeline configuration

This fragment illustrates a pipeline with saved geometry. Replace the model placeholder and paths. For a runnable test without any weights, start with [the optional test](#the-optional-test).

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

HTRflow builds its list of steps on import. A small program must therefore call `ht.register_htrflow()` before the pipeline is read. `TextRecognition` has been run on real cells, see below.

## What survives

An invented page with 15 cells, of which 5 were sure enough to be read. Pipeline, text recognition step and formats are HTRflow's; the reader is pretended, so no weights are needed. The table is compared with a real run by `tests/test_htrflow.py`.

<!-- checked by tests/test_htrflow.py -->
| | HTRflow JSON | HTRflow PAGE | HTRflow ALTO | our PAGE 2019 | our JSON rows |
|---|---|---|---|---|---|
| document | Yes | **No** | **No** | Yes | Yes |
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

Row and column spans follow the row and column numbers. Corners are whole pixels everywhere except in `page_polygon` and our JSON. Both PAGE files are valid against PAGE 2019; ALTO was not checked. The current PAGE custom field and JSON rows carry coordinate steps. Keep the full `CellPage` for reconstruction. The historical runs below describe their original formats.

### The optional test

The core package and HTRflow can share a Python 3.12 process. Keep this optional environment separate from the locked research environment. The tested upstream checkout reported 0.2.7 at [ad686f5](https://github.com/AI-Riksarkivet/htrflow/commit/ad686f558be9dbe9bfa619dd3572f6bafc785a06). The registry and Region annotations are version-sensitive. No compatibility claim covers other releases.

```sh
uv venv --python 3.12 tmp/htr
uv pip install --python tmp/htr/bin/python . pytest "htrflow @ git+https://github.com/AI-Riksarkivet/htrflow@ad686f558be9dbe9bfa619dd3572f6bafc785a06"
tmp/htr/bin/python scripts/htrflow_example.py --output runs/htr-demo
HTRFLOW_PYTHON=tmp/htr/bin/python uv run --locked python scripts/verify.py htrflow
```

On Windows use `tmp/htr/Scripts/python.exe` and set `$env:HTRFLOW_PYTHON=(Resolve-Path tmp/htr/Scripts/python.exe).Path` before verification. Choose an empty output folder. The example uses real HTRflow and a simulated reader. The optional tests run separately from routine CI. The [recognition-only YAML](../examples/swedish_lion.yaml) and GuidedDates both ran with local Lion weights on the published row 24 strip. They returned the same disputed reading. This checks execution, not accuracy. The installation recipe pins upstream code, not transitive dependencies. Local tests used an existing HTRflow checkout with Python 3.12.11, NumPy 2.5.5, headless OpenCV 5.1.0.95, CPU Torch 2.16.0 and Transformers 5.27.1.

## Direct segmentation or saved cells

[The pipeline example](../examples/htrflow_pipeline.py) detects lines or restores a CellPage. It attaches regions to a fresh Document, runs a recognition-only pipeline and collects predictions using the original geometry. Reuse an initialized pipeline across sequential calls. Do not also run TableCells on a populated document. Empty geometry is rejected to avoid reading the entire page. Keeping detection and export outside this pipeline lets the caller retain full coordinates and choose output paths without shared per-page state.

For a YAML-driven import instead, save `api.to_json(page)` as `<image stem>.json` in the configured cells folder. Register once per process before `Pipeline.from_config`. Repeated calls are safe. Registration changes the process-wide step registry. Set `document_id` in TableCells settings for a collection with one expected ID. Confidence filtering skips known low scores. Missing scores remain eligible.

## Guided dates

Use only active date regions. The adapter skips inactive cells and those flagged `little_ink`. The latter requires an upstream blank check. A plain grid is insufficient. Constraining a blank, crossed-out or partially legible field can yield a plausible wrong date. Scores under restricted decoding are not calibrated probabilities.

The TrOCR reader options are `lion`, `fin` and `tab` with local weights. Only Lion was exercised here with real weights. The reader cache reuses loaded models. See the [one-strip example](../examples/README.md#normalize-or-read-dates) and [candidate generator](../src/htr_tables/date_norm.py).

| Layout | Allowed forms |
|---|---|
| `year day month` | Two digits or 1780–1929 followed by day/month |
| `day month year` | Day/month with the same years, absent year or ditto |
| `month day` | Named month or ditto and a day |
| `any` | Union of the preceding three |
| `year month day` | Ledger dates with a named month, 1790–1885 |

Decoding restricts generated text. Separately, `api.normalize_date` accepts a known layout and keeps raw text. Missing years remain XXXX and short years retain XX. Question marks and impossible complete dates such as 29 February 1900 yield no normalized value. Parsing uses exact aliases and does not resolve ditto marks from surrounding rows. A valid date can still belong to another person.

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

## Precision and identifiers

`attach_cells` checks dimensions and, for local HTRflow documents with a stored file digest, the source bytes. Verify image identity yourself for legacy pages without a digest. Integer polygons are relative to the parent region. The `page_polygon` annotation rounds to hundredths of a pixel. Preserve the input `CellPage` to retain the original floating-point coordinates. In the format comparison above, “exact polygon” checks the fixture coordinates only.

## Traps

- HTRflow looks up a model by its name on Hugging Face and fails on a folder. The script lays the files out as the hub's cache does and sets `HF_HUB_OFFLINE`.
- `fin` was not run in HTRflow. It needs its picture size set, which was not tried.

- A child polygon counts from the box of its parent. `attach_cells` does this and rounds to whole pixels; the largest difference on the invented page was 0.49.
- HTRflow masks everything outside a polygon before cutting. Writing that crosses a row line is then lost, and in this material writing often hangs below the line ([0026](experiments/0026-automatic-rows.md)). **A margin does not help:** on dates, HTRflow's way of cutting was as good as any, and wide margins harmed ([0032](experiments/0032-cutting-cells.md)).
- Doubtful cells are made inactive. They stay in JSON, but JSON does not say that they were inactive. The confidence does.
- Geometry cannot tell an empty cell from a full one. `cell_state` is `unknown` until something has read the cell.
- A cell with several lines must be divided into lines before a line reader sees it.
- The list of steps is a variable in HTRflow, not a promised interface. Pin the version.

## Not done

General text collection is tested with fixtures. Real non-date recognition through this adapter, interoperability with htrflow-batch, Workbench or Rask, and institutional format agreements remain outside these tests. The names of the fields follow a proposal in this workspace, not a standard.
