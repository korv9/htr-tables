import hashlib
import io
import zipfile

import pytest

from htr_tables import dataset
from htr_tables.page2013 import read_page

XML = """<PcGts xmlns="http://schema.primaresearch.org/PAGE/gts/pagecontent/2013-07-15">
<Page imageFilename="a_1.jpg" imageWidth="100" imageHeight="50"><TableRegion id="t">
<Coords points="0,0 0,40 90,40 90,0"/>
<TableCell row="1" col="2" rowSpan="1" colSpan="2" custom="structure {type:multi-line;}">
<Coords points="0,0 0,20 45,20 45,0"/>
<TextLine><TextEquiv><Unicode>Anna</Unicode></TextEquiv></TextLine>
<TextLine><TextEquiv><Unicode>Maja</Unicode></TextEquiv></TextLine></TableCell>
<TableCell row="0" col="0"><Coords points="45,0 45,20 90,20 90,0"/></TableCell>
</TableRegion></Page></PcGts>"""


def test_reader(tmp_path):
    path = tmp_path / "a_1.xml"
    path.write_text(XML)
    page = read_page(path)
    first, second = page.tables[0].cells
    assert (page.width, page.height) == (100, 50)
    assert (first.row, first.col, first.row_span, first.col_span) == (1, 2, 1, 2)
    assert (first.kind, first.text) == ("multi-line", "Anna\nMaja")
    assert first.polygon[2] == (45, 20)
    assert (second.kind, second.text) == (None, None)


def test_reader_refuses_entities(tmp_path):
    path = tmp_path / "bad.xml"
    path.write_text('<!DOCTYPE x [<!ENTITY a "b">]>' + XML)
    with pytest.raises(ValueError):
        read_page(path)


def test_book_ignores_split_prefix():
    assert dataset.book("mands-simo_muuttaneet_ap_47") == dataset.book("simo_muuttaneet_ap_9")


def test_unsafe_archive_entry(tmp_path):
    with pytest.raises(ValueError):
        dataset.safe_target(tmp_path, "../outside")


def test_disk_reserve(tmp_path):
    with pytest.raises(SystemExit):
        dataset.require_space(tmp_path, 10**18)


class Response(io.BytesIO):
    status = 206


def test_download_resumes(tmp_path, monkeypatch):
    payload = bytes(range(256)) * 10
    starts = []

    def request(url, start=None, end=None):
        starts.append(start)
        if len(starts) == 1:
            return Response(payload[start : start + 100])  # connection ends early
        return Response(payload[start:])

    monkeypatch.setattr(dataset, "request", request)
    monkeypatch.setattr(dataset, "RESERVE", 0)
    target = tmp_path / "x.zip"
    dataset.download("u", target, len(payload), hashlib.md5(payload).hexdigest())
    assert starts == [0, 100]
    assert target.read_bytes() == payload
    with pytest.raises(SystemExit):
        dataset.download("u", tmp_path / "y.zip", len(payload), "wrong")
    assert not (tmp_path / "y.zip").exists()


def test_extract_repairs_and_skips(tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("release/training-set/a_1.jpg", b"image")
    with zipfile.ZipFile(buffer) as archive:
        members = dataset.image_members(archive)
        assert dataset.extract(archive, members, tmp_path) == 1
        assert dataset.extract(archive, members, tmp_path) == 0
        (tmp_path / "images/training-set/a_1.jpg").write_bytes(b"imagX")
        assert dataset.extract(archive, members, tmp_path) == 1


def test_only_known_flaws_are_accepted():
    clean = {"errors": [], "missing_image": [], "no_cells": []}
    assert dataset.acceptable(clean)
    assert dataset.acceptable({**clean, "missing_image": list(dataset.KNOWN_MISSING)})
    assert not dataset.acceptable({**clean, "missing_image": ["new"]})
    assert not dataset.acceptable({**clean, "no_cells": ["new"]})
    assert not dataset.acceptable({**clean, "errors": ["x"]})
