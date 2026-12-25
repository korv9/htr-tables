"""Public interface, resumable processing and stable projections on invented data."""

import csv
import importlib.util
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

import htr_tables as ht
from htr_tables import api
from htr_tables.cells import RegisteredValue
from htr_tables.drawn import synthetic


@pytest.fixture
def page():
    cell = ht.ExtractedCell(
        0,
        0,
        1,
        ((1, 2), (22, 2), (22, 30), (1, 30)),
        col_span=2,
        registered=(RegisteredValue("secret", "register", "1"),),
    )
    return ht.CellPage(
        "folio",
        "volume",
        40,
        50,
        "predicted",
        ht.Provenance("lines", "1"),
        cells=(cell,),
        image_filename="test.png",
        image_sha256="b" * 64,
        run_id="detection",
    )


@pytest.fixture
def read(page):
    candidates = [
        ht.Reading("1850 Juni 29", "predicted", "ÅÄÖ", 0.0, "lion", "1", "beam", "ocr"),
        ht.Reading("1850 Juni 27", "annotated", "editor"),
    ]
    return ht.with_readings(page, {page.cell_id(page.cells[0]): candidates}, check_dates=True)


def test_sources(tmp_path):
    assert ht.detect_cells is api.detect_cells
    a = synthetic()[0]
    f = tmp_path / "a.png"
    assert cv2.imwrite(str(f), a)
    p = ht.detect_cells(source=f)
    assert p == api.detect_cells(path=str(f))
    assert p.image_filename == f.name and p.image_sha256
    other = tmp_path / "sub" / f.name
    other.parent.mkdir()
    other.write_bytes(f.read_bytes())
    second = ht.detect_cells(other)
    assert second.document_id != p.document_id and second.page_id != p.page_id
    array = ht.detect_cells(a)
    assert array == ht.detect_cells(a.copy())
    assert array.image_filename is None
    with pytest.raises(TypeError):
        ht.detect_cells(a, path=f)


def test_identity(page, read):
    key = page.cell_id(page.cells[0])
    restored = ht.from_json(ht.to_json(read))
    assert restored == read and restored.cell_id(restored.cells[0]) == key
    for new in [
        replace(page, document_id="B"),
        replace(page, page_id="b"),
        replace(page, image_sha256="c" * 64),
        replace(page, width=99),
        replace(page, cells=(replace(page.cells[0], col_span=1),)),
    ]:
        with pytest.raises(ValueError, match="does not have"):
            ht.with_readings(new, {key: read.cells[0].readings})
    for name in ("document_id", "page_id", "image_sha256", "run_id"):
        with pytest.raises(ValueError):
            replace(page, **{name: " "})
    data = json.loads(ht.to_json(page))
    data["cells"][0]["polygon"][0][0] = 0
    with pytest.raises(ValueError, match="geometry"):
        ht.from_json(json.dumps(data))
    for k in ("geometry_id", "image_filename", "image_sha256", "run_id"):
        del data[k]
    assert ht.from_json(json.dumps(data)).image_sha256 is None
    for name in ("image_sha256", "geometry_id", "page_id", "document_id"):
        region = SimpleNamespace(annotations={"cell_id": key, name: "other"}, transcription=[])
        with pytest.raises(ValueError):
            ht.collect_readings(page, SimpleNamespace(traverse=lambda r=region: [r]), "reader")


@pytest.mark.parametrize(
    ("raw", "status", "value"),
    [
        ("1850 Juni 29", "valid", "1850-06-29"),
        ("1850-06-29", "valid", "1850-06-29"),
        ("1850 Novb. 9", "valid", "1850-11-09"),
        ("28/8 74", "incomplete", "XX74-08-28"),
        ("28/8", "incomplete", "XXXX-08-28"),
        ("1850 Juni", "incomplete", None),
        ("1850-13", "invalid", None),
        ("1850- -29", "unresolved", None),
        ("1850", "incomplete", None),
        ("1900-02-29", "invalid", None),
        ("2000-02-29", "valid", "2000-02-29"),
        ("1850 Jun? 2", "unresolved", None),
        ("1850 Jani 2", "unresolved", None),
        ("31/4 74", "invalid", None),
    ],
)
def test_consistent_dates(page, raw, status, value):
    parsed = ht.normalize_date(raw)
    assert parsed.raw_text == raw and parsed.status == status
    p = ht.with_readings(
        page, {page.cell_id(page.cells[0]): ht.Reading(raw, "predicted", "r")}, check_dates=True
    )
    (cell,) = p.cells
    assert ("no_date" in cell.flags) == (value is None)
    row = next(ht.row_records(p, {1: "birth"}, date_layouts={"birth": parsed.layout}))
    candidate = row["fields"]["birth"]["readings"][0]
    assert candidate["text"] == raw and candidate["date_status"] == status
    assert candidate["normalized_date"] == cell.readings[0].normalized_date == value


@pytest.mark.parametrize("fmt", ["csv", "jsonl"])
@pytest.mark.parametrize("level", ["cell", "row", "reading"])
def test_exports(read, tmp_path, fmt, level):
    path = tmp_path / "new" / fmt
    save = getattr(read.write, fmt)
    save(path=path, level=level)
    original = path.read_bytes()
    assert "secret" not in original.decode() and "ÅÄÖ" in original.decode()
    with pytest.raises(FileExistsError):
        save(path)
    save(path, mode="ignore")
    assert path.read_bytes() == original
    save(path, mode="append", level=level)
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream)) if fmt == "csv" else [json.loads(s) for s in stream]
    assert len(rows) == (4 if level == "reading" else 2)
    assert all(r["level"] == level for r in rows)
    with pytest.raises(ValueError):
        save(path, mode="append", level="row" if level == "cell" else "cell")
    path.write_text("broken", encoding="utf-8")
    with pytest.raises(ValueError):
        save(path, mode="append", level=level)
    assert path.read_bytes() == b"broken"
    save(path, mode="overwrite", level=level)
    assert path.read_bytes() == original


def test_single_page(read, tmp_path):
    for save in (read.write.json, read.write.page_xml):
        with pytest.raises(ValueError, match="append"):
            save(tmp_path / "out", mode="append")
    read.write.json(tmp_path / "page.json")
    assert ht.from_json((tmp_path / "page.json").read_text("utf8")) == read
    read.write.page_xml(tmp_path / "page.xml")
    root = ET.parse(tmp_path / "page.xml")
    assert root.find("{*}Page").get("imageFilename") == "test.png"
    assert root.find(".//{*}TableCellRole").get("colSpan") == "2"
    assert [t.get("conf") for t in root.findall(".//{*}TextEquiv")] == ["0.0", None]
    assert 'imageFilename="scan.tif"' in ht.page_xml(read, image_filename="scan.tif")


def test_optional(monkeypatch, page):
    monkeypatch.setitem(sys.modules, "pyarrow", None)
    with pytest.raises(ModuleNotFoundError, match="pip install pyarrow"):
        page.to_arrow()


@pytest.mark.parametrize("level", ["cell", "row", "reading"])
def test_arrow(read, page, tmp_path, level):
    pq = pytest.importorskip("pyarrow.parquet")
    table = read.to_arrow(level)
    assert (
        table.schema
        == replace(page, cells=()).to_arrow(level).schema
        == page.to_arrow(level).schema
    )
    assert not table.schema.field("page_id").nullable
    assert table.schema.field("image_sha256").nullable
    assert len(table) == (2 if level == "reading" else 1)
    assert "secret" not in str(table.to_pylist())
    single = tmp_path / "one.parquet"
    read.write.parquet(single, level=level)
    assert pq.read_table(single).equals(table)
    with pytest.raises(ValueError):
        page.write.parquet(single, level=level, mode="append")
    folder = tmp_path / "dataset"
    for p in (page, read):
        p.write.parquet(folder, level=level, mode="append")
    assert len(list(folder.glob("*.parquet"))) == 2
    assert len(pq.read_table(folder)) == len(table) + len(page.to_arrow(level))
    with pytest.raises(ValueError):
        page.write.parquet(folder, mode="append", level="row" if level == "cell" else "cell")
    if level == "cell":
        row = table.to_pylist()[0]
        assert row["polygon"][0] == [1.0, 2.0]
        assert row["readings"][0]["model_id"] == "lion"
        assert row["readings"][1]["confidence"] is None
        duckdb = pytest.importorskip("duckdb")
        assert duckdb.read_parquet(str(single)).fetchall()


def test_batch(tmp_path):
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    blank = np.full((500, 800), 255, np.uint8)
    a.write_bytes(b"bad")
    assert cv2.imwrite(str(b), blank)
    folder = tmp_path / "out"

    def run(run_id="r", resume=True):
        return ht.process_batch([b, a, b], folder, document_id="book", run_id=run_id, resume=resume)

    report = run()
    assert report.failed == report.successful == 1 and report.pages[0].error
    assert cv2.imwrite(str(a), blank)
    assert run().skipped == 1 and run().skipped == 2
    out = folder / report.pages[0].output
    out.unlink()
    assert run().successful == 1
    out.write_bytes(b"{}")
    assert run().successful == 1
    assert cv2.imwrite(str(a), blank - 1)
    assert run().successful == 1
    assert run("new").successful == 2
    assert run("new", False).successful == 2
    assert len(list((folder / "pages").glob("*.json"))) == 2
    assert json.loads((folder / "manifest.json").read_text("utf8"))["run_id"] == "new"


def test_readme(tmp_path, monkeypatch):
    docs = (Path(__file__).parents[1] / "README.md").read_text("utf8")
    blocks = re.findall(r"```python\n(.*?)```", docs, re.S)
    assert len(blocks) == 7
    monkeypatch.chdir(tmp_path)
    Path("runs/example").mkdir(parents=True)
    assert cv2.imwrite("runs/example/page.png", synthetic()[0])
    scope = {}
    for block in blocks:
        if "from htrflow." in block:
            continue
        if "import pyarrow" in block and not importlib.util.find_spec("pyarrow"):
            continue
        exec(block, scope)
    assert scope["report"].successful == 1
    assert scope["date"].normalized_date == "1850-06-29"
    assert scope["page"] == scope["restored"]
    if "pq" in scope:
        assert scope["pq"].read_table("output/register").num_rows == 552
        import duckdb

        sql = re.search(r"```sql\n(.*?)```", docs, re.S)[1]
        assert sum(row[2] for row in duckdb.sql(sql).fetchall()) == 276


def test_batch_ownership_and_checkpoint(tmp_path):
    path = tmp_path / "a.png"
    assert cv2.imwrite(str(path), np.full((500, 800), 255, np.uint8))
    output = tmp_path / "out"
    output.mkdir()
    manifest = output / "manifest.json"
    manifest.write_text("existing", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        ht.process_batch([path], output, document_id="a", run_id="r")
    assert manifest.read_text("utf-8") == "existing"
    folder = tmp_path / "managed"
    ht.process_batch([path], folder, document_id="a", run_id="r")
    with pytest.raises(ValueError, match="another document"):
        ht.process_batch([path], folder, document_id="b", run_id="r")
    (folder / "manifest.json").unlink()
    assert ht.process_batch([path], folder, document_id="a", run_id="r").skipped == 1
    checkpoint = next((folder / "checkpoints").glob("*.json"))
    info = json.loads(checkpoint.read_text("utf8"))
    info["inputs"]["config_id"] = "old"
    checkpoint.write_text(json.dumps(info), encoding="utf8")
    assert ht.process_batch([path], folder, document_id="a", run_id="r").successful == 1


def test_wrong_file_and_shifted_region(page, tmp_path):
    file = tmp_path / "scan.png"
    assert cv2.imwrite(str(file), np.full((page.height, page.width), 255, np.uint8))
    doc = SimpleNamespace(
        _image_path=file, polygon=SimpleNamespace(width=page.width, height=page.height)
    )
    with pytest.raises(ValueError, match="image_sha256"):
        ht.attach_cells(page, doc, object, list)
    region = SimpleNamespace(
        annotations={"cell_id": page.cell_id(page.cells[0])},
        polygon=page.cells[0].polygon,
        transcription=[],
    )
    parent = SimpleNamespace(polygon=SimpleNamespace(xmin=1, ymin=0), regions=[region])
    document = SimpleNamespace(regions=[parent], traverse=lambda: [region])
    with pytest.raises(ValueError, match="polygon"):
        ht.collect_readings(page, document, "r")


def test_append_checks_nested_shape_and_version(read, tmp_path):
    file = tmp_path / "records.jsonl"
    read.write.jsonl(file)
    row = json.loads(file.read_text("utf8"))
    for key, value in [
        ("schema_version", "next"),
        ("cell_id", None),
        ("polygon", [[1, 2]]),
        ("readings", [{"text": "x"}]),
    ]:
        existing = json.dumps(row | {key: value})
        file.write_text(existing, encoding="utf8")
        with pytest.raises(ValueError, match="incompatible"):
            read.write.jsonl(file, mode="append")
        assert file.read_text("utf8") == existing


def test_interrupted_parquet_append(read, tmp_path):
    pq = pytest.importorskip("pyarrow.parquet")
    folder = tmp_path / "dataset"
    read.write.parquet(folder, mode="append")
    (folder / ("." + "a" * 32 + ".tmp")).write_bytes(b"partial")
    replace(read, run_id="another").write.parquet(folder, mode="append")
    assert set(pq.read_table(folder)["run_id"].to_pylist()) == {"detection", "another"}
    (folder / "bad.parquet").write_bytes(b"broken")
    with pytest.raises((ValueError, OSError)):
        read.write.parquet(folder, mode="append")
    assert len(list(folder.glob("*.parquet"))) == 3


def test_duplicate_json_keys_are_rejected(read, tmp_path):
    path = tmp_path / "data.jsonl"
    read.write.jsonl(path)
    original = b'{"page_id":"other",' + path.read_bytes()[1:]
    path.write_bytes(original)
    with pytest.raises(ValueError, match="incompatible"):
        read.write.jsonl(path, mode="append")
    assert path.read_bytes() == original
    with pytest.raises(ValueError, match="duplicate"):
        ht.from_json('{"document_id":"other",' + ht.to_json(read)[1:])


def test_scoped_ids_survive_mutable_input(page):
    polygon = [list(p) for p in page.cells[0].polygon]
    cells = [replace(page.cells[0], polygon=polygon)]
    reconstructed = replace(page, cells=cells)
    key = reconstructed.cell_id(cells[0])
    polygon[0][0] = 42
    cells.clear()
    assert reconstructed == page
    assert key == page.cell_id(page.cells[0])
    assert next(ht.cell_records(page))["run_id"] == page.run_id
