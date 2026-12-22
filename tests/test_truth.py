import pytest

from htr_tables import page2013
from htr_tables.truth import ground_truth, table_truth


def cell(row, col, x0, x1, *, rows=1, cols=1, lean=0.0):
    y0, y1 = row * 100.0, (row + rows) * 100.0
    polygon = [
        (x0 + lean * y0, y0),
        (x0 + lean * y1, y1),
        (x1 + lean * y1, y1),
        (x1 + lean * y0, y0),
    ]
    return page2013.Cell(row, col, polygon, rows, cols)


def lines(table):
    return [(round(b.top[0], 6), round(b.bottom[0], 6)) for b in table.boundaries]


GRID = [
    cell(r, c, x0, x1)
    for r in range(3)
    for c, (x0, x1) in enumerate([(0, 50), (50, 90), (90, 200)])
]


def test_plain_grid():
    table = table_truth(page2013.Table([], GRID))
    assert lines(table) == [(0, 0), (50, 50), (90, 90), (200, 200)]
    assert table.outline[2] == pytest.approx((200, 300))
    assert [c.index for c in table.columns] == [0, 1, 2]
    assert table.columns[1].right is table.columns[2].left


def test_merged_cell_hides_no_boundary():
    merged = [
        cell(0, 0, 0, 90, cols=2),
        *(c for c in GRID if (c.row, c.col) not in {(0, 0), (0, 1)}),
    ]
    assert lines(table_truth(page2013.Table([], merged))) == lines(
        table_truth(page2013.Table([], GRID))
    )


def test_missing_cells_are_tolerated_until_a_boundary_has_no_evidence():
    assert len(table_truth(page2013.Table([], GRID[:4])).columns) == 3
    with pytest.raises(ValueError, match="no cell touches boundary"):
        table_truth(page2013.Table([], [cell(0, 0, 0, 50), cell(0, 3, 90, 200)]))


def test_slanted_table():
    leaning = [
        cell(r, c, x0, x1, lean=0.1)
        for r in range(3)
        for c, (x0, x1) in enumerate([(0, 50), (50, 200)])
    ]
    assert lines(table_truth(page2013.Table([], leaning))) == [(0, 30), (50, 80), (200, 230)]


def test_page_leaves_out_header_boxes_and_uses_the_image_size():
    page = page2013.Page("a.jpg", 1, 1, [page2013.Table([], [GRID[0]]), page2013.Table([], GRID)])
    truth = ground_truth("a", page, (400, 300))
    assert (truth.width, truth.height, len(truth.tables)) == (400, 300, 1)
