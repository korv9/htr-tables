"""What stands in the picture of one table cell: printed rules, writing, and what may be wrong.

Classical image processing only. Nothing here knows the text of a cell. The flags are guesses
about a picture; how often each is right was measured by eye (experiment 0036).
"""

from dataclasses import dataclass

import cv2
import numpy as np

from htr_tables.crops import ink

HIGH, WIDE = 240, 260  # every cell is looked at in this size
DARK = 0.12  # darkness against the paper that counts as ink
FULL = 0.75  # share of the height that a printed vertical rule covers
LOWER = 0.28  # the top of the cell often holds a year or writing from the row above


@dataclass(frozen=True)
class Look:
    """All places are shares of the width or height."""

    rules: tuple[float, ...]  # vertical rules inside the cell, from left to right
    heavy: tuple[float, ...]  # those that are thick, as at the side of a table column
    writing: float  # share of ink in the lower part, printed rules taken away
    above: float  # the same in the upper part
    crossed: float  # longest nearly level line through the lower part, share of the width
    at_edge: float  # share of the right and lower edge where writing runs out
    contrast: float
    sharpness: float


def dark(picture: np.ndarray) -> np.ndarray:
    """Ink as 0 and 1, in the common size."""
    grey = cv2.cvtColor(cv2.resize(picture, (WIDE, HIGH), interpolation=cv2.INTER_AREA),
                        cv2.COLOR_RGB2GRAY)  # fmt: skip
    return (ink(grey) > DARK).astype(np.uint8)


def verticals(mask: np.ndarray) -> list[tuple[int, int]]:
    """First and last column of each printed vertical rule. Slant up to a few pixels is allowed."""
    thick = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 1), np.uint8))
    long = cv2.morphologyEx(thick, cv2.MORPH_OPEN, np.ones((HIGH // 5, 1), np.uint8))
    spread = cv2.dilate(long, np.ones((1, 5), np.uint8))  # a slanted rule steps sideways
    columns = np.flatnonzero(spread.mean(0) > FULL)
    if not len(columns):
        return []
    runs = np.split(columns, np.flatnonzero(np.diff(columns) > 1) + 1)
    return [(int(r[0]) + 2, max(int(r[0]) + 2, int(r[-1]) - 2)) for r in runs]


def writing(mask: np.ndarray) -> np.ndarray:
    """Ink without printed vertical rules, dotted lines and the frame."""
    left = mask.copy()
    for a, b in verticals(mask):
        left[:, max(a - 2, 0) : b + 3] = 0
    level = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((1, WIDE // 3), np.uint8))
    left[level > 0] = 0
    count, names, stats, _ = cv2.connectedComponentsWithStats(left, connectivity=8)
    small = stats[:, cv2.CC_STAT_AREA] < 25  # dots of the printed line, and dust
    small[0] = True
    left[np.isin(names, np.flatnonzero(small))] = 0
    return left if count > 1 else np.zeros_like(left)


def without_rules(picture: np.ndarray) -> np.ndarray:
    """The picture with printed vertical rules painted over in the colour of the paper."""
    made, scale = picture.copy(), picture.shape[1] / WIDE
    for a, b in verticals(dark(picture)):
        first, last = max(round((a - 3) * scale), 0), round((b + 4) * scale)
        beside = np.r_["1", picture[:, max(first - 6, 0) : first], picture[:, last : last + 6]]
        if beside.size:
            paper = np.percentile(beside, 60, axis=1).astype(np.uint8)
            made[:, first:last] = cv2.blur(paper[:, None], (1, 9)).reshape(-1, 1, 3)
    return made


def around_writing(picture: np.ndarray, top: float = 0.0) -> tuple[int, int, int, int] | None:
    """Left, top, right and bottom of the writing below `top`, with a little air."""
    text, high, wide = writing(dark(picture)), picture.shape[0], picture.shape[1]
    text[: round(top * HIGH)] = 0
    text[:, :6], text[:, -6:], text[-4:] = 0, 0, 0
    rows, columns = np.flatnonzero(text.any(1)), np.flatnonzero(text.any(0))
    if len(rows) < 10 or len(columns) < 10:
        return None
    low = max(rows[0] - 8, 0), min(rows[-1] + 9, HIGH)
    side = max(columns[0] - 8, 0), min(columns[-1] + 9, WIDE)
    return (round(side[0] * wide / WIDE), round(low[0] * high / HIGH),
            round(side[1] * wide / WIDE), round(low[1] * high / HIGH))  # fmt: skip


def crossing(mask: np.ndarray) -> float:
    """Longest line at up to 25 degrees through the lower part, as a share of the width."""
    low = mask[round(LOWER * HIGH) : HIGH - 4] * 255
    found = cv2.HoughLinesP(low, 1, np.pi / 180, 60, minLineLength=WIDE // 4, maxLineGap=4)
    best = 0.0
    for x1, y1, x2, y2 in np.reshape(found, (-1, 4)) if found is not None else ():
        if abs(y2 - y1) <= 0.47 * abs(x2 - x1):
            best = max(best, abs(int(x2) - int(x1)) / WIDE)
    return best


def look(picture: np.ndarray) -> Look:
    mask = dark(picture)
    text, top = writing(mask), round(LOWER * HIGH)
    rules = [(a, b) for a, b in verticals(mask) if 0.05 * WIDE < (a + b) / 2 < 0.95 * WIDE]
    grey = cv2.cvtColor(picture, cv2.COLOR_RGB2GRAY)
    contrast = float(np.percentile(grey, 95) - np.percentile(grey, 2))
    edge = np.r_[text[top:, -3:].max(1), text[-3:, :].max(0)]
    return Look(
        tuple((a + b) / 2 / WIDE for a, b in rules),
        tuple((a + b) / 2 / WIDE for a, b in rules if b - a >= 4),
        float(text[top:-6, 8:-8].mean()), float(text[12:top, 8:-8].mean()), crossing(mask),
        float(edge.mean()),
        contrast, float(cv2.Laplacian(grey, cv2.CV_64F).std()) / max(contrast, 1.0),
    )  # fmt: skip


def flags(look: Look, divider: float | None = None) -> tuple[str, ...]:
    """What may be wrong. `divider`: where the form has its printed rule, if it is known."""
    found = []
    if look.writing < 0.01:
        found.append("blank")
    # The left side of a cell cut well stands at the edge, so a rule further in is another's.
    if divider is not None and any(0.12 < r < divider - 0.2 for r in look.rules):
        found.append("shifted")
    if look.above > 0.08:
        found.append("writing above")
    if look.crossed > 0.65:
        found.append("crossed")
    if look.at_edge > 0.05:
        found.append("cut by the edge")
    return tuple(found)


def print_of(picture: np.ndarray) -> int:
    """Difference hash of 64 bits: near copies differ in a few."""
    grey = cv2.cvtColor(picture, cv2.COLOR_RGB2GRAY)
    small = cv2.resize(grey, (9, 8), interpolation=cv2.INTER_AREA)
    return int("".join("1" if x else "0" for x in (small[:, 1:] > small[:, :-1]).ravel()), 2)
