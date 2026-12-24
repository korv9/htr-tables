"""What lies in `results/` comes from open sources only, and nothing unknown is filled in."""

import csv
from pathlib import Path

import pytest

from htr_tables.experiments import publish

ROOT = Path(__file__).parents[1]
FILES = sorted((ROOT / "results").rglob("*.csv"))


def rows(name):
    with (ROOT / "results" / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def test_nothing_known_is_not_an_empty_reading(tmp_path, monkeypatch):
    monkeypatch.setattr(publish, "OUT", tmp_path)
    publish.table("x.csv", [{"a": publish.said(None), "b": publish.said(""), "c": 1 / 3}])
    assert (tmp_path / "x.csv").read_text("utf-8") == "a,b,c\n,(empty),0.3333\n"
    with pytest.raises(ValueError, match="empty"):
        publish.table("y.csv", [])


def test_an_interval_is_told_from_a_list():
    found = list(publish.flat({"m": [0.5, 0.4, 0.6], "n": [3, 1]}))
    assert [(r["level_1"], r["value"], r["low_95"]) for r in found] == [
        ("m", 0.5, 0.4), ("n", "[3, 1]", None)]  # fmt: skip


@pytest.mark.parametrize("file", FILES, ids=lambda f: f.name)
def test_no_restricted_source(file):
    text = file.read_text("utf-8").casefold()
    for sign in ("eval_lines", "ra-ood-lines z", "swedpop", "/files/", "sha256", "testset"):
        assert sign not in text


def test_single_readings_come_from_open_sources():
    """Files with raw text of a model: every row must be of a source with a licence."""
    cells = {"handwriting/swedish-dates-by-reader.csv": ("cell", "Type"),
             "domain-adaptation/new-swedish-dates.csv": ("cell", "Type"),
             "impact-review/swedish-queue.csv": ("cell", "Type"),
             "handwriting/occupations-in-court-records.csv": ("source", publish.LINES_ALLOWED),
             "handwriting/court-lines-by-mixture.csv": ("line", ""),
             "rotemansarkivet/records.csv": ("record_id", "07393-"),
             "rotemansarkivet/names-by-reader.csv": ("record_id", "07393-"),
             "rotemansarkivet/birth-dates-by-reader.csv": ("record_id", "07393-")}  # fmt: skip
    with_text = {f.relative_to(ROOT / "results").as_posix() for f in FILES
                 if "_raw" in f.open(encoding="utf-8").readline()}  # fmt: skip
    assert with_text == set(cells)
    for name, (column, start) in cells.items():
        assert all(r[column].startswith(start) for r in rows(name)), name


def test_github_can_show_every_table():
    assert not [f.name for f in FILES if f.stat().st_size > 512 * 1024]


def test_records_are_unverified_and_unread_stays_unknown():
    found = rows("rotemansarkivet/records.csv")
    assert len(found) == 405
    assert {r["status"] for r in found} == {"unverified"}
    assert all(bool(r["birth_not_read_because"]) != bool(r["birth_text_raw"]) for r in found)
