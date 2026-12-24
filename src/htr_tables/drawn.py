"""An invented page, drawn by code, for examples and figures. Shows how, never how well."""

from collections.abc import Sequence

import cv2
import numpy as np

from htr_tables.contracts import Boundary, GroundTruth, Table

Ends = tuple[tuple[float, float], tuple[float, float]]


def _ruling(x: float, top: float, bottom: float, slope: float) -> Ends:
    return (x, top), (x + slope * (bottom - top), bottom)


def _pixel(point: tuple[float, float]) -> tuple[int, int]:
    return round(point[0]), round(point[1])


def _as_table(lines: Sequence[Ends]) -> Table:
    first, last = lines[0], lines[-1]
    return Table((first[0], last[0], last[1], first[1]), tuple(Boundary(*e) for e in lines[1:-1]))


def synthetic(width: int = 1800, height: int = 1200) -> tuple[np.ndarray, GroundTruth]:
    """An invented opening on a dark table, with uneven light, breaks, writing and page edges."""
    rng = np.random.default_rng(3)
    image = np.full((height, width), 28, np.uint8)
    cv2.rectangle(image, (70, 40), (width - 70, height - 30), 214, -1)
    for x in (62, 54, 46, width - 62, width - 54):  # edges of the pages below
        cv2.line(image, (x, 60), (x + 4, height - 50), 150, 3)
    cv2.line(image, (width // 2, 40), (width // 2 + 3, height - 30), 60, 4)
    tables = []
    for left in (130, 940):
        columns = [left + c for c in (0, 60, 120, 420, 520, 640, 720)]
        top, bottom, slope = 190.0, 1120.0, 0.008
        lines = [_ruling(x, top, bottom, slope) for x in columns]
        for a, b in lines:
            cv2.line(image, _pixel(a), _pixel(b), 120, 2)
        for y in np.linspace(top, bottom, 24):
            cv2.line(image, (columns[0], round(y)), (columns[-1], round(y)), 165, 1)
            for x in range(columns[2] + 12, columns[3] - 40, 14):
                tall = 26 if rng.random() < 0.15 else 11
                points = [(x, round(y) - 6), (x + 5, round(y) - 6 - tall), (x + 9, round(y) - 5)]
                cv2.polylines(image, [np.array(points, np.int32)], False, 70, 2, cv2.LINE_AA)
        for y in rng.integers(250, 1000, 6):  # worn places
            image[y : y + 18, left + 400 : left + 700] = 212
        tables.append(_as_table(lines))
    light = np.linspace(0.7, 1.05, width)
    noisy = image * light + rng.normal(0, 4, image.shape)
    return np.clip(noisy, 0, 255).astype(np.uint8), GroundTruth(
        "synthetic", width, height, tuple(tables)
    )
