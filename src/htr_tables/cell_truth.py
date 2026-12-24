"""Rows and cells as annotated. For scoring and for runs labelled oracle; never for a method."""

from collections.abc import Sequence

import numpy as np

from htr_tables.cell_metrics import REST, Cells, area
from htr_tables.cells import RowLine
from htr_tables.contracts import Table

FEW = 3  # a table with fewer rows was not divided into rows by the annotators


def row_count(table: Table) -> int:
    return max(c.row + c.row_span for c in table.cells)


def row_lines(table: Table) -> tuple[RowLine, ...]:
    """A straight line through the corners of the cells that touch it, for every row line."""
    count = row_count(table)
    points: list[list[tuple[float, float]]] = [[] for _ in range(count + 1)]
    for cell in table.cells:
        a, b, c, d = cell.polygon  # top left, bottom left, bottom right, top right
        points[cell.row] += [a, d]
        points[cell.row + cell.row_span] += [b, c]
    left = min(p[0] for p in table.outline)
    right = max(p[0] for p in table.outline)
    lines = []
    for found in points:
        x, y = np.array(found).T
        rise, level = np.polyfit(x, y, 1)
        lines.append(RowLine((left, level + rise * left), (right, level + rise * right)))
    return tuple(lines)


def unused(table: Table) -> set[int]:
    """Rows about which the annotation says nothing.

    The guidelines tell annotators not to divide empty tables, nor the empty end or beginning of a
    table. What is left is one tall row at the bottom or top.
    """
    count = row_count(table)
    if count < FEW:
        return set(range(count))
    tall = np.array([[c.polygon[1][1] - c.polygon[0][1], c.row] for c in table.cells])
    height = np.array([np.median(tall[tall[:, 1] == r, 0]) for r in range(count)])
    limit = REST * float(np.median(height))
    return {r for r in (0, count - 1) if height[r] > limit}


def true_cells(tables: Sequence[Table]) -> Cells:
    """Annotated corners, clockwise from top left. Cells without area are ignored."""
    shapes, places, skip = [], [], []
    for t, table in enumerate(tables):
        rest = unused(table)
        for cell in table.cells:
            a, b, c, d = cell.polygon
            shapes.append((a, d, c, b))
            places.append((t, cell.row, cell.col))
            skip.append(cell.row in rest)
    shape = np.array(shapes, float).reshape(-1, 4, 2)
    ignored = np.array(skip, bool) | (area(shape) < 4) if skip else np.zeros(0, bool)
    return Cells(shape, np.array(places, int).reshape(-1, 3), ignored)
