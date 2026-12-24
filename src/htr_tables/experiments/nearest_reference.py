"""Diagnostic for Sprint 1.2: how much does the table outline matter to a copied column layout?

The columns of the most similar annotated table are placed in the outline of the query table.
This is one nearest neighbour without checks or fallback, not method M1. The functions here take
outlines as given. Which outlines they get, automatic or true, is decided in `oracle_study`.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from htr_tables.contracts import Boundary, Table
from htr_tables.geometry import Quad, from_quad
from htr_tables.rulings import BANDS, WIDTH, Evidence, band_centres

BINS = 200
STRETCH = 0.06  # how far each side of an outline may be moved when a layout is aligned
STEPS = 9


@dataclass(frozen=True)
class Reference:
    page_id: str
    signature: np.ndarray
    columns: tuple[tuple[float, float], ...]  # inner boundaries, top and bottom, share of width


def signature(evidence: Evidence, outline: Quad) -> np.ndarray:
    """Vertical ruling cover across the outline, blurred and scaled to unit length."""
    sx, sy = evidence.size[0] / WIDTH, evidence.size[1] / evidence.height
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = ((x / sx, y / sy) for x, y in outline)
    down = band_centres(evidence)
    top, bottom = (y0 + y1) / 2, (y2 + y3) / 2
    rows = np.flatnonzero((down >= top) & (down <= bottom))
    if not len(rows):
        rows = np.array([min(BANDS - 1, max(0, int(top / evidence.height * BANDS)))])
    share = (down[rows] - top) / max(bottom - top, 1.0)
    left, right = x0 + share * (x3 - x0), x1 + share * (x2 - x1)
    across = (np.arange(BINS) + 0.5) / BINS
    columns = np.rint(left[:, None] + across * (right - left)[:, None]).astype(int)
    profile = evidence.vertical[rows[:, None], np.clip(columns, 0, WIDTH - 1)].mean(0)
    blurred = np.convolve(profile, [0.1, 0.2, 0.4, 0.2, 0.1], "same")
    return blurred / (float(np.linalg.norm(blurred)) + 1e-9)


def reference(
    page_id: str, evidence: Evidence, table: Table, outline: Quad | None = None
) -> Reference:
    """`outline` replaces the annotated outline when its effect on the reference is studied."""
    frame = outline or table.outline
    place = from_quad(frame, uses_reference=outline is None)
    columns = []
    for line in table.internal:
        (a, _), (b, _) = place.apply([line.top, line.bottom])
        columns.append((a, b))
    return Reference(page_id, signature(evidence, frame), tuple(columns))


def nearest(query: np.ndarray, pool: Sequence[Reference]) -> Reference:
    likeness = np.stack([r.signature for r in pool]) @ query
    return pool[int(np.argmax(likeness))]


def align(query: np.ndarray, found: Reference) -> tuple[float, float]:
    """Where the left and right side of the reference lie in the query outline, best of a grid."""
    places = (np.arange(BINS) + 0.5) / BINS
    moves = np.linspace(-STRETCH, STRETCH, STEPS)
    best, sides = -1.0, (0.0, 1.0)
    for left in sorted(moves, key=abs):  # ties go to the smallest move
        for right in sorted(1 + moves, key=lambda r: abs(r - 1)):
            source = (places - left) / (right - left)
            value = float(np.interp(source, places, found.signature, 0, 0) @ query)
            if value > best + 1e-9:
                best, sides = value, (float(left), float(right))
    return sides


def search(query: np.ndarray, stack: np.ndarray) -> tuple[int, tuple[float, float]]:
    """Reference and frame chosen together, for outlines that may be much too wide.

    `stack` holds one reference signature per row. Every candidate frame cuts the query profile
    anew, so the outline only has to contain the table roughly.
    """
    places = (np.arange(BINS) + 0.5) / BINS
    lefts = np.linspace(-0.06, 0.2, 14)
    frames = [(a, 1 - b) for a in lefts.tolist() for b in lefts.tolist()]
    cuts = np.stack([np.interp(a + places * (b - a), places, query, 0, 0) for a, b in frames])
    cuts /= np.linalg.norm(cuts, axis=1, keepdims=True) + 1e-9
    likeness = cuts @ stack.T
    frame, row = np.unravel_index(int(np.argmax(likeness)), likeness.shape)
    return int(row), frames[int(frame)]


def transfer(
    found: Reference, outline: Quad, sides: tuple[float, float], *, uses_reference: bool
) -> Table:
    """The reference columns in the query outline. The outer sides move with the alignment."""
    left, right = sides
    back = from_quad(outline, uses_reference=uses_reference).inverse()

    def line(a: float, b: float) -> Boundary:
        top, bottom = back.apply(
            [(left + a * (right - left), 0.0), (left + b * (right - left), 1.0)]
        )
        return Boundary(top, bottom)

    first, last = line(0.0, 0.0), line(1.0, 1.0)
    return Table(
        (first.top, last.top, last.bottom, first.bottom),
        tuple(line(a, b) for a, b in found.columns),
    )
