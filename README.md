# htr-tables

Extract cells from ruled historical tables and keep each transcription tied to its place on the scan. The Python library takes an image path or a NumPy array and returns a page of tables, rows and cells with pixel coordinates and quality flags. You can also [supply geometry from your own detector](docs/api.md#supply-your-own-cells).

Detection runs on CPU and leaves the text unread. Pass crops to your own recognizer or use [HTRflow](https://github.com/AI-Riksarkivet/htrflow) to run a recognition pipeline. Save the complete page for review or export structured records for analysis.

![Review of the birth date in row 24 alongside the scan and competing readings](docs/figures/ledger_preview.png)

*Stockholms stadsarkiv, Rotemansarkivet, ledger 07393, folio 7 via [Stockholmskällan](https://stockholmskallan.stockholm.se/post/8502), CC BY. Crops and overlays added. Swedish Lion read 29 with a score of 0.993. An AI assistant read 27. Neither is a human reference.*

## Quickstart

With Python 3.12+ and [uv](https://docs.astral.sh/uv/), run from a fresh checkout.

```sh
git clone https://github.com/korv9/htr-tables.git
cd htr-tables
uv run --locked --no-dev python examples/quickstart.py
```

Open **`runs/quickstart/preview.html`** locally. Select rows 8 and 24, inspect the scan and the outlines, then expand the row data. The example detects 27 rows in the first seven columns using rules for this form. It checks all 189 outlines against published coordinates before joining precomputed, unverified readings. No credentials, weights or GPU are needed.

## Install in another project

Run `uv build --wheel` in the checkout. In your application environment install the resulting wheel with `uv pip install /path/to/htr_tables-0.0.1-py3-none-any.whl`. Core dependencies are NumPy and headless OpenCV. Install PyArrow separately for columnar output. Research studies and example data stay in the checkout.

## Try it without data

Generate a ruled page, then start Python in the checkout. For Parquet, add `--extra arrow` before `python` on the second line.

```sh
uv run --locked --no-dev python scripts/example.py
uv run --locked --no-dev python
```

Run the following blocks in the same session. For your own scan, change `source` to a path such as `"register.png"`.

```python
import htr_tables as ht

source = "runs/example/page.png"
page = ht.detect_cells(source=source)
print(len(page.cells))  # 276 on the generated page
```

`source` is a path or a uint8 array (grayscale or BGR). `document_id` identifies a book or volume. `page_id` identifies one page within it. Defaults derive from the resolved path or array content. Supply archival IDs to group pages and keep their logical names when moving files.

```python
from pathlib import Path

page = ht.detect_cells(
    source=source,
    document_id="volume-07393",
    page_id="folio-007",
)
for cell in page.cells[:3]:
    print(cell.table, cell.row, cell.col, page.cell_id(cell))
    print(cell.box, cell.polygon, cell.flags)
```

Compare `runs/example/page.png` with `runs/example/cells.png`. The detector needs visible ruling lines. Broken lines can merge rows. Check `page.refused` for rejected positions. A blank page can have zero cells. [Preview your own scan](examples/README.md#process-a-ruled-page).

## Attach predictions

This example uses a **simulated reader** on the first cell. Replace its body with your model call and record the actual revision. Keep the ID with the crop when running inference elsewhere.

```python
def recognize(pixels):
    assert pixels.size
    return "1850 Juni 29", 0.91  # simulated


cell = page.cells[0]
crop = ht.crop_cell(ht.read_grey(Path(source)), cell)
text, score = recognize(crop.image)
reading = ht.Reading(
    text,
    "predicted",
    source="demo",
    confidence=score,
    model_id="example/date-reader",
    model_version="1.2",
    decoding_method="greedy",
    run_id="reader-01",
)
page = ht.with_readings(page, {page.cell_id(cell): reading}, date_layout="year month day")
date = ht.normalize_date(text, "year month day")
print(date.raw_text, date.normalized_date, date.status)  # 1850 Juni 29 1850-06-29 valid
print(ht.normalize_date("28/8 74", "day month year").normalized_date)  # XX74-08-28
row = next(ht.row_records(page, {0: "birth"}))
print(row["fields"]["birth"]["readings"])
```

A cell can have several ordered readings. Pass a list per ID to retain alternatives. Only the first new candidate drives flags. An annotation carries `kind="annotated"` and its own source. A linked register value or a high confidence score never verifies a transcription.

## Write and restore

Each writer creates missing parent directories and defaults to `mode="error"` if the target exists.

```python
page.write.json(path="output/page.json")
restored = ht.from_json(Path("output/page.json").read_text(encoding="utf-8"))
assert restored == page
page.write.jsonl(path="output/cells.jsonl")
page.write.csv(path="output/cells.csv")
page.write.page_xml(path="output/page.xml")
```

| Format | Preserves | Limits |
|---|---|---|
| JSON | Complete restorable page, grids, refused positions, readings and linked values | One page per file. May contain sensitive information |
| JSONL | Nested cell, row or reading records | Omits grids and linked register values |
| CSV | Same projections with JSON for nested columns | Parse nested fields explicitly |
| Arrow / Parquet | Typed nested records, including empty tables | Optional PyArrow. Same omissions as JSONL |
| PAGE XML 2019 | Table and cell roles, spans, alternatives, scores and custom metadata | Rounded coordinates. Other tools can discard custom fields |

Use `overwrite` to replace a file, `ignore` to leave an existing target alone, and `append` to add compatible records. CSV and JSONL validate and rewrite the stream atomically. Parquet appends a new part in a dataset directory. JSON and XML reject append. Use one writer per target.

### Arrow and Parquet

With the `arrow` extra installed, export one file per level. The append example reuses the scan as a second logical page.

```python
import pyarrow.parquet as pq

table = page.to_arrow()
print(table.select(["page_id", "row_index", "col_index"]).slice(0, 3))
page.write.parquet(path="output/cells.parquet", level="cell")
page.write.parquet(path="output/rows.parquet", level="row")
page.write.parquet(path="output/readings.parquet", level="reading")
second = ht.detect_cells(source, document_id=page.document_id, page_id="folio-008")
for item in (page, second):
    item.write.parquet(path="output/register", mode="append")
print(pq.read_table("output/register", columns=["cell_id"]).num_rows)
```

For example, query the single file with [DuckDB](https://duckdb.org/) in an environment with `duckdb` installed.

```sql
SELECT page_id, table_index, count(*) AS cells
FROM read_parquet('output/cells.parquet')
GROUP BY page_id, table_index;
```

## Read the records

An abbreviated projection from [external_results.py](examples/external_results.py) shows the birth strip on printed row 24. One crop spans three columns. The reading belongs to that strip.

```json
{"page_id":"07393-f007","table_index":0,"row_index":23,"col_index":3,"col_span":3,
 "box":[777,1272,904,1324],"flags":[],
 "readings":[{"kind":"predicted","text":"1850 Juni 29","normalized_date":"1850-06-29",
 "model_id":"Riksarkivet/swedish-lion-trocr-large-handwritten-char",
 "model_version":"211e6b9c","confidence":0.993}]}
```

The named projection from `ht.row_records` groups readings by field. This excerpt omits IDs and metadata.

```json
{"row_index":23,"status":"unverified","fields":{"birth":{"readings":[
 {"text":"1850 Juni 29","normalized_date":"1850-06-29","confidence":0.993}]}}}
```

| Writer fields | Type and meaning |
|---|---|
| `document_id`, `page_id`, `cell_id` | Strings. Keep the original cell key for prediction joins |
| `image_sha256`, `geometry_id`, `run_id` | Image digest, geometry fingerprint and optional processing label |
| `table_index`, `row_index`, `col_index` | Zero-based integers. Spans start at one |
| `box`, `polygon` | Pixel bounds and four clockwise x/y pairs from upper left |
| `provenance`, `flags` | Structure method and history, list of review signals |
| `readings` | Ordered structs. Empty means unread. A null score means unknown |

[Schema, compatibility and resume rules](docs/exchange.md) · [Python API](docs/api.md) · [Examples](examples/README.md)

## Process a volume

The example uses the generated scan. For a volume, pass `Path("images").glob("*.png")` as `sources`. Repeating a batch skips completed pages with unchanged inputs and intact output. Repeating an append adds duplicates.

```python
from pathlib import Path
import htr_tables as ht

report = ht.process_batch(
    sources=[Path("runs/example/page.png")],
    path="output/volume-07393",
    document_id="volume-07393",
    run_id="run-001",
    resume=True,
)
print(report.successful, report.failed, report.skipped)
for result in report.pages:
    if result.error:
        print(result.source, result.error)
```

The [batch example](examples/batch_processing.py) demonstrates two consecutive runs. The manifest lists the current inputs and per-page outcomes. Keep this output directory dedicated to the volume.

## Use HTRflow

Install in a separate environment. On Windows replace `bin/python` with `Scripts/python.exe`. The [adapter example](scripts/htrflow_example.py) runs an actual HTRflow pipeline with a simulated reader and validates PAGE XML without downloading weights.

```sh
uv venv --python 3.12 tmp/htr
uv pip install --python tmp/htr/bin/python . "htrflow @ git+https://github.com/AI-Riksarkivet/htrflow@ad686f558be9dbe9bfa619dd3572f6bafc785a06"
tmp/htr/bin/python scripts/htrflow_example.py
```

With a recognition-only pipeline, attach the original geometry once per fresh document. This example uses the same simulated reader from the checkout. Run it from the repository root after generating the sample page.

```python
import htr_tables as ht
from htrflow.document import Document
from htrflow.pipeline import steps
from htrflow.pipeline.pipeline import Pipeline
from scripts.htrflow_example import Pretended

source = "runs/example/page.png"
geometry = ht.detect_cells(source)
document = Document(source)
ht.attach_cells(geometry, document)
pipeline = Pipeline([steps.TextRecognition(Pretended(), batch_size=8)])
result = ht.collect_readings(
    geometry,
    pipeline.run(document),
    source="simulation",
    model_id="pretended",
    model_version="1",
    alternatives=True,
)
print(len(result.cells))
```

For saved geometry call `ht.register_htrflow()` before loading YAML with `TableCells`. Choose either this step or direct attachment. See the [integration guide](docs/htrflow-cells.md) and [pipeline example](examples/htrflow_pipeline.py).

## Redaction

Opt-in helpers `ht.RedactionPolicy`, `ht.redact`, `ht.redact_cells`, `ht.mask_image`, `ht.write_masked_image` and `ht.sanitize_for_sharing` provide deterministic personal data detection and redaction for structured records and scan pixels without mutating inputs or adding mandatory dependencies. Column selection redacts any cell whose span `[col, col + col_span)` intersects a selected column—including merged, empty and unread cells—sanitising all alternative readings, date normalisations, linked register values and annotated grid text while producing a PII-free `RedactionReport`. Masking structured text does not mask image pixels, and masking an image does not remove structured text.

Automated redaction is a technical safeguard and does **not** guarantee anonymisation or GDPR compliance. Handwriting crossing cell boundaries, missed or refused cells, layout shifts, OCR errors and indirect identifiers require calibrated padding and human review. Run `uv run --locked --no-dev python examples/redaction_demo.py` for a synthetic end-to-end demonstration, and see the [Personal Data Detection and Redaction guide](docs/redaction.md).

## Research and limitations

When a date is legible, can we still assign it to the wrong person? The research compares supplied cells with automatic segmentation.

- **Finnish migration records.** On 4,063 annotated dates and date fragments, a published reader matched all digits in 64.1% of supplied cells. With automatic segmentation, 59.3% matched. Requiring the right person and variable reduced this to **51.8%**. [Experiment](docs/experiments/0033-reading-dates.md) · [Measurements](benchmark/reading-1.5.7.json)
- **Swedish DARE dates.** On 1,775 labelled cells from 31 reserve volumes, restricting the same reader to valid dates raised whole-date agreement from 78.0% to 86.8%. These crops bypass page layout. [Experiment](docs/experiments/0045-weights-on-the-way.md) · [Predictions](results/domain-adaptation/new-swedish-dates.csv)
- **Stockholm application.** Rules for this form locate cells. Swedish Lion reads birth dates through HTRflow. A separate reader handles names and occupations. All 405 rows come from one volume. [Independent transcription is pending](docs/experiments/swedish-validation-protocol-v1.md).

Finnish development folds have informed design decisions. The Finnish test split remains sealed. No institution, including Riksarkivet, SwedPop or Stockholms stadsarkiv, commissioned or endorsed this project.

## Further documentation

```mermaid
flowchart LR
    A[Source image] --> B[CPU detection or external geometry]
    B --> C[Structured cells]
    C --> D[Optional external reader or HTRflow]
    D --> E[Validation and optional normalization]
    C --> E
    E --> F[Structured export and review]
```

[Development and tests](CONTRIBUTING.md) · [Documentation](docs/README.md) · [Stockholm records](docs/person-records.md) · [Local overlays](docs/ledger.html)

| Question | Start here |
|---|---|
| Which findings held up? | [Report](docs/research/report.md) · [Results](results/README.md) · [Evidence audit and priorities](docs/research/review.md) |
| What can I reuse? | [Architecture](docs/architecture.md) · [Integration](docs/integration.md) · [Field records](docs/person-records.md) |
| How were comparisons made? | [Experiments](docs/experiments/README.md) · [Metrics](docs/evaluation.md) · [Model cards](docs/models/README.md) · [Prior work](docs/research/related-work.md) |
| What can I reproduce? | [Data and rights](docs/datasets/registry.md) · [Engineering](docs/engineering.md) · [Compute](docs/cloud.md) · [History](docs/history.md) · [Sprints](docs/sprints/README.md) |

Code and documentation are [Apache-2.0](LICENSE), subject to [notices](NOTICE). Third-party works retain their licences. Finnish scans and crops cannot be redistributed.
