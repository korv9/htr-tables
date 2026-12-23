"""Synthetic pages for tests. Drawn, not photographed; no measured result comes from them."""

import cv2
import numpy as np

from htr_tables.contracts import Boundary, GroundTruth, Table


def page(width: int = 1500, height: int = 1100, paper: int = 215) -> np.ndarray:
    image = np.full((height, width), paper, np.uint8)
    noise = np.random.default_rng(0).normal(0, 3, image.shape)
    return np.clip(image + noise, 0, 255).astype(np.uint8)


def rule(
    image: np.ndarray, a: tuple[float, float], b: tuple[float, float], ink: int = 90, thick: int = 3
) -> None:
    start, end = ((round(p[0]), round(p[1])) for p in (a, b))
    cv2.line(image, start, end, ink, thick)


def table(
    image: np.ndarray,
    columns: list[float],
    top: float = 150,
    bottom: float = 1000,
    rows: int = 18,
    slope: float = 0.0,
    ink: int = 90,
    skip: tuple[int, ...] = (),
) -> Table:
    """Draw a ruled table. `skip` names column lines that are in the truth but not drawn."""
    ends = [Boundary((x, top), (x + slope * (bottom - top), bottom)) for x in columns]
    for i, line in enumerate(ends):
        if i not in skip:
            rule(image, line.top, line.bottom, ink)
    left, right = ends[0], ends[-1]
    for r in range(rows + 1):
        share = r / rows
        y = top + share * (bottom - top)
        shift = slope * (y - top)
        rule(image, (columns[0] + shift, y), (columns[-1] + shift, y), ink, 2)
    return Table((left.top, right.top, right.bottom, left.bottom), tuple(ends[1:-1]))


def writing(image: np.ndarray, box: tuple[int, int, int, int], seed: int = 1) -> None:
    """Short curved strokes in rows, some tall like long s and f."""
    rng = np.random.default_rng(seed)
    left, top, right, bottom = box
    for y in range(top + 20, bottom - 10, 46):
        for x in range(left + 8, right - 14, 13):
            tall = 30 if rng.random() < 0.15 else 12
            points = [(x, y), (x + 5, y - tall), (x + 9 + int(rng.integers(3)), y + 3)]
            cv2.polylines(image, [np.array(points, np.int32)], False, 60, 2, cv2.LINE_AA)


def truth(image: np.ndarray, *tables: Table) -> GroundTruth:
    return GroundTruth("synthetic", image.shape[1], image.shape[0], tables)
