"""From a drawn page to cells: columns by M0+, rows by a simple rule, JSON rows and PAGE XML.

Needs no data, model or network. The page is drawn by code, so the numbers say nothing about
real records.

Usage: python scripts/example.py [folder]     default: runs/example/
"""

import json
import sys
from pathlib import Path

import cv2

from htr_tables.baselines import M0PlusParams, predict
from htr_tables.cell_export import page_xml, records
from htr_tables.cells import CellPage, Provenance, build
from htr_tables.drawn import synthetic
from htr_tables.metrics import score_page
from htr_tables.rows import RowParams, find_rows, grid, read_rows, worth


def main(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    image, truth = synthetic()
    cv2.imwrite(str(folder / "page.png"), image)

    found, _ = predict(folder / "page.png", "synthetic", M0PlusParams())
    grids = []
    for table in found.tables:
        evidence, rule = read_rows(image, table), RowParams("R1")
        value = worth(evidence, rule)
        grids.append(grid(table, evidence, find_rows(evidence, rule, value), value))
    cells, refused = build(grids, (found.width, found.height))
    page = CellPage("synthetic", "invented", found.width, found.height, "predicted",
                    Provenance("M0+ and R1", "example"), tuple(grids), cells, refused)  # fmt: skip

    drawn = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    for cell in cells:
        points = [(round(x), round(y)) for x, y in cell.polygon]
        for a, b in zip(points, points[1:] + points[:1], strict=True):
            cv2.line(drawn, a, b, (200, 90, 20), 2)
    cv2.imwrite(str(folder / "cells.png"), drawn)
    lines = [json.dumps(r, ensure_ascii=False) for r in records(page, "example")]
    (folder / "cells.jsonl").write_text("\n".join(lines) + "\n", "utf-8")
    (folder / "cells.page.xml").write_text(page_xml(page), "utf-8")

    score = score_page(truth, found)
    print(f"Tables: {len(found.tables)} found, {len(truth.tables)} drawn")
    print(f"Column boundaries: F1 {score.f1():.2f}")
    print(f"Cells: {len(cells)}, by table " + ", ".join(f"{g.rows} x {g.columns}" for g in grids))
    print(f"See {folder.as_posix()}/: page.png, cells.png, cells.jsonl, cells.page.xml")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("runs/example"))
