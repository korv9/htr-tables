"""Public operations against invented inputs, including failure paths."""

import json
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from htr_tables import api
from htr_tables.cells import RegisteredValue
from htr_tables.drawn import synthetic


def test_page_round_trip(tmp_path):
    path = tmp_path / "page.png"
    assert cv2.imwrite(str(path), synthetic()[0])
    page = api.detect_cells(path, document_id="book", page_id="p")
    assert api.from_json(api.to_json(page)) == page
    assert len(page.grids) == 2
    assert len(page.cells) == 276
    assert not page.refused
    xml = ET.fromstring(api.page_xml(page))
    regions = xml.findall(".//{*}TextRegion")
    assert len(regions) == len(page.cells)
    for cell, region in zip(page.cells, regions, strict=True):
        role = region.find("./{*}Roles/{*}TableCellRole")
        assert int(role.attrib["rowIndex"]) == cell.row
        assert int(role.attrib["columnIndex"]) == cell.col
        assert region.attrib["id"] == f"t{cell.table}r{cell.row}c{cell.col}"


def test_invalid_input_and_no_table(tmp_path):
    path = tmp_path / "blank.png"
    path.touch()
    with pytest.raises(ValueError, match="empty image"):
        api.read_grey(path)
    with pytest.raises(ValueError, match="page_id"):
        api.detect_cells(path, document_id="book", page_id="")
    assert cv2.imwrite(str(path), np.full((500, 800), 255, dtype=np.uint8))
    page = api.detect_cells(path, document_id="book", page_id="blank")
    assert not page.grids and not page.cells


def test_general_reading_and_export():
    cell = api.ExtractedCell(
        0,
        0,
        0,
        ((1.125, 1), (12, 1), (12, 14), (1, 14)),
        registered=(RegisteredValue("private value", "example", "1"),),
    )
    page = api.CellPage("p", "book", 20, 20, "predicted", api.Provenance("fixture"), cells=(cell,))
    region = SimpleNamespace(
        annotations={"cell_id": page.cell_id(cell), "document_id": "book"},
        transcription=[SimpleNamespace(text="Örebro", confidence=0.2)],
    )
    document = SimpleNamespace(traverse=lambda: [region])
    result = api.collect_readings(page, document, "reader@1", least=0.5)
    (row,) = api.cell_records(result, "run")
    assert row["readings"][0]["text"] == "Örebro"
    assert row["polygon"][0] == 1.125
    assert row["flags"] == ["doubtful_text"]
    assert "private value" not in json.dumps(row)
    assert page.cells[0].registered and not page.cells[0].readings
    with pytest.raises(ValueError, match="duplicate"):
        api.collect_readings(page, SimpleNamespace(traverse=lambda: [region, region]), "r")
    region.annotations["document_id"] = "other"
    with pytest.raises(ValueError, match="another document"):
        api.collect_readings(page, document, "r")


def test_collapsed_cell_cannot_disappear():
    cell = api.ExtractedCell(0, 0, 0, ((21, 1), (25, 1), (25, 10), (21, 10)))
    page = api.CellPage("p", "book", 20, 20, "predicted", api.Provenance("fixture"), cells=(cell,))
    document = SimpleNamespace(polygon=SimpleNamespace(width=20, height=20))
    with pytest.raises(ValueError, match="clipping"):
        api.attach_cells(page, document, object, list)


@pytest.mark.parametrize("kind", ["grey", "bgr", "file"])
def test_input_types(tmp_path, kind):
    image = synthetic()[0]
    source = image
    if kind == "bgr":
        source = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    elif kind == "file":
        source = str(tmp_path / "test.png")
        assert cv2.imwrite(source, image)
    page = api.detect_cells(source, document_id="A", page_id="page")
    assert len(page.cells) == 276
    assert len(list(api.row_records(page))) == 46
    assert api.crop_cell(image, page.cells[0]).image.size


@pytest.mark.parametrize(
    "image",
    [np.zeros((2, 3)), np.zeros((0, 0), dtype=np.uint8), np.zeros((10, 20, 4), dtype=np.uint8)],
)
def test_bad_arrays(image):
    with pytest.raises(ValueError):
        api.detect_cells(image, document_id="A", page_id="p")


def test_readings_and_semantic_rows(tmp_path):
    cells = tuple(
        api.ExtractedCell(0, 0, i, ((i * 10, 0), (i * 10 + 10, 0), (i * 10 + 10, 10), (i * 10, 10)))
        for i in range(5)
    )
    page = api.CellPage("p", "A", 50, 10, "predicted", api.Provenance("fixture"), cells=cells)

    def region(c, text):
        return SimpleNamespace(
            annotations={"cell_id": page.cell_id(c)},
            transcription=[SimpleNamespace(text=text, confidence=0.45)],
        )

    regions = [region(c, t) for c, t in zip(cells[:4], ["Åsa", "Piga", "28/8 74", ""], strict=True)]
    regions[0].transcription.append(SimpleNamespace(text="Asa", confidence=0.1))
    doc = SimpleNamespace(traverse=lambda: reversed(regions))
    full = api.collect_readings(page, doc, "fixture", 0.5, alternatives=True)
    assert all("no_date" not in c.flags for c in full.cells)
    assert not full.cells[4].readings
    assert full.cells[3].readings[0].text == ""
    checked = api.collect_readings(page, doc, "fixture", check_dates=True)
    assert "no_date" in checked.cells[0].flags and "no_date" not in checked.cells[2].flags
    rows = api.row_records(
        full,
        {0: "name", 1: "occupation", 2: "birth", 6: "missing"},
        date_layouts={"birth": "day month year"},
    )
    api.write_jsonl(rows, tmp_path / "rows.jsonl")
    row = json.loads((tmp_path / "rows.jsonl").read_text("utf-8"))
    fields = row["fields"]
    assert fields["missing"] is None
    assert fields["birth"]["cell_id"] == page.cell_id(cells[2])
    assert fields["birth"]["readings"][0]["normalized_date"] == "XX74-08-28"
    assert fields["birth"]["readings"][0]["text"] == "28/8 74"
    assert [r["text"] for r in fields["name"]["readings"]] == ["Åsa", "Asa"]
    assert fields["occupation"]["readings"][0]["text"] == "Piga"
    assert row["status"] == "unverified"
    with pytest.raises(ValueError, match="distinct"):
        list(api.row_records(full, {0: "name", 1: "name"}))
    for value in ("", "unknown", None):
        regions[0].annotations["cell_id"] = value
        with pytest.raises(ValueError):
            api.collect_readings(page, doc, "fixture")


@pytest.mark.parametrize(
    ("raw", "layout", "normalized"),
    [
        ("28/8", "day month year", "XXXX-08-28"),
        ("2?/8 74", "day month year", ""),
        ("1900 Febr 29", "year month day", ""),
        ("1850-06-02", "year month day", "1850-06-02"),
        ("1844 3/7", "year day month", "1844-07-03"),
        ("Jan 22", "month day", "XXXX-01-22"),
        ("31/2 1840", "day month year", ""),
    ],
)
def test_normalization(raw, layout, normalized):
    result = api.normalize_date(raw, layout)
    assert result.raw_text == raw and result.normalized_date == normalized


def test_external_readers_and_detector_comparison():
    from htr_tables.cell_metrics import Cells, match_cells

    cell = api.ExtractedCell(0, 0, 0, ((0, 0), (50, 0), (50, 40), (0, 40)))
    page = api.CellPage("p", "A", 50, 40, "predicted", api.Provenance("custom"), cells=(cell,))
    key = page.cell_id(cell)
    candidate = api.Reading("Anna", "predicted", "reader-a", 0.4)
    other = api.Reading("Annie", "predicted", "reader-b")
    a = api.with_readings(page, {key: candidate}, least=0.5)
    b = api.with_readings(page, {key: other})
    assert not page.cells[0].readings and not b.cells[0].flags
    assert a.cells[0].flags == ("doubtful_text",)
    assert api.with_readings(a, {key: other}).cells[0].readings == (candidate, other)
    for invalid in [
        api.Reading("", "predicted", ""),
        api.Reading("A", "predicted", "x", float("nan")),
    ]:
        with pytest.raises(ValueError):
            api.with_readings(page, {key: invalid})
    with pytest.raises(ValueError):
        api.with_readings(page, {"unknown": other})
    shifted = api.ExtractedCell(0, 1, 0, cell.polygon)
    match = match_cells(Cells.from_cells([cell]), Cells.from_cells([shifted]))
    assert match.iou.tolist() == [1.0] and not match.placed[0]
    assert len(Cells.from_cells([])) == 0


def test_page_xml_escaping_and_control_characters():
    reading = api.Reading('Åsa & <"Örebro">\tline1\nline2\x00\x0b\x1f', "predicted", 'r<&"\x0b>')
    cell = api.ExtractedCell(0, 0, 0, ((0, 0), (10, 0), (10, 10), (0, 10)), readings=(reading,))
    page = api.CellPage(
        'p<&"\x0b', "book", 20, 20, "predicted", api.Provenance('m<&"\x0b'), cells=(cell,)
    )
    root = ET.fromstring(api.page_xml(page))
    page_el = root.find("./{*}Page")
    assert page_el is not None and page_el.attrib["imageFilename"] == 'p<&"'
    equiv = root.find(".//{*}TextEquiv")
    assert equiv is not None and equiv.attrib["comments"] == 'r<&">'
    unicode_el = equiv.find("./{*}Unicode")
    assert unicode_el is not None and unicode_el.text == 'Åsa & <"Örebro">\tline1\nline2'


def test_write_jsonl_is_atomic_on_nan(tmp_path):
    target = tmp_path / "rows.jsonl"
    with pytest.raises(ValueError):
        api.write_jsonl(iter([{"ok": 1}, {"bad": float("nan")}]), target)
    assert not target.exists()
    assert list(tmp_path.iterdir()) == []

    api.write_jsonl([{"ok": "initial"}], target)
    original = target.read_text(encoding="utf-8")
    with pytest.raises(ValueError):
        api.write_jsonl(iter([{"ok": 2}, {"bad": float("nan")}]), target)
    assert target.read_text(encoding="utf-8") == original
    assert [p.name for p in tmp_path.iterdir()] == ["rows.jsonl"]


def test_to_json_rejects_nan():
    cell = api.ExtractedCell(
        0,
        0,
        0,
        ((0, 0), (10, 0), (10, 10), (0, 10)),
        readings=(api.Reading("x", "predicted", "reader", float("nan")),),
    )
    page = api.CellPage("p", "book", 20, 20, "predicted", api.Provenance("m"), cells=(cell,))
    with pytest.raises(ValueError):
        api.to_json(page)


def test_public_namespace_is_clean():
    import htr_tables

    assert dir(htr_tables) == sorted(htr_tables.__all__)
    for leaked in (
        "CodeType",
        "ModuleType",
        "Path",
        "importlib",
        "sys",
        "cut",
        "attach",
        "register",
    ):
        assert leaked not in dir(htr_tables)
        assert not hasattr(htr_tables, leaked)
    for name in ("crop_cell", "attach_cells", "register_htrflow"):
        assert name in htr_tables.__all__
        assert callable(getattr(htr_tables, name))
