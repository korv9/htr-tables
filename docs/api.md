# Python API

Use Python 3.12 or later. From the repository root, install the library into an existing virtual environment with `uv pip install --python .venv/bin/python .` (Windows uses `.venv/Scripts/python.exe`). For a separate application follow the [wheel instructions](../README.md#install-in-another-project). For the smallest locked checkout environment use `uv sync --locked --no-dev`. With Python 3.12, NumPy and headless OpenCV are sufficient for the [example](../scripts/example.py).

## Public interface

Use `import htr_tables as ht`. The [original module](../src/htr_tables/api.py) and the legacy `path=` keyword remain available. Coordinates are in decoded image pixels. Detection and export never download a model.

### Documents, tables and crops

| Call | Inputs and options | Result and use |
|---|---|---|
| `ht.read_grey(path)` | pathlib Path to an OpenCV-readable scan | Grayscale NumPy array. Invalid images raise an error |
| `ht.detect_cells(source, *, document_id=None, page_id=None, run_id=None)` | Path, string or uint8 grayscale/BGR array and optional non-empty IDs | CellPage with zero or more grids. Inspect `grid.rows`, `grid.columns`, `grid.lines` and `grid.table.boundaries` for structure |
| `ht.crop_cell(image, cell, margin=0.0)` | Array, ExtractedCell, optional margin in cell heights | Crop with a copy of the bounding rectangle in `.image` and coordinate transform in `.frame`. Clipped to the image, no polygon mask |

### External geometry and predictions

| Constructor or method | Required inputs | Optional inputs and result |
|---|---|---|
| `ht.Provenance` | method string | version and experiment default to empty strings, steps and references to empty tuples. Records the geometry source |
| `ht.ExtractedCell` | table, row, col, polygon | row_span and col_span default to 1, confidence to None, flags, readings and registered to empty tuples. Represents one logical position with a `.box` property |
| `ht.CellPage` | page_id, document_id, width, height, origin, provenance | Optional image_filename, image_sha256 and run_id. Grids, cells and refused default to empty tuples. Keep the default schema. External cells do not automatically reconstruct grid lines |
| `page.cell_id(cell)` | Cell belonging to this page | Scoped key ending in `/t0/r0/c0` for the first cell |
| `ht.Reading` | text, kind (`predicted` or `annotated`), source | Preserve raw text. Optional confidence in [0, 1], model_id, model_version, decoding_method and run_id |
| `ht.with_readings(page, results, *, least=0.0, check_dates=False, date_layout=None)` | Mapping of cell IDs to Reading objects or sequences | New CellPage with appended readings. The first new candidate drives low-score and optional date flags |

### HTRflow and recognition

Install the [optional environment](htrflow-cells.md#the-optional-test). The following calls require compatible HTRflow classes or results. The two registered step names belong to the pipeline registry, not to the Python API namespace.

| Call | Required inputs and options | Result |
|---|---|---|
| `ht.register_htrflow(steps=None)` | Defaults to HTRflow's process-wide step registry | None. Registers TableCells and GuidedDates before YAML loading |
| `ht.attach_cells(page, document, region=None, polygon=None)` | Non-empty page and fresh Document of the same dimensions. Supply both classes or neither | Mutates the document and returns the cell count as an int. Check image identity first |
| `ht.collect_readings(page, document, source, least=0.0, *, check_dates=False, alternatives=False, date_layout=None, model_id=None, model_version=None, decoding_method=None, run_id=None)` | Original page, processed document and reader label | New CellPage. Set alternatives to keep additional candidates. Untagged regions are ignored |
| `TableCells(cells, least_confidence=0.0, document_id=None)` | Directory of saved pages, optional geometry threshold and expected book ID | Pipeline step attaching table and cell regions. Low scores deactivate cells |
| `GuidedDates(reader, layout, batch_size=8)` | Local TrOCR weights, known layout and positive batch size | Pipeline step writing transcriptions to eligible regions. See [supported layouts and blank handling](htrflow-cells.md#guided-dates) |

For a runnable example use [the simulated reader](../scripts/htrflow_example.py) in the optional environment. It attaches 15 cells and reads five. [The guided example](../examples/guided_dates.py) needs local weights for live recognition.

### Normalization, storage and export

| Call | Input | Result |
|---|---|---|
| `ht.normalize_date(text, layout='')` | Raw string and an optional [layout](htrflow-cells.md#guided-dates), excluding `any` | Record with raw_text, date parts, year_source and normalized_date. Inspect status when the normalized string is empty |
| `ht.to_json(page)` | CellPage | Full schema JSON string including any linked register values |
| `ht.from_json(text)` | Full page JSON string | Restored CellPage. Does not read JSONL or PAGE |
| `ht.cell_records(page, run_id=None, image_sha256="")` | Page, optional run label (defaults to page.run_id) and optional source digest | Iterator of dictionaries, one per cell. Omits linked register fields |
| `ht.row_records(page, columns=None, *, date_layouts=None)` | Optional integer-to-name mapping and field-to-layout mapping | Iterator of unverified row dictionaries. No automatic semantic inference |
| `ht.write_jsonl(rows, path)` | Iterable of mappings, Path or string in an existing directory | None. Writes UTF-8 JSON Lines |
| `ht.page_xml(page, *, image_filename=None)` | CellPage | PAGE 2019 XML string with integer coordinates. Override imageFilename with image_filename. Defaults to the source basename or page ID |
| `ht.RedactionPolicy(...)` | Optional `columns`, `table_columns`, `swedish_pnr`, `email`, `phone`, `iban`, `postal_code`, `date_of_birth`, `patterns`, `mode`, `action_on_suspected`, `replacement`, `mask_padding`, `mask_expand_factor`, `mask_color`, `policy_version` | Immutable, JSON-serialisable policy with deterministic `.fingerprint()`. See [redaction guide](redaction.md) |
| `ht.redact(page, *, policy, detector=None, image=None, source_path=None, verify_image_identity=False)` | CellPage, RedactionPolicy and optional detector/image | `RedactionResult` with redacted `page`, safe aggregate `report` (`RedactionReport`), internal `review_items` (`ReviewItem` tuple) and optional `masked_image` |
| `ht.redact_cells(page, *, columns=None, swedish_pnr=False, email=False, phone=False, iban=False, postal_code=False, date_of_birth=False, patterns=None, detector=None, mode="standard", replacement="[MASKERAD]")` | CellPage and opt-in redaction rules | Convenience wrapper returning a new CellPage; redacts every cell whose column span `[col, col + col_span)` intersects `columns` and sanitises all readings, normalised dates, linked register values and annotated grid text |
| `ht.mask_image(image, page, *, padding=4, color=0, expand_factor=0.0, source_path=None, verify_identity=False)` | Grayscale or 3-channel array matching `page.width`/`page.height` and CellPage | Copy of `image` with the complete polygon of every `"redacted"` cell expanded and filled with opaque `color` |
| `ht.write_masked_image(image, path, *, mode="error")` | Masked NumPy image and destination PNG/JPEG/TIFF path | None. Atomically writes encoded pixels without copying source EXIF or thumbnails |
| `ht.sanitize_for_sharing(page, *, document_id=None, page_id=None, run_id=None, keep_image_sha256=False, keep_provenance_method=True)` | CellPage and optional synthetic IDs | Sharing-oriented CellPage applying a metadata allowlist while preserving consistent `geometry_id` and `cell_id` relationships |

### Writers and batch processing

| Call | Result |
|---|---|
| `page.write.json(path, *, mode="error")` | Full page snapshot. Use `ht.from_json` to restore |
| `page.write.page_xml(path, *, mode="error", image_filename=None)` | One PAGE 2019 file |
| `page.write.csv(path, *, mode="error", level="cell")` | CSV records. The same arguments apply to `page.write.jsonl` and `page.write.parquet` |
| `page.to_arrow(level="cell")` | PyArrow Table, requires the arrow extra |
| `ht.process_batch(sources, path, *, document_id, run_id, resume=True, redaction=None, detector=None)` | BatchReport with ordered PageResult entries, counts and optional aggregate RedactionReport |

Writers return None. Use `cell`, `row` or `reading` for level. See [schema, modes and resume](exchange.md). The older `ht.write_jsonl` replaces its target.

### Visualization, review and evaluation

The [preview](../examples/README.md) is a checkout example. Use page.write.csv for structured records. The [comparison example](#compare-detectors) uses lower-level modules shipped in the wheel. `Cells.from_cells(sequence)` returns geometry and index arrays bundled as Cells. `match_cells(truth, found)` returns a CellMatch for one page. Neither loads a model. Review flags are signals for inspection, not proof of an error.

## From image to cells

Run the [example](../README.md#try-it-without-data) first to create the input below. Substitute your own ruled page and identifiers to process a different scan.

```python
from pathlib import Path
import htr_tables as ht

folder = Path("runs/example")
path = folder / "page.png"
page = ht.detect_cells(path, document_id="book", page_id="page")
print(len(page.grids), len(page.cells), page.refused)  # 2 276 ()
print([(grid.rows, grid.columns) for grid in page.grids])  # [(23, 6), (23, 6)]

if page.cells:
    cell = page.cells[0]
    print(page.cell_id(cell), cell.polygon, cell.flags)
    crop = ht.crop_cell(ht.read_grey(path), cell)
    print(crop.image.shape)

ht.write_jsonl(ht.cell_records(page, run_id="trial"), folder / "predictions.jsonl")

(folder / "page.xml").write_text(ht.page_xml(page), encoding="utf-8")
```

The detector uses ruling lines for columns and line spacing for rows (M0+ and R1). No table gives an empty grid list. Insufficient row evidence can give one row spanning the table. Inspect the overlay before reading. This baseline does not provide the learned results in the [research report](research/report.md).

## Supply your own cells

A page can carry externally predicted quadrilaterals without a grid. This example uses invented coordinates. Table, row and column indices start at zero. Points follow the outline clockwise from the upper left in original image pixels.

```python
import htr_tables as ht

cell = ht.ExtractedCell(
    table=0,
    row=0,
    col=0,
    polygon=((10, 20), (110, 20), (110, 60), (10, 60)),
    readings=(ht.Reading("Örebro", "predicted", "example-reader@1"),),
)
page = ht.CellPage(
    page_id="p1",
    document_id="book",
    width=400,
    height=300,
    origin="predicted",
    provenance=ht.Provenance("example-layout", "1"),
    cells=(cell,),
)
assert ht.from_json(ht.to_json(page)) == page
assert page.cell_id(cell).endswith("/t0/r0/c0")
```

Use `annotated` for manual geometry and `oracle` for predictions that used true coordinates. Keep the document ID together with the cell ID. The cell key binds the logical IDs, image digest when present, and geometry. Check the source image before joining. Matching dimensions do not prove identity.

## External models

The exchange boundary is a page of cells plus readings keyed by cell ID. Your model owns preprocessing, inference and device selection. Convert resized or rotated coordinates back to original pixels before constructing `ExtractedCell`. Use a quadrilateral, explicit zero-based indices and positive spans. A detector returning boxes alone still needs a table assignment and row and column indices. Set `confidence=None` when a score is unavailable. Use `Provenance` for model revision and coordinate steps.

For example, given the page and cell above, append an alternative prediction without modifying the input.

```python
candidate = ht.Reading("Orebro", "predicted", "other-reader@2", confidence=0.63)
updated = ht.with_readings(page, {page.cell_id(cell): candidate}, least=0.8)
assert updated.cells[0].readings[-1] == candidate
assert "doubtful_text" in updated.cells[0].flags
```

Pass a single reading or an ordered sequence per ID. Unknown IDs raise an error. Check the document ID, page ID and original image digest before constructing the mapping. Duplicate keys in a Python dictionary already overwrite one another. Keep separate results for independent reader comparisons by starting each time from the original page. Flags accumulate when appending. The threshold above illustrates the interface. Calibrate it for your own material. See the [executable import](../examples/external_results.py).

| Component | Responsibility |
|---|---|
| Core data structures and exports | Carry geometry, readings and provenance independently of model choice |
| Classical CPU algorithms | `detect_cells` uses line evidence. `crop_cell` extracts a crop for an external reader |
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
        return p.document_id, p.page_id, p.image_sha256, p.width, p.height

    if identity(reference) != identity(prediction):
        raise ValueError("pages differ")
    return match_cells(Cells.from_cells(reference.cells), Cells.from_cells(prediction.cells))


# Identity check on the supplied geometry, not an accuracy estimate.
assert compare(page, updated).placed.tolist() == [True]
assert stratum(updated.cells[0]) == "clean"  # No structural warning, despite doubtful text.
```

Inspect `match.iou` and `match.placed` separately. Perfect overlap can still assign a cell to the wrong row. This conversion includes all positions. Supply `Cells` with an explicit ignore mask for excluded annotations. Scores measure accuracy only against appropriate independent references. See [evaluation](evaluation.md) for table metrics and protocols. For review sampling, `htr_tables.review.stratum(cell)` groups selected structural flags. Its clean group can still contain low-confidence readings. Check `doubtful_text` separately.

## Recognition and output

- [HTRflow](htrflow-cells.md) can import a page with `attach_cells` or the registered `TableCells` step. Call `ht.collect_readings(page, document, source="reader@revision")` on the processed document. It appends the first prediction per matching cell to a new page. Missing predictions leave the original cell unchanged. Duplicate IDs and conflicting document identifiers raise errors.
- `least` flags low text confidence. Use `check_dates=True` only for compatible date fields. The legacy `cell_export.collect` retains its date check. Scores are model outputs and need validation before automatic acceptance.
- `cell_records` yields dictionaries with identifiers, original polygon coordinates, geometry confidence, flags and readings. Pass `image_sha256` if known. This export omits joined register values. Text and identifiers may still be sensitive.
- `to_json` and `from_json` preserve the full internal page, including any register values. Keep restricted pages local. The legacy `cell_export.records` also includes those values.
- `page_xml` exports PAGE 2019 with integer coordinates and cell roles. Keep the original page for complete provenance. See the [format comparison](htrflow-cells.md#what-survives).

## From an application to logical rows

This function needs no checkout, model or output directory. Supply a path or a uint8 grayscale or BGR array. Use the same image orientation and scale for detection and cropping.

```python
import htr_tables as ht


def extract(image, book, stem):
    page = ht.detect_cells(image, document_id=book, page_id=stem)
    return list(ht.row_records(page))
```

With a known schema, project named fields explicitly. For example, on a page where column 0 is a name and column 2 contains a complete date, use the following after reading. Change the mapping for other forms.

```python
rows = ht.row_records(page, {0: "name", 2: "birth"}, date_layouts={"birth": "day month year"})
ht.write_jsonl(rows, "runs/example/rows.jsonl")
print(ht.normalize_date("28/8 74", "day month year").normalized_date)  # XX74-08-28
```

Without a mapping the field keys are column numbers as strings. A mapped missing cell is null. An unread cell has an empty list of readings. An empty transcription is a reading with empty text. Spans belong to the starting row and column. The row status stays unverified. Join to cell records by document and cell ID. Keep independent corrections with their source and review history. Pass `alternatives=True` to collect all returned candidates. Only the first drives quality flags.

Count cell flags from `ht.row_records` output without flattening nested predictions into CSV (the [archival example](../examples/README.md) additionally attaches row-level `"flags"` from its precomputed CSV).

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

## Redaction and limitations

`ht.redact` and `ht.redact_cells` provide opt-in, deterministic personal data detection and redaction without mutating input pages. When `columns` or `table_columns` is supplied, every cell whose column span `[col, col + col_span)` intersects a selected column—including merged, empty and unread cells—is redacted in full. Content detectors (`swedish_pnr`, `email`, `phone`, `iban`, `postal_code`, `date_of_birth`, `patterns`, `detector`) support `mode="standard"` (validated matches) and `mode="conservative"` (bounded OCR/HTR error tolerance with separate suspected-match review reporting). `ht.mask_image` enforces matching image dimensions, supports cryptographic `image_sha256` verification via `source_path` or `verify_identity=True`, and fills redacted polygons with opaque pixels; `ht.write_masked_image` writes EXIF-free images atomically. Use `ht.sanitize_for_sharing` to strip filenames, archival IDs, source hashes, annotator names and provenance references via an explicit allowlist before external sharing.

Masking structured text does not mask image pixels, and masking an image does not remove structured text. Automated redaction is a technical safeguard and does **not** guarantee anonymisation or GDPR compliance—handwriting crossing boundaries (`cut_writing`), refused or missed cells (`page.refused`), OCR errors and indirect identifiers require review. See the full [Personal Data Detection and Redaction guide](redaction.md).

## Troubleshooting

An unreadable image raises an error. For missing cells, inspect `page.refused` and the input resolution. A polygon with no width or height after clipping and rounding cannot be attached. A missing HTRflow step usually means `ht.register_htrflow()` has not run in that process. For research imports install [the appropriate extras](engineering.md#tools) from a checkout.
