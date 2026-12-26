# Page identity, record schemas and recovery

## Identity and migration

The full JSON document uses `schema="htr-tables/cells/1"`. Use `ht.from_json(text)` to read old and new pages. New optional fields default to null. The reader validates a stored geometry fingerprint when present. New JSON contains additional fields that older readers may reject. Retain the original image independently.

- File defaults use the first 24 hexadecimal characters of SHA-256 of the UTF-8 resolved POSIX-style path, with separate `doc-` and `page-` prefixes. This treats each file as a standalone document. A renamed file can get new IDs. Supply explicit IDs for portable joins and multi-page documents.
- `image_sha256` hashes file bytes. For uint8 arrays it hashes the Python shape tuple as UTF-8 followed by C-order bytes. This also supplies the default ID suffix for arrays. Identical arrays require explicit IDs to distinguish physical pages. Pass the original path for integration with a file-backed HTRflow document.
- `geometry_id` hashes dimensions, table outlines, boundaries, row lines, sorted cell locations, spans, original quadrilaterals and refused positions. Adding readings, flags or run labels leaves it unchanged. Changing one cell invalidates all prediction keys for that geometry.
- `page.cell_id(cell)` is an opaque key scoped to document, page, image digest and geometry with a readable table/row/column suffix. Preserve the key when sending crops to a reader. For external geometry supply the image digest at construction. Without it there is no image-content check. Metadata supplied by a caller cannot prove where a prediction came from.
- Old `page/t0/r0/c0` keys lack this scope. Reopen the original page and verify its document, scan and coordinates before migrating any separate results. New attachment rejects unscoped keys. The legacy register-inclusive `cell_export.records` keeps its old keys. Public `ht.cell_records` uses scoped keys and retains its flat eight-number polygon for compatibility. Avoid mixing this legacy projection with the new page writer schema.
- The original `path=` and positional inputs to `detect_cells` still work. Use exactly one input. All prediction operations return a new page. HTRflow attachment modifies its document.

## Analytical records

CSV, JSONL, Arrow and Parquet share `schema_version="htr-tables/records/1"`. See the [schema definitions](../src/htr_tables/writer.py). Strings use UTF-8, indices and spans are int64 and numeric scores and coordinates are float64 in Arrow. Lists and structs have explicit element types even when empty. Absence is null. CSV uses blank scalar fields for null and JSON for lists and structs. Preserve leading zeros when importing scalar IDs. Untrusted text should be imported as data with spreadsheet formula evaluation disabled.

| Level | One record per | Nested content |
|---|---|---|
| cell (default) | Accepted cell in page order | `readings` in original order |
| row | Table and starting row, including empty grid rows | `cells` in column order with nested readings |
| reading | Candidate or annotation, including empty text | `reading_index` and one `reading` with cell geometry |

For one immutable snapshot, key cells by `cell_id` and readings by `(cell_id, reading_index)`. Keep `run_id` with each snapshot when combining runs. Key a row by document, page, image digest, geometry, run, table and row index. Repeated append operations do not enforce uniqueness. Use distinct run labels to separate independent exports.

No placeholder reading is emitted for an unread cell. Spans belong to their starting place. For a named projection with nulls for missing fields, use `ht.row_records(page, columns, date_layouts=...)`. That application-specific mapping has a separate shape and always reports unverified status.

| Scope | Columns |
|---|---|
| All | schema_version, level, document_id, page_id, image_filename, image_width, image_height, image_sha256, geometry_id, run_id, geometry_origin, provenance, table_index, row_index |
| provenance | method, version, experiment, steps and references (lists of strings). Empty legacy strings indicate unspecified metadata |
| Cell | cell_id, col_index, row_span, col_span, box, polygon, geometry_confidence, flags, cell_state |
| Reading | text, kind, source, confidence, model_id, model_version, decoding_method, run_id, normalized_date, date_status, date_layout |

Coordinates use original decoded pixels with x increasing right and y down. Bounds are left, top, right, bottom. The polygon contains four [x, y] pairs clockwise from top left. Crops round outward and clip to the image. Indices start at zero and spans at one. Scores are in [0, 1] when supplied. Structure confidence, reader score and verification are distinct. Cell state is unknown without readings, empty if all texts are empty, otherwise text. Geometry origin is predicted, annotated or oracle. Use separate annotated readings for human review with a source and run identifier. No review decision or register link establishes independent verification.

`date_layout=` on attachment enables validation and retains the normalized candidate alongside its text. `check_dates=True` selects a layout from the writing. Prefer an explicit order on ambiguous forms. The public parser accepts exact month aliases including Febr., Sept., Septr., Oktb., Novb. and Decb. It checks the proleptic Gregorian calendar without calendar conversion. Unknown digits and uncertain tokens remain unresolved. Missing year digits use X when day and month are known. A missing day produces no normalized value. Invalid calendar dates retain their written components. A blank normalized string on the parser becomes null in records. The four statuses are valid, incomplete, invalid and unresolved. The first new candidate adds `no_date` if no day and month can be normalized and `doubtful_text` below the requested threshold. Earlier flags remain review history. Historical experiment scoring uses its original separate functions.

## Files and consumers

Single-page JSON includes linked values, complete grids and rejected locations. Restrict its distribution. Analytical projections and PAGE omit linked register values but can still contain personal data. `ht.redact` / `ht.redact_cells` sanitise matching cells—including any merged cell whose column span intersects selected `columns`—across all readings, normalised dates, linked register values and annotated grid cell text, while preserving geometry, identifiers and provenance. Use `ht.sanitize_for_sharing` to strip filenames, source hashes, archival IDs, annotator names and provenance references via an explicit allowlist for external sharing. `ht.mask_image` requires matching image dimensions, supports cryptographic `image_sha256` verification and fills the complete expanded polygon of every `"redacted"` cell; `ht.write_masked_image` writes EXIF-free images atomically. Automated redaction is a technical safeguard and does not guarantee anonymisation or GDPR compliance; see [Personal Data Detection and Redaction](redaction.md). PAGE uses integer coordinates, one TableRegion per populated table, TextRegion children, TableCellRole spans and indexed TextEquiv alternatives. The image basename can be overridden with `image_filename=`. Custom JSON includes structural provenance and reading metadata.

Writers stage files in the target directory. Error and ignore use exclusive hard-link creation on local filesystems. Overwrite replaces a single file. Text append checks existing headers, record shape, level and version and streams into a replacement. For repeated appends prefer Parquet. Use a fresh extensionless directory with append from the first page. Each append checks existing part schemas and adds one file. File append and directory overwrite are unsupported for Parquet. One writer owns a target. There is no transactional coordination across processes.

PyArrow can pass a table directly to Polars via `pl.from_arrow(table)` or to Pandas via `table.to_pandas()`. Nested fields can become object columns. Spark can use `spark.read.parquet(path)` and explode the readings array. DuckDB can query the files directly. The standard list and struct types are intended for Arrow consumers including Lance. Consumer-specific catalog rules and ingestion remain with the caller. A local check with PyArrow 27, pylance 15, Polars 2.2 and Pandas 3.1 used all three projections of the public quickstart. Lance preserved the Arrow values on read-back. Polars and Pandas returned matching row counts.

## Resuming a volume

`ht.process_batch` accepts local paths, deduplicates resolved inputs and sorts by path. It runs detection only. Use a new or empty output directory. A marker ties it to the supplied document ID. Each page has a restorable file under `pages/` and an atomic receipt under `checkpoints/`. Resume compares the document, page, run, detector revision and parameter digest, schema, OpenCV and NumPy versions, source SHA-256 and output SHA-256. A changed input, missing receipt or damaged file triggers replacement. Set `resume=False` to rerun all inputs. Bump the detector revision when changing detection defaults.

`manifest.json` is the latest completed invocation, including local source paths, output names and errors. A failed page can leave an older output on disk. Consume only successful or skipped entries from the current manifest. Omitting a source never deletes its old file. Changing the run ID replaces the previous output at the same path. Choose separate directories to retain multiple runs. The report counts newly successful, failed and skipped pages separately. A failure writing the manifest itself raises an error. Receipts survive interruption. No model execution, scheduling, remote storage or automatic retries occur within a call.

## Public interoperability evidence

Reviewed the following public revisions. These links document the boundary, without assuming access to an archive's deployment.

- [HTRflow document and region implementation](https://github.com/AI-Riksarkivet/htrflow/blob/ad686f558be9dbe9bfa619dd3572f6bafc785a06/src/htrflow/document.py) and [PAGE template](https://github.com/AI-Riksarkivet/htrflow/blob/ad686f558be9dbe9bfa619dd3572f6bafc785a06/src/htrflow/serialization/templates/page2019) use an image stem, region tree, annotations and Text alternatives. The adapter translates page coordinates to parent-relative polygons and tags the original cells. A local file digest check uses the pinned Document's image path when available. Model identity is supplied by the caller. Our [PAGE 2019](https://www.primaresearch.org/schema/PAGE/gts/pagecontent/2019-07-15/pagecontent.xsd) writer preserves table roles and the filename extension.
- [htrflow-batch streaming wrapper](https://github.com/AI-Riksarkivet/htrflow-batch/blob/8903519036c5a9601e2731d2032ed1906d5be87b/packages/wrapper/src/htrflow_batch/stream.py) tracks per-page outcomes and remote resume. Our local manifest is independent of its object storage and IIIF conventions.
- [Rask catalog writes](https://github.com/AI-Riksarkivet/rask/blob/a8e2fe62532c55bfca343cc9bd88fa9a35ba24e9/services/catalog/src/catalog/services/tables/writes.py) and [table creation](https://github.com/AI-Riksarkivet/rask/blob/a8e2fe62532c55bfca343cc9bd88fa9a35ba24e9/services/catalog/src/catalog/services/tables/creation.py) handle schema conversion and dataset identity. We provide Arrow data and leave catalog UUIDs, lineage stamps and Lance storage to the owner.
- [ra-atr architecture](https://github.com/AI-Riksarkivet/ra-atr/blob/c09a9782f641c78d33d769c30d2113bb137009d0/docs/architecture/index.md) describes crop recognition with text and confidence. Our unit of exchange is a positioned table cell, which may contain multiple lines. A line reader may require further segmentation.
