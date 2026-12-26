"""Supported entry points for ruled pages and cell exchange. No model or study is loaded."""

import hashlib
import json
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.baselines import M0PlusParams, predict_grey
from htr_tables.cell_export import (
    attach as attach_cells,
)
from htr_tables.cell_export import (
    collect_readings,
    page_xml,
    records,
    with_readings,
)
from htr_tables.cell_export import (
    register as register_htrflow,
)
from htr_tables.cells import (
    CellPage,
    ExtractedCell,
    Provenance,
    Reading,
    build,
    from_json,
    to_json,
)
from htr_tables.cells import (
    cut as crop_cell,
)
from htr_tables.date_norm import LAYOUTS, normalize_date
from htr_tables.files import atomic
from htr_tables.redact import (
    RedactionPolicy,
    RedactionReport,
    RedactionResult,
    ReviewItem,
    mask_image,
    redact,
    redact_cells,
    sanitize_for_sharing,
    write_masked_image,
)
from htr_tables.rows import RowParams, find_rows, grid, read_rows, worth
from htr_tables.rulings import decode_grey, read_grey

__all__ = [
    "CellPage",
    "ExtractedCell",
    "Provenance",
    "Reading",
    "RedactionPolicy",
    "RedactionReport",
    "RedactionResult",
    "ReviewItem",
    "attach_cells",
    "cell_records",
    "collect_readings",
    "crop_cell",
    "detect_cells",
    "from_json",
    "mask_image",
    "normalize_date",
    "page_xml",
    "read_grey",
    "redact",
    "redact_cells",
    "register_htrflow",
    "row_records",
    "sanitize_for_sharing",
    "to_json",
    "with_readings",
    "write_jsonl",
    "write_masked_image",
]


_COLUMNS = M0PlusParams()
_ROWS = RowParams("R1")


def _path_key(file: Path) -> str:
    return hashlib.sha256(file.resolve().as_posix().encode()).hexdigest()[:24]


def detect_cells(
    source: Path | str | np.ndarray | None = None,
    *,
    document_id: str | None = None,
    page_id: str | None = None,
    run_id: str | None = None,
    path: Path | str | np.ndarray | None = None,
) -> CellPage:
    """Find ruled tables using M0+ columns and R1 rows. No recognition or learned weights.

    Coordinates refer to the decoded image. If no table is found, the page has no grids.
    Inspect refused positions and flags before using the cells.
    """
    if (source is None) == (path is None):
        raise TypeError("supply exactly one source (or legacy path)")
    path = source if source is not None else path
    assert path is not None
    if any(
        v is not None and (not isinstance(v, str) or not v.strip()) for v in (page_id, document_id)
    ):
        raise ValueError("document_id and page_id must both be non-empty")
    filename = None
    if isinstance(path, np.ndarray):
        if path.dtype != np.uint8 or not path.size:
            raise ValueError("expected a non-empty uint8 image")
        if path.ndim == 2:
            image = path
        elif path.ndim == 3 and path.shape[2] == 3:
            image = cv2.cvtColor(path, cv2.COLOR_BGR2GRAY)
        else:
            raise ValueError("expected greyscale (H, W) or BGR (H, W, 3)")
        hasher = hashlib.sha256(str(path.shape).encode())
        hasher.update(np.ascontiguousarray(path))
        digest = hasher.hexdigest()
        identity = digest
    else:
        file = Path(path)
        filename = file.name
        identity = _path_key(file)
        data = file.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        image = decode_grey(np.frombuffer(data, np.uint8), filename)
    document_id = document_id or f"doc-{identity[:24]}"
    page_id = page_id or f"page-{identity[:24]}"
    found, _ = predict_grey(image, page_id, _COLUMNS)
    rule = _ROWS
    grids = []
    for table in found.tables:
        evidence = read_rows(image, table)
        value = worth(evidence, rule)
        grids.append(grid(table, evidence, find_rows(evidence, rule, value), value))
    cells, refused = build(grids, (found.width, found.height))
    return CellPage(
        page_id,
        document_id,
        found.width,
        found.height,
        "predicted",
        Provenance("M0+ and R1"),
        tuple(grids),
        cells,
        refused,
        image_filename=filename,
        image_sha256=digest,
        run_id=run_id,
    )


def cell_records(
    page: CellPage, run_id: str | None = None, image_sha256: str = ""
) -> Iterator[dict[str, Any]]:
    """Yield predictions and source geometry without linked register values.

    Raw text and identifiers may still be sensitive. This is not an anonymisation step.
    """
    if run_id is not None and (not isinstance(run_id, str) or not run_id.strip()):
        raise ValueError("run_id must be a non-empty string")
    yield from records(
        page, run_id if run_id is not None else page.run_id, image_sha256, include_registered=False
    )


def row_records(
    page: CellPage,
    columns: Mapping[int, str] | None = None,
    *,
    date_layouts: Mapping[str, str] | None = None,
) -> Iterator[dict[str, Any]]:
    """One record per table and row. Spanning cells belong to their starting position.

    With no mapping the keys are zero-based column numbers as strings. With a mapping
    only named fields are projected. Missing cells have null values.
    """
    if columns is not None and (
        len(set(columns.values())) != len(columns)
        or any(key < 0 or not name.strip() for key, name in columns.items())
    ):
        raise ValueError("use non-negative column indices and distinct non-empty field names")
    layouts = date_layouts or {}
    if set(layouts) - set((columns or {}).values()):
        raise ValueError("date layouts require explicitly named fields")
    if any(v not in (*LAYOUTS, "year month day") for v in layouts.values()):
        raise ValueError("unknown date layout")
    grouped: dict[tuple[int, int], dict[int, ExtractedCell]] = {
        (i, j): {} for i, g in enumerate(page.grids) for j in range(g.rows)
    }
    for cell in page.cells:
        grouped.setdefault((cell.table, cell.row), {})[cell.col] = cell
    for (table, row), by_col in sorted(grouped.items()):
        mapping = columns if columns is not None else {i: str(i) for i in sorted(by_col)}
        fields: dict[str, Any] = dict.fromkeys(mapping.values())
        for col, name in mapping.items():
            if col not in by_col:
                continue
            c = by_col[col]
            readings = []
            for item in c.readings:
                item.validate()
                reading = asdict(item)
                if name in layouts:
                    parsed = normalize_date(item.text, layouts[name])
                    reading.update(
                        normalized_date=parsed.normalized_date or None,
                        date_status=parsed.status,
                        date_layout=parsed.layout,
                    )
                readings.append(reading)
            fields[name] = {
                "cell_id": page.cell_id(c),
                "readings": readings,
                "flags": list(c.flags),
            }
        yield {
            **page._identity(),
            "table_index": table,
            "row_index": row,
            "fields": fields,
            "status": "unverified",
        }


def write_jsonl(rows: Iterable[Mapping[str, Any]], path: str | Path) -> None:
    """Stream JSON records atomically to a caller-selected file in an existing directory."""
    target = Path(path)
    if not target.parent.is_dir():
        raise FileNotFoundError(target.parent)
    with atomic(target, "overwrite") as part:
        assert part
        with part.open("w", encoding="utf-8", newline="\n") as out:
            for row in rows:
                print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=out)
