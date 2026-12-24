"""Field records, source profiles, linking to a register, and samples for review. All invented."""

import json
import re
from dataclasses import replace
from pathlib import Path

import pytest

from htr_tables import fields as F
from htr_tables import review as V
from htr_tables import roteman as R
from htr_tables.cells import CellPage, ExtractedCell, Grid, Provenance, Reading, RowLine, build
from htr_tables.contracts import Boundary, Table
from htr_tables.profiles import MIGRATION, PROFILES, WARD_LEDGER
from htr_tables.registry import load

PERIOD = WARD_LEDGER.period


def page(rows: int = 27, columns: int = 7) -> CellPage:
    w, h = columns * 40.0, rows * 10.0
    inner = tuple(Boundary((x * 40.0, 0), (x * 40.0, h)) for x in range(1, columns))
    table = Table(((0, 0), (w, 0), (w, h), (0, h)), inner)
    lines = tuple(RowLine((0, y * 10.0), (w, y * 10.0)) for y in range(rows + 1))
    grid = Grid(table, lines)
    cells, _ = build([grid], (int(w), int(h)))
    source = Provenance("made", "1")
    return CellPage("p", "doc", int(w), int(h), "predicted", source, (grid,), cells)


def read(made: CellPage, texts: dict[tuple[int, int], str]) -> CellPage:
    def one(c: ExtractedCell) -> ExtractedCell:
        text = texts.get((c.row + 1, c.col + 1))
        return replace(c, readings=(Reading(text, "predicted", "r1", 0.9),)) if text else c

    return replace(made, cells=tuple(one(c) for c in made.cells))


@pytest.mark.parametrize(
    ("text", "kind", "value"),
    [
        ("1849", "year", "1849"),
        ("49", "year", None),  # a birth year is never completed
        ("1849?", "year", None),
        ("Okt.", "month", "10"),
        ("Maj", "month", "5"),
        ("Ju", "month", None),  # June or July
        ("31", "day", "31"),
        ("32", "day", None),
        ("007", "number", "7"),
        ("80 16/10", "year day/month", "1880-10-16"),
        ("1879 1/2", "year day/month", "1879-02-01"),
        ("80", "year day/month", "1880"),
        ("85 1/1", "year day/month", None),  # not a year of this ledger
        ("79 29/2", "year day/month", None),  # no such day
        ("5/11 1880", "day/month year", "1880-11-05"),
        ("5/11", "day/month year", None),
        ('5/11 "', "day/month year", None),  # the year stands further up
        ("  d:o  ", "text", "d:o"),  # a ditto mark is kept, not filled in
        ("", "text", None),
    ],
)
def test_normalise(text, kind, value):
    assert F.normalise(text, kind, PERIOD) == value


def test_two_digits_are_no_year_when_two_fit():
    assert F.normalise("5/11 05", "day/month year", MIGRATION.period) is None
    volume = (1874, 1899)  # the years of the volume settle it
    assert F.normalise("5/11 95", "day/month year", volume) == "1895-11-05"


def test_records_keep_place_and_raw_text():
    made = read(page(), {(12, 4): "1849", (13, 4): "l849"})
    records = F.from_page(made, WARD_LEDGER, "v", 5, first=1, image_sha256="ab")
    assert len(records) == 27 * 7
    a = next(r for r in records if (r.row, r.column) == (12, 4))
    b = next(r for r in records if (r.row, r.column) == (13, 4))
    assert (a.field, a.predicted_text, a.normalized_value) == ("birth_year", "1849", "1849")
    assert (b.predicted_text, b.normalized_value) == ("l849", None)
    assert a.requires_review and a.verification_status == "unverified"
    assert a.polygon == F.cell_of(made, a).polygon and a.image_sha256 == "ab"
    assert F.from_json(F.to_json(a)) == a


def test_no_field_is_guessed():
    """Without knowledge of the form, only a table of all its columns gets names."""
    for made, named in ((page(), False), (page(columns=41), True), (page(columns=40), False)):
        records = F.from_page(made, WARD_LEDGER, "v", 1)
        assert all((r.field is not None) == named for r in records)
    short = F.from_page(page(rows=26), WARD_LEDGER, "v", 1, first=1)
    assert all(r.row is None for r in short)  # which row is missing is unknown
    assert all(r.field is None and r.column is None for r in F.from_page(page(), MIGRATION, "v", 1))


def test_register_never_changes_the_reading():
    record = F.from_page(read(page(), {(1, 4): "1848"}), WARD_LEDGER, "v", 1, first=1)[3]
    seen = F.compare(record, ["1849"], "harmonised", "made register")
    assert (seen.predicted_text, seen.normalized_value) == ("1848", "1848")
    assert seen.reference_value == "1849" and seen.reference_agreement is False
    same = F.compare(record, ["1848"], "harmonised", "made register")
    assert same.reference_agreement is True
    assert same.verification_status == "unverified" and same.requires_review
    two = F.compare(record, ["1848", "1849"], "harmonised", "made register")
    assert two.reference_value is None and two.reference_agreement is None
    assert two.reference_status == "ambiguous"
    unread = F.compare(replace(record, normalized_value=None), ["1849"], "harmonised", "x")
    assert unread.reference_agreement is None


def test_only_a_blind_review_verifies():
    record = F.from_page(read(page(), {(1, 4): "1848"}), WARD_LEDGER, "v", 1, first=1)[3]
    blind = F.HumanReview("a", "2027-01-01", "1849", "right", False, False)
    fixed = F.review(record, blind)
    assert fixed.verification_status == "corrected" and fixed.verified_text == "1849"
    assert fixed.predicted_text == "1848"
    for told in (replace(blind, saw_reference=True), replace(blind, saw_prediction=True)):
        assert F.review(record, told).verification_status == "unverified"
    assert F.review(record, replace(blind, geometry="cut")).verification_status == "unverified"
    assert F.review(record, replace(blind, text=None)).verification_status == "unreadable"
    assert F.from_json(F.to_json(fixed)) == fixed


@pytest.mark.parametrize(
    "change",
    [
        {"verification_status": "verified"},
        {"reference_agreement": True},
        {"reference_value": "1849"},
        {"geometry_confidence": 1.5},
    ],
)
def test_contract_refuses(change):
    record = F.from_page(page(), WARD_LEDGER, "v", 1, first=1)[0]
    with pytest.raises(ValueError):
        replace(record, **change)
    broken = {**json.loads(F.to_json(record)), "schema": "other"}
    with pytest.raises(ValueError):
        F.from_json(json.dumps(broken))


def test_profiles():
    assert len(WARD_LEDGER.fields) == 41
    assert len({f.name for f in WARD_LEDGER.fields}) == 41
    assert WARD_LEDGER.field(4).name == "birth_year" and WARD_LEDGER.field(42) is None
    ends = [c for panel in WARD_LEDGER.panels for c in panel]
    assert ends[0] == 1 and ends[-1] == 41 and ends[2::2] == [e + 1 for e in ends[1:-1:2]]
    assert all(p.dataset in load() for p in PROFILES.values())


def test_general_methods_know_no_source():
    """What is measured as zero-shot must not be able to look up a form or a register."""
    known = {"ledger", "profiles", "fields", "roteman"}
    users = known | {"gallery", "ledger_figures"}
    for file in Path("src/htr_tables").glob("*.py"):
        if file.stem in users:
            continue
        text = file.read_text(encoding="utf-8")
        for line in re.findall(r"^\s*(?:from|import) .*", text, re.M):
            assert not re.search(rf"htr_tables(\.| import .*\b)({'|'.join(known)})\b", line), file


# --- register. Ids and persons are invented ------------------------------------------------------


def person(text: str, year: str | None = "1849", how: str = "Exact") -> R.RegisterRow:
    return R.RegisterRow(R.parse(text), (year, "2", "3"), how)


def test_roteman_id():
    a = R.parse("123450670081")
    assert (a.ledger, a.page, a.suffix, a.row, a.subrow) == ("12345", 67, "", 8, 1)
    b = R.parse("00012003A011")
    assert (b.ledger, b.page, b.suffix, b.row, b.subrow) == ("00012", 3, "A", 1, 1)
    assert R.parse("000120000000").page == 0 and R.parse("000120010000").row == 0
    assert all(str(R.parse(t)) == t for t in ("123450670081", "00012003A011"))
    for bad in ("23450670081", "1234506700810", "12345067008x", "1234506a0081", "123450670081\n"):
        with pytest.raises(ValueError) as error:
            R.parse(bad)
        assert bad.strip() not in str(error.value)


def linkage() -> R.Linkage:
    ids = ("000120010010", "000120010020", "000120010021", "000120010030", "00012001A040",
           "000120010000", "000120010280", "000120090010", "000120010050")  # fmt: skip
    places = {(1, r) for r in range(1, 28)} - {(1, 5)}
    return R.link([person(i) for i in ids], places, pages={1, 2}, rows=27, blank={(1, 3)})


def test_every_record_gets_a_status():
    got = {str(v.row.id): (v.status, v.reasons) for v in linkage().links}
    assert got == {
        "000120010010": ("linked", ()),
        "000120010020": ("ambiguous", ("several persons on the row",)),
        "000120010021": ("ambiguous", ("several persons on the row",)),
        "000120010030": ("ambiguous", ("no ink seen",)),
        "00012001A040": ("unmatched", ("page suffix is not in the images",)),
        "000120010000": ("unmatched", ("row is not on the form",)),
        "000120010280": ("unmatched", ("row is not on the form",)),
        "000120090010": ("unmatched", ("page is not in the images",)),
        "000120010050": ("unmatched", ("row was not found",)),
    }
    assert (1, 4) in linkage().unregistered and (1, 1) not in linkage().unregistered
    assert R.summary(linkage()) == {"linked": 1, "ambiguous": 3, "unmatched": 5}


def test_beside():
    made = read(page(), {(r, 4): "1849" for r in (1, 2, 3, 4)})
    records = R.beside(F.from_page(made, WARD_LEDGER, "v", 1, first=1), linkage())
    by = {(r.row, r.field): r for r in records}
    assert by[1, "birth_year"].reference_agreement is True
    assert by[1, "birth_year"].reference_kind == "harmonised"
    assert by[1, "name_and_occupation"].reference_status == "none"
    for row in (2, 3):
        assert by[row, "birth_year"].reference_status == "ambiguous"
        assert by[row, "birth_year"].reference_agreement is None
    assert by[4, "birth_year"].reference_status == "none"


def test_estimated_and_impossible_dates_are_not_compared():
    sure, about = person("000120010010"), person("000120010010", how="Estimated")
    assert sure.value("birth_day") == "3" and about.value("birth_day") is None
    assert about.value("birth_year") == "1849"
    never = R.RegisterRow(sure.id, ("1849", "2", "30"))
    assert not never.possible and never.value("birth_day") is None
    assert R.RegisterRow(sure.id, (None, None, None)).value("birth_year") is None


def test_register_extract(tmp_path):
    pytest.importorskip("duckdb")
    head = "ID_I;BIRTH_YEAR;BIRTH_MONTH;BIRTH_DAY;BIRTH_ESTIMATION"
    (tmp_path / "person.csv").write_text(f"{head}\n1;1849;02;03;Exact\n2;;;;\n", "utf-8-sig")
    lines = "ID_I;ROTEMAN_ID\n1;000120010010\n2;000120010011\n1;000130010010\n"
    with pytest.raises(FileNotFoundError):
        R.connect(tmp_path)
    (tmp_path / "rotemanid.csv").write_text(lines, "utf-8-sig")
    rows = R.ledger_rows(R.connect(tmp_path), "00012")
    assert [str(r.id) for r in rows] == ["000120010010", "000120010011"]
    assert rows[0].birth == ("1849", "2", "3") and rows[1].birth == (None, None, None)


# --- review --------------------------------------------------------------------------------------


def test_sample_and_estimate():
    strata = {f"c{i}": "clean" if i < 90 else "cut_writing" for i in range(100)}
    drawn = V.draw(strata, 20, seed=1)
    assert drawn == V.draw(strata, 20, seed=1) and len({d.cell_id for d in drawn}) == 20
    assert sum(d.stratum == "cut_writing" for d in drawn) == 10
    assert sum(d.weight for d in drawn) == pytest.approx(100)
    # All clean cells right, no cut cell right: 90% of all, not 50% as in the sample.
    got = V.estimate(drawn, {d.cell_id: d.stratum == "clean" for d in drawn})
    assert got.share == pytest.approx(0.9) and got.covered == 100
    part = V.estimate(drawn, {d.cell_id: True for d in drawn if d.stratum == "clean"})
    assert part.covered == 90
    assert len(V.draw(strata, 1000, seed=1)) == 100
    with pytest.raises(ValueError):
        V.estimate(drawn, {})


def test_stratum():
    cell = page().cells[0]
    assert V.stratum(cell) == "clean"
    both = replace(cell, flags=("cut_writing", "possible_second_entry"))
    assert V.stratum(both) == "possible_second_entry"
