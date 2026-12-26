# Personal Data Detection and Redaction

Opt-in, deterministic personal data detection, structured sanitisation and image pixel masking for historical tables and recognition results. Uses only the core library dependencies (Python standard library, NumPy and OpenCV). No models are downloaded and no document content is transmitted externally.

> **Important scope boundary:** Automated redaction is a technical safeguard to reduce accidental disclosure. It does **not** guarantee anonymisation or automatic GDPR compliance. Under EDPB Guidelines 01/2025 and IMY guidance, pseudonymised or partially masked records remain personal data whenever re-identification remains possible through retained keys, auxiliary registers or unredacted scans.

## Quick usage

Masking structured text does **not** automatically mask image pixels, and masking an image does **not** automatically remove structured text. Apply both when releasing both data and scans.

### Simple usage

```python
import htr_tables as ht

redacted = ht.redact_cells(page, columns=[0, 1])
masked = ht.mask_image(image, redacted, padding=6)
ht.write_masked_image(masked, "output/redacted.png")
```

### Policy-based usage with audit report and sharing export

```python
import htr_tables as ht

policy = ht.RedactionPolicy(
    columns=[0, 1],
    swedish_pnr=True,
    email=True,
    phone=True,
    mode="conservative",
    mask_padding=6,
    mask_expand_factor=0.1,
)

result = ht.redact(
    page,
    policy=policy,
    image=image,
    source_path="scan.png",
    verify_image_identity=True,
)
print(result.report.to_dict())

shared = ht.sanitize_for_sharing(
    result.page,
    document_id="shared-doc-001",
    page_id="shared-page-001",
)
shared.write.parquet("output/redacted.parquet")
ht.write_masked_image(result.masked_image, "output/redacted.png")
```

Run the self-contained synthetic demonstration without external data:

```sh
uv run --locked --no-dev python examples/redaction_demo.py
```

## Detection categories and modes

All content detectors are individually opt-in (`False` by default) so historical dates, occupations, volume numbers and archival references are never altered unless requested.

| Category | Option | Validation and scope |
|---|---|---|
| Column policy | `columns`, `table_columns` | Redacts every cell whose column span `[col, col + col_span)` intersects a selected column, including merged, empty and unread cells |
| Swedish personal & coordination numbers | `swedish_pnr=True` | Supports `YYMMDD-XXXX`, `YYYYMMDD-XXXX`, `+`, compact and spaced forms, plus coordination numbers (`day + 60`). Calendar and Luhn validated in `standard` mode |
| Email addresses | `email=True` | Bounded email pattern |
| Telephone numbers | `phone=True` | Swedish domestic (`07x`, `08`, regional prefixes) and international (`+` / `00`) with length checks; avoids historical date-like pairs such as `08-1844` |
| IBAN | `iban=True` | ISO 13616 country length and ISO 7064 Mod 97-10 checksum |
| Swedish postal codes | `postal_code=True` | Requires explicit context (`SE-123 45`, `postnr 123 45`, or `123 45 <Capitalised Locality>`) to avoid matching ledger numbers |
| Date of birth | `date_of_birth=True` | Explicit opt-in only; matches explicit birth context (`född`, `f.`, `dob`, `born`) and readings carrying `normalized_date` |
| Custom patterns | `patterns={name: regex}` | Organisation-specific references or identifiers; reported under `pattern:<name>` |
| External detector | `detector=fn` | Any callable `str -> Iterable[(start, end)]`; offsets are validated strictly and exceptions fail closed without echoing raw text |

### Standard vs conservative mode (`mode=`)

- **`standard` (default):** Prioritises validated matches (e.g., calendar-valid and Luhn-valid Swedish personal/coordination numbers).
- **`conservative`:** Adds bounded OCR/HTR error tolerance (`O/o -> 0`, `I/l -> 1`, `S/s -> 5`, `B -> 8`, at most 2 substitutions per candidate, valid calendar date required) and flags plausible separator-delimited numbers with broken check digits as **suspected** matches (`suspected_personal_number`, `suspected_coordination_number`).
  - Original readings are **never** silently corrected or reconstructed.
  - Suspected matches are counted separately from validated matches in `RedactionReport` and added to `result.review_items`.
  - `action_on_suspected="redact_and_review"` (default) redacts suspected cells and queues them for review; `"review_only"` queues them without modifying text.

## Merged cells and multi-table support

Column-based redaction evaluates half-open span intersection `[cell.col, cell.col + cell.col_span)`. A merged cell starting at column `0` with `col_span=2` spans columns `0` and `1` and is therefore redacted **in full** whenever `columns=[1]` is supplied. Use `table_columns={0: [0], 1: [2]}` when different tables on a page have different column schemas. Geometry, spans, identifiers, provenance and the input page remain unchanged.

## Image masking and EXIF handling

- `ht.mask_image` uses **opaque pixel replacement** (`cv2.fillPoly`)—never blur, pixelation or reversible overlays—and always returns a new array without modifying the input.
- Image dimensions are always validated against `page.width` and `page.height`.
- Cryptographic identity verification (`image_identity_verified=True` in `RedactionReport`) happens **only** when `source_path` is verified against a file-backed `page.image_sha256` or when `verify_identity=True` verifies a decoded array digest on an array-backed page. Dimension checks alone never set `image_identity_verified=True`.
- Polygons are expanded outward by `padding + expand_factor * local_cell_height` pixels to accommodate rotated quadrilaterals and handwriting ascenders/descenders, and clipped cleanly to image bounds.
- `ht.write_masked_image` encodes raw pixel arrays via OpenCV and publishes atomically, stripping EXIF tags, XMP/IPTC blocks and embedded JPEG thumbnails from source scans.

## Structured exports and sharing separation

When a cell is redacted, **all** primary and alternative readings, `normalized_date` / `date_status` / `date_layout`, linked `RegisteredValue` entries (`.value` and `.record`) and matching annotated `Grid.table.cells[*].text` are sanitised so personal data cannot leak through JSON, JSONL, CSV, PAGE XML, Arrow or Parquet. Single-reading cells triggered directly on their text use span-level replacement; cells with multiple readings or triggered via `normalized_date` / `registered` are conservatively redacted in full across every candidate so OCR-corrupted or shifted spans cannot survive in another alternative.

- **Internal archival records (`result.page`):** Retain `document_id`, `page_id`, `image_filename`, `image_sha256`, `run_id`, `geometry_id` and `provenance` for traceability.
- **Sharing-oriented exports (`ht.sanitize_for_sharing(result.page, ...)`):** Applies an explicit metadata allowlist—replacing `document_id` and `page_id` with non-reversible random tokens (or caller-supplied synthetic IDs for multi-page joins), stripping `image_filename`, `image_sha256` (unless `keep_image_sha256=True`), `run_id`, `provenance.experiment` / `steps` / `references`, all `registered` values, annotated `Grid.table.cells`, `Reading.run_id`, and human annotator names in `Reading.source`. All exported record relationships (`cell_id`, `geometry_id`) stay internally consistent.

## Redaction reports and auditability

- `result.report` (`RedactionReport`) contains **aggregate counts only** (`cells_processed`, `cells_redacted`, `cells_requiring_review`, `unread_cells_redacted`, `validated_detections`, `suspected_detections`, `detections`, `policy_version`, `policy_fingerprint`, `mode`, `image_masked`, `image_identity_verified`, `failures`). It never contains original text, matched identifiers, filenames or source paths.
- `result.review_items` (`tuple[ReviewItem, ...]`) is a separate internal review queue holding `cell_id`, `(table, row, col)`, non-PII reason codes (`suspected_personal_number`, `unread_redacted_column`, `cut_writing_on_redacted_cell`, `outside_image_on_redacted_cell`) and redaction status.
- Policies can be stored and reloaded via `policy.to_dict()` / `RedactionPolicy.from_dict()` / `RedactionPolicy.from_json()` and carry a deterministic `policy.fingerprint()`.

## Optional Microsoft Presidio integration

External NER detectors such as [Microsoft Presidio](https://microsoft.github.io/presidio/) connect directly through the `detector` callback without adding mandatory dependencies or sending data externally:

```python
from presidio_analyzer import AnalyzerEngine
import htr_tables as ht

analyzer = AnalyzerEngine()


def presidio_sv(text: str) -> list[tuple[int, int]]:
    hits = analyzer.analyze(text=text, language="sv", score_threshold=0.5)
    return [(hit.start, hit.end) for hit in hits]


policy = ht.RedactionPolicy(swedish_pnr=True, mode="conservative")
result = ht.redact(page, policy=policy, detector=presidio_sv)
```

Modern Swedish NER models are trained on contemporary text and have **unverified accuracy on 19th-century historical spelling, abbreviations and HTR errors**. Validate on your own material and combine with column-based redaction and human review.

## Batch processing

Pass `redaction=policy` (and optionally `detector=...`) to `ht.process_batch`:

- The policy version and `policy.fingerprint()` are included in `config_id` and every page checkpoint. Unredacted outputs are never reused as redacted outputs, and changing the policy automatically triggers reprocessing.
- Running an unredacted batch into a previously redacted volume directory raises `ValueError`.
- Redaction fails closed: if detection or redaction fails on a page, no unredacted output is written and any stale output/checkpoint for that page is removed.
- `manifest.json` remains a **private** processing manifest (contains local source paths); `redaction_report.json` stores the safe aggregate summary without paths or PII.

## Remaining limitations and recommended review

1. **Handwriting crossing boundaries:** Historical ascenders, descenders and flourishes routinely cross ruling lines into neighbouring cells (`cut_writing`). Calibrate `mask_padding` and `mask_expand_factor` for scan DPI and row height, and inspect masked scans visually; overflowing strokes can also be read by OCR into adjacent unredacted cells.
2. **Refused or missed geometry:** Positions in `page.refused` or tables missed by detection have no `ExtractedCell` and are **not** masked by `mask_image`. Column shifts can place sensitive entries outside selected `columns`.
3. **OCR/HTR errors:** Severe recognition errors can still evade even `conservative` pattern rules.
4. **Indirect identification:** Combinations of non-redacted fields (dates, occupations, rare locations) or preserved metadata can still indirectly identify individuals in small cohorts.
5. **External files:** Redacting a `CellPage` never deletes or alters previously written unredacted files, caches or source scans on disk.
