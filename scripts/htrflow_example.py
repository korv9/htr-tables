"""Send an invented table through HTRflow and check what survives. Needs HTRflow, not our extras.

Run it with the Python of an HTRflow installation, from this folder:
    PYTHONPATH=src <htrflow venv>/python scripts/htrflow_example.py
No image, text or model is real. See docs/htrflow-cells.md.
"""

import json
import re
import tempfile
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from htrflow.document import ImageLoader, Text
from htrflow.pipeline import steps
from htrflow.pipeline.pipeline import Pipeline
from htrflow.serialization.serialization import (
    AltoXML,
    Json,
    PageXML,
)

from htr_tables.cell_export import page_xml, register
from htr_tables.cells import CellPage, Grid, Provenance, RowLine, build, to_json
from htr_tables.contracts import Boundary, Table


def invented() -> tuple[np.ndarray, CellPage]:
    """Two slanted tables, 3 rows by 3 and 2 columns."""
    image = np.full((400, 900, 3), 245, np.uint8)
    grids = []
    for left, count in ((50, 3), (480, 2)):
        sides = [Boundary((left + 120.4 * k, 60.0), (left + 6 + 120.4 * k, 330.0))
                 for k in range(count + 1)]  # fmt: skip
        a, b = sides[0], sides[-1]
        lines = tuple(RowLine((left - 5.0, 80 + 70.3 * r), (left + 400.0, 86 + 70.3 * r))
                      for r in range(4))  # fmt: skip
        grids.append(Grid(Table((a.top, b.top, b.bottom, a.bottom), tuple(sides[1:-1])), lines,
                          (0.9, 0.95, 0.3, 0.9)))  # fmt: skip
    cells, refused = build(grids, (900, 400))
    page = CellPage("page1", "book", 900, 400, "predicted", Provenance("invented", "1"),
                    tuple(grids), cells, refused)  # fmt: skip
    return image, page


def main() -> None:
    register(steps)
    image, page = invented()
    with tempfile.TemporaryDirectory() as folder:
        place = Path(folder)
        cv2.imwrite(str(place / "page1.png"), image)
        (place / "page1.json").write_text(to_json(page), "utf-8")
        config = f"steps:\n- step: TableCells\n  settings:\n    cells: {place.as_posix()}\n"
        config += "    least_confidence: 0.5\n"
        (place / "pipeline.yaml").write_text(config, "utf-8")
        pipeline = Pipeline.from_config(str(place / "pipeline.yaml"))
        document = pipeline.run(steps.Document(str(place / "page1.png")))
        cells = document.leaves()
        worst = 0.0
        for table in document.regions:
            for cell in table.regions:
                exact = np.array(cell.annotations["page_polygon"]).reshape(4, 2)
                moved = np.array([(x + table.polygon.xmin, y + table.polygon.ymin)
                                  for x, y in cell.polygon])  # fmt: skip
                worst = max(worst, float(np.abs(exact - moved).max()))
        read = list(ImageLoader(document))
        for number, (cell, _) in enumerate(read):
            Text(f"word{number}", 0.9).attach(cell)
        outputs = {f.__class__.__name__: f.serialize(document)
                   for f in (Json(), PageXML(), AltoXML())}  # fmt: skip
    result: dict[str, Any] = {
        "cells": len(cells),
        "cells read": len(read),
        "largest rounding in pixels": worst,
        "first crop": list(read[0][1].size) if hasattr(read[0][1], "size") else None,
    }
    for name, text in {**outputs, "our PAGE 2019": page_xml(page)}.items():
        result[name] = {
            "readings kept": len(set(re.findall(r"word\d+", text))),
            "row and column": "row_index" in text or "rowIndex" in text,
            "confidence": "geometry_confidence" in text,
            "flags": "uncertain_row" in text,
            "exact coordinates": "page_polygon" in text,
            "valid": None,
        }
    page_format = PageXML()
    for name, text in (("PageXML", outputs["PageXML"]), ("our PAGE 2019", page_xml(page))):
        try:
            page_format.validate(text)
            result[name]["valid"] = True
        except Exception as error:
            result[name]["valid"] = f"{type(error).__name__}: {str(error)[:300]}"
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
