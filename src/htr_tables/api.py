"""Supported entry points for ruled pages and cell exchange. No model or study is loaded."""

import json
import re
import uuid
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import asdict, replace
from datetime import date
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.baselines import M0PlusParams, predict_grey
from htr_tables.cell_export import (
    attach,
    collect_readings,
    page_xml,
    records,
    register,
    with_readings,
)
from htr_tables.cells import (
    CellPage,
    ExtractedCell,
    Provenance,
    Reading,
    build,
    cut,
    from_json,
    to_json,
)
from htr_tables.date_norm import LAYOUTS, Record, record
from htr_tables.rows import RowParams, find_rows, grid, read_rows, worth
from htr_tables.rulings import read_grey

__all__ = [
    "CellPage",
    "ExtractedCell",
    "Provenance",
    "Reading",
    "attach",
    "cell_records",
    "collect_readings",
    "cut",
    "detect_cells",
    "from_json",
    "normalize_date",
    "page_xml",
    "read_grey",
    "register",
    "row_records",
    "to_json",
    "with_readings",
    "write_jsonl",
]


def detect_cells(path: Path | str | np.ndarray, *, document_id: str, page_id: str) -> CellPage:
    """Find ruled tables using M0+ columns and R1 rows. No recognition or learned weights.

    Coordinates refer to the decoded image. If no table is found, the page has no grids.
    Inspect refused positions and flags before using the cells.
    """
    if not document_id.strip() or not page_id.strip():
        raise ValueError("document_id and page_id must both be non-empty")
    if isinstance(path, np.ndarray):
        if path.dtype != np.uint8 or not path.size:
            raise ValueError("expected a non-empty uint8 image")
        if path.ndim == 2:
            image = path
        elif path.ndim == 3 and path.shape[2] == 3:
            image = cv2.cvtColor(path, cv2.COLOR_BGR2GRAY)
        else:
            raise ValueError("expected greyscale (H, W) or BGR (H, W, 3)")
    else:
        image = read_grey(Path(path))
    found, _ = predict_grey(image, page_id, M0PlusParams())
    rule = RowParams("R1")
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
    )


def cell_records(page: CellPage, run_id: str, image_sha256: str = "") -> Iterator[dict[str, Any]]:
    """Yield predictions and source geometry without linked register values.

    Raw text and identifiers may still be sensitive. This is not an anonymisation step.
    """
    for row in records(page, run_id, image_sha256, include_registered=False):
        yield {**row, "provenance": asdict(page.provenance)}


def normalize_date(text: str, layout: str) -> Record:
    """Parse a known layout without adding a century. Preserve the original reading."""
    if layout not in (*LAYOUTS, "year month day"):
        raise ValueError(f"unknown date layout: {layout}")
    numeric = re.fullmatch(r"\s*([0-9]{2}|[0-9]{4})[ ./-]+([0-9]{1,2})[ ./-]+([0-9]{1,2})\s*", text)
    if layout == "year month day" and numeric:
        year, month, day = numeric.groups()
        parsed = replace(
            record(f"{year} {day}/{month}", "year day month"), raw_text=text, layout=layout
        )
    else:
        parsed = record(text, layout)
    if "?" in text:
        return replace(parsed, normalized_date="")
    if parsed.normalized_date and len(parsed.year) == 4:
        try:
            date.fromisoformat(parsed.normalized_date)
        except ValueError:
            return replace(parsed, normalized_date="")
    return parsed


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
                reading = asdict(item)
                if name in layouts:
                    reading["normalized_date"] = (
                        normalize_date(item.text, layouts[name]).normalized_date or None
                    )
                readings.append(reading)
            fields[name] = {
                "cell_id": page.cell_id(c),
                "readings": readings,
                "flags": list(c.flags),
            }
        yield {
            "document_id": page.document_id,
            "page_id": page.page_id,
            "table_index": table,
            "row_index": row,
            "fields": fields,
            "status": "unverified",
        }


def write_jsonl(rows: Iterable[Mapping[str, Any]], path: str | Path) -> None:
    """Stream JSON records atomically to a caller-selected file in an existing directory."""
    target = Path(path)
    part = target.with_name(f"{target.name}.{uuid.uuid4().hex}.part")
    try:
        with part.open("w", encoding="utf-8", newline="\n") as out:
            for row in rows:
                print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=out)
        part.replace(target)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
