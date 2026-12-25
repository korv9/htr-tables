"""Tests for opt-in deterministic PII redaction (`redact_cells` and `mask_image`)."""

import json
import re
import xml.etree.ElementTree as ET

import numpy as np
import pytest

import htr_tables as ht
from htr_tables import api
from htr_tables.cells import CellPage, ExtractedCell, Provenance, Reading, RegisteredValue


def _make_cell(
    col: int,
    *,
    row: int = 0,
    x0: float = 20.0,
    y0: float = 20.0,
    x1: float = 80.0,
    y1: float = 60.0,
    readings: tuple[Reading, ...] = (),
    registered: tuple[RegisteredValue, ...] = (),
) -> ExtractedCell:
    return ExtractedCell(
        table=0,
        row=row,
        col=col,
        polygon=((x0, y0), (x1, y0), (x1, y1), (x0, y1)),
        readings=readings,
        registered=registered,
    )


def _make_page(*cells: ExtractedCell, width: int = 200, height: int = 120) -> CellPage:
    return CellPage(
        page_id="p1",
        document_id="doc1",
        width=width,
        height=height,
        origin="predicted",
        provenance=Provenance("fixture"),
        cells=cells,
    )


def test_swedish_pnr_and_samordningsnummer():
    # Official Skatteverket test numbers:
    # 811218-9876 (valid personnummer), 19811218-9876 (12-digit), 701063-2391 (samordningsnummer)
    # 811218-9875 (invalid Luhn), 811318-9876 (invalid month), 2026-04-15 / 123456-7890 (non-PNR)
    c_pnr10 = _make_cell(0, readings=(Reading("Pnr 811218-9876 här", "predicted", "r@1"),))
    c_pnr12 = _make_cell(1, readings=(Reading("19811218+9876", "predicted", "r@1"),))
    c_coord = _make_cell(2, readings=(Reading("Samordning 701063 2391", "predicted", "r@1"),))
    c_bad_luhn = _make_cell(3, readings=(Reading("Ogiltig 811218-9875", "predicted", "r@1"),))
    c_bad_date = _make_cell(4, readings=(Reading("Datum 2026-04-15 kr 1000", "predicted", "r@1"),))
    c_feb29_nonleap = _make_cell(5, readings=(Reading("19850229-1231", "predicted", "r@1"),))
    page = _make_page(c_pnr10, c_pnr12, c_coord, c_bad_luhn, c_bad_date, c_feb29_nonleap)

    redacted = ht.redact_cells(page, swedish_pnr=True)

    # Original page is untouched.
    assert page.cells[0].readings[0].text == "Pnr 811218-9876 här"
    assert "redacted" not in page.cells[0].flags

    assert redacted.cells[0].readings[0].text == "Pnr [MASKERAD] här"
    assert "redacted" in redacted.cells[0].flags

    assert redacted.cells[1].readings[0].text == "[MASKERAD]"
    assert "redacted" in redacted.cells[1].flags

    assert redacted.cells[2].readings[0].text == "Samordning [MASKERAD]"
    assert "redacted" in redacted.cells[2].flags

    # Invalid Luhn, normal date/amount, and impossible leap date are untouched.
    for idx in (3, 4, 5):
        assert redacted.cells[idx] == page.cells[idx]
        assert "redacted" not in redacted.cells[idx].flags


def test_column_redaction_including_empty_and_unread():
    c_with_text = _make_cell(0, readings=(Reading("Anna Andersson", "predicted", "r@1"),))
    c_empty_text = _make_cell(1, readings=(Reading("", "predicted", "r@1"),))
    c_unread = _make_cell(2, readings=())
    c_keep = _make_cell(3, readings=(Reading("Stockholm", "predicted", "r@1"),))
    page = _make_page(c_with_text, c_empty_text, c_unread, c_keep)

    redacted = api.redact_cells(page, columns={0, 1, 2}, replacement="[DOLD]")

    assert redacted.cells[0].readings[0].text == "[DOLD]"
    assert redacted.cells[1].readings[0].text == "[DOLD]"
    assert redacted.cells[2].readings == ()
    for idx in (0, 1, 2):
        assert "redacted" in redacted.cells[idx].flags
    assert redacted.cells[3] == page.cells[3]
    assert "redacted" not in redacted.cells[3].flags
    # Original remains immutable.
    assert page.cells[0].readings[0].text == "Anna Andersson"
    assert "redacted" not in page.cells[2].flags


def test_custom_patterns_and_detector_hook():
    c0 = _make_cell(0, readings=(Reading("Tel: 070-1234567, Ref ABC-99", "predicted", "r@1"),))
    c1 = _make_cell(1, readings=(Reading("Bostad hos Karl Svensson i Lund", "predicted", "r@1"),))
    c2 = _make_cell(2, readings=(Reading("Ingen träff", "predicted", "r@1"),))
    page = _make_page(c0, c1, c2)

    def mock_ner(text: str):
        target = "Karl Svensson"
        pos = text.find(target)
        if pos != -1:
            return [(pos, pos + len(target))]
        return []

    redacted = ht.redact_cells(
        page,
        patterns={"phone": r"\b07\d-\d{7}\b", "ref": re.compile(r"\bABC-\d+\b")},
        detector=mock_ner,
    )

    assert redacted.cells[0].readings[0].text == "Tel: [MASKERAD], Ref [MASKERAD]"
    assert "redacted" in redacted.cells[0].flags
    assert redacted.cells[1].readings[0].text == "Bostad hos [MASKERAD] i Lund"
    assert "redacted" in redacted.cells[1].flags
    assert redacted.cells[2] == page.cells[2]

    with pytest.raises(ValueError, match="invalid detector span"):
        ht.redact_cells(page, detector=lambda text: [(0, len(text) + 5)])


def test_mask_image_greyscale_and_bgr():
    c_redacted = _make_cell(0, x0=20, y0=20, x1=60, y1=50)
    c_clean = _make_cell(1, x0=110, y0=20, x1=150, y1=50)
    page = _make_page(c_redacted, c_clean, width=200, height=100)
    redacted = ht.redact_cells(page, columns={0})

    # Greyscale image.
    grey = np.full((100, 200), 200, dtype=np.uint8)
    masked_grey = ht.mask_image(grey, redacted, padding=4, color=0)
    assert np.all(grey == 200)  # original not mutated
    assert masked_grey[35, 40] == 0  # inside redacted cell
    assert masked_grey[17, 40] == 0  # inside 4px padding above y0=20
    assert masked_grey[10, 40] == 200  # outside padding
    assert masked_grey[35, 130] == 200  # clean cell untouched

    # 3-channel BGR image with scalar color=255 (must fill all 3 channels).
    bgr = np.full((100, 200, 3), 50, dtype=np.uint8)
    masked_bgr = ht.mask_image(bgr, redacted, padding=4, color=255)
    assert np.all(bgr == 50)
    assert tuple(masked_bgr[35, 40]) == (255, 255, 255)
    assert tuple(masked_bgr[35, 130]) == (50, 50, 50)

    # Clipping near image border should not raise.
    edge_cell = _make_cell(0, x0=0, y0=0, x1=10, y1=10)
    edge_page = ht.redact_cells(_make_page(edge_cell, width=30, height=30), columns={0})
    small = np.full((30, 30), 128, dtype=np.uint8)
    masked_small = ht.mask_image(small, edge_page, padding=10, color=0)
    assert masked_small[0, 0] == 0
    assert masked_small[29, 29] == 128


def test_no_pii_leak_across_exports():
    # Primary reading has valid PNR; alternative reading has an OCR typo (invalid Luhn)
    # that would leak if alternatives were not also sanitised; cell also has normalized_date
    # and a linked RegisteredValue.
    secret_pnr = "811218-9876"
    secret_alt = "811218-9875"
    secret_date = "1981-12-18"
    secret_reg = "Hemligt Namn"
    cell = _make_cell(
        0,
        readings=(
            Reading(
                f"Född {secret_pnr}",
                "predicted",
                "reader@1",
                normalized_date=secret_date,
                date_status="valid",
                date_layout="day month year",
            ),
            Reading(f"Född {secret_alt}", "predicted", "reader@1"),
        ),
        registered=(RegisteredValue(secret_reg, "rotemansarkivet", "rec-42"),),
    )
    page = _make_page(cell)
    redacted = ht.redact_cells(page, swedish_pnr=True)

    serialized_json = ht.to_json(redacted)
    assert ht.from_json(serialized_json) == redacted
    serialized_xml = ht.page_xml(redacted)
    ET.fromstring(serialized_xml)
    serialized_records = json.dumps(
        list(ht.cell_records(redacted, run_id="r1")), ensure_ascii=False
    )
    serialized_rows = json.dumps(list(ht.row_records(redacted)), ensure_ascii=False)

    for payload in (serialized_json, serialized_xml, serialized_records, serialized_rows):
        for secret in (secret_pnr, secret_alt, secret_date, secret_reg):
            assert secret not in payload
        assert "[MASKERAD]" in payload
