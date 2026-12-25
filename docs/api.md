# Python API

Use Python 3.12 or later. From the repository root, install the library into an existing virtual environment with `uv pip install --python .venv/bin/python .` (Windows uses `.venv/Scripts/python.exe`). For a separate application follow the [wheel instructions](../README.md#install-in-another-project). For the smallest locked checkout environment use `uv sync --locked --no-dev`. With Python 3.12, NumPy and headless OpenCV are sufficient for the [example](../scripts/example.py).

The supported starting point is [htr_tables.api](../src/htr_tables/api.py). Existing module paths remain available. Model selection, dataset acquisition and experiment commands are separate from this interface.

## Public interface

Import `from htr_tables import api` for every entry below. These are all names in `api.__all__`. Except for the HTRflow operations they require only the core install. The examples below share variables within each workflow. All coordinates refer to the decoded image in pixels. File writes replace the named file. No model is downloaded by these functions.

### Documents, tables and crops

| Call | Inputs and options | Result and use |
|---|---|---|
| `api.read_grey(path)` | pathlib Path to an OpenCV-readable scan | Grayscale NumPy array. Invalid images raise an error |
| `api.detect_cells(path, *, document_id, page_id)` | Path, string or uint8 grayscale/BGR array and two non-empty IDs | CellPage with zero or more grids. Inspect `grid.rows`, `grid.columns`, `grid.lines` and `grid.table.boundaries` for structure |
| `api.cut(image, cell, margin=0.0)` | Array, ExtractedCell, optional margin in cell heights | Crop with a copy of the bounding rectangle in `.image` and coordinate transform in `.frame`. Clipped to the image, no polygon mask |

### External geometry and predictions

| Constructor or method | Required inputs | Optional inputs and result |
|---|---|---|
| `api.Provenance` | method string | version and experiment default to empty strings, steps and references to empty tuples. Records the geometry source |
| `api.ExtractedCell` | table, row, col, polygon | row_span and col_span default to 1, confidence to None, flags, readings and registered to empty tuples. Represents one logical position with a `.box` property |
| `api.CellPage` | page_id, document_id, width, height, origin, provenance | grids, cells and refused default to empty tuples. Keep the default schema. External cells do not automatically reconstruct grid lines |
| `page.cell_id(cell)` | Cell belonging to this page | String such as `p1/t0/r0/c0`. Pair it with document_id |
| `api.Reading` | text, kind (`predicted` or `annotated`), source | confidence defaults to None. Use a score in [0, 1] if available. Preserve raw text |
| `api.with_readings(page, results, *, least=0.0, check_dates=False)` | Mapping of cell IDs to Reading objects or sequences | New CellPage with appended readings. The first new candidate drives low-score and optional date flags |

### HTRflow and recognition

Install the [optional environment](htrflow-cells.md#the-optional-test). The following calls require compatible HTRflow classes or results. The two registered step names belong to the pipeline registry, not to the Python API namespace.

| Call | Required inputs and options | Result |
|---|---|---|
| `api.register(steps=None)` | Defaults to HTRflow's process-wide step registry | None. Registers TableCells and GuidedDates before YAML loading |
| `api.attach(page, document, region=None, polygon=None)` | Non-empty page and fresh Document of the same dimensions. Supply both classes or neither | Mutates the document and returns the cell count as an int. Check image identity first |
| `api.collect_readings(page, document, source, least=0.0, *, check_dates=False, alternatives=False)` | Original page, processed document and reader label | New CellPage. Set alternatives to keep additional candidates. Untagged regions are ignored |
| `TableCells(cells, least_confidence=0.0, document_id=None)` | Directory of saved pages, optional geometry threshold and expected book ID | Pipeline step attaching table and cell regions. Low scores deactivate cells |
| `GuidedDates(reader, layout, batch_size=8)` | Local TrOCR weights, known layout and positive batch size | Pipeline step writing transcriptions to eligible regions. See [supported layouts and blank handling](htrflow-cells.md#guided-dates) |

For a runnable example use [the simulated reader](../scripts/htrflow_example.py) in the optional environment. It attaches 15 cells and reads five. [The guided example](../examples/guided_dates.py) needs local weights for live recognition.

### Normalization, storage and export

| Call | Input | Result |
|---|---|---|
| `api.normalize_date(text, layout)` | Raw string and one explicit [layout](htrflow-cells.md#guided-dates), excluding `any` | Record with raw_text, date parts, year_source and normalized_date. An empty normalized string means unresolved |
| `api.to_json(page)` | CellPage | Full schema JSON string including any linked register values |
| `api.from_json(text)` | Full page JSON string | Restored CellPage. Does not read JSONL or PAGE |
| `api.cell_records(page, run_id, image_sha256="")` | Page, run label and optional source digest | Iterator of dictionaries, one per cell. Omits linked register fields |
| `api.row_records(page, columns=None, *, date_layouts=None)` | Optional integer-to-name mapping and field-to-layout mapping | Iterator of unverified row dictionaries. No automatic semantic inference |
| `api.write_jsonl(rows, path)` | Iterable of mappings, Path or string in an existing directory | None. Writes UTF-8 JSON Lines |
| `api.page_xml(page)` | CellPage | PAGE 2019 XML string with integer coordinates. The imageFilename field uses the page ID. Keep the scan filename separately |

### Visualization, review and evaluation

The [preview](../examples/README.md) is a checkout example. No public HTML API or generic CSV writer is shipped. The [comparison example](#compare-detectors) uses lower-level modules shipped in the wheel. `Cells.from_cells(sequence)` returns geometry and index arrays bundled as Cells. `match_cells(truth, found)` returns a CellMatch for one page. Neither loads a model. Review flags are signals for inspection, not proof of an error.

## From image to cells

Run the [example](../README.md#try-it-without-data) first to create the input below. Substitute your own ruled page and identifiers to process a different scan.

```python
from pathlib import Path
from htr_tables import api

folder = Path("runs/example")
path = folder / "page.png"
page = api.detect_cells(path, document_id="book", page_id="page")
print(len(page.grids), len(page.cells), page.refused)  # 2 276 ()
print([(grid.rows, grid.columns) for grid in page.grids])  # [(23, 6), (23, 6)]

if page.cells:
    cell = page.cells[0]
    print(page.cell_id(cell), cell.polygon, cell.flags)
    crop = api.cut(api.read_grey(path), cell)
    print(crop.image.shape)

api.write_jsonl(api.cell_records(page, run_id="trial"), folder / "predictions.jsonl")

(folder / "page.xml").write_text(api.page_xml(page), encoding="utf-8")
```

The detector uses ruling lines for columns and line spacing for rows (M0+ and R1). No table gives an empty grid list. Insufficient row evidence can give one row spanning the table. Inspect the overlay before reading. This baseline does not provide the learned results in the [research report](research/report.md).

## Supply your own cells

A page can carry externally predicted quadrilaterals without a grid. This example uses invented coordinates. Table, row and column indices start at zero. Points follow the outline clockwise from the upper left in original image pixels.

```python
from htr_tables import api

cell = api.ExtractedCell(
    table=0,
    row=0,
    col=0,
    polygon=((10, 20), (110, 20), (110, 60), (10, 60)),
    readings=(api.Reading("Örebro", "predicted", "example-reader@1"),),
)
page = api.CellPage(
    page_id="p1",
    document_id="book",
    width=400,
    height=300,
    origin="predicted",
    provenance=api.Provenance("example-layout", "1"),
    cells=(cell,),
)
assert api.from_json(api.to_json(page)) == page
assert page.cell_id(cell) == "p1/t0/r0/c0"
```

Use `annotated` for manual geometry and `oracle` for predictions that used true coordinates. Keep the document ID together with the cell ID. The latter encodes page, table, row and column and can repeat across books. Check the source image before joining. Matching dimensions do not prove identity.

## External models

The exchange boundary is a page of cells plus readings keyed by cell ID. Your model owns preprocessing, inference and device selection. Convert resized or rotated coordinates back to original pixels before constructing `ExtractedCell`. Use a quadrilateral, explicit zero-based indices and positive spans. A detector returning boxes alone still needs a table assignment and row and column indices. Set `confidence=None` when a score is unavailable. Use `Provenance` for model revision and coordinate steps.

For example, given the page and cell above, append an alternative prediction without modifying the input.

```python
candidate = api.Reading("Orebro", "predicted", "other-reader@2", confidence=0.63)
updated = api.with_readings(page, {page.cell_id(cell): candidate}, least=0.8)
assert updated.cells[0].readings[-1] == candidate
assert "doubtful_text" in updated.cells[0].flags
```

Pass a single reading or an ordered sequence per ID. Unknown IDs raise an error. Check the document ID, page ID and original image digest before constructing the mapping. Duplicate keys in a Python dictionary already overwrite one another. Keep separate results for independent reader comparisons by starting each time from the original page. Flags accumulate when appending. The threshold above illustrates the interface. Calibrate it for your own material. See the [executable import](../examples/external_results.py).

| Component | Responsibility |
|---|---|
| Core data structures and exports | Carry geometry, readings and provenance independently of model choice |
| Classical CPU algorithms | `detect_cells` uses line evidence. `cut` extracts a crop for an external reader |
| Form-specific rules | `ledger.read_page` uses the Stockholm form layout |
| External models | Supply predictions directly or use HTRflow. Swedish Lion is one optional pretrained reader |
| Experimental models | [Research implementations and model cards](models/README.md) document alternatives and weight availability. No trained project model is required for these interfaces |

### Compare detectors

Use [cell metrics](cell-evaluation.md) on two pages in the same coordinate system with the same indexing conventions.

```python
from htr_tables.cell_metrics import Cells, match_cells
from htr_tables.review import stratum


def compare(reference, prediction):
    def identity(p):
        return p.document_id, p.page_id, p.width, p.height

    if identity(reference) != identity(prediction):
        raise ValueError("pages differ")
    return match_cells(Cells.from_cells(reference.cells), Cells.from_cells(prediction.cells))


# Identity check on the supplied geometry, not an accuracy estimate.
assert compare(page, updated).placed.tolist() == [True]
assert stratum(updated.cells[0]) == "clean"  # No structural warning, despite doubtful text.
```

Inspect `match.iou` and `match.placed` separately. Perfect overlap can still assign a cell to the wrong row. This conversion includes all positions. Supply `Cells` with an explicit ignore mask for excluded annotations. Scores measure accuracy only against appropriate independent references. See [evaluation](evaluation.md) for table metrics and protocols. For review sampling, `htr_tables.review.stratum(cell)` groups selected structural flags. Its clean group can still contain low-confidence readings. Check `doubtful_text` separately.

## Recognition and output

- [HTRflow](htrflow-cells.md) can import a page with `attach` or the registered `TableCells` step. Call `api.collect_readings(page, document, source="reader@revision")` on the processed document. It appends the first prediction per matching cell to a new page. Missing predictions leave the original cell unchanged. Duplicate IDs and conflicting document identifiers raise errors.
- `least` flags low text confidence. Use `check_dates=True` only for compatible date fields. The legacy `cell_export.collect` retains its date check. Scores are model outputs and need validation before automatic acceptance.
- `cell_records` yields dictionaries with identifiers, original polygon coordinates, geometry confidence, flags and readings. Pass `image_sha256` if known. This export omits joined register values. Text and identifiers may still be sensitive.
- `to_json` and `from_json` preserve the full internal page, including any register values. Keep restricted pages local. The legacy `cell_export.records` also includes those values.
- `page_xml` exports PAGE 2019 with integer coordinates and cell roles. Keep the original page for complete provenance. See the [format comparison](htrflow-cells.md#what-survives).

## From an application to logical rows

This function needs no checkout, model or output directory. Supply a path or a uint8 grayscale or BGR array. Use the same image orientation and scale for detection and cropping.

```python
from htr_tables import api


def extract(image, book, stem):
    page = api.detect_cells(image, document_id=book, page_id=stem)
    return list(api.row_records(page))
```

With a known schema, project named fields explicitly. For example, on a page where column 0 is a name and column 2 contains a complete date, use the following after reading. Change the mapping for other forms.

```python
rows = api.row_records(page, {0: "name", 2: "birth"}, date_layouts={"birth": "day month year"})
api.write_jsonl(rows, "runs/example/rows.jsonl")
print(api.normalize_date("28/8 74", "day month year").normalized_date)  # XX74-08-28
```

Without a mapping the field keys are column numbers as strings. A mapped missing cell is null. An unread cell has an empty list of readings. An empty transcription is a reading with empty text. Spans belong to the starting row and column. The row status stays unverified. Join to cell records by document and cell ID. Keep independent corrections with their source and review history. Pass `alternatives=True` to collect all returned candidates. Only the first drives quality flags.

Count cell flags from `api.row_records` output without flattening nested predictions into CSV (the [archival example](../examples/README.md) additionally attaches row-level `"flags"` from its precomputed CSV).

```python
import json
from collections import Counter
from pathlib import Path

with Path("runs/example/rows.jsonl").open(encoding="utf-8") as lines:
    print(
        Counter(
            flag
            for line in lines
            for field in json.loads(line)["fields"].values()
            if field
            for flag in field["flags"]
        )
    )
```

## Troubleshooting

An unreadable image raises an error. For missing cells, inspect `page.refused` and the input resolution. A polygon with no width or height after clipping and rounding cannot be attached. A missing HTRflow step usually means `api.register()` has not run in that process. For research imports install [the appropriate extras](engineering.md#tools) from a checkout.
