"""R4 without a network: targets, reading of maps, order of rows; and the check of columns."""

import numpy as np
import pytest

from htr_tables.contracts import Cell, Table
from htr_tables.forms import FormParams, exact_path, expected, value_of_path
from htr_tables.fusion import Graph
from htr_tables.partition import decoder, paths
from htr_tables.row_maps import (
    AFTER,
    BEFORE,
    RowParams4,
    frame_of,
    map_grid,
    quick_f1,
    read_map,
    row_targets,
    rows_of,
    table_array,
)
from htr_tables.separators import LEFT, RIGHT, TALL, WIDE


def drawn(heights, fall=0.0):
    """A table 600 wide whose lines drop by `fall` from left to right."""
    y = np.cumsum([100, *heights])
    cells = tuple(
        Cell(r, c, ((x, a + fall * x / 600), (x, b + fall * x / 600),
                    (x + 200, b + fall * (x + 200) / 600), (x + 200, a + fall * (x + 200) / 600)))
        for r, (a, b) in enumerate(zip(y[:-1].tolist(), y[1:].tolist(), strict=True))
        for c, x in enumerate((0, 200, 400))
    )  # fmt: skip
    top, bottom = float(y[0]), float(y[-1])
    outline = ((0.0, top), (600.0, top + fall), (600.0, bottom + fall), (0.0, bottom))
    return Table(outline, (), cells)


def maps(targets, sigma=2.0):
    heat = np.zeros((3, TALL, WIDE), np.float32)
    u, v = (np.arange(TALL) + 0.5) / TALL, np.arange(WIDE) + 0.5
    for v0, _, v1, _, role in targets:
        if role >= AFTER:
            continue
        line = np.exp(-0.5 * ((v - ((v0 + (v1 - v0) * u) * WIDE)[:, None]) / sigma) ** 2)
        for k in {0, int(role)}:
            heat[k] = np.maximum(heat[k], line)
    return heat


@pytest.mark.parametrize("fall", [0.0, 12.0])
@pytest.mark.parametrize("sigma", [1.5, 3.0])
def test_rows_come_back_from_their_own_maps(fall, sigma):
    table = drawn([40, 40, 55, 40, 80, 40, 40, 40], fall)
    m = read_map(maps(row_targets(table, frame_of(table.outline)), sigma))
    found = map_grid(table, m, rows_of(m, RowParams4()))
    assert [round(v.at(300)) for v in found.lines] == pytest.approx(
        [100 + fall / 2, *(100 + fall / 2 + np.cumsum([40, 40, 55, 40, 80, 40, 40, 40]))], abs=1.5
    )
    heights = [v.at(300) for v in found.lines]
    assert heights == sorted(heights)  # row numbers follow the page


def test_an_undivided_end_is_silent():
    def rows_in(*heights):
        table = drawn(heights)
        return row_targets(table, frame_of(table.outline))

    rows = rows_in(40, 40, 40, 40, 400)
    assert rows[:, 4].tolist() == [LEFT, 0, 0, 0, RIGHT, AFTER]
    rows = rows_in(400, 40, 40, 40, 40)
    assert rows[:, 4].tolist() == [LEFT, BEFORE, 0, 0, 0, RIGHT]
    assert len(rows_in(200, 200)) == 0


def test_an_empty_map_gives_one_row_and_no_error():
    table = drawn([40, 40, 40])
    m = read_map(np.zeros((3, TALL, WIDE), np.uint8))
    assert map_grid(table, m, rows_of(m, RowParams4())).rows == 1
    assert quick_f1(np.zeros((1, 3, TALL, WIDE), np.uint8),
                    [row_targets(table, frame_of(table.outline))]) == 0  # fmt: skip


def test_a_table_is_turned_and_not_mirrored():
    page = np.full((400, 800), 255, np.uint8)
    page[100:110, 50:750] = 0  # near the top
    page[100:300, 60:80] = 0  # near the left
    found = table_array(page, ((50.0, 90.0), (750.0, 90.0), (750.0, 310.0), (50.0, 310.0)))
    mean = found[0]
    assert mean.shape == (TALL, WIDE)
    assert mean.mean(0).argmin() < WIDE // 4  # the top of the table is at small v
    assert mean.mean(1).argmin() < TALL // 4  # its left side at small u


def lines(x, strength):
    n = len(x)
    roles = np.zeros((1, n, 3))
    roles[0, 0, 0] = roles[0, -1, 2] = 1
    roles[0, :, 1] = 1 - roles[0, :, 0] - roles[0, :, 2]
    s = np.array(strength, float)
    gaps = (tuple((a, b) for a in range(n) for b in range(a, n)),)
    return Graph(np.array(x, float), np.zeros(n), s, s, np.ones(n, bool), roles, ((),), gaps, 0.0,
                 {"M3": ()}, s)  # fmt: skip


def test_a_weak_line_is_found_when_similar_pages_ask_for_it():
    graph = lines([0.1, 0.2, 0.3, 0.4, 0.5], [0.9, 0.9, 0.1, 0.9, 0.9])
    params = decoder(0.3, 2.0)
    free = paths(graph, params)[0]
    assert len(free[0][0]) == 4
    assert value_of_path(graph, params, free[0]) == pytest.approx(free[1])
    path, value = exact_path(graph, params, (4,))
    assert path == ((0, 1, 2, 3, 4),)
    assert value < free[1]
    again, same = exact_path(graph, params, (3,))
    assert (again, same) == (free[0], pytest.approx(free[1]))
    assert exact_path(graph, params, (9,))[0] == ()


def test_unknown_forms_are_left_alone():
    p = FormParams(votes=4, score=0.5)
    assert expected([(7, 7)] * 4 + [(6, 7)], 0.6, p) == (7, 7)
    assert expected([(7, 7)] * 3 + [(6, 7)] * 2, 0.6, p) is None
    assert expected([(7, 7)] * 5, 0.4, p) is None
    assert expected([], 0.9, p) is None


def test_lines_are_counted_against_the_annotated_ones():
    from htr_tables.cell_truth import row_lines
    from htr_tables.cells import Grid
    from htr_tables.contracts import GroundTruth
    from htr_tables.experiments.row_report import line_counts

    table = drawn([40, 40, 40, 40])
    truth, lines = GroundTruth("p", 700, 400, (table,)), row_lines(table)
    assert line_counts((truth, [Grid(table, lines)])).tolist() == [5, 5, 5, 0, 1, 1]
    hit, real, ours, _, tables, right = line_counts((truth, [Grid(table, lines[:2] + lines[3:])]))
    assert (hit, real, ours, tables, right) == (4, 5, 4, 1, 0)
    assert line_counts((truth, [])).tolist() == [0, 5, 0, 0, 1, 0]


@pytest.mark.parametrize(
    ("text", "kind"),
    [("31/7 96", "date"), ("?/12. 90.", "number"), ('"', "ditto mark"), ("Do", "ditto mark"),
     ("-", "dash"), ("?", "unreadable"), ("Kuopio", "words"), ("Mb 5/3 75", "words and digits"),
     ("1889", "number")],
)  # fmt: skip
def test_kinds_of_text(text, kind):
    from htr_tables.experiments.text_audit import kind_of

    assert kind_of(text) == kind


def test_dates():
    from htr_tables.experiments.text_audit import date_shape, possible

    assert date_shape("1/11") == "day and month"
    assert date_shape("31/7 96") == "with year of two digits"
    assert date_shape('19/12 "') == "day, month and ditto mark"
    assert possible("31/12")
    assert not possible("12/31")


def test_right_places_and_right_counts_are_repaired_apart():
    from htr_tables.cells import Grid, RowLine
    from htr_tables.contracts import GroundTruth
    from htr_tables.experiments.row_study import repaired

    table = drawn([40] * 6)
    truth = GroundTruth("p", 700, 400, (table,))
    # Third line missing, all others 6 pixels low, one line too many.
    heights = [106.0, 146.0, 226.0, 266.0, 280.0, 306.0, 346.0]
    found = [RowLine((0.0, y), (600.0, y)) for y in heights]
    grid = [Grid(Table(table.outline, (200.0, 400.0)), tuple(found))]
    placed = [v.at(300) for v in repaired(truth, grid, "place")[0].lines]
    counted = [v.at(300) for v in repaired(truth, grid, "count")[0].lines]
    assert placed == pytest.approx([100, 140, 220, 260, 280, 300, 340])
    assert counted == pytest.approx([106, 146, 180, 226, 266, 306, 346])


def test_stored_maps_are_read_a_few_at_a_time(tmp_path):
    from htr_tables.experiments.row_study import _blocks

    maps_ = np.arange(7 * 3 * 4 * 5, dtype=np.uint8).reshape(7, 3, 4, 5)
    np.savez_compressed(tmp_path / "heats.npz", heats=maps_, kinds=np.array(["a"]))
    parts = list(_blocks(tmp_path / "heats.npz", 3))
    assert [len(p) for p in parts] == [3, 3, 1]
    assert np.array_equal(np.concatenate(parts), maps_)
