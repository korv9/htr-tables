"""Rows of a table whose columns are known. Reads the image and predicted columns, nothing else.

The table is straightened with some space above and below, and levelled so that its row lines lie
flat. Two profiles are read down the table: horizontal rulings, and writing in every column.

People write on the ruling and a little below it, and annotators cut where the writing ends. The
row line therefore lies below the ruling, by a share of the row that is a setting.

R0   rulings only: every clear horizontal line is a row line
R1   the best chain of row lines: rulings and even spacing
R2   R1, with writing as evidence: a row line should pass between entries
R3   the same chain, with a small fitted model that weighs the evidence around every height

Rows and columns are not treated alike. A column ends at a line. A row ends where the next person
starts, so that an entry may cross several rulings, and the unused end of a table has no rows.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np

from htr_tables.cells import Grid, RowLine
from htr_tables.contracts import Table
from htr_tables.geometry import Quad, Transform, from_quad

STRIPS = 24
WIDTH = 1600  # of the whole image while rows are read, in pixels
SPARE = 0.06  # of the height of the table, read above and below it
LEANS = np.linspace(-0.02, 0.02, 41)  # downward shift per pixel to the right, left after squaring
PITCHES = np.geomspace(16, 160, 60)  # possible row heights, in working pixels
AROUND = np.concatenate(
    [np.linspace(-1, 1, 17), [-3, -2.5, -2, -1.5, 1.5, 2, 2.5, 3]]
)  # where the fitted model looks, in row heights


@dataclass(frozen=True)
class RowEvidence:
    """Profiles down one levelled table, one value per working pixel."""

    frame: Transform  # image to the straightened working raster
    size: tuple[int, int]
    lean: float
    line: np.ndarray  # strength of a horizontal ruling, 0 to 1
    ink: np.ndarray  # share covered by writing, mean over the columns
    spread: np.ndarray  # share of the columns with writing
    start: np.ndarray  # share covered by writing in the first two columns, where an entry begins
    pitch: float  # usual row height in working pixels

    @property
    def height(self) -> int:
        return len(self.line)

    def to_image(self, y: float) -> RowLine:
        wide = self.size[0]
        drop = self.lean * wide / 2
        a, b = self.frame.inverse().apply([(0.0, y - drop), (float(wide), y + drop)])
        return RowLine(a, b)

    def from_image(self, line: RowLine) -> float:
        """Height at which a line crosses the middle of the table."""
        (x0, y0), (x1, y1) = self.frame.apply([line.left, line.right])
        return y0 + (y1 - y0) * (self.size[0] / 2 - x0) / (x1 - x0)


def _wider(table: Table) -> Quad:
    a, b, c, d = np.array(table.outline, float)
    left, right = SPARE * (d - a), SPARE * (c - b)
    p, q, r, s = ((float(x), float(y)) for x, y in (a - left, b - right, c + right, d + left))
    return p, q, r, s


def _level(values: np.ndarray, centres: np.ndarray, lean: float) -> np.ndarray:
    """Parts (rows) of the table moved up or down, so that lines with this lean lie flat."""
    high = values.shape[1]
    shift = np.rint(centres * lean).astype(int)
    at = np.clip(np.arange(high)[None] + shift[:, None], 0, high - 1)
    return values[np.arange(len(values))[:, None], at]


def _means(image: np.ndarray, edges: np.ndarray) -> np.ndarray:
    total = np.pad(np.cumsum(image, axis=1, dtype=np.float64), ((0, 0), (1, 0)))
    return ((total[:, edges[1:]] - total[:, edges[:-1]]) / np.diff(edges)).T


def _pitch(line: np.ndarray, ink: np.ndarray) -> float:
    """Row height with the strongest repetition in rulings and writing together."""
    power = np.zeros(len(PITCHES))
    for profile in (line, ink):
        flat = profile - cv2.blur(profile.astype(np.float32)[:, None], (1, 161))[:, 0]
        flat = flat / (flat.std() + 1e-6)
        whole = np.correlate(flat, flat, "full")[len(flat) - 1 :] / len(flat)
        lags = np.arange(len(whole))
        for k in (1, 2, 3):
            power += np.interp(PITCHES * k, lags, whole, right=0) / 3
        power -= np.interp(PITCHES / 2, lags, whole) / 2
    return float(PITCHES[power.argmax()])


def read_rows(grey: np.ndarray, table: Table) -> RowEvidence:
    """Evidence for the rows of one table, from the grey original image."""
    outline = _wider(table)
    a, b, c, d = outline
    factor = min(1.0, WIDTH / grey.shape[1])
    wide = max(STRIPS * 4, round(factor * (b[0] - a[0] + c[0] - d[0]) / 2))
    high = max(32, round(factor * (d[1] - a[1] + c[1] - b[1]) / 2))
    frame = from_quad(outline, uses_reference=False, size=(wide, high))
    half = np.array([[1, 0, 0.5], [0, 1, 0.5], [0, 0, 1]])
    matrix = np.linalg.inv(half) @ np.array(frame.matrix) @ half
    if factor < 0.7:  # keep thin rulings when a large scan shrinks
        grey = cv2.blur(grey, (round(1 / factor),) * 2)
    flat = cv2.warpPerspective(
        grey, matrix, (wide, high), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
    )
    # Averaged along the ruling, grain disappears and a dotted line becomes a whole one.
    hat = cv2.morphologyEx(cv2.blur(flat, (31, 1)), cv2.MORPH_BLACKHAT, np.ones((9, 1), np.uint8))
    spots = np.linspace(0, wide, STRIPS + 1).astype(int)
    line = np.minimum(_means(np.minimum(hat, 40), spots), 25)
    ink = cv2.adaptiveThreshold(
        cv2.GaussianBlur(flat, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV,
        41, 14,
    )  # fmt: skip
    level = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, 41), np.uint8))
    upright = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((41, 1), np.uint8))
    marks = cv2.max(cv2.dilate(level, np.ones((3, 1), np.uint8)),
                    cv2.dilate(upright, np.ones((1, 3), np.uint8)))  # fmt: skip
    text = cv2.subtract(ink, marks)
    middle = [((p.top[0] + p.bottom[0]) / 2, (p.top[1] + p.bottom[1]) / 2)
              for p in table.boundaries]  # fmt: skip
    sides = np.unique(np.clip(np.rint([u for u, _ in frame.apply(middle)]), 0, wide).astype(int))
    if len(sides) < 2:
        sides = np.array([0, wide])
    written = _means(text, sides) / 255
    centres = (spots[1:] + spots[:-1]) / 2 - wide / 2
    bends = [np.square(_level(line, centres, v).mean(0)).sum() for v in LEANS]
    lean = float(LEANS[int(np.argmax(bends))])
    written = _level(written, (sides[1:] + sides[:-1]) / 2 - wide / 2, lean)
    ruled = _level(line, centres, lean).mean(0)
    ruled = ruled / max(4.0, float(np.percentile(ruled, 98)))
    covered = written.mean(0)
    return RowEvidence(
        frame, (wide, high), lean, np.minimum(ruled, 1.5).astype(np.float32),
        covered.astype(np.float32), (written > 0.02).mean(0).astype(np.float32),
        written[:2].mean(0).astype(np.float32), _pitch(ruled, covered),
    )  # fmt: skip


def _smooth(profile: np.ndarray, width: float) -> np.ndarray:
    size = max(1, round(width)) | 1
    return cv2.blur(profile.astype(np.float32)[:, None], (1, size))[:, 0]


@dataclass(frozen=True)
class RowParams:
    kind: str  # R0, R1, R2 or R3
    price: float = 0.3  # worth a line must exceed; for R0 the strength of a ruling
    spacing: float = 1.0  # cost of a row far from the usual height
    writing: float = 1.0  # R2: cost of writing at the line
    shift: float = 0.0  # row lines lie this share of a row below the ruling: writing hangs down


def features(e: RowEvidence) -> np.ndarray:
    """What lies around every height, at distances counted in row heights."""
    at = np.arange(e.height)[:, None] + AROUND[None] * e.pitch
    low, blank = _smooth(e.line, 3), _smooth(e.ink, e.pitch / 8)
    usual = float(np.percentile(blank, 90)) + 1e-3
    first = _smooth(e.start, e.pitch / 8)
    parts = [low[None], blank[None] / usual, _smooth(e.spread, 3)[None],
             first[None] / (float(np.percentile(first, 90)) + 1e-3)]  # fmt: skip
    grid = np.arange(e.height)
    seen = [np.interp(at, grid, p[0], left=0, right=0) for p in parts]
    place = grid / e.height
    edge = e.height * SPARE / (1 + 2 * SPARE)  # the table ends this far from both ends
    more = np.stack([
        place, (grid - edge) / e.pitch, (e.height - edge - grid) / e.pitch,
        np.full(e.height, e.pitch / e.height), np.full(e.height, float(e.spread.mean())),
        np.cumsum(blank) / max(1e-6, float(blank.sum())),
        _smooth(e.ink, 3 * e.pitch) / usual, _smooth(e.line, 3 * e.pitch),
        np.full(e.height, float(e.line.std())),
    ], axis=1)  # fmt: skip
    return np.concatenate([*seen, more], axis=1).astype(np.float32)


def worth(e: RowEvidence, params: RowParams, model: Any = None) -> np.ndarray:  # noqa: ANN401
    """How good a row line would be at every height."""
    if params.kind == "R3":
        p = np.clip(model.predict_proba(features(e))[:, 1], 1e-4, 1 - 1e-4)
        return np.log(p / (1 - p)) / 4 + 0.5
    value = _smooth(e.line, 3)
    value = np.interp(np.arange(e.height) - params.shift * e.pitch, np.arange(e.height), value)
    if params.kind == "R2":
        blank = _smooth(e.ink, e.pitch / 6)
        value = value - params.writing * blank / (float(np.percentile(blank, 90)) + 1e-3)
    return value


def _tops(value: np.ndarray, gap: int) -> np.ndarray:
    """Local maxima within `gap` pixels to each side."""
    size = 2 * gap + 1
    value = value.astype(np.float32)  # as OpenCV has it, or equal values would differ
    highest = cv2.dilate(value[:, None], np.ones((size, 1), np.uint8))[:, 0]
    found = np.flatnonzero(value >= highest)
    return found[np.insert(np.diff(found) > 1, 0, True)]


def chain(value: np.ndarray, pitch: float, price: float, spacing: float,
          first: np.ndarray | None = None, last: np.ndarray | None = None,
          ) -> np.ndarray:  # fmt: skip
    """Heights with the largest sum of worth, less a price per line and for odd rows.

    `first` and `last` add worth to the height where the chain begins and ends.
    """
    at = _tops(value, max(1, round(pitch / 10)))
    gain = value[at] - price
    begin = np.zeros(len(at)) if first is None else first[at]
    best, back = gain + begin, np.full(len(at), -1)
    for i in range(1, len(at)):
        tall = (at[i] - at[:i]) / pitch
        cost = np.minimum(np.abs(np.log(np.maximum(tall, 1e-3))) * spacing, 1.5 * spacing)
        cost[tall < 0.4] = np.inf
        score = best[:i] - cost
        j = int(score.argmax())
        if score[j] > begin[i]:
            best[i], back[i] = gain[i] + score[j], j
    path = [int((best if last is None else best + last[at]).argmax())]
    while back[path[-1]] >= 0:
        path.append(int(back[path[-1]]))
    return at[path[::-1]]


def find_rows(e: RowEvidence, params: RowParams, value: np.ndarray) -> np.ndarray:
    """Heights of the row lines in the working raster."""
    if params.kind == "R0":
        at = _tops(value, max(1, round(0.4 * e.pitch)))
        return at[value[at] > params.price]
    return chain(value, e.pitch, params.price, params.spacing)


def grid(table: Table, e: RowEvidence, heights: Sequence[float] | np.ndarray,
         value: np.ndarray | None = None) -> Grid:  # fmt: skip
    """The table with its row lines. Without two lines it is one row between top and bottom."""
    if len(heights) < 2:
        a, b, c, d = table.outline
        return Grid(table, (RowLine(a, b), RowLine(d, c)), (0.0, 0.0))
    sure = () if value is None else tuple(
        float(1 / (1 + np.exp(-4 * (value[int(y)] - 0.5)))) for y in heights)  # fmt: skip
    return Grid(table, tuple(e.to_image(float(y) + 0.5) for y in heights), sure)
