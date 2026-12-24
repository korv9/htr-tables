from htr_tables.experiments.quality import cell_kinds, table_problems
from htr_tables.page2013 import Cell, Table


def box(row, col, x=None, y=None, **kwargs):
    x, y = col * 10 if x is None else x, row * 10 if y is None else y
    return Cell(row, col, [(x, y), (x, y + 10), (x + 10, y + 10), (x + 10, y)], **kwargs)


def test_clean_grid_has_no_problems():
    cells = [box(r, c) for r in range(2) for c in range(2)]
    assert table_problems(Table([], cells), 20, 20) == {}


def test_span_fills_its_slots():
    cells = [box(0, 0, col_span=2), box(1, 0), box(1, 1)]
    assert table_problems(Table([], cells), 20, 20) == {}


def test_each_problem_is_counted():
    cells = [box(0, 0), box(0, 0), box(1, 1, x=95), Cell(1, 0, [(0, 0)])]
    found = table_problems(Table([], cells), 100, 100)
    assert found["slot used twice"] == 1
    assert found["grid slot without cell"] == 1
    assert found["cell outside image"] == 1
    assert found["cell without area"] == 1


def test_swapped_order():
    rows = [box(0, 0, y=10), box(1, 0, y=0)]
    assert table_problems(Table([], rows), 20, 20)["row order contradicts position"] == 1


def test_unmarked_cell_is_a_line_only_in_a_typed_table():
    assert cell_kinds(Table([], [box(0, 0), box(0, 1)])) is None
    assert cell_kinds(Table([], [box(0, 0), box(0, 1, kind="empty")])) == ["line", "empty"]
