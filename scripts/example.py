"""From a drawn page to cells: columns by M0+, rows by a simple rule, JSON rows and PAGE XML.

Needs no data, model or network. The page is drawn by code, so the numbers say nothing about
real records.

Usage: python scripts/example.py [folder]     default: runs/example/
"""

import json
import sys
from pathlib import Path

import cv2

from htr_tables.api import cell_records, detect_cells, page_xml
from htr_tables.drawn import synthetic


def main(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    image, truth = synthetic()
    if not cv2.imwrite(str(folder / "page.png"), image):
        raise OSError(f"Cannot write example image to {folder}")

    page = detect_cells(folder / "page.png", document_id="invented", page_id="synthetic")
    cells, grids = page.cells, page.grids

    drawn = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    for cell in cells:
        points = [(round(x), round(y)) for x, y in cell.polygon]
        for a, b in zip(points, points[1:] + points[:1], strict=True):
            cv2.line(drawn, a, b, (200, 90, 20), 2)
    if not cv2.imwrite(str(folder / "cells.png"), drawn):
        raise OSError(f"Cannot write cell overlay to {folder}")
    lines = [json.dumps(r, ensure_ascii=False) for r in cell_records(page, "example")]
    (folder / "cells.jsonl").write_text("\n".join(lines) + "\n", "utf-8")
    (folder / "cells.page.xml").write_text(page_xml(page), "utf-8")

    print(f"Tables: {len(grids)} found, {len(truth.tables)} drawn")
    print(f"Cells: {len(cells)}, by table " + ", ".join(f"{g.rows} x {g.columns}" for g in grids))
    print(f"See {folder.as_posix()}/: page.png, cells.png, cells.jsonl, cells.page.xml")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("runs/example"))
