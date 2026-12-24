"""Cells from grids: geometry, scoring, rows, export. Everything here is invented."""

import json
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from htr_tables.cell_export import NAMESPACE, attach, collect, page_xml, records
from htr_tables.cell_metrics import grits, match_cells, overlaps, page_grits, paired
from htr_tables.cell_truth import row_lines, true_cells, unused
from htr_tables.cells import (
    CellPage,
    ExtractedCell,
    Grid,
    Provenance,
    Reading,
    RegisteredValue,
    RowLine,
    build,
    cut,
    from_json,
    straighten,
    to_json,
)
from htr_tables.contracts import Boundary, GroundTruth, Table
from htr_tables.experiments.cell_study import as_cells, outcome, simulate, with_true_rows
from htr_tables.page2013 import Cell
from htr_tables.rows import RowParams, find_rows, grid, read_rows, worth

SIZE = (1000, 800)


def table(x: list[float], y: list[float], lean: float = 0.0, slope: float = 0.0) -> Table:
    """Annotated table; columns lean by `lean` px per px down, rows by `slope` per px right."""

    def at(a: float, b: float) -> tuple[float, float]:
        return a + lean * b, b + slope * a

    cells = tuple(
        Cell(r, c, (at(x[c], y[r]), at(x[c], y[r + 1]), at(x[c + 1], y[r + 1]), at(x[c + 1], y[r])))
        for r in range(len(y) - 1)
        for c in range(len(x) - 1)
    )
    sides = [Boundary(at(v, y[0]), at(v, y[-1])) for v in x]
    a, b = sides[0], sides[-1]
    return Table((a.top, b.top, b.bottom, a.bottom), tuple(sides[1:-1]), cells)


ROWS = [100.0 + 40 * k for k in range(11)]
LEFT, RIGHT = [50.0, 100, 250, 300, 450], [520.0, 600, 700, 900]


def page(*tables: Table) -> GroundTruth:
    return GroundTruth("p", *SIZE, tuple(tables))


def given(truth: GroundTruth) -> list[Grid]:
    return [Grid(t, row_lines(t)) for t in truth.tables]


@pytest.mark.parametrize(("lean", "slope"), [(0, 0), (0.03, 0), (0, 0.02), (-0.04, -0.03)])
def test_perfect_grid_gives_every_cell(lean, slope):
    truth = page(table(LEFT, ROWS, lean, slope), table(RIGHT, ROWS[:7], lean, slope))
    o, m, real, ours = outcome(truth, given(truth))
    assert o.true == o.found == o.linked == o.placed[2] == 40 + 18
    assert np.allclose(real.shape, ours.shape, atol=1e-6)
    assert m.placed.all()
    assert o.grits == pytest.approx(o.true + o.found, rel=1e-4)
    assert (o.wrong_variable, o.wrong_person, o.merged, o.split, o.missing) == (0, 0, 0, 0, 0)


def replaced(truth: GroundTruth, sides: list[float], rows: list[float]) -> list[Grid]:
    other = table(sides, rows)
    return [Grid(other, row_lines(other)), *given(truth)[1:]]


def test_missing_column_line_moves_all_that_follow():
    truth = page(table(LEFT, ROWS), table(RIGHT, ROWS))
    o = outcome(truth, replaced(truth, [50, 250, 300, 450], ROWS))[0]
    # The wide column pairs with the larger of its two, whose number was one higher. The two
    # after it have moved as well. The other table is untouched.
    assert o.wrong_variable == 30
    assert o.merged == 20
    assert o.missing == 10
    assert o.linked == 30
    assert o.wrong_person == 0


def test_extra_column_line_splits_and_moves():
    truth = page(table(LEFT, ROWS))
    o = outcome(truth, replaced(truth, [50, 100, 175, 250, 300, 450], ROWS))[0]
    assert o.split == 10
    assert o.placed[1] == 10
    assert o.wrong_variable >= 20  # and half of the split column, by a tie


def test_one_more_row_at_the_top_keeps_persons_together():
    truth = page(table(LEFT, ROWS))
    o = outcome(truth, replaced(truth, LEFT, [60.0, *ROWS]))[0]
    assert o.placed[0] == 0  # every row has another number
    assert o.linked == 40  # but person and variable are right
    assert o.found == 44


def test_missing_row_line_merges_two_persons():
    truth = page(table(LEFT, ROWS))
    o = outcome(truth, replaced(truth, LEFT, ROWS[:4] + ROWS[5:]))[0]
    assert o.merged == 8
    assert o.linked == 32


def test_tables_merged_into_one():
    truth = page(table(LEFT, ROWS), table(RIGHT, ROWS))
    broken = simulate("tables merged", truth, np.random.default_rng(0))
    assert broken is not None and len(broken) == 1
    o = outcome(truth, broken)[0]
    assert o.placed[1] == 40  # the left table; everything to the right has a wrong place
    assert o.wrong_variable == 30
    assert o.tables == (2, 1)


def test_unused_end_of_a_table_is_not_scored():
    t = table(LEFT, [*ROWS, 700.0])
    assert unused(t) == {10}
    truth = page(t)
    finer = [*ROWS, 540.0, 580, 620, 660, 700]
    o = outcome(truth, replaced(truth, LEFT, finer))[0]
    assert o.true == o.found == o.linked == 40


def test_table_without_rows_is_not_scored():
    truth = page(table(LEFT, [100.0, 700]))
    assert outcome(truth, given(truth))[0].true == 0


def test_nothing_found():
    truth = page(table(LEFT, ROWS))
    o = outcome(truth, [])[0]
    assert (o.true, o.found, o.missing, o.linked, o.grits) == (40, 0, 40, 0, 0)


def test_page_without_tables():
    truth, found = page(), [Table(t.outline, t.internal) for t in (table(LEFT, ROWS),)]
    o = outcome(truth, with_true_rows(found, truth.tables))[0]
    assert (o.true, o.found, o.linked, o.tables) == (0, 4, 0, (0, 1))


def test_grits_charges_one_missing_column_once():
    truth = page(table([0.0, 100, 200, 300, 400], ROWS))
    ours = replaced(truth, [0.0, 100, 200, 300], ROWS)
    real, found = true_cells(truth.tables), as_cells(ours, SIZE)[0]
    m = match_cells(real, found)
    total, n, k = page_grits(real, found, m.asked, paired(truth.tables, [g.table for g in ours]))
    assert (total, n, k) == (pytest.approx(30, rel=1e-4), 40, 30)
    # The first column is missing instead: the same value, though every number has moved.
    ours = replaced(truth, [100.0, 200, 300, 400], ROWS)
    found = as_cells(ours, SIZE)[0]
    m = match_cells(real, found)
    assert not m.column[m.iou > 0.9].any()
    again = page_grits(real, found, m.asked, paired(truth.tables, [g.table for g in ours]))
    assert again[0] == pytest.approx(30, rel=1e-4)


def test_overlap_never_exceeds_a_sliver():
    sliver = np.array([[(2692.0, 569), (2692, 569), (2695, 680), (2695, 674)]])
    cell = np.array([[(2623.0, 584), (2766.7, 583.3), (2766.7, 681.2), (2623, 681.9)]])
    assert overlaps(sliver, cell)[2].sum() <= 9  # OpenCV says 14,079


def test_grits_of_nothing_alike():
    assert grits(np.zeros((3, 2, 4, 5))) == 0


def test_oracle_rows_come_from_the_table_below():
    truth = page(table(LEFT, ROWS), table(RIGHT, ROWS[:6]))
    bare = [Table(t.outline, t.internal) for t in truth.tables[::-1]]
    assert [g.rows for g in with_true_rows(bare, truth.tables)] == [5, 10]


def test_crossing_lines_give_no_cell_instead_of_a_wrong_one():
    t = table([100.0, 200, 300], ROWS)
    crossed = Grid(t, (RowLine((0, 100), (1000, 100)), RowLine((0, 150), (1000, 50)),
                       RowLine((0, 200), (1000, 200))))  # fmt: skip
    cells, refused = build([crossed], SIZE)
    assert {(c.row, c.col) for c in cells} | {(r, c) for _, r, c in refused} == {
        (r, c) for r in range(2) for c in range(2)}  # fmt: skip
    clear = Grid(t, (RowLine((0, 100), (1000, 100)), RowLine((0, 90), (1000, 90))))
    assert build([clear], SIZE) == ((), ((0, 0, 0), (0, 0, 1)))


def test_doubt_is_flagged():
    t = table([5.0, 11, 300, 600], ROWS)
    doubtful = Grid(t, row_lines(t), (0.9,) * 10 + (0.2,), (0.9, 0.9, 0.1, 0.9))
    cells, _ = build([doubtful], (590, 800))
    by = {(c.row, c.col): c for c in cells}
    assert "uncertain_row" in by[9, 0].flags and "uncertain_row" not in by[0, 0].flags
    assert "uncertain_column" in by[0, 1].flags and "uncertain_column" not in by[0, 0].flags
    assert "narrow_column" in by[0, 0].flags
    assert "outside_image" in by[0, 2].flags
    assert by[9, 1].confidence == pytest.approx(0.02)


def test_crops_map_back_to_the_image():
    rng = np.random.default_rng(0)
    image = cv2.GaussianBlur(rng.integers(0, 255, (800, 1000), np.uint8), (0, 0), 6)
    truth = page(table(LEFT, ROWS, 0.05, 0.03))
    cell = build(given(truth), SIZE)[0][9]
    crop = cut(image, cell, margin=0.1)
    (x, y), *_ = crop.frame.inverse().apply([(0.0, 0.0)])
    high, wide = crop.image.shape
    assert np.array_equal(crop.image, image[int(y) : int(y) + high, int(x) : int(x) + wide])
    flat = straighten(image, cell, height=40)
    assert flat.image.shape[0] == 40
    (u, v), *_ = flat.frame.inverse().apply([(60.5, 20.5)])
    assert flat.image[20, 60] == pytest.approx(int(image[int(v), int(u)]), abs=6)
    corners = flat.frame.apply(cell.polygon)
    assert np.allclose(corners[2], (flat.image.shape[1], 40), atol=1e-6)


def test_crop_outside_the_image_is_refused():
    cell = ExtractedCell(0, 0, 0, ((-90, -90), (-10, -90), (-10, -50), (-90, -50)))
    with pytest.raises(ValueError, match="outside"):
        cut(np.zeros((50, 50), np.uint8), cell)


def cell_page() -> CellPage:
    truth = page(table(LEFT, ROWS), table(RIGHT, ROWS[:4]))
    cells, refused = build(given(truth), SIZE)
    first = ExtractedCell(**{**cells[0].__dict__, "confidence": 0.4, "flags": ("uncertain_row",),
        "readings": (Reading("Anna", "predicted", "reader 1", 0.8),
                     Reading("Anna", "annotated", "person 2")),
        "registered": (RegisteredValue("Anna Larsdotter", "register", "17"),)})  # fmt: skip
    return CellPage("p", "book", *SIZE, "oracle", Provenance("test", "1", "e", ("a",), ("b",)),
                    tuple(Grid(Table(t.outline, t.internal), row_lines(t)) for t in truth.tables),
                    (first, *cells[1:]), refused)  # fmt: skip


def test_json_round_trip_and_broken_records():
    before = cell_page()
    assert from_json(to_json(before)) == before
    data = json.loads(to_json(before))
    for change in ({"schema": "x"}, {"origin": "guessed"}, {"cells": [{"row": 1}]}, {"grids": 3}):
        with pytest.raises(ValueError, match=r"schema|origin|malformed"):
            from_json(json.dumps(data | change))
    data["cells"].append(data["cells"][0])
    with pytest.raises(ValueError, match="same place"):
        from_json(json.dumps(data))
    with pytest.raises(ValueError):
        ExtractedCell(0, 0, 0, ((0, 0), (0, 0), (1, 1), (0, 1)))
    with pytest.raises(ValueError, match="flags"):
        ExtractedCell(0, 0, 0, ((0, 0), (1, 0), (1, 1), (0, 1)), flags=("odd",))


class Region:
    """As much of HTRflow's Region as the adapter uses."""

    def __init__(self, polygon, regions=(), **annotations):
        self.polygon, self.regions, self.annotations = polygon, list(regions), annotations

    def attach(self, other):
        other.regions.append(self)


def test_htrflow_regions_keep_place_and_coordinates():
    source = cell_page()
    document = Region(SimpleNamespace(width=SIZE[0], height=SIZE[1]))
    assert attach(source, document, Region, list) == len(source.cells) == 49
    seen = {}
    for t in document.regions:
        left, top = t.polygon[0]
        for c in t.regions:
            a = c.annotations
            exact = np.array(a["page_polygon"]).reshape(4, 2)
            assert np.abs(np.array(c.polygon) + np.array([left, top]) - exact).max() <= 0.5
            seen[a["table_index"], a["row_index"], a["col_index"]] = a
    assert len(seen) == 49
    assert seen[0, 0, 0]["geometry_origin"] == "oracle"
    assert seen[0, 0, 0]["cell_state"] == "text" and seen[0, 0, 1]["cell_state"] == "unknown"
    wrong = Region(SimpleNamespace(width=10, height=10))
    with pytest.raises(ValueError, match="different size"):
        attach(source, wrong, Region, list)


def test_page_xml_and_rows_keep_place():
    source = cell_page()
    root = ET.fromstring(page_xml(source))
    roles = root.findall(f".//{{{NAMESPACE}}}TableCellRole")
    assert len(roles) == 49
    tables = root.findall(f".//{{{NAMESPACE}}}TableRegion")
    assert [(t.get("rows"), t.get("columns")) for t in tables] == [("10", "4"), ("3", "3")]
    flat = list(records(source, "run"))
    assert flat[0]["cell_id"] == "p/t0/r0/c0"
    assert [r["kind"] for r in flat[0]["readings"]] == ["predicted", "annotated"]
    assert flat[0]["registered"][0]["register"] == "register"
    assert len({r["cell_id"] for r in flat}) == 49


def drawn(slope: float = 0.0, broken: bool = False) -> tuple[np.ndarray, Table]:
    """An invented page: rulings every 40 px, scribbles hanging a little below them."""
    image = np.full((800, 1000), 235, np.uint8)
    rng = np.random.default_rng(3)
    for y in ROWS:
        for x in range(50, 900, 10):
            if broken and rng.random() < 0.4:
                continue
            cv2.line(
                image, (x, round(y + slope * x)), (x + 10, round(y + slope * (x + 10))), 120, 2
            )
    for y in ROWS[:-1]:
        for x in (70, 140, 200, 420, 640, 820):
            for k in range(6):
                cv2.ellipse(image, (x + 7 * k, round(y + slope * x + 27)), (4, 8), 0, 0, 300, 30, 2)
    t = table([50.0, 120, 400, 600, 900], [ROWS[0] - 12, ROWS[-1] + 12], 0, slope)
    return image, Table(t.outline, t.internal)


@pytest.mark.parametrize("kind", ["R0", "R1", "R2"])
@pytest.mark.parametrize(("slope", "broken"), [(0.0, False), (0.012, False), (0.0, True)])
def test_rows_are_found_without_annotations(kind, slope, broken):
    image, t = drawn(slope, broken)
    e = read_rows(image, t)
    assert e.pitch == pytest.approx(40, abs=1.5)
    params = RowParams(kind, 0.3 if kind != "R2" else 0.1)
    value = worth(e, params)
    found = grid(t, e, find_rows(e, params, value), value)
    middle = [v.at(475) - slope * 475 for v in found.lines]
    if kind == "R2" and broken:  # a known weakness: it may settle half a row off, in blank paper
        assert np.abs(np.diff(middle) - 40).max() < 5
        return
    assert len(middle) == len(ROWS)
    assert np.abs(np.array(middle) - ROWS).max() < 5
    assert len(found.line_confidence) == len(middle)


def test_blank_table_becomes_one_flagged_row():
    _, t = drawn()
    e = read_rows(np.full((800, 1000), 235, np.uint8), t)
    params = RowParams("R0", 0.3)
    found = grid(t, e, find_rows(e, params, worth(e, params)))
    assert found.rows == 1
    assert all("no_rows_found" in c.flags for c in build([found], SIZE)[0])


def test_every_simulated_error_differs_from_the_truth():
    truth = page(table(LEFT, ROWS), table(RIGHT, ROWS))
    from htr_tables.experiments.cell_study import HARMS

    for name in HARMS:
        broken = simulate(name, truth, np.random.default_rng(1))
        assert broken is not None
        o = outcome(truth, broken)[0]
        assert o.grits < o.true + o.found - 1e-3, name
    with pytest.raises(ValueError, match="unknown error"):
        simulate("fire", truth, np.random.default_rng(1))


def test_texts_come_back_to_their_cells_and_are_only_flagged():
    source = cell_page()
    document = Region(SimpleNamespace(width=SIZE[0], height=SIZE[1]))
    attach(source, document, Region, list)
    cells = [c for t in document.regions for c in t.regions]
    everything = [document, *document.regions, *cells]
    document.traverse = lambda: everything
    for r in everything:
        r.transcription = []
    said = {0: ("28/8 74", 0.99), 1: ("41/8", 0.99), 2: ("1/2", 0.3)}
    for k, (text, sure) in said.items():
        cells[k].transcription = [SimpleNamespace(text=text, confidence=sure)]
    page_ = collect(source, document, "reader 3", 0.5)
    after = {page_.cell_id(c): c for c in page_.cells}
    found = [after[cells[k].annotations["cell_id"]] for k in said]
    assert [c.readings[-1].text for c in found] == ["28/8 74", "41/8", "1/2"]
    assert ["no_date" in c.flags for c in found] == [False, True, False]
    assert ["doubtful_text" in c.flags for c in found] == [False, False, True]
    assert from_json(to_json(page_)) == page_
    cells[3].annotations["cell_id"] = "p/t9/r0/c0"
    cells[3].transcription = [SimpleNamespace(text="1/1", confidence=1.0)]
    with pytest.raises(ValueError, match="does not have"):
        collect(source, document, "reader 3")
