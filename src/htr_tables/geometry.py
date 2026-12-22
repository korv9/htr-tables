"""Coordinate frames and the transformations between them. See docs/evaluation.md.

Points are (x, y) with x to the right and y down. The image frame has its origin at the top left
corner of the image, so an image of width W covers 0 to W and the centre of pixel i is i + 0.5.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

Point = tuple[float, float]
Quad = tuple[Point, Point, Point, Point]  # top left, top right, bottom right, bottom left
Matrix = tuple[tuple[float, float, float], ...]
UNIT: Quad = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))


@dataclass(frozen=True)
class Transform:
    """A projective map from one named frame to another, with a record of how it was made."""

    matrix: Matrix
    source: str
    target: str
    steps: tuple[str, ...] = ()
    uses_reference: bool = False  # true if any step was derived from annotations of the page

    def apply(self, points: Sequence[Point]) -> list[Point]:
        if not points:
            return []
        rows = np.column_stack([np.asarray(points, float), np.ones(len(points))])
        x, y, w = np.array(self.matrix) @ rows.T
        if np.any(np.abs(w) < 1e-12):
            raise ValueError(f"point has no image in frame {self.target!r}")
        return list(zip((x / w).tolist(), (y / w).tolist(), strict=True))

    def inverse(self) -> "Transform":
        return Transform(
            _matrix(np.linalg.inv(np.array(self.matrix))),
            self.target,
            self.source,
            tuple(f"inverse of {s}" for s in reversed(self.steps)),
            self.uses_reference,
        )

    def then(self, other: "Transform") -> "Transform":
        if self.target != other.source:
            raise ValueError(f"cannot go from frame {self.target!r} to a map from {other.source!r}")
        return Transform(
            _matrix(np.array(other.matrix) @ np.array(self.matrix)),
            self.source,
            other.target,
            self.steps + other.steps,
            self.uses_reference or other.uses_reference,
        )


def _matrix(values: np.ndarray) -> Matrix:
    a, b, c = (values / values[2, 2]).tolist()
    return (tuple(a), tuple(b), tuple(c))


def crop(left: float, top: float) -> Transform:
    """Image to a crop whose top left corner is at (left, top)."""
    matrix = ((1.0, 0.0, -left), (0.0, 1.0, -top), (0.0, 0.0, 1.0))
    return Transform(matrix, "image", "crop", (f"crop at ({left}, {top})",))


def normalise_page(width: float, height: float) -> Transform:
    """Image to page shares: x / width and y / height, both from 0 to 1."""
    if width <= 0 or height <= 0:
        raise ValueError("page size must be positive")
    matrix = ((1 / width, 0.0, 0.0), (0.0, 1 / height, 0.0), (0.0, 0.0, 1.0))
    return Transform(matrix, "image", "page", (f"divide by ({width}, {height})",))


def from_quad(
    outline: Quad, *, uses_reference: bool, size: tuple[float, float] | None = None
) -> Transform:
    """Image to a table frame that sends `outline` to the unit square, straightening the table.

    With `size`, the target is a rectified raster of that width and height instead.
    """
    check_quad(outline)
    width, height = size or (1.0, 1.0)
    rows, values = [], []
    for (x, y), (u, v) in zip(outline, UNIT, strict=True):
        u, v = u * width, v * height
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        values += [u, v]
    solution = np.linalg.solve(np.array(rows, float), np.array(values, float))
    origin = "annotated" if uses_reference else "predicted"
    return Transform(
        _matrix(np.append(solution, 1.0).reshape(3, 3)),
        "image",
        "rectified" if size else "table",
        (f"{origin} outline {outline} to {width} x {height}",),
        uses_reference,
    )


def area(polygon: Sequence[Point]) -> float:
    """Signed area, positive when the corners run clockwise on screen (y points down)."""
    following = [*polygon[1:], *polygon[:1]]
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(polygon, following, strict=True)) / 2


def _turn(a: Point, b: Point, c: Point) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def check_quad(quad: Quad) -> None:
    if len(quad) != 4 or not all(len(p) == 2 and all(map(math.isfinite, p)) for p in quad):
        raise ValueError("an outline needs four finite corners")
    turns = [_turn(quad[i], quad[(i + 1) % 4], quad[(i + 2) % 4]) for i in range(4)]
    if min(turns) <= 0:
        raise ValueError("outline must be convex, from top left and clockwise")


def intersection(first: Quad, second: Quad) -> float:
    """Area shared by two convex quadrilaterals (Sutherland-Hodgman clipping)."""
    shape: list[Point] = list(first)
    for i in range(4):
        a, b = second[i], second[(i + 1) % 4]
        kept: list[Point] = []
        for p, q in zip(shape, [*shape[1:], *shape[:1]], strict=True):
            side_p, side_q = _turn(a, b, p), _turn(a, b, q)
            if side_p >= 0:
                kept.append(p)
            if side_p * side_q < 0:
                t = side_p / (side_p - side_q)
                kept.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        shape = kept
        if len(shape) < 3:
            return 0.0
    return max(0.0, area(shape))


def iou(first: Quad, second: Quad) -> float:
    shared = intersection(first, second)
    return shared / (area(first) + area(second) - shared)
