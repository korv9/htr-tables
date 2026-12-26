# Examples

Run from the checkout root. The first three examples use Python 3.12, NumPy and headless OpenCV. Use `python -m uv run` instead of `uv run` if uv is installed as a Python module outside PATH. Always specify the target interpreter when installing a wheel.

## Inspect a real page

```sh
uv run --locked --no-dev python examples/quickstart.py
```

Open `runs/quickstart/preview.html`. The scan and predictions are embedded. Keep adjacent files for the export links. Treat the HTML as a copy of the source and its data. The example can refresh its own marked directory for the same page ID and image digest. Keep the input outside that directory. Use a fresh `--output` for each input.

[Ledger 07393, folio 7](../results/rotemansarkivet/images/07393-f007.jpg) comes from Stockholms stadsarkiv, Rotemansarkivet, via [Stockholmskällan](https://stockholmskallan.stockholm.se/post/8502), CC BY. Crops and overlays added. The live form-specific detector checks the integer corners against [published geometry](../results/rotemansarkivet/cells.csv). A mismatch stops the join. This is a consistency check. It cannot establish that a row boundary is correct.

The example joins [existing readings](../results/rotemansarkivet/records.csv) and [selected AI comparisons](../results/rotemansarkivet/birth-dates-by-reader.csv). In the viewer, row 8 shows agreement, row 24 a disputed day and row 27 an empty first-column reading. Check for writing crossing a rule. The displayed row numbers start at one. File indices start at zero.

| File | Contents |
|---|---|
| `cells.png` | Detected outlines on the scan |
| `07393-f007.json` | Restorable CellPage, including first-column readings. The CSV empty marker becomes an empty string |
| `cells.jsonl` | One cell per line, with polygon, source digest, flags and readings |
| `rows.jsonl` | 27 unverified rows. The birth reader saw a shifted strip spanning three cells. Its box, raw text, normalized date and source cell IDs live here only |
| `table.page.xml` | PAGE 2019 table roles and cell readings. Keep JSON for full precision and row-level fields |

## Import existing predictions

```sh
uv run --locked --no-dev python examples/external_results.py
```

This small [CSV adapter](external_results.py) reads image dimensions and one real strip from the published results. It constructs a cell spanning three columns, attaches the stored Swedish Lion prediction by ID and prints a cell and a logical row. The original row flags stay at row level. No model, segmentation, HTRflow or file output is involved. Replace CSV parsing with your own detector and reader outputs using the [same contracts](../docs/api.md#external-models).

## Process a ruled page

```sh
uv run --locked --no-dev python scripts/example.py
uv run --locked --no-dev python examples/custom_document.py --input runs/example/page.png --output runs/custom
```

Replace the input with a single upright JPEG or PNG. The preview uses grayscale. The exports above use the input stem for the page JSON, numeric column keys and no recognition. The line detector can miss broken rules, merge rows, split a single grid into two tables or confuse decoration with lines. It does not infer a field schema. No usable cells produces an error. Learned research methods require separate weights.

## Normalize or read dates

```sh
uv run --locked --no-dev python examples/guided_dates.py
```

This parses illustrative strings only. To run live constrained recognition on row 24, run the quickstart first and use the [HTRflow environment](../docs/htrflow-cells.md#the-optional-test) below. Commands use POSIX paths. The optional fetch downloads about 2 GB of Swedish Lion files. Check [model terms](../src/htr_tables/readers.py) first. Skip it if the pinned files already exist under `models/readers` or `$HTR_MODELS/readers`.

```sh
tmp/htr/bin/python -c "from htr_tables.readers import fetch; fetch('lion')"
tmp/htr/bin/python examples/guided_dates.py --recognize
```

The example uses the stored strip box, reads the original pixels and prints a fresh prediction alongside its normalized value. The comparison text never enters decoding. See [constraints and failure modes](../docs/htrflow-cells.md#guided-dates).

## Read your own cells

In the optional environment, use a recognition-only pipeline. This command assumes you have supplied `register.png` and may download model weights to the Hugging Face cache.

```sh
tmp/htr/bin/python examples/htrflow_pipeline.py --input register.png --document book --pipeline examples/swedish_lion.yaml --source lion@211e6b9c --output runs/lion
```

This detects lines, attaches cells, runs HTRflow TextRecognition and writes `page.json`, `cells.jsonl`, `rows.jsonl` and `table.page.xml`. For fixed geometry add `--geometry runs/lion/page.json` and select a fresh output directory. Prior readings are retained. Pass `--sha256` with the original digest to detect changed bytes. For legacy pages without a digest, the page ID must match the input stem. Use a separate geometry-only page for independent comparisons. Select a reader suitable for the language and line count. Keep the source label consistent with the actual configuration.

See the [Python API](../docs/api.md) for in-memory processing, [Personal Data Detection and Redaction](../docs/redaction.md) for privacy controls and [format comparison](../docs/htrflow-cells.md#what-survives) for the model-free HTRflow example.

## Redact a synthetic register

```sh
uv run --locked --no-dev python examples/redaction_demo.py
```

Creates an invented ruled table with synthetic personal numbers (including OCR errors), emails, phone numbers, merged cells and unread cells. Separates private inputs (`runs/redaction-demo/private/`) from redacted, metadata-sanitised sharing outputs (`runs/redaction-demo/shared/`), writes a PII-free `redaction_report.json` and compares `standard` against `conservative` detection.

## Export and inspect a saved page

Run the quickstart first and choose an unused output path. The [format example](export_formats.py) checks each Parquet projection against the in-memory Arrow table and prints its schema.

```sh
uv run --locked --no-dev --extra arrow python examples/export_formats.py runs/quickstart/07393-f007.json --output runs/exports
```

## Detect a volume and resume

Put your PNG scans in a separate directory. The [batch example](batch_processing.py) processes the files twice so you can inspect skipped and failed pages. For a small synthetic input you can use the directory generated by `scripts/example.py`. Every PNG there, including any overlay, is treated as an input.

```sh
uv run --locked --no-dev python examples/batch_processing.py runs/example --output runs/volume
```
