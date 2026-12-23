"""What one image shows of its layout, before any table is located. Image evidence only.

A layout is the set of near-vertical ruling candidates of a whole scanned page or opening, each
with its support. It is taken from the diagnosis of M0+, but uses none of its decisions about
which lines or tables to keep. Sideways positions are shares of the image width, measured at the
middle height of the ruled area, so that a slanted page still gives one number per ruling.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from htr_tables.baselines import Diagnosis
from htr_tables.contracts import Boundary, Table
from htr_tables.rulings import WIDTH


@dataclass(frozen=True)
class Layout:
    page_id: str
    size: tuple[int, int]  # width and height of the original image
    x: np.ndarray  # position of every candidate ruling, left to right
    support: np.ndarray  # share of the ruled height that it covers
    top: float  # ruled area, share of the image height
    bottom: float
    slant: tuple[float, float]  # expected slope: change across the image, value at the middle

    def slope(self, x: float) -> float:
        """Sideways pixels per pixel downwards, expected at this place."""
        return self.slant[0] * (x - 0.5) + self.slant[1]


@dataclass(frozen=True)
class ReferenceTable:
    lines: tuple[float, ...]  # all boundaries, outer sides included, in the frame of the layout
    top: float  # distance from the ruled area to the table, share of the ruled height
    bottom: float


@dataclass(frozen=True)
class ReferenceLayout:
    """An annotated page: what its image shows, and where people put the columns."""

    layout: Layout
    tables: tuple[ReferenceTable, ...]

    @property
    def lines(self) -> np.ndarray:
        return np.array([x for t in self.tables for x in t.lines])


def read_layout(page_id: str, size: tuple[int, int], seen: Diagnosis) -> Layout:
    """`seen` comes from M0+ on the same image."""
    width, height = size
    working = height * WIDTH / width
    top, bottom = (seen.top, seen.bottom) if seen.bottom > seen.top else (0.0, working)
    middle = (top + bottom) / 2 - working / 2
    lines = sorted((v.position + v.slope * middle, v.support, v.slope) for v in seen.lines)
    x, support, slope = np.array(lines, float).reshape(-1, 3).T
    x = x / WIDTH
    return Layout(
        page_id, size, x, support, top / working, bottom / working, _slant(x, support, slope)
    )


def _slant(x: np.ndarray, support: np.ndarray, slope: np.ndarray) -> tuple[float, float]:
    """Straight-line fit of slope against position over the good rulings, trimmed once."""
    good = support > 0.5
    if not good.any():
        return 0.0, 0.0
    change, middle = 0.0, float(np.median(slope[good]))
    for limit in (0.02, 0.01):
        near = good & (np.abs(change * (x - 0.5) + middle - slope) < limit)
        if near.sum() >= 4 and np.ptp(x[near]) > 0.2:
            change, middle = np.polyfit(x[near] - 0.5, slope[near], 1, w=support[near]).tolist()
    return change, middle


def as_reference(layout: Layout, tables: Sequence[Table]) -> ReferenceLayout:
    """Express annotated tables in the frame of the layout of the same page."""
    width, height = layout.size
    ruled = (layout.bottom - layout.top) * height
    middle = (layout.top + layout.bottom) / 2 * height
    found = []
    for table in sorted(tables, key=lambda t: t.outline[0][0]):
        (_, y0), (_, y1), (_, y2), (_, y3) = table.outline
        lines = sorted(_at(b, middle) / width for b in table.boundaries)
        found.append(
            ReferenceTable(
                tuple(lines),
                ((y0 + y1) / 2 - layout.top * height) / ruled,
                ((y2 + y3) / 2 - layout.bottom * height) / ruled,
            )
        )
    return ReferenceLayout(layout, tuple(found))


def _at(line: Boundary, y: float) -> float:
    (x0, y0), (x1, y1) = line.top, line.bottom
    return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
