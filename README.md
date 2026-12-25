# htr-tables

A model-agnostic Python toolkit for historical tables with an optional [HTRflow](https://github.com/AI-Riksarkivet/htrflow) extension. Keep the table, row, column, source polygon and reader together so a disputed value can be traced back to the scan. Use the CPU detector or supply your own geometry.

![Local viewer with row 24 highlighted and the handwritten birth date beside two conflicting readings](docs/figures/ledger_preview.png)

*Stockholms stadsarkiv, Rotemansarkivet, ledger 07393, folio 7 via [Stockholmskällan](https://stockholmskallan.stockholm.se/post/8502), CC BY. Crops and overlays added. Swedish Lion read day 29 with a score of 0.993. An AI assistant read 27. Neither is a human reference.*

**Available with the core install** · Ruled-table detection, cell crops, external predictions, quality flags, date parsing and JSONL or PAGE XML export. Live recognition requires a reader and its weights. Experimental project models are optional.

## Quickstart

With [uv](https://docs.astral.sh/uv/) and Python 3.12, run

```sh
git clone https://github.com/korv9/htr-tables.git
cd htr-tables
uv run --locked --no-dev python examples/quickstart.py
```

If uv is installed as a Python module but missing from PATH, use `python -m uv run --locked --no-dev python examples/quickstart.py`.

Open **`runs/quickstart/preview.html`** locally. Switch between rows 8 and 24, then compare the recognition strip with a single cell. Expand the row data to find the original coordinates and readings.

The example locates 27 rows and the first seven columns on a real scan using rules for this particular form. It checks all 189 cell outlines against saved corners before joining **precomputed, unverified** readings. No model download, GPU or credentials. [Examples and file formats](examples/README.md)

## Try it without data

```sh
uv run --locked --no-dev python scripts/example.py
uv run --locked --no-dev python examples/custom_document.py --input runs/example/page.png --output runs/custom
```

Replace the input with your own ruled scan. The general detector needs visible ruling lines. Missing lines can merge rows. Check the overlay before recognising text.

## Install in another project

Build with `uv build --wheel` from the checkout. Copy the wheel from `dist/` into a separate application directory. In that directory, create a fresh environment and explicitly target its interpreter. On Windows use `.venv/Scripts/python.exe` in place of `.venv/bin/python`.

```sh
uv venv --python 3.12
uv pip install --python .venv/bin/python htr_tables-0.0.1-py3-none-any.whl
.venv/bin/python -c "from htr_tables import api; print(api.normalize_date('28/8 74', 'day month year').normalized_date)"
```

Expect `XX74-08-28`. Examples and the scan stay in the checkout. See the [API reference](docs/api.md#public-interface) for in-memory use.

## Python API

After creating the drawn page above, run this in the project environment.

```python
from htr_tables import api

page = api.detect_cells("runs/example/page.png", document_id="book", page_id="page")
print(len(page.grids), len(page.cells))
api.write_jsonl(api.cell_records(page, "trial"), "runs/example/trial.jsonl")
```

- **Bring your own models.** Map detector output to `ExtractedCell` and reader output to `Reading`. Run `uv run --locked --no-dev python examples/external_results.py` to see [the exchange format](docs/api.md#external-models) without running either model.
- **Detect once, read repeatedly.** Save `api.to_json(page)` and restore with `api.from_json`. [Python API and custom geometry](docs/api.md)
- **Connect HTRflow.** Call `api.register()` before loading a pipeline with `TableCells`, or attach a page in memory. HTRflow runs the reader you supply. Our adapter matches predictions to cells. Optional `GuidedDates` constrains decoding for known layouts. [Installation and tested versions](docs/htrflow-cells.md)
- **Export.** Use `api.row_records` with an explicit column mapping for analysis and `api.page_xml` for PAGE 2019 table roles. Retain the full page JSON for provenance.

The library runs independently of the research environment. See the [documentation index](docs/README.md) and [development and testing guide](CONTRIBUTING.md). This is an independent project with no institutional affiliation or endorsement.

[Inspect the overlays locally](docs/ledger.html) or [follow both rows here](docs/person-records.md) · [Inspect all 405 unverified rows](results/rotemansarkivet/records.csv) · [Research report](docs/research/report.md)

## Where information is lost

When a date is legible, can we still assign it to the wrong person? The research compares supplied cells with automatic segmentation.

- **Finnish migration records.** On 4,063 annotated dates and date fragments, a published reader matched all digits in 64.1% of supplied cells. With automatic segmentation, 59.3% matched. Requiring the right person and variable reduced this to **51.8%**. [Experiment](docs/experiments/0033-reading-dates.md) · [Measurements](benchmark/reading-1.5.7.json)
- **Swedish DARE dates.** On 1,775 labelled cells from 31 reserve volumes, restricting the same reader to valid dates raised whole-date agreement from 78.0% to 86.8%. These crops bypass page layout. [Experiment](docs/experiments/0045-weights-on-the-way.md) · [Predictions](results/domain-adaptation/new-swedish-dates.csv)
- **Stockholm application.** Rules for this form locate cells. Swedish Lion reads birth dates through HTRflow. A separate reader handles names and occupations. All 405 rows come from one volume. [Independent transcription is pending](docs/experiments/swedish-validation-protocol-v1.md).

Finnish development folds have informed design decisions. The Finnish test split remains sealed. No institution, including Riksarkivet, SwedPop or Stockholms stadsarkiv, commissioned or endorsed this project.

## Inspect the evidence

| Question | Start here |
|---|---|
| Which findings held up? | [Report](docs/research/report.md) · [Results](results/README.md) · [Evidence audit and priorities](docs/research/review.md) |
| What can I reuse? | [Architecture](docs/architecture.md) · [Integration](docs/integration.md) · [Field records](docs/person-records.md) |
| How were comparisons made? | [Experiments](docs/experiments/README.md) · [Metrics](docs/evaluation.md) · [Model cards](docs/models/README.md) · [Prior work](docs/research/related-work.md) |
| What can I reproduce? | [Data and rights](docs/datasets/registry.md) · [Engineering](docs/engineering.md) · [Compute](docs/cloud.md) · [History](docs/history.md) · [Sprints](docs/sprints/README.md) |

Code and documentation are [Apache-2.0](LICENSE), subject to [notices](NOTICE). Third-party works retain their licences. Finnish scans and crops cannot be redistributed.
