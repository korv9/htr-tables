# htr-tables

**From handwritten historical tables to structured data.**

A Python library for extracting and processing tabular information from historical documents. Use it independently or integrate it into an existing [HTRflow](https://github.com/AI-Riksarkivet/htrflow) pipeline.

```bash
pip install git+https://github.com/korv9/htr-tables.git
```

- [**Detect**](#detect) tables, rows, columns and cells.
- [**Transcribe**](#transcribe) handwriting with HTRflow or custom models.
- [**Structure**](#structure) extracted text into individual records.
- [**Review**](#review) predictions alongside the original scan.
- [**Redact**](#redact) sensitive information in text and images.
- [**Export**](#export) structured datasets in standard formats.
- [**Scale**](#scale) processing across entire historical volumes.

*CPU-based table detection. Optional handwriting recognition. No external API required.*

![Overview of htr-tables: historical register scan from Rotemansarkivet ledger 07393 folio 7, detected table cells with row 24 selected, and corresponding extracted record fields](docs/figures/readme_overview.png)

## Quickstart

Try htr-tables on a historical population register from Stockholm's city archives.

```bash
git clone https://github.com/korv9/htr-tables.git
cd htr-tables
uv run --locked --no-dev python examples/quickstart.py
```

Open `runs/quickstart/preview.html` in your browser to explore the detected cells and precomputed transcriptions.

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/). No GPU, credentials or model downloads required for this example.

## Detect

Identify the structure of ruled tables in scanned historical documents. Extract individual cells while preserving their exact position on the original page.

![Side-by-side comparison of the original historical register scan and detected table cells on Rotemansarkivet ledger 07393 folio 7](docs/figures/readme_detection.png)

```python
import htr_tables as ht

page = ht.detect_cells("register.png")

for cell in page.cells:
    print(cell.row, cell.col, cell.box)
```

The built-in detector runs on CPU using NumPy and OpenCV. You can also supply cell coordinates from your own table detection model.

[Detection and geometry](docs/api.md)

## Transcribe

Read handwritten entries using HTRflow or your own recognition model. Each prediction remains connected to its original cell, row and column.

![Extracted handwritten name, occupation and birth date cell crops from Rotemansarkivet ledger 07393 folio 7 with corresponding unverified model predictions](docs/figures/readme_transcription.png)

- Extract individual cell images for recognition.
- Preserve alternative transcriptions and confidence scores.
- Apply constrained decoding to handwritten dates.
- Record the recognition model and version for each prediction.

Handwriting recognition is optional. The core library works independently of the recognition model.

[HTRflow integration](docs/htrflow-cells.md) · [Custom recognizers](docs/api.md)

## Structure

Reconstruct individual records from handwritten table cells. Map columns to named variables while preserving the original transcription and its source coordinates.

![Highlighted row 24 from Rotemansarkivet ledger 07393 folio 7 aligned above its extracted structured record table](docs/figures/readme_structure.png)

```python
records = ht.row_records(
    page,
    {0: "name", 1: "occupation", 3: "birth"},
)
```

Historical dates can be normalized while retaining the original text and incomplete information.

| Original transcription | Normalized date |
|---|---|
| 1850 Juni 29 | 1850-06-29 |
| 28/8 74 | XX74-08-28 |

Every record retains its connection to the source document, page and table position.

[Data model and schemas](docs/exchange.md)

## Review

Inspect uncertain predictions alongside the original handwriting. Compare alternative readings and trace individual values back to their location on the scanned page.

![Visual inspection of a low-confidence cell in Rotemansarkivet ledger 07393 folio 7 row 25 showing the page context, enlarged handwriting crop, model prediction, confidence and quality flags](docs/figures/readme_review.png)

- Inspect individual cells in their original context.
- Compare alternative transcription candidates.
- Identify low-confidence predictions and invalid dates.
- Review uncertain table boundaries.

Human annotations and model predictions remain distinguishable throughout the workflow.

[Examples and visual inspection](examples/README.md)

## Redact

Detect and mask sensitive information in structured records and scanned documents before sharing.

![Before-and-after personal data redaction on a synthetic table showing masked image regions and redacted structured text values](docs/figures/readme_redaction.png)

```python
policy = ht.RedactionPolicy(
    columns=(0, 1),
    swedish_pnr=True,
    email=True,
    phone=True,
)

redacted = ht.redact(page, policy=policy)
```

- Mask entire columns, including merged and unread cells.
- Detect Swedish personal identity numbers, email addresses and telephone numbers.
- Detect IBANs, postal codes and dates of birth.
- Define custom detection patterns.
- Mask sensitive image regions and generate redaction reports.

Text redaction and image masking can be applied separately. Automated redaction requires human review and does not guarantee anonymisation.

[Redaction guide](docs/redaction.md) · [Runnable example](examples/redaction_demo.py)

## Export

Export structured records for statistical analysis, archival workflows and downstream data pipelines.

```python
page.write.csv(path="output/cells.csv")
page.write.json(path="output/page.json")
page.write.jsonl(path="output/cells.jsonl")
page.write.parquet(path="output/cells.parquet")
page.write.page_xml(path="output/page.xml")
```

| Format | Use case |
|---|---|
| CSV | Spreadsheets and statistical analysis |
| JSON | Complete document preservation and restoration |
| JSONL | Record-oriented data processing |
| Apache Arrow | In-memory columnar processing |
| Parquet | Analytical datasets and data pipelines |
| PAGE XML | Document analysis and archival workflows |

Arrow and Parquet require PyArrow.

Query exported records directly with DuckDB.

```sql
SELECT
    document_id,
    page_id,
    COUNT(*) AS cells
FROM read_parquet('output/cells.parquet')
GROUP BY document_id, page_id;
```

[Export formats and interoperability](docs/exchange.md)

## Scale

Process entire historical volumes with resumable batch processing and page-level error reporting.

![Batch processing across four distinct folios of Rotemansarkivet ledger 07393 with detected table structures and measured resume outcomes](docs/figures/readme_batch.png)

```python
from pathlib import Path

report = ht.process_batch(
    sources=Path("images").glob("*.png"),
    path="output/volume",
    document_id="volume-07393",
    resume=True,
)
```

- Process multiple scanned pages in a single run.
- Resume interrupted processing.
- Skip unchanged, successfully processed pages.
- Identify and retry failed pages.
- Track processing outcomes through manifests.

[Batch processing example](examples/batch_processing.py)

## Research

**Can a handwritten date be read correctly but assigned to the wrong person?**

The research behind htr-tables investigates how table detection, handwriting recognition and record reconstruction affect the reliability of historical datasets.

### Table structure and recognition accuracy

An evaluation on 4,063 annotated dates and date fragments from Finnish migration records measured how recognition performance changes across processing stages.

| Evaluation stage | Exact digit agreement |
|---|---:|
| Recognition using supplied cells | 64.1% |
| Recognition using automatic segmentation | 59.3% |
| Correct reading, person and variable | 51.8% |

These results illustrate how structural errors can affect historical records even when handwriting is recognized correctly.

[Experiment](docs/experiments/0033-reading-dates.md) · [Measurements](benchmark/reading-1.5.7.json)

### Handwritten date recognition

Restricting recognition to valid date formats improved whole-date agreement on 1,775 labelled Swedish date cells from 31 held-out volumes.

| Recognition method | Exact date agreement |
|---|---:|
| Standard recognition | 78.0% |
| Constrained date decoding | **86.8%** |

![Comparison of standard recognition and constrained date decoding on five held-out Swedish date cells from the DARE dataset](docs/figures/readme_dates.png)

This experiment evaluates recognition on individual cell crops, independently of page segmentation.

[Experiment](docs/experiments/0045-weights-on-the-way.md) · [Predictions](results/domain-adaptation/new-swedish-dates.csv)

### Historical population registers

The Stockholm application combines table reconstruction, handwritten date recognition and structured record extraction across 405 rows from a volume of Rotemansarkivet.

The application uses form-specific detection rules. Independent human transcription is pending.

[Stockholm field records](docs/person-records.md) · [Research report](docs/research/report.md)

## Installation

Requires Python 3.12 or later.

The core library depends on NumPy and headless OpenCV.

### Install from GitHub

```bash
pip install git+https://github.com/korv9/htr-tables.git
```

With Arrow and Parquet support:

```bash
pip install "htr-tables[arrow] @ git+https://github.com/korv9/htr-tables.git"
```

### From source

```bash
git clone https://github.com/korv9/htr-tables.git
cd htr-tables
uv sync --locked --no-dev
```

### With Arrow and Parquet support

```bash
uv sync --locked --no-dev --extra arrow
```

### Install in another project

Build the Python package from the repository root.

```bash
uv build --wheel
```

Install the resulting wheel in your application environment.

```bash
uv pip install /path/to/htr_tables-0.0.1-py3-none-any.whl
```

HTRflow integration and research dependencies are optional.

## Documentation

| Guide | Description |
|---|---|
| [Python API](docs/api.md) | Public functions and data structures |
| [Examples](examples/README.md) | Runnable examples |
| [HTRflow integration](docs/htrflow-cells.md) | Recognition pipelines |
| [Redaction](docs/redaction.md) | Sensitive data detection and masking |
| [Data formats](docs/exchange.md) | Schemas and interoperability |
| [Architecture](docs/architecture.md) | System design |
| [Experiments](docs/experiments/README.md) | Research methodology and results |
| [Model registry](docs/models/README.md) | Models and evaluations |
| [Datasets](docs/datasets/registry.md) | Data sources and usage permissions |
| [Contributing](CONTRIBUTING.md) | Development guidelines |

## License

[Apache License 2.0](LICENSE) · [NOTICE](NOTICE)

Historical documents, third-party datasets and recognition models retain their respective licences.

Historical register examples courtesy of Stockholms stadsarkiv, Rotemansarkivet, via [Stockholmskällan](https://stockholmskallan.stockholm.se/post/8502), CC BY.

htr-tables is an independent open-source project with optional integration with [HTRflow](https://github.com/AI-Riksarkivet/htrflow).
