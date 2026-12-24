"""Cells through a real HTRflow: its pipeline, its step for text recognition, its three formats.

Only the reader is pretended, so no weights are needed. HTRflow wants other versions of packages
than this project, so it lives in an environment of its own, named by `HTRFLOW_PYTHON`:

    uv venv <folder>
    uv pip install --python <folder> "htrflow @ git+https://github.com/AI-Riksarkivet/htrflow@ad686f5"
    HTRFLOW_PYTHON=<folder>/bin/python uv run python scripts/verify.py htrflow
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
PINNED = "0.2.7"
pytestmark = pytest.mark.htrflow


@pytest.fixture(scope="module")
def result():
    python = os.environ.get("HTRFLOW_PYTHON")
    if not python:
        pytest.fail("set HTRFLOW_PYTHON to the Python of an environment with HTRflow")
    done = subprocess.run(
        [python, "scripts/htrflow_example.py"], cwd=ROOT, check=False, capture_output=True,
        text=True, encoding="utf-8",
        env=os.environ | {"PYTHONPATH": "src", "PYTHONUTF8": "1", "HF_HUB_OFFLINE": "1"},
    )  # fmt: skip
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout[done.stdout.index("{\n") :])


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
