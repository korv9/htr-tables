"""Dates of birth of ledger 07393, from scan to records, inside HTRflow. This computer only.

First `uv run python -m htr_tables.experiments.ledger_dates prepare`, then with the Python of
HTRflow (docs/htrflow-cells.md):
    PYTHONPATH=src <htrflow venv>/python scripts/htrflow_ledger.py [folio ...]
Writes to `runs/1.5.14/htrflow`, which is ignored: HTRflow's JSON, our PAGE XML and one record per
date. Nothing is verified by a person, and every record says so.
"""

import dataclasses
import json
import sys
import time
from pathlib import Path

from htrflow.document import Document
from htrflow.pipeline import steps
from htrflow.pipeline.pipeline import Pipeline
from htrflow.serialization.serialization import Json

from htr_tables.cell_export import page_xml, register
from htr_tables.cells import Reading, from_json
from htr_tables.date_norm import record

FOLDER, LAYOUT, READER = Path("runs/1.5.14/htrflow"), "year month day", "lion"
SOURCE = "Riksarkivet/swedish-lion-trocr-large-handwritten-char@211e6b9c, guided"
CONFIG = f"""steps:
- step: TableCells
  settings:
    cells: {FOLDER.as_posix()}
- step: GuidedDates
  settings:
    reader: {READER}
    layout: {LAYOUT}
"""


def main(folios: list[str]) -> None:
    register(steps)
    (FOLDER / "pipeline.yaml").write_text(CONFIG, "utf-8")
    pipeline, begun, rows = Pipeline.from_config(str(FOLDER / "pipeline.yaml")), time.time(), 0
    images = [FOLDER / f"07393-f{int(f):03d}.png" for f in folios] or sorted(FOLDER.glob("*.png"))
    for file in images:
        done = FOLDER / f"{file.stem}.records.jsonl"
        if done.exists():
            continue
        document = pipeline.run(Document(str(file)))
        page = from_json((FOLDER / f"{file.stem}.json").read_text("utf-8"))
        read = {r.annotations["cell_id"]: r.transcription[0] for r in document.leaves()
                if r.transcription}  # fmt: skip
        cells, lines = [], []
        for cell in page.cells:
            name = page.cell_id(cell)
            said = read.get(name)
            if said:
                sure = float(said.confidence)
                cell = dataclasses.replace(
                    cell, readings=(Reading(said.text, "predicted", SOURCE, sure),))  # fmt: skip
            date = record(said.text if said else "", LAYOUT)
            cells.append(cell)
            lines.append(json.dumps({
                "document_id": page.document_id, "page_id": page.page_id, "cell_id": name,
                "table": cell.table, "row": cell.row + 1, "columns": [4, 5, 6],
                "field": "birth_date", "polygon": [list(p) for p in cell.polygon],
                **dataclasses.asdict(date), "confidence": sure if said else None,
                "geometry_confidence": cell.confidence, "flags": list(cell.flags),
                "structure_model": page.provenance.method, "reader": SOURCE,
                "verification_status": "unverified"}))  # fmt: skip
        whole = dataclasses.replace(page, cells=tuple(cells))
        (FOLDER / f"{file.stem}.page.xml").write_text(page_xml(whole), "utf-8")
        (FOLDER / f"{file.stem}.htrflow.json").write_text(str(Json().serialize(document)), "utf-8")
        done.write_text("\n".join(lines) + "\n", "utf-8")  # last: marks the folio as finished
        rows += len(lines)
        print(
            file.stem, len(read), "read of", len(lines), f"{time.time() - begun:.0f} s", flush=True
        )


if __name__ == "__main__":
    main(sys.argv[1:])
