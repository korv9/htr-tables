"""Run the public commands outside the checkout with no recognition weights."""

import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from htr_tables import api
from htr_tables.drawn import synthetic


def run_example(folder, name, *args):
    script = Path(__file__).resolve().parents[1] / "examples" / name
    return subprocess.run(
        [sys.executable, "-X", "utf8", script, "--output", "out", *args],
        cwd=folder,
        capture_output=True,
        encoding="utf-8",
        check=False,
    )


def test_ledger_preview(tmp_path):
    result = run_example(tmp_path, "quickstart.py")
    assert result.returncode == 0, result.stderr
    folder = tmp_path / "out"
    page = api.from_json((folder / "07393-f007.json").read_text("utf-8"))
    assert len(page.cells) == 189
    rows = [json.loads(line) for line in (folder / "rows.jsonl").read_text("utf-8").splitlines()]
    assert len(rows) == 27 and rows[23]["status"] == "unverified"
    birth = rows[23]["fields"]["birth"]
    assert birth["raw"] == "1850 Juni 29" and len(birth["cell_ids"]) == 3
    assert "27" in birth["assistant_comparison"]
    html = (folder / "preview.html").read_text("utf-8")
    assert "data:image/jpeg;base64," in html and "__PAGE_DATA__" not in html


@pytest.mark.parametrize("kind", ["missing", "invalid", "blank", "ruled"])
def test_custom(tmp_path, kind):
    path = tmp_path / "input.png"
    if kind == "invalid":
        path.write_bytes(b"bad")
    if kind in ("blank", "ruled"):
        image = synthetic()[0] if kind == "ruled" else np.full((800, 600), 255, np.uint8)
        assert cv2.imwrite(str(path), image)
    result = run_example(tmp_path, "custom_document.py", "--input", path)
    folder = tmp_path / "out"
    if kind == "ruled":
        assert result.returncode == 0, result.stderr
        assert len((folder / "cells.jsonl").read_text("utf-8").splitlines()) == 276
        assert (folder / "preview.html").is_file()
    else:
        assert result.returncode == 2 and "Traceback" not in result.stderr
        assert not folder.exists()


def test_custom_output_stays_with_its_source(tmp_path):
    path = tmp_path / "input.png"
    assert cv2.imwrite(str(path), synthetic()[0])
    assert run_example(tmp_path, "custom_document.py", "--input", path).returncode == 0
    original = (tmp_path / "out/cells.jsonl").read_bytes()
    path.rename(tmp_path / "other.png")
    rejected = run_example(tmp_path, "custom_document.py", "--input", "other.png")
    assert rejected.returncode == 2 and "another input" in rejected.stderr
    assert (tmp_path / "out/cells.jsonl").read_bytes() == original


def test_redaction_demo(tmp_path):
    result = run_example(tmp_path, "redaction_demo.py")
    assert result.returncode == 0, result.stderr
    shared = tmp_path / "out/shared"
    for name in (
        "redacted.png",
        "redacted_page.json",
        "redacted_cells.jsonl",
        "redacted_cells.csv",
        "redacted.page.xml",
        "redaction_report.json",
    ):
        assert (shared / name).is_file()
    report = json.loads((shared / "redaction_report.json").read_text("utf-8"))
    assert report["cells_redacted"] > 0 and report["suspected_detections"] > 0
    for text_file in (
        "redacted_page.json",
        "redacted_cells.jsonl",
        "redacted_cells.csv",
        "redacted.page.xml",
        "redaction_report.json",
    ):
        content = (shared / text_file).read_text("utf-8")
        synthetic_email = "@".join(("anna.test", "example.se"))
        for secret in (
            "811218-9876",
            "81I218-9876",
            synthetic_email,
            "070-123 45 67",
            "701063-2392",
            "synthetic-folio-01",
            "synthetic-volume-01",
            "local-demo",
        ):
            assert secret not in content
