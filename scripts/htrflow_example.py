"""Send an invented table through HTRflow and check what survives. Needs HTRflow, not our extras.

Run it with the Python of an HTRflow installation, from this folder:
    PYTHONPATH=src <htrflow venv>/python scripts/htrflow_example.py
No image, text or model is real. See docs/htrflow-cells.md.
"""

import argparse
import json
import tempfile
from importlib.metadata import version
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from htrflow.document import Text
from htrflow.models.base_model import BaseModel
from htrflow.pipeline import steps
from htrflow.pipeline.pipeline import Pipeline
from htrflow.serialization.serialization import AltoXML, Json, PageXML

from htr_tables import api
from htr_tables.api import cell_records, collect_readings, page_xml
from htr_tables.cells import CellPage, Grid, Provenance, RowLine, build, from_json, to_json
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


class Pretended(BaseModel):
    """Stands in for a reader, so that no weights are needed. Everything around it is HTRflow's."""

    def __init__(self) -> None:
        super().__init__(device="cpu")
        self.metadata |= {"model": "pretended", "model_version": "1"}  # as HTRflow's readers do
        self.read = 0

    def _predict(self, images: list[Any], **_: Any) -> list[list[Text]]:  # noqa: ANN401
        first, self.read = self.read, self.read + len(images)
        return [[Text(f"word{first + k}", 0.875)] for k in range(len(images))]


def main(output: Path | None = None) -> None:
    api.register_htrflow()
    api.register_htrflow(steps)  # safe to call again in a notebook
    image, page = invented()
    with tempfile.TemporaryDirectory() as folder:
        place = Path(folder)
        cv2.imwrite(str(place / "page1.png"), image)
        (place / "page1.json").write_text(to_json(page), "utf-8")
        config = f"steps:\n- step: TableCells\n  settings:\n    cells: {place.as_posix()}\n"
        config += "    least_confidence: 0.5\n    document_id: book\n"
        (place / "pipeline.yaml").write_text(config, "utf-8")
        pipeline = Pipeline.from_config(str(place / "pipeline.yaml"))
        reader = Pretended()
        pipeline.steps.append(steps.TextRecognition(reader, batch_size=2))
        document = pipeline.run(steps.Document(str(place / "page1.png")))
        found = {name: form.serialize(document)
                 for name, form in (("HTRflow JSON", Json()), ("HTRflow PAGE", PageXML()),
                                    ("HTRflow ALTO", AltoXML()))}  # fmt: skip
    worst = 0.0
    for table in document.regions:
        for cell in table.regions:
            exact = np.array(cell.annotations["page_polygon"]).reshape(4, 2)
            origin = np.array([table.polygon.xmin, table.polygon.ymin])
            moved = np.array([tuple(p) for p in cell.polygon]) + origin
            worst = max(worst, float(np.abs(exact - moved).max()))
    full = collect_readings(page, document, "pretended@1")
    found["our PAGE 2019"] = page_xml(full)
    found["our JSON rows"] = "\n".join(json.dumps(r) for r in cell_records(full, "trial"))

    if output is not None:
        if output.exists() and any(output.iterdir()):
            raise ValueError("choose a new or empty output directory")
        output.mkdir(parents=True, exist_ok=True)
        for key, filename in (
            ("HTRflow JSON", "htrflow.json"),
            ("HTRflow PAGE", "htrflow.page.xml"),
            ("HTRflow ALTO", "htrflow.alto.xml"),
            ("our PAGE 2019", "table.page.xml"),
            ("our JSON rows", "cells.jsonl"),
        ):
            (output / filename).write_text(str(found[key]), encoding="utf-8")
        (output / "page1.json").write_text(to_json(full), encoding="utf-8")
    cell = next(c for c in full.cells if c.readings)
    corner = cell.polygon[1][0]
    sought = {
        "document": ("document_id",), "page": ("page1",), "table": ("table_index", "TableRegion"),
        "row": ("row_index", "rowIndex"), "column": ("col_index", "columnIndex"),
        "exact polygon": (str(corner), f"{corner:.2f}"),
        "transcription": ("word0",), "confidence of the text": ("0.875", "0.88"),
        "confidence of the place": ("geometry_confidence",), "structure model": ("invented 1",),
        "reader": ("pretended",), "origin of the geometry": ("geometry_origin",),
    }  # fmt: skip
    kept = {
        name: {what: any(s in str(text) for s in signs) for what, signs in sought.items()}
        for name, text in found.items()
    }
    valid: dict[str, bool | str] = {}
    for name in ("HTRflow PAGE", "our PAGE 2019"):
        try:
            PageXML().validate(found[name])
            valid[name] = True
        except Exception as error:
            valid[name] = f"{type(error).__name__}: {str(error)[:300]}"
    print(json.dumps({
        "htrflow": version("htrflow"),
        "cells": len(page.cells),
        "cells read": reader.read,
        "cells found again with their text": sum(bool(c.readings) for c in full.cells),
        "places unchanged": [(c.table, c.row, c.col, c.polygon) for c in full.cells]
        == [(c.table, c.row, c.col, c.polygon) for c in page.cells],
        "our own JSON loses nothing": from_json(to_json(full)) == full,
        "largest rounding in pixels": round(worst, 3),
        "valid PAGE 2019": valid,
        "kept": kept,
    }, indent=1))  # fmt: skip


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    main(parser.parse_args().output)
