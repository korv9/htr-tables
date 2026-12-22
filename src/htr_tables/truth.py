"""Column ground truth from annotated cells. For evaluation and reference pages only."""

import collections

import numpy as np

from htr_tables import page2013
from htr_tables.contracts import Boundary, GroundTruth, Table
from htr_tables.geometry import Point


def _fit(points: list[Point]) -> tuple[float, float]:
    """Least-squares line through points as (slope, offset) of the first value on the second."""
    if len({b for _, b in points}) < 2:
        raise ValueError("a table side needs corners at two different positions")
    slope, offset = np.polyfit([b for _, b in points], [a for a, _ in points], 1)
    return float(slope), float(offset)


def _cross(vertical: tuple[float, float], horizontal: tuple[float, float]) -> Point:
    """Where x = a*y + b meets y = c*x + d."""
    (a, b), (c, d) = vertical, horizontal
    y = (c * b + d) / (1 - a * c)
    return a * y + b, y


def table_truth(table: page2013.Table) -> Table:
    """Fit one straight line per boundary to the corners of the cells that touch it.

    Merged cells add corners only at their outer sides. Missing cells add none. A boundary that no
    cell touches cannot be known, and raises ValueError.
    """
    rows = max(c.row + c.row_span for c in table.cells)
    columns = max(c.col + c.col_span for c in table.cells)
    sides: dict[int, list[Point]] = collections.defaultdict(list)
    top: list[Point] = []
    bottom: list[Point] = []
    for cell in table.cells:
        if len(cell.polygon) != 4:
            raise ValueError("expected cells with four corners")
        a, b, c, d = cell.polygon  # top left, bottom left, bottom right, top right
        sides[cell.col] += [a, b]
        sides[cell.col + cell.col_span] += [d, c]
        if cell.row == 0:
            top += [(y, x) for x, y in (a, d)]
        if cell.row + cell.row_span == rows:
            bottom += [(y, x) for x, y in (b, c)]
    missing = [k for k in range(columns + 1) if k not in sides]
    if missing or not top or not bottom:
        raise ValueError(f"no cell touches boundary {missing or 'top or bottom'}")
    upper, lower = _fit(top), _fit(bottom)
    lines = []
    for k in range(columns + 1):
        side = _fit(sides[k])
        lines.append(Boundary(_cross(side, upper), _cross(side, lower)))
    first, last = lines[0], lines[-1]
    return Table(
        (first.top, last.top, last.bottom, first.bottom), tuple(lines[1:-1]), tuple(table.cells)
    )


def ground_truth(page_id: str, page: page2013.Page, size: tuple[int, int]) -> GroundTruth:
    """`size` is that of the image. The size stated in the XML is wrong on some pages."""
    tables = [table_truth(t) for t in page.tables if len(t.cells) > 1]
    tables.sort(key=lambda t: t.outline[0])
    return GroundTruth(page_id, *size, tuple(tables))
