"""Run with python -I in a clean environment containing only the installed core wheel."""

import json
import runpy
import sys
from contextlib import chdir
from importlib.metadata import distribution
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

import htr_tables


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    assert not Path(htr_tables.__file__).resolve().is_relative_to(root / "src")
    assert find_spec("htr_tables.experiments") is None
    assert not any(type(f).__module__ == "htr_tables" for f in sys.meta_path)
    for name in ("pyarrow", "torch", "htrflow", "sklearn", "PIL", "matplotlib", "scipy"):
        assert find_spec(name) is None, name
    for item in distribution("htr-tables").files or ():
        if item.parts[0].endswith(".dist-info"):
            continue
        assert item.parts[0] == "htr_tables", item
        assert item.suffix in {".py", ".pyc"} or item.name == "py.typed", item
    with TemporaryDirectory() as tmp, chdir(tmp):
        runpy.run_path(str(root / "scripts/example.py"))["main"](Path(tmp))
        rows = (Path(tmp) / "cells.jsonl").read_text("utf-8").splitlines()
        assert len(rows) == len({json.loads(r)["cell_id"] for r in rows}) == 276
        from htr_tables import api

        page = api.detect_cells(Path("page.png"), document_id="consumer", page_id="page")
        assert htr_tables.detect_cells(source="page.png").image_sha256
        page.write.csv("wheel.csv")
        assert Path("wheel.csv").is_file()
        try:
            page.to_arrow()
        except ModuleNotFoundError as error:
            assert "pip install pyarrow" in str(error)
        else:
            raise AssertionError("Unexpected Arrow installation")
        assert api.from_json(api.to_json(page)) == page
        assert len(list(api.row_records(page))) == 46
        assert len(list(api.cell_records(page, "consumer"))) == 276
        assert api.crop_cell(api.read_grey(Path("page.png")), page.cells[0]).image.size
        assert "TableCellRole" in api.page_xml(page)
        from htr_tables.cell_metrics import Cells

        assert len(Cells.from_cells(page.cells)) == 276
        first = page.cell_id(page.cells[0])
        read = api.with_readings(page, {first: api.Reading("A", "predicted", "fixture")})
        assert read.cells[0].readings[0].text == "A" and not page.cells[0].readings
        redacted = htr_tables.redact(read, policy=htr_tables.RedactionPolicy(columns=[0]))
        assert redacted.report.cells_redacted > 0
        assert htr_tables.sanitize_for_sharing(redacted.page).image_filename is None
        try:
            api.register_htrflow()
        except ModuleNotFoundError as error:
            assert "Install HTRflow" in str(error)
        else:
            raise AssertionError("Unexpected HTRflow installation")
    print("Installed core wheel passed")


if __name__ == "__main__":
    main()
