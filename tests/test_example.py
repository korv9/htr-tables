"""The example in the README runs without data."""

import json

from scripts.example import main


def test_example(tmp_path):
    main(tmp_path)
    rows = [json.loads(line) for line in (tmp_path / "cells.jsonl").read_text("utf-8").splitlines()]
    assert len(rows) == 276  # two drawn tables with 23 rows and 6 columns
    assert (tmp_path / "cells.page.xml").read_text("utf-8").count("<TextRegion ") == 276
    assert all(r["geometry_origin"] == "predicted" and r["readings"] == [] for r in rows)
