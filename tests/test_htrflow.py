"""Cells through a real HTRflow: its pipeline, its step for text recognition, its three formats.

Only the reader is simulated. The optional environment is named by `HTRFLOW_PYTHON`:

    uv venv <folder>
    uv pip install --python <folder> "htrflow @ git+https://github.com/AI-Riksarkivet/htrflow@ad686f5"
    HTRFLOW_PYTHON=<folder>/bin/python uv run python scripts/verify.py htrflow
"""

import json
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
PINNED = "0.2.7"
pytestmark = pytest.mark.htrflow


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    output = tmp_path_factory.mktemp("formats")
    python = os.environ.get("HTRFLOW_PYTHON")
    if not python:
        pytest.fail("set HTRFLOW_PYTHON to the Python of an environment with HTRflow")
    done = subprocess.run(
        [python, "scripts/htrflow_example.py", "--output", str(output)],
        cwd=ROOT, check=False, capture_output=True,
        text=True, encoding="utf-8",
        env=os.environ | {"PYTHONPATH": "src", "PYTHONUTF8": "1", "HF_HUB_OFFLINE": "1"},
    )  # fmt: skip
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout[done.stdout.index("{\n") :]) | {"output": output}


def test_cells_come_back_to_their_places(result):
    assert result["htrflow"] == PINNED
    assert (result["cells"], result["cells read"]) == (15, 5)  # the others were too uncertain
    assert result["cells found again with their text"] == 5
    assert result["places unchanged"] and result["our own JSON loses nothing"]
    assert result["largest rounding in pixels"] <= 0.5
    assert result["valid PAGE 2019"] == {"HTRflow PAGE": True, "our PAGE 2019": True}


def test_what_each_format_keeps_is_what_the_document_says(result):
    """Each cell of the table in docs/htrflow-cells.md. A new HTRflow may well keep more."""
    said = {}
    lines = (ROOT / "docs/htrflow-cells.md").read_text(encoding="utf-8").splitlines()
    table = [line for line in lines[lines.index("<!-- checked by tests/test_htrflow.py -->") + 1 :]]
    head = [c.strip() for c in table[0].strip("|").split("|")][1:]
    for line in table[2:]:
        if not line.startswith("|"):
            break
        what, *kept = (c.strip().strip("*") for c in line.strip("|").split("|"))
        for name, answer in zip(head, kept, strict=True):
            said.setdefault(name, {})[what] = answer == "Yes"
    assert said == result["kept"]


def test_serialized_cell_correspondence(result):
    folder = result["output"]
    upstream = json.loads((folder / "htrflow.json").read_text("utf-8"))
    rows = [json.loads(line) for line in (folder / "cells.jsonl").read_text("utf-8").splitlines()]
    regions = [cell for table in upstream["regions"] for cell in table["regions"]]
    xml = ET.parse(folder / "table.page.xml")
    nodes = xml.findall(".//{*}TextRegion")
    assert len(rows) == len(regions) == len(nodes) == 15
    for row, region, node in zip(rows, regions, nodes, strict=True):
        a = region["annotations"]
        for key in (
            "cell_id",
            "page_id",
            "document_id",
            "table_index",
            "row_index",
            "col_index",
            "row_span",
            "col_span",
            "flags",
            "box",
            "geometry_confidence",
        ):
            assert a[key] == row[key]
        assert a["page_polygon"] == [round(v, 2) for v in row["polygon"]]
        role = node.find("./{*}Roles/{*}TableCellRole")
        assert int(role.attrib["rowIndex"]) == row["row_index"]
        assert int(role.attrib["columnIndex"]) == row["col_index"]
        assert int(role.attrib["rowSpan"]) == row["row_span"]
        assert int(role.attrib["colSpan"]) == row["col_span"]
        texts = [r["text"] for r in row["readings"]]
        assert texts == [item["text"] for item in region.get("transcription", [])]
        assert texts == [child.text for child in node.findall("./{*}TextEquiv/{*}Unicode")]
    for name in ("htrflow.page.xml", "htrflow.alto.xml"):
        assert not ET.parse(folder / name).findall(".//{*}TableCellRole")


def test_direct_and_guided_paths(tmp_path):
    code = """
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import cv2
from htrflow.document import Document
from htrflow.pipeline import steps
from htrflow.pipeline.pipeline import Pipeline
from htr_tables import api, readers
from htr_tables.drawn import synthetic
from examples.htrflow_pipeline import recognize
from scripts.htrflow_example import Pretended
import sys
path = Path(sys.argv[1]) / "test.png"
assert cv2.imwrite(str(path), synthetic()[0])
page = api.detect_cells(path, document_id="book", page_id="test")
sample = replace(page, grids=(), cells=page.cells[:3])
reader = Pretended()
pipeline = Pipeline([steps.TextRecognition(reader, batch_size=2)])
for _ in range(2):
    out = recognize(path, sample, pipeline, "fixture")
    assert [len(c.readings) for c in out.cells] == [1,1,1]
assert reader.read == 6 and not sample.cells[0].readings
api.register_htrflow()
document = Document(str(path))
a,b,c = sample.cells
sample = replace(sample, cells=(replace(a, flags=("little_ink",)), b,c))
api.attach_cells(sample, document)
document.leaves()[1].is_active = False
with (
    patch.object(readers, "folder_of", return_value=path.parent),
    patch.object(readers,"load") as load,
):
    load.return_value.read.return_value = [readers.Read("28/8 74",0.9,0.8)]
    step = steps.get_step_class("GuidedDates")("lion","day month year")
    step.run(document)
    assert len(load.return_value.read.call_args.args[0]) == 1
    assert [bool(r.transcription) for r in document.leaves()] == [False,False,True]
"""
    done = subprocess.run(
        [os.environ["HTRFLOW_PYTHON"], "-c", code, str(tmp_path)],
        cwd=ROOT,
        check=False,
        text=True,
        capture_output=True,
        encoding="utf-8",
        env=os.environ | {"PYTHONPATH": "src", "PYTHONUTF8": "1", "HF_HUB_OFFLINE": "1"},
    )
    assert done.returncode == 0, done.stderr[-3000:]


def test_readme_pipeline(tmp_path):
    import cv2

    from htr_tables.drawn import synthetic

    path = tmp_path / "runs/example/page.png"
    path.parent.mkdir(parents=True)
    assert cv2.imwrite(str(path), synthetic()[0])
    docs = (ROOT / "README.md").read_text("utf8")
    (block,) = [s for s in re.findall(r"```python\n(.*?)```", docs, re.S) if "from htrflow." in s]
    checks = """
assert all(len(c.readings)==1 for c in result.cells)
assert result.cells[0].readings[0].model_version=="1"
from htrflow.serialization.serialization import PageXML
first=result.cells[0]
two=ht.with_readings(result,{result.cell_id(first): ht.Reading("Å","predicted","test",0.0)})
PageXML().validate(ht.page_xml(two))
"""
    done = subprocess.run(
        [os.environ["HTRFLOW_PYTHON"], "-X", "utf8", "-c", block + checks],
        cwd=tmp_path,
        check=False,
        text=True,
        capture_output=True,
        encoding="utf-8",
        env=os.environ
        | {"PYTHONPATH": os.pathsep.join([str(ROOT / "src"), str(ROOT)]), "HF_HUB_OFFLINE": "1"},
    )
    assert done.returncode == 0, done.stderr[-3000:]
