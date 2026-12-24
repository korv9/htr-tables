"""Automatic cells of real pages, read by Swedish Lion inside HTRflow. What survives?

First `uv run python -m htr_tables.experiments.reading_study handover`, then with the Python of
HTRflow:
    PYTHONPATH=src <htrflow venv>/python scripts/htrflow_reading.py
Needs the images, which may not be redistributed, and the weights in `models/readers`. Everything
is written to `runs/`, which is ignored. The report holds counts only. See docs/htrflow-cells.md.
"""

import json
import os
import time
from pathlib import Path
from typing import Any

FOLDER = Path("runs/1.5.7/handover")
os.environ |= {"HF_HUB_OFFLINE": "1", "HF_HUB_CACHE": str((FOLDER / "hub").absolute())}

import numpy as np  # noqa: E402
from htrflow.document import Document  # noqa: E402
from htrflow.pipeline import steps  # noqa: E402
from htrflow.pipeline.pipeline import Pipeline  # noqa: E402
from htrflow.serialization.serialization import AltoXML, Json, PageXML  # noqa: E402

from htr_tables.cell_export import collect, page_xml, records, register  # noqa: E402
from htr_tables.cells import from_json, to_json  # noqa: E402

IMAGES = Path("data/finnish-migration/images")
MODEL = Path("models/readers/lion-211e6b9c")
NAME = "Riksarkivet/swedish-lion-trocr-large-handwritten-char"
REVISION = "211e6b9c155ff7744e5d189901543a6a78a34938"
SOURCE = f"{NAME}@{REVISION[:8]}"
LEAST = 0.8  # confidence below which a text is flagged for review; not tuned
CONFIG = f"""steps:
- step: TableCells
  settings:
    cells: {FOLDER.as_posix()}
- step: TextRecognition
  settings:
    model: TrOCR
    model_settings:
      model: {NAME}
      device: cpu
      model_kwargs:
        revision: {REVISION}
      processor_kwargs:
        revision: {REVISION}
    generation_settings:
      batch_size: 8
      num_beams: 1
      max_new_tokens: 32
      interpolate_pos_encoding: true
"""


def as_hub_cache() -> None:
    """HTRflow asks for the name of a model on the hub and fails on a folder, so the weights that
    were checked by hash are linked into the layout of the hub's cache."""
    there = FOLDER / "hub" / f"models--{NAME.replace('/', '--')}" / "snapshots" / REVISION
    there.mkdir(parents=True, exist_ok=True)
    for file in MODEL.iterdir():
        if not (there / file.name).exists():
            os.link(file, there / file.name)


def main() -> None:
    as_hub_cache()
    register(steps)
    expected = json.loads((FOLDER / "expected.json").read_text("utf-8"))
    (FOLDER / "pipeline.yaml").write_text(CONFIG, "utf-8")
    pipeline = Pipeline.from_config(str(FOLDER / "pipeline.yaml"))
    count = {"pages": len(expected), "cells": 0, "read": 0, "same text as on Modal": 0}
    worst, start = 0.0, time.perf_counter()
    kept: dict[str, dict[str, list[bool]]] = {}
    formats: dict[str, Any] = {"HTRflow JSON": Json(), "HTRflow PAGE": PageXML(),
                               "HTRflow ALTO": AltoXML()}  # fmt: skip
    for name, row in expected.items():
        document = pipeline.run(Document(str(IMAGES / row["image"])))
        page = from_json((FOLDER / f"{name}.json").read_text("utf-8"))
        full = collect(page, document, SOURCE, LEAST)
        assert from_json(to_json(full)) == full, "our own JSON loses nothing"
        (FOLDER / f"{name}.read.json").write_text(to_json(full), "utf-8")
        for cell in full.cells:
            there = row["cells"][full.cell_id(cell)]
            count["cells"] += 1
            count["read"] += bool(cell.readings)
            if cell.readings and there:
                count["same text as on Modal"] += cell.readings[0].text.strip() == there[0]
                sure = cell.readings[0].confidence or 0.0
                worst = max(worst, abs(sure - there[1]))
        texts = {k: f.serialize(document) for k, f in formats.items()}
        texts["our PAGE 2019"] = page_xml(full)
        texts["our JSON rows"] = "\n".join(json.dumps(r) for r in records(full, "trial"))
        for c in full.cells:
            there = row["cells"][full.cell_id(c)]
            if c.readings and there and c.readings[0].text.strip() != there[0]:
                print("differs:", repr(c.readings[0].text), repr(there[0]), there[1])
        cell = next(c for c in full.cells if c.readings and "/" in c.readings[0].text)
        flagged = {f for c in full.cells for f in c.flags if f in ("doubtful_text", "no_date")}
        x = cell.polygon[0][0]
        seek = {
            "document id": "document_id", "page id": page.page_id, "table id": "table",
            "row index": "row", "column index": "col", "exact polygon": "",
            "text": cell.readings[0].text.split(" ")[0], "reader": "swedish-lion",
            "structure model": "M6b-P4", "review flags": "flags",
        }  # fmt: skip
        for kind, text in texts.items():
            text = str(text)
            has = {k: v in text for k, v in seek.items()}
            has["row index"] = any(v in text for v in ("row_index", "rowIndex"))
            has["column index"] = any(v in text for v in ("col_index", "columnIndex"))
            has["table id"] = any(v in text for v in ("table_index", "TableRegion"))
            has["reader"] = any(v in text for v in ("swedish-lion", REVISION))
            confidence = cell.readings[0].confidence or 0.0
            has["text confidence"] = any(f"{confidence:.{n}f}" in text for n in (3, 4, 5, 6))
            has["exact polygon"] = f"{x:.2f}" in text or str(x) in text
            has["text flags"] = all(f in text for f in flagged) if flagged else True
            for k, v in has.items():
                kept.setdefault(kind, {}).setdefault(k, []).append(v)
            suffix = "json" if "JSON" in kind else "xml"
            (FOLDER / f"{name}.{kind.replace(' ', '-')}.{suffix}").write_text(text, "utf-8")
    report = {
        **count, "largest difference in confidence": round(worst, 4),
        "seconds per cell": round((time.perf_counter() - start) / count["cells"], 2),
        "numpy": np.__version__,
        "survives": {k: {n: all(v) for n, v in row.items()} for k, row in kept.items()},
    }  # fmt: skip
    print(json.dumps(report, indent=1))
    (FOLDER / "report.json").write_text(json.dumps(report, indent=1), "utf-8")


if __name__ == "__main__":
    main()
