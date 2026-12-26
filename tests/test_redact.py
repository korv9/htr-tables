"""Comprehensive tests for personal data detection, redaction, masking and sharing exports.

All test inputs use invented synthetic records only.
"""

import json
import re
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

import htr_tables as ht
from htr_tables.cells import (
    CellPage,
    ExtractedCell,
    Grid,
    Provenance,
    Reading,
    RegisteredValue,
    RowLine,
)
from htr_tables.contracts import Boundary, Table
from htr_tables.drawn import synthetic
from htr_tables.page2013 import Cell


def _make_cell(
    col: int,
    *,
    table: int = 0,
    row: int = 0,
    row_span: int = 1,
    col_span: int = 1,
    x0: float = 20.0,
    y0: float = 20.0,
    x1: float = 80.0,
    y1: float = 60.0,
    flags: tuple[str, ...] = (),
    readings: tuple[Reading, ...] = (),
    registered: tuple[RegisteredValue, ...] = (),
) -> ExtractedCell:
    return ExtractedCell(
        table=table,
        row=row,
        col=col,
        row_span=row_span,
        col_span=col_span,
        polygon=((x0, y0), (x1, y0), (x1, y1), (x0, y1)),
        flags=flags,  # type: ignore[arg-type]
        readings=readings,
        registered=registered,
    )


def _make_page(
    *cells: ExtractedCell,
    width: int = 200,
    height: int = 120,
    grids: tuple[Grid, ...] = (),
    image_filename: str | None = "secret-person-scan.png",
    image_sha256: str | None = "a" * 64,
    run_id: str | None = "internal-run-1",
) -> CellPage:
    return CellPage(
        page_id="folio-secret-001",
        document_id="archive-secret-doc",
        width=width,
        height=height,
        origin="predicted",
        provenance=Provenance(
            "fixture",
            version="1",
            experiment="private-exp-42",
            steps=("local/path/step",),
            references=("ref-person-page-9",),
        ),
        grids=grids,
        cells=cells,
        image_filename=image_filename,
        image_sha256=image_sha256,
        run_id=run_id,
    )


# --- 1. Swedish personal identity & coordination numbers: standard vs conservative ---------------


def test_swedish_pnr_standard_mode_formats_and_negatives():
    # Official Skatteverket synthetic test numbers:
    # 811218-9876, 19811218+9876, 8112189876, 198112189876, 811218 - 9876, 701063 2391 (coord)
    positives = [
        ("Pnr 811218-9876 här", "Pnr [MASKERAD] här"),
        ("19811218+9876", "[MASKERAD]"),
        ("8112189876", "[MASKERAD]"),
        ("198112189876", "[MASKERAD]"),
        ("811218 - 9876", "[MASKERAD]"),
        ("Samordning 701063 2391", "Samordning [MASKERAD]"),
    ]
    negatives = [
        "Ogiltig Luhn 811218-9875",
        "Ogiltig månad 811318-9876",
        "Datum 2026-04-15 kr 1000",
        "Omöjligt skottår 19850229-1231",
        "Omöjligt skottår 19000229-1234",
        "Arkivserie 1862-1888 vol 07393",
        "Nummer 123456-7890",
    ]
    cells = [
        _make_cell(i, readings=(Reading(text, "predicted", "r@1"),))
        for i, (text, _) in enumerate(positives)
    ] + [
        _make_cell(len(positives) + i, readings=(Reading(text, "predicted", "r@1"),))
        for i, text in enumerate(negatives)
    ]
    page = _make_page(*cells)
    res = ht.redact(page, policy=ht.RedactionPolicy(swedish_pnr=True, mode="standard"))

    assert res.report.cells_redacted == len(positives)
    assert res.report.validated_detections == len(positives)
    assert res.report.suspected_detections == 0
    assert res.report.detections == {"coordination_number": 1, "personal_number": 5}

    for i, (_, expected) in enumerate(positives):
        assert res.page.cells[i].readings[0].text == expected
        assert "redacted" in res.page.cells[i].flags
    for i in range(len(negatives)):
        idx = len(positives) + i
        assert res.page.cells[idx] == page.cells[idx]
        assert "redacted" not in res.page.cells[idx].flags

    # Original page is untouched.
    assert page.cells[0].readings[0].text == positives[0][0]


def test_swedish_pnr_conservative_mode_ocr_errors_and_review():
    # OCR/HTR confusions and broken check digits that standard misses but conservative catches.
    ocr_cases = [
        "811218-9875",  # valid date, wrong check digit
        "81I218-9876",  # I -> 1
        "19811218+987S",  # S -> 5
        "81121O-9876",  # O -> 0
        "811218-98B6",  # B -> 8
        "81 12 18 - 9876",  # unexpected whitespace inside date with '-'
        "811O189878",  # compact with O -> 0 (Luhn valid after mapping)
        "Pnr 811218 9875",  # space separator with explicit PNR context
        "701063-2392",  # coordination number with broken check digit
    ]
    # Historical / non-PNR negatives that MUST NOT trigger even in conservative mode.
    hard_negatives = [
        "1862-1888",
        "07393-0007",
        "1850-06-29",
        "123456-7890",
        "19850229-1231",
        "19000229-1234",
        "202401015000",  # 12 digits, no separator, invalid Luhn, no PNR context
        "Stockholm 1874",
        "År 1848 Sept 3",
    ]
    cells = [
        _make_cell(i, readings=(Reading(text, "predicted", "r@1"),))
        for i, text in enumerate(ocr_cases + hard_negatives)
    ]
    page = _make_page(*cells)

    conservative = ht.redact(page, policy=ht.RedactionPolicy(swedish_pnr=True, mode="conservative"))
    assert conservative.report.cells_redacted == len(ocr_cases)
    assert conservative.report.suspected_detections == len(ocr_cases)
    assert conservative.report.cells_requiring_review == len(ocr_cases)
    assert len(conservative.review_items) == len(ocr_cases)
    assert all(item.redacted for item in conservative.review_items)
    for i in range(len(ocr_cases)):
        assert "redacted" in conservative.page.cells[i].flags
        assert "[MASKERAD]" in conservative.page.cells[i].readings[0].text
    for i in range(len(hard_negatives)):
        idx = len(ocr_cases) + i
        assert conservative.page.cells[idx] == page.cells[idx]

    # Review-only policy flags suspected matches for review without altering cell text.
    review_only = ht.redact(
        page,
        policy=ht.RedactionPolicy(
            swedish_pnr=True, mode="conservative", action_on_suspected="review_only"
        ),
    )
    assert review_only.report.cells_redacted == 0
    assert review_only.report.cells_requiring_review == len(ocr_cases)
    assert all(not item.redacted for item in review_only.review_items)
    assert review_only.page == page

    # Original readings are never silently corrected or mutated.
    assert [c.readings[0].text for c in page.cells[: len(ocr_cases)]] == ocr_cases


def test_synthetic_precision_recall_standard_vs_conservative():
    """Synthetic benchmark comparing standard and conservative Swedish PNR detection."""
    dataset = [
        # (text, is_pnr_ground_truth)
        ("811218-9876", True),
        ("19811218-9876", True),
        ("701063+2391", True),
        ("8112189876", True),
        ("811218-9875", True),  # OCR check digit error
        ("81I218-9876", True),  # OCR I/1 confusion
        ("19811218-98B6", True),  # OCR B/8 confusion
        ("81121O-9876", True),  # OCR O/0 confusion
        ("1862-1888", False),
        ("1850-06-29", False),
        ("07393-0007", False),
        ("123456-7890", False),
        ("19850229-1231", False),
        ("202401015000", False),
        ("Fol. 7 rad 24", False),
        ("1848 Sept 3", False),
    ]
    cells = [
        _make_cell(i, readings=(Reading(text, "predicted", "r@1"),))
        for i, (text, _) in enumerate(dataset)
    ]
    page = _make_page(*cells)

    def score(mode: str) -> tuple[float, float]:
        res = ht.redact(page, policy=ht.RedactionPolicy(swedish_pnr=True, mode=mode))  # type: ignore[arg-type]
        tp = fp = fn = 0
        for cell, (_, truth) in zip(res.page.cells, dataset, strict=True):
            pred = "redacted" in cell.flags
            tp += int(pred and truth)
            fp += int(pred and not truth)
            fn += int(not pred and truth)
        precision = tp / (tp + fp) if (tp + fp) else 1.0
        recall = tp / (tp + fn) if (tp + fn) else 1.0
        return precision, recall

    std_p, std_r = score("standard")
    con_p, con_r = score("conservative")
    assert std_p == 1.0 and std_r == 0.5
    assert con_p == 1.0 and con_r == 1.0
    assert con_r > std_r


# --- 2. Additional lightweight detectors ---------------------------------------------------------


def test_email_phone_iban_postal_and_dob_detectors():
    synthetic_email = "@".join(("anna.lind", "example.se"))
    cases = [
        (f"Kontakt: {synthetic_email}", {"email": True}, "Kontakt: [MASKERAD]", "email"),
        ("Mobil 070-123 45 67", {"phone": True}, "Mobil [MASKERAD]", "phone"),
        ("Tel +46 70 123 45 67", {"phone": True}, "Tel [MASKERAD]", "phone"),
        ("Tel 08-12 34 56", {"phone": True}, "Tel [MASKERAD]", "phone"),
        (
            "Konto SE45 5000 0000 0583 9825 7466",
            {"iban": True},
            "Konto [MASKERAD]",
            "iban",
        ),
        (
            "Adress: SE-111 22 Stockholm",
            {"postal_code": True},
            "Adress: SE-[MASKERAD] Stockholm",
            "postal_code",
        ),
        ("111 22 Stockholm", {"postal_code": True}, "[MASKERAD] Stockholm", "postal_code"),
        ("Född 1850-06-29 i Lund", {"date_of_birth": True}, "[MASKERAD] i Lund", "date_of_birth"),
    ]
    for text, flags, expected, category in cases:
        page = _make_page(_make_cell(0, readings=(Reading(text, "predicted", "r@1"),)))
        res = ht.redact(page, policy=ht.RedactionPolicy(**flags))
        assert res.page.cells[0].readings[0].text == expected
        assert res.report.detections == {category: 1}

    # Historical negatives must NOT trigger email, phone, IBAN, postal_code or default date rules.
    negatives = [
        "Volym 07393 folio 7",
        "123 45 kr",
        "08-1844",
        "1850 Juni 29",
        "SE45 5000 0000 0583 9825 7467",  # invalid IBAN checksum
        "Ref 08/04 1844",
        "Åsa Öberg, sömmerska",
    ]
    neg_page = _make_page(
        *[
            _make_cell(i, readings=(Reading(text, "predicted", "r@1"),))
            for i, text in enumerate(negatives)
        ]
    )
    res_neg = ht.redact(
        neg_page,
        policy=ht.RedactionPolicy(
            swedish_pnr=True, email=True, phone=True, iban=True, postal_code=True
        ),
    )
    assert res_neg.report.cells_redacted == 0
    assert res_neg.page == neg_page


# --- 3. Merged-cell, multi-table, empty/unread, custom patterns & detector callbacks -------------


def test_merged_cell_column_span_intersection_and_boundaries():
    before = _make_cell(0, x0=5, x1=25, readings=(Reading("Left", "predicted", "r@1"),))
    merged = _make_cell(
        1,
        col_span=3,
        row_span=2,
        x0=30,
        x1=150,
        readings=(
            Reading(
                "Hemligt Namn",
                "predicted",
                "r@1",
                confidence=0.9,
                normalized_date="1850-06-29",
                date_status="valid",
                date_layout="year month day",
            ),
            Reading("Alternativt Namn", "predicted", "r@2", confidence=0.4),
        ),
        registered=(RegisteredValue("Reg Namn", "rotemansarkivet", "rec-9"),),
    )
    after = _make_cell(4, x0=155, x1=190, readings=(Reading("Right", "predicted", "r@1"),))
    page = _make_page(before, merged, after)

    for outside in ([], [0], [4], [0, 4]):
        kept = ht.redact_cells(page, columns=outside)
        assert kept.cells[1] == merged
        assert "redacted" not in kept.cells[1].flags
        assert kept.cells[0].flags == (("redacted",) if 0 in outside else ())
        assert kept.cells[2].flags == (("redacted",) if 4 in outside else ())

    # Left boundary (1), interior (2) or right boundary (3) redacts the entire merged cell.
    for target in ([1], [2], [3], [2, 4]):
        redacted = ht.redact_cells(page, columns=target)
        got = redacted.cells[1]
        assert "redacted" in got.flags
        assert [r.text for r in got.readings] == ["[MASKERAD]", "[MASKERAD]"]
        assert all(
            r.normalized_date is None and r.date_status is None and r.date_layout is None
            for r in got.readings
        )
        assert got.registered == ()
        assert (got.table, got.row, got.col, got.row_span, got.col_span, got.polygon) == (
            merged.table,
            merged.row,
            merged.col,
            merged.row_span,
            merged.col_span,
            merged.polygon,
        )
        assert redacted.geometry_id == page.geometry_id
        assert redacted.cell_id(got) == page.cell_id(merged)
        assert redacted.provenance == page.provenance
        assert redacted.cells[0] == before
        if 4 in target:
            assert "redacted" in redacted.cells[2].flags
        else:
            assert redacted.cells[2] == after

    assert page.cells[1] == merged


def test_multi_table_policy_and_empty_unread_cells():
    t0_c0 = _make_cell(0, table=0, readings=(Reading("Tab0 Col0", "predicted", "r@1"),))
    t0_c1 = _make_cell(1, table=0, readings=())
    t1_c0 = _make_cell(
        0, table=1, col_span=2, readings=(Reading("Tab1 Merged", "predicted", "r@1"),)
    )
    t1_c2 = _make_cell(2, table=1, readings=(Reading("", "predicted", "r@1"),))
    page = _make_page(t0_c0, t0_c1, t1_c0, t1_c2)

    policy = ht.RedactionPolicy(
        table_columns={0: [1], 1: [1, 2]},
        replacement="[DOLD]",
        policy_version="2.1",
    )
    res = ht.redact(page, policy=policy)
    assert res.page.cells[0] == t0_c0
    assert res.page.cells[1].readings == () and "redacted" in res.page.cells[1].flags
    assert res.page.cells[2].readings[0].text == "[DOLD]" and "redacted" in res.page.cells[2].flags
    assert res.page.cells[3].readings[0].text == "[DOLD]" and "redacted" in res.page.cells[3].flags
    assert res.report.unread_cells_redacted == 1
    assert res.report.cells_redacted == 3
    assert res.report.policy_version == "2.1"

    # Policy round-trip through dict and JSON preserves identical fingerprint.
    restored = ht.RedactionPolicy.from_json(json.dumps(policy.to_dict()))
    assert restored == policy
    assert restored.fingerprint() == policy.fingerprint()


def test_custom_patterns_presidio_adapter_and_detector_errors():
    c0 = _make_cell(0, readings=(Reading("Ref ABC-99 hos Karl Svensson", "predicted", "r@1"),))
    c1 = _make_cell(1, readings=(Reading("Ingen träff", "predicted", "r@1"),))
    page = _make_page(c0, c1)

    # Simulate Microsoft Presidio AnalyzerEngine.analyze(...) duck-typed interface.
    class FakePresidioAnalyzer:
        def analyze(self, *, text: str, language: str, entities=None, score_threshold: float = 0.5):
            assert language == "sv" and score_threshold == 0.6
            pos = text.find("Karl Svensson")
            if pos != -1:
                return [SimpleNamespace(start=pos, end=pos + len("Karl Svensson"), score=0.85)]
            return []

    analyzer = FakePresidioAnalyzer()

    def presidio_callback(text: str):
        return [
            (r.start, r.end)
            for r in analyzer.analyze(text=text, language="sv", score_threshold=0.6)
        ]

    policy = ht.RedactionPolicy(patterns={"ref": re.compile(r"\bABC-\d+\b")})
    res = ht.redact(page, policy=policy, detector=presidio_callback)
    assert res.page.cells[0].readings[0].text == "Ref [MASKERAD] hos [MASKERAD]"
    assert res.report.detections == {"external_detector": 1, "pattern:ref": 1}
    assert res.page.cells[1] == c1

    # Invalid offsets fail explicitly.
    with pytest.raises(ValueError, match="invalid detector span"):
        ht.redact(page, policy=ht.RedactionPolicy(), detector=lambda t: [(0, len(t) + 5)])

    # Detector crash fails closed and NEVER echoes raw cell text in the exception message.
    def crashing_detector(text: str):
        raise KeyError(f"leaked secret: {text}")

    with pytest.raises(RuntimeError, match="external redaction detector failed") as exc_info:
        ht.redact(page, policy=ht.RedactionPolicy(), detector=crashing_detector)
    assert "Karl Svensson" not in str(exc_info.value)


def test_idempotency_and_report_contains_no_pii():
    secret = "811218-9876"
    cell = _make_cell(
        0,
        flags=("cut_writing",),
        readings=(Reading(f"Namn {secret}", "predicted", "r@1"),),
    )
    page = _make_page(cell)
    policy = ht.RedactionPolicy(swedish_pnr=True, mode="conservative")
    first = ht.redact(page, policy=policy)
    second = ht.redact(first.page, policy=policy)
    assert second.page == first.page
    assert second.report.cells_redacted == 0

    report_json = json.dumps(first.report.to_dict(), ensure_ascii=False)
    for forbidden in (
        secret,
        "Namn",
        "secret-person-scan.png",
        "archive-secret-doc",
        "folio-secret",
    ):
        assert forbidden not in report_json


# --- 4. Structured leakage audit & sharing-sanitised exports across all formats ------------------


def test_leak_checks_registered_record_normalized_date_and_grid_cells():
    annot_merged = Cell(
        row=0,
        col=0,
        col_span=2,
        polygon=[(10.0, 10.0), (110.0, 10.0), (110.0, 50.0), (10.0, 50.0)],
        text="Hemlig Grid-Text",
    )
    annot_keep = Cell(
        row=0,
        col=2,
        col_span=1,
        polygon=[(110.0, 10.0), (180.0, 10.0), (180.0, 50.0), (110.0, 50.0)],
        text="Publik Grid-Text",
    )
    table = Table(
        outline=((10.0, 10.0), (180.0, 10.0), (180.0, 100.0), (10.0, 100.0)),
        internal=(Boundary((60.0, 10.0), (60.0, 100.0)), Boundary((110.0, 10.0), (110.0, 100.0))),
        cells=(annot_merged, annot_keep),
    )
    grid = Grid(
        table=table,
        lines=(RowLine((10.0, 10.0), (180.0, 10.0)), RowLine((10.0, 100.0), (180.0, 100.0))),
    )
    c_merged = _make_cell(
        0, col_span=2, x0=10, y0=10, x1=110, y1=50, readings=(Reading("Anna", "predicted", "r@1"),)
    )
    c_reg_record = _make_cell(
        2,
        x0=110,
        y0=10,
        x1=180,
        y1=50,
        readings=(Reading("Vanlig text", "predicted", "r@1"),),
        registered=(RegisteredValue("Ofarlig", "folk", "811218-9876"),),
    )
    c_norm = _make_cell(
        3,
        x0=10,
        y0=55,
        x1=80,
        y1=95,
        readings=(
            Reading(
                "18/12 81",
                "predicted",
                "r@1",
                normalized_date="1981-12-18",
                date_status="valid",
                date_layout="day month year",
            ),
        ),
    )
    page = _make_page(c_merged, c_reg_record, c_norm, grids=(grid,))

    redacted = ht.redact_cells(page, columns=[1], swedish_pnr=True, patterns={"iso": r"1981-12-18"})
    assert redacted.geometry_id == page.geometry_id
    assert redacted.grids[0].table.cells[0].text == "[MASKERAD]"
    assert redacted.grids[0].table.cells[1].text == "[MASKERAD]"
    assert redacted.cells[2].readings[0].normalized_date is None

    snapshot = ht.to_json(redacted)
    for secret in ("Hemlig Grid-Text", "Publik Grid-Text", "Anna", "811218-9876", "1981-12-18"):
        assert secret not in snapshot
    assert ht.from_json(snapshot) == redacted


def test_sentinel_audit_across_all_exports_and_sanitize_for_sharing(tmp_path):
    sentinels = {
        "primary": "SENTINEL_PRIMARY_TEXT",
        "alt": "SENTINEL_ALT_TEXT",
        "human": "SENTINEL_HUMAN_ANNOT",
        "date": "1852-07-08",
        "reg_val": "SENTINEL_REG_VAL",
        "reg_rec": "SENTINEL_REG_REC",
        "annotator": "SENTINEL_ANNOTATOR_NAME",
        "filename": "SENTINEL_FILENAME.png",
        "doc_id": "SENTINEL_DOC_ID",
        "page_id": "SENTINEL_PAGE_ID",
        "run_id": "SENTINEL_RUN_ID",
        "exp": "SENTINEL_EXPERIMENT",
        "step": "SENTINEL_LOCAL_PATH",
        "ref": "SENTINEL_REF_PAGE",
        "grid_text": "SENTINEL_GRID_TEXT",
    }
    annot_cell = Cell(
        row=0,
        col=2,
        polygon=[(125.0, 10.0), (190.0, 10.0), (190.0, 50.0), (125.0, 50.0)],
        text=sentinels["grid_text"],
    )
    grid = Grid(
        table=Table(
            outline=((10.0, 10.0), (190.0, 10.0), (190.0, 60.0), (10.0, 60.0)),
            internal=(Boundary((70.0, 10.0), (70.0, 60.0)), Boundary((125.0, 10.0), (125.0, 60.0))),
            cells=(annot_cell,),
        ),
        lines=(RowLine((10.0, 10.0), (190.0, 10.0)), RowLine((10.0, 60.0), (190.0, 60.0))),
    )
    merged = _make_cell(
        0,
        col_span=2,
        x0=10,
        y0=10,
        x1=120,
        y1=50,
        readings=(
            Reading(
                sentinels["primary"],
                "predicted",
                "r@1",
                confidence=0.95,
                run_id=sentinels["run_id"],
                normalized_date=sentinels["date"],
                date_status="valid",
                date_layout="year month day",
            ),
            Reading(sentinels["alt"], "predicted", "r@2", confidence=0.35),
            Reading(sentinels["human"], "annotated", sentinels["annotator"]),
        ),
        registered=(
            RegisteredValue(sentinels["reg_val"], "rotemansarkivet", sentinels["reg_rec"]),
        ),
    )
    clean = _make_cell(
        2,
        x0=125,
        y0=10,
        x1=190,
        y1=50,
        readings=(Reading("Offentlig Kolumn", "annotated", sentinels["annotator"]),),
        registered=(RegisteredValue("SENTINEL_CLEAN_REG", "reg", "rec-2"),),
    )
    page = CellPage(
        page_id=sentinels["page_id"],
        document_id=sentinels["doc_id"],
        width=200,
        height=120,
        origin="predicted",
        provenance=Provenance(
            "M0+ and R1",
            version="1",
            experiment=sentinels["exp"],
            steps=(sentinels["step"],),
            references=(sentinels["ref"],),
        ),
        grids=(grid,),
        cells=(merged, clean),
        image_filename=sentinels["filename"],
        image_sha256="c" * 64,
        run_id=sentinels["run_id"],
    )

    redacted = ht.redact(page, policy=ht.RedactionPolicy(columns=[1])).page
    shared = ht.sanitize_for_sharing(redacted, document_id="pub-doc-1", page_id="pub-page-1")

    assert shared.geometry_id == page.geometry_id
    assert shared.image_filename is None and shared.image_sha256 is None and shared.run_id is None
    assert shared.provenance == Provenance("M0+ and R1", version="1")
    # Cell IDs remain internally consistent across all records in the shared page.
    expected_ids = {shared.cell_id(c) for c in shared.cells}
    assert {r["cell_id"] for r in ht.cell_records(shared)} == expected_ids

    # Export to JSON, PAGE XML, JSONL, CSV across cell/row/reading levels.
    json_path = tmp_path / "shared.json"
    xml_path = tmp_path / "shared.xml"
    shared.write.json(json_path)
    shared.write.page_xml(xml_path)
    assert ht.from_json(json_path.read_text(encoding="utf-8")) == shared
    ET.fromstring(xml_path.read_text(encoding="utf-8"))

    payloads = [
        json_path.read_text(encoding="utf-8"),
        xml_path.read_text(encoding="utf-8"),
        json.dumps(list(ht.cell_records(shared)), ensure_ascii=False),
        json.dumps(list(ht.row_records(shared)), ensure_ascii=False),
    ]
    for level in ("cell", "row", "reading"):
        jl = tmp_path / f"{level}.jsonl"
        cs = tmp_path / f"{level}.csv"
        shared.write.jsonl(jl, level=level)
        shared.write.csv(cs, level=level)
        payloads.append(jl.read_text(encoding="utf-8"))
        payloads.append(cs.read_text(encoding="utf-8"))

    for payload in payloads:
        for secret in (*sentinels.values(), "SENTINEL_CLEAN_REG", "c" * 64):
            assert secret not in payload
        assert "[MASKERAD]" in payload
        assert "Offentlig Kolumn" in payload


def test_merged_redaction_arrow_and_parquet_exports(tmp_path):
    pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq

    merged = _make_cell(
        0,
        col_span=2,
        x0=10,
        y0=10,
        x1=120,
        y1=50,
        readings=(
            Reading(
                "SENTINEL_ARROW_1",
                "predicted",
                "r@1",
                normalized_date="1852-07-08",
                date_status="valid",
                date_layout="year month day",
            ),
            Reading("SENTINEL_ARROW_2", "predicted", "r@2"),
        ),
        registered=(RegisteredValue("SENTINEL_REG", "reg", "1"),),
    )
    clean = _make_cell(
        2, x0=125, y0=10, x1=190, y1=50, readings=(Reading("OK", "predicted", "r@1"),)
    )
    page = _make_page(merged, clean)
    shared = ht.sanitize_for_sharing(ht.redact_cells(page, columns=[1]))

    for level in ("cell", "row", "reading"):
        arrow_dump = json.dumps(shared.to_arrow(level=level).to_pylist(), ensure_ascii=False)
        pq_path = tmp_path / f"{level}.parquet"
        shared.write.parquet(pq_path, level=level)
        pq_dump = json.dumps(pq.read_table(pq_path).to_pylist(), ensure_ascii=False)
        for dump in (arrow_dump, pq_dump):
            for secret in ("SENTINEL_ARROW_1", "SENTINEL_ARROW_2", "1852-07-08", "SENTINEL_REG"):
                assert secret not in dump
            assert "[MASKERAD]" in dump
            assert "OK" in dump


# --- 5. Image redaction: merged, rotated, identity verification & EXIF-free export ---------------


def test_mask_image_merged_rotated_expand_and_identity(tmp_path):
    # Merged cell + rotated quadrilateral + clean cell.
    merged = _make_cell(0, col_span=2, x0=10, y0=20, x1=110, y1=50, readings=())
    rotated = ExtractedCell(
        table=0,
        row=1,
        col=0,
        polygon=((30.0, 65.0), (80.0, 75.0), (75.0, 95.0), (25.0, 85.0)),
    )
    clean = _make_cell(2, x0=140, y0=20, x1=190, y1=50)
    page = _make_page(
        merged, rotated, clean, width=200, height=100, image_filename=None, image_sha256=None
    )
    redacted = ht.redact_cells(page, columns=[1, 0])

    bgr = np.full((100, 200, 3), 210, dtype=np.uint8)
    masked = ht.mask_image(bgr, redacted, padding=2, expand_factor=0.1, color=0)
    assert np.all(bgr == 210)
    # Merged cell covered completely across col 0..1 plus expansion.
    for x in (8, 10, 60, 110, 112):
        assert tuple(masked[35, x]) == (0, 0, 0)
    # Interior of rotated polygon is masked.
    assert tuple(masked[80, 52]) == (0, 0, 0)
    # Unrelated cell at col 2 stays intact.
    assert np.all(masked[20:51, 140:191] == 210)

    # Dimension mismatch rejected loudly.
    with pytest.raises(ValueError, match="does not match page size"):
        ht.mask_image(np.full((50, 100, 3), 210, dtype=np.uint8), redacted)

    # File-backed identity verification vs decoded-array identity verification.
    img_arr = synthetic()[0]
    scan_path = tmp_path / "scan.png"
    other_path = tmp_path / "other.png"
    assert cv2.imwrite(str(scan_path), img_arr)
    assert cv2.imwrite(str(other_path), np.full_like(img_arr, 250))

    file_page = ht.detect_cells(scan_path, document_id="d", page_id="p")
    res_file = ht.redact(
        file_page,
        policy=ht.RedactionPolicy(columns=[0]),
        image=img_arr,
        source_path=scan_path,
        verify_image_identity=True,
    )
    assert res_file.report.image_masked and res_file.report.image_identity_verified
    # Passing wrong file fails.
    with pytest.raises(ValueError, match="SHA-256"):
        ht.mask_image(img_arr, res_file.page, source_path=other_path, verify_identity=True)
    # File-backed page without source_path rejects verify_identity=True instead of faking it.
    with pytest.raises(ValueError, match="source_path"):
        ht.mask_image(img_arr, res_file.page, verify_identity=True)

    # Array-backed page verifies decoded array hash directly.
    arr_page = ht.detect_cells(img_arr, document_id="d", page_id="p")
    res_arr = ht.redact(
        arr_page,
        policy=ht.RedactionPolicy(columns=[0]),
        image=img_arr,
        verify_image_identity=True,
    )
    assert res_arr.report.image_identity_verified
    with pytest.raises(ValueError, match="decoded image array"):
        ht.mask_image(np.full_like(img_arr, 250), res_arr.page, verify_identity=True)

    # write_masked_image writes atomically without EXIF/metadata.
    out_img = tmp_path / "masked.png"
    ht.write_masked_image(res_arr.masked_image, out_img)  # type: ignore[arg-type]
    raw_bytes = out_img.read_bytes()
    assert b"Exif" not in raw_bytes
    assert (
        cv2.imdecode(np.frombuffer(raw_bytes, np.uint8), cv2.IMREAD_GRAYSCALE).shape
        == img_arr.shape
    )


# --- 6. Batch processing privacy, resume & policy invalidation -----------------------------------


def test_batch_redaction_policy_invalidation_and_fail_closed(tmp_path):
    scan = tmp_path / "inputs" / "page1.png"
    scan.parent.mkdir()
    assert cv2.imwrite(str(scan), synthetic()[0])
    out = tmp_path / "volume"

    # 1. Unredacted run first.
    r1 = ht.process_batch([scan], out, document_id="vol1", run_id="run1")
    assert r1.successful == 1 and r1.redaction_report is None
    page_file = out / r1.pages[0].output
    raw_page = ht.from_json(page_file.read_text(encoding="utf-8"))
    assert all("redacted" not in c.flags for c in raw_page.cells)

    # 2. Running with a RedactionPolicy MUST NOT reuse the unredacted output!
    p1 = ht.RedactionPolicy(columns=[0])
    r2 = ht.process_batch([scan], out, document_id="vol1", run_id="run1", redaction=p1)
    assert r2.successful == 1 and r2.skipped == 0
    assert r2.redaction_report is not None and r2.redaction_report.cells_redacted > 0
    redacted_page = ht.from_json(page_file.read_text(encoding="utf-8"))
    assert any("redacted" in c.flags for c in redacted_page.cells)
    # Aggregate report file has no source paths.
    agg_text = (out / "redaction_report.json").read_text(encoding="utf-8")
    assert "page1.png" not in agg_text and str(scan) not in agg_text

    # 3. Same policy resumes (skips) and preserves aggregate report totals.
    r3 = ht.process_batch([scan], out, document_id="vol1", run_id="run1", redaction=p1)
    assert r3.skipped == 1 and r3.successful == 0
    assert r3.redaction_report == r2.redaction_report

    # 4. Changing policy invalidates checkpoint and reprocesses.
    p2 = ht.RedactionPolicy(columns=[0, 1])
    r4 = ht.process_batch([scan], out, document_id="vol1", run_id="run1", redaction=p2)
    assert r4.successful == 1 and r4.skipped == 0
    assert r4.redaction_report is not None
    assert r4.redaction_report.cells_redacted > r2.redaction_report.cells_redacted

    # 5. Unredacted run into a redacted volume directory is rejected.
    with pytest.raises(ValueError, match="unredacted batch"):
        ht.process_batch([scan], out, document_id="vol1", run_id="run1")

    # 6. If redaction fails, batch fails closed and removes stale output rather than leaking.
    scan.write_bytes(b"corrupt")
    r6 = ht.process_batch([scan], out, document_id="vol1", run_id="run3", redaction=p2)
    assert r6.failed == 1
    assert not page_file.exists()


def test_batch_redaction_exception_fails_closed(tmp_path, monkeypatch):
    import htr_tables.batch as batch_mod

    scan = tmp_path / "inputs" / "page1.png"
    scan.parent.mkdir()
    assert cv2.imwrite(str(scan), synthetic()[0])
    out = tmp_path / "volume"

    p1 = ht.RedactionPolicy(columns=[0])
    ok = ht.process_batch([scan], out, document_id="vol1", run_id="run1", redaction=p1)
    assert ok.successful == 1
    page_file = out / ok.pages[0].output
    assert page_file.is_file()

    def failing_redact(*args, **kwargs):
        raise RuntimeError("simulated detector crash")

    monkeypatch.setattr(batch_mod, "redact", failing_redact)
    p2 = ht.RedactionPolicy(columns=[0, 1])
    failed = ht.process_batch([scan], out, document_id="vol1", run_id="run2", redaction=p2)
    assert failed.failed == 1 and failed.successful == 0
    assert not page_file.exists()
    assert failed.redaction_report is not None and len(failed.redaction_report.failures) == 1


def test_partial_span_never_leaks_unmatched_sibling_or_normalized_secret(tmp_path):
    # 1. Equal detection counts at different positions across alternative readings.
    cell_shifted = ExtractedCell(
        table=0,
        row=0,
        col=0,
        polygon=((10.0, 10.0), (150.0, 10.0), (150.0, 30.0), (10.0, 30.0)),
        readings=(
            Reading("ID-1234 ID-567B", "predicted", "m@1", confidence=0.9),
            Reading("ID-123A ID-5678", "predicted", "m@2", confidence=0.6),
        ),
    )
    # 2. Multiple corrupted alternatives, different lengths, multiple values of same category.
    cell_corrupted = ExtractedCell(
        table=0,
        row=1,
        col=0,
        polygon=((10.0, 35.0), (150.0, 35.0), (150.0, 55.0), (10.0, 55.0)),
        readings=(
            Reading("Ref ID-2222 and ID-3333", "predicted", "m@1", confidence=0.88),
            Reading("ID-222Z", "predicted", "m@2", confidence=0.51),
            Reading(
                "Prefix ID-2222 suffix ID-333X trailing note", "predicted", "m@3", confidence=0.4
            ),
        ),
    )
    # 3. Cell-level normalized_date and registered triggers alongside a span in text.
    cell_norm_reg = ExtractedCell(
        table=0,
        row=2,
        col=0,
        polygon=((10.0, 60.0), (150.0, 60.0), (150.0, 80.0), (10.0, 80.0)),
        readings=(
            Reading(
                "1850-05-12 tel 070-123 45 67",
                "predicted",
                "m@1",
                normalized_date="1850-05-12",
                date_status="valid",
            ),
        ),
        registered=(RegisteredValue("ID-9999", "reg", "rec-9999"),),
    )
    # 4. Unrelated cell that must remain completely untouched.
    cell_unrelated = ExtractedCell(
        table=0,
        row=3,
        col=0,
        polygon=((10.0, 85.0), (150.0, 85.0), (150.0, 105.0), (10.0, 105.0)),
        readings=(
            Reading("Snickare, folio 7", "predicted", "m@1", confidence=0.95),
            Reading("Snickare, fol 7", "predicted", "m@2", confidence=0.70),
        ),
    )
    page = CellPage(
        page_id="p-leak-check",
        document_id="doc-leak-check",
        width=200,
        height=120,
        origin="predicted",
        provenance=Provenance("test", version="1", experiment="priv-exp"),
        cells=(cell_shifted, cell_corrupted, cell_norm_reg, cell_unrelated),
        image_filename="secret-scan.png",
    )
    policy = ht.RedactionPolicy(
        patterns={"case": r"ID-\d{4}"},
        phone=True,
        date_of_birth=True,
        mode="standard",
    )
    res = ht.redact(page, policy=policy)

    # Every multi-reading redacted cell and norm/reg-triggered cell is redacted in full.
    assert [r.text for r in res.page.cells[0].readings] == ["[MASKERAD]", "[MASKERAD]"]
    assert [r.text for r in res.page.cells[1].readings] == [
        "[MASKERAD]",
        "[MASKERAD]",
        "[MASKERAD]",
    ]
    assert [r.text for r in res.page.cells[2].readings] == ["[MASKERAD]"]
    assert res.page.cells[2].registered == ()
    assert res.page.cells[2].readings[0].normalized_date is None
    # Unrelated multi-reading cell is preserved intact.
    assert res.page.cells[3] == cell_unrelated

    shared = ht.sanitize_for_sharing(res.page, document_id="shared-d", page_id="shared-p")
    secrets = (
        "ID-1234",
        "ID-567B",
        "ID-123A",
        "ID-5678",
        "ID-2222",
        "ID-3333",
        "ID-222Z",
        "ID-333X",
        "ID-9999",
        "rec-9999",
        "1850-05-12",
        "070-123 45 67",
        "p-leak-check",
        "doc-leak-check",
        "secret-scan.png",
        "priv-exp",
    )

    # Verify across all structured export formats: JSON, JSONL, CSV, PAGE XML, Arrow & Parquet.
    json_path = tmp_path / "shared.json"
    jsonl_path = tmp_path / "shared.jsonl"
    csv_path = tmp_path / "shared.csv"
    xml_path = tmp_path / "shared.page.xml"
    shared.write.json(json_path)
    shared.write.jsonl(jsonl_path)
    shared.write.csv(csv_path)
    shared.write.page_xml(xml_path)

    for path in (json_path, jsonl_path, csv_path, xml_path):
        content = path.read_text("utf-8")
        for secret in secrets:
            assert secret not in content, f"{secret!r} leaked into {path.name}"
        assert "Snickare, folio 7" in content

    # Deserialise JSON and JSONL to confirm structural integrity.
    restored = ht.from_json(json_path.read_text("utf-8"))
    assert restored == shared
    jsonl_rows = [json.loads(line) for line in jsonl_path.read_text("utf-8").splitlines()]
    assert len(jsonl_rows) == 4
    assert all(r["text"] == "[MASKERAD]" for r in jsonl_rows[0]["readings"])
    assert jsonl_rows[3]["readings"][0]["text"] == "Snickare, folio 7"

    import importlib.util

    if importlib.util.find_spec("pyarrow") is not None:
        import pyarrow.parquet as pq

        arrow_tbl = shared.to_arrow("reading")
        arrow_blob = json.dumps(arrow_tbl.to_pylist(), ensure_ascii=False)
        for secret in secrets:
            assert secret not in arrow_blob
        assert "Snickare, folio 7" in arrow_blob

        pq_path = tmp_path / "shared.parquet"
        shared.write.parquet(pq_path, level="cell")
        pq_blob = json.dumps(pq.read_table(pq_path).to_pylist(), ensure_ascii=False)
        for secret in secrets:
            assert secret not in pq_blob
        assert "Snickare, folio 7" in pq_blob
