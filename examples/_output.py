"""Shared file presentation for the two local image examples."""

import base64
import hashlib
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables import api


def save(
    folder: Path,
    source: Path,
    image: np.ndarray,
    page: api.CellPage,
    rows: list[dict[str, Any]],
    *,
    credit: str = "",
) -> None:
    marker = folder / ".htr-tables-example"
    if folder.exists() and any(folder.iterdir()) and not marker.is_file():
        raise ValueError(f"choose a new or empty output directory: {folder}")
    if source.resolve().parent == folder.resolve():
        raise ValueError("keep the input image outside the output directory")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    identity = f"{page.page_id} {digest}"
    if marker.is_file():
        previous = marker.read_text(encoding="utf-8")
        if not previous:  # Older examples wrote an empty marker.
            records = folder / "cells.jsonl"
            if records.is_file():
                with records.open(encoding="utf-8") as stream:
                    first = json.loads(stream.readline())
                previous = f"{first.get('page_id')} {first.get('image_sha256')}"
        if previous != identity:
            raise ValueError("output belongs to another input. Choose a new directory")
    folder.mkdir(parents=True, exist_ok=True)
    marker.write_text(identity, encoding="utf-8")
    cells = list(api.cell_records(page, "example", digest))
    api.write_jsonl(cells, folder / "cells.jsonl")
    api.write_jsonl(rows, folder / "rows.jsonl")
    (folder / f"{page.page_id}.json").write_text(api.to_json(page), encoding="utf-8")
    (folder / "table.page.xml").write_text(api.page_xml(page), encoding="utf-8")
    overlay = image.copy()
    for cell in page.cells:
        points = np.rint(cell.polygon).astype(np.int32)
        cv2.polylines(overlay, [points], True, (205, 87, 0), 2, cv2.LINE_AA)
    (folder / "cells.png").write_bytes(cv2.imencode(".png", overlay)[1].tobytes())
    picture = source.read_bytes() if credit else cv2.imencode(".png", image)[1].tobytes()
    data = {
        "page": page.page_id,
        "width": page.width,
        "height": page.height,
        "credit": credit,
        "cells": cells,
        "rows": rows,
        "tables": [g.table.outline for g in page.grids],
        "image": ("data:image/jpeg;base64," if credit else "data:image/png;base64,")
        + base64.b64encode(picture).decode("ascii"),
    }
    template = Path(__file__).with_name("preview.html").read_text(encoding="utf-8")
    payload = json.dumps(data, allow_nan=False).replace("<", "\\u003c")
    (folder / "preview.html").write_text(
        template.replace("__PAGE_DATA__", payload), encoding="utf-8"
    )
    print(
        f"Tables: {len(page.grids)} | Rows: {len(rows)} | Cells: {len(cells)} | "
        f"{len(page.refused)} refused positions"
    )
    print(
        f"Output: {folder.resolve()}\nOpen preview.html locally. Inspect cells.png, "
        f"{page.page_id}.json, cells.jsonl, rows.jsonl and table.page.xml."
    )
