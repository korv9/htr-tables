"""R4: row lines as something to segment, one table at a time. Needs no deep-learning library.

The table is straightened, with the margin that R3 uses, and turned so that its row lines stand
upright. The network, the targets and the page array of M6b can then be used as they are, and the
longer side of the input, WIDE pixels, runs down the rows. The table is not mirrored: writing
stands on a ruling and hangs below it, and the annotated line follows the writing.

The three maps are: any row line, the first line of the divided part, its last line. Where the
annotators left a part undivided the target is silent.

Coordinates: `u` across the table, 0 to TALL; `v` down the rows, 0 to WIDE.
"""

import itertools
from collections.abc import Sequence
from dataclasses import dataclass

import cv2
import numpy as np

from htr_tables.cell_truth import FEW, row_count, row_lines, unused
from htr_tables.cells import Grid, RowLine
from htr_tables.contracts import Table
from htr_tables.geometry import Quad, Transform, from_quad
from htr_tables.rows import _pitch, _tops, _wider, chain
from htr_tables.separators import LEFT, LINE, RIGHT, TALL, WIDE, page_array

ROWS_VERSION = "1"  # of `table_array` and `row_targets`; part of the names of stored tables
AFTER, BEFORE = 3, 4  # roles: nothing is known after, or before, this line
STRIPS = 16
DROPS = np.arange(-36, 37, 2)  # fall of a line from side to side, in map pixels
STEADY = 0.005  # cost per pixel of falling otherwise than the table as a whole
LEEWAY = 12  # pixels; with more, a line could begin in one row and end in the next


def frame_of(outline: Quad) -> Transform:
    """Image to `u`, `v`."""
    return from_quad(_wider(Table(outline, ())), uses_reference=False, size=(TALL, WIDE))


def table_array(grey: np.ndarray, outline: Quad) -> np.ndarray:
    """One table as channels x TALL (u) x WIDE (v), 8 bits."""
    a, b, c, d = (np.array(p) for p in _wider(Table(outline, ())))
    wide = max(32, round(float(np.linalg.norm(b - a) + np.linalg.norm(c - d)) / 2))
    high = max(32, round(float(np.linalg.norm(d - a) + np.linalg.norm(c - b)) / 2))
    corners = np.array([a, b, c, d], np.float32) - 0.5
    goal = np.array([(0, 0), (wide, 0), (wide, high), (0, high)], np.float32) - 0.5
    matrix = cv2.getPerspectiveTransform(corners, goal)
    flat = cv2.warpPerspective(grey, matrix, (wide, high), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)  # fmt: skip
    return page_array(np.ascontiguousarray(flat.T))


def row_targets(table: Table, frame: Transform) -> np.ndarray:
    """As `separators.line_rows`: shares of the map (v, u) at both sides of the table, and role."""
    count, rest, result = row_count(table), unused(table), []
    if count < FEW:
        return np.zeros((0, 5), np.float32)
    first, last = int(0 in rest), count - int(count - 1 in rest)
    for k, line in enumerate(row_lines(table)):
        if not first <= k <= last:
            continue
        (u0, v0), (u1, v1) = frame.apply([line.left, line.right])
        fall = (v1 - v0) / (u1 - u0)
        ends = ((v0 - fall * u0) / WIDE, 0.0, (v0 + fall * (TALL - u0)) / WIDE, 1.0)
        result.append((*ends, LEFT if k == first else RIGHT if k == last else LINE))
        if k == first and first:
            result.append((*ends, BEFORE))
        if k == last and last < count:
            result.append((*ends, AFTER))
    return np.array(result, np.float32)


# --- from maps to rows ---------------------------------------------------------------------------


@dataclass(frozen=True)
class RowParams4:
    price: float = 0.3  # what the support of a line must exceed
    spacing: float = 0.15  # cost of a row far from the usual height
    ends: float = 0.5  # worth of the maps of the first and the last line


@dataclass(frozen=True)
class RowMap:
    """Support for a row line at every height, and how such a line would fall."""

    line: np.ndarray
    drop: np.ndarray  # from side to side, map pixels
    first: np.ndarray
    last: np.ndarray
    pitch: float


def read_map(heats: np.ndarray) -> RowMap:
    """`heats`: 3 x TALL x WIDE, 8 bits or 0 to 1."""
    scale = 255.0 if heats.dtype == np.uint8 else 1.0
    edges = np.linspace(0, heats.shape[1], STRIPS + 1).astype(int)
    band = np.stack([heats[:, a:b].mean(1) for a, b in itertools.pairwise(edges)], 1) / scale
    centre = (edges[1:] + edges[:-1]) / 2 / heats.shape[1] - 0.5
    v = np.arange(heats.shape[2])
    shift = np.rint(DROPS[:, None] * centre[None]).astype(int)  # drop, strip
    at = np.clip(v[None, None] + shift[..., None], 0, len(v) - 1)
    strip = np.arange(STRIPS)[None, :, None]
    support = band[LINE][strip, at].mean(1)  # drop, height
    usual = DROPS[int(np.square(support).sum(1).argmax())]
    away = np.abs(DROPS - usual)
    best = np.where(away <= LEEWAY, STEADY * away, np.inf)[:, None]
    best = (support - best).argmax(0)
    line = support[best, v]
    first, last = (cv2.blur(band[k][strip[0], at[best, strip[0], v]].mean(0)[:, None],
                            (1, 5))[:, 0] for k in (LEFT, RIGHT))  # fmt: skip
    level = support[int(np.abs(DROPS - usual).argmin())]
    strong = _tops(level, 4)
    strong = strong[level[strong] > 0.4]
    pitch = float(np.median(np.diff(strong))) if len(strong) > 3 else _pitch(line, line)
    return RowMap(line, DROPS[best].astype(float), first, last, pitch)


def rows_of(m: RowMap, params: RowParams4) -> np.ndarray:
    return chain(m.line, m.pitch, params.price, params.spacing,
                 params.ends * m.first, params.ends * m.last)  # fmt: skip


def spans(heights: np.ndarray) -> np.ndarray:
    return np.stack([heights[:-1], heights[1:]], 1) if len(heights) > 1 else np.zeros((0, 2))


def map_grid(table: Table, m: RowMap, heights: Sequence[int] | np.ndarray) -> Grid:
    """The table with the rows found, back on the page."""
    if len(heights) < 2:
        a, b, c, d = table.outline
        return Grid(table, (RowLine(a, b), RowLine(d, c)), (0.0, 0.0))
    back, lines = frame_of(table.outline).inverse(), []
    for v in heights:
        fall = m.drop[int(v)] / 2
        left, right = back.apply([(0.0, v + 0.5 - fall), (float(TALL), v + 0.5 + fall)])
        lines.append(RowLine(left, right))
    sure = tuple(float(np.clip(m.line[int(v)], 0, 1)) for v in heights)
    return Grid(table, tuple(lines), sure)


def quick_f1(heats: np.ndarray, targets: Sequence[np.ndarray], level: float = 0.75) -> float:
    """Row F1 inside the frame, at the middle of the table. For early stopping only."""
    from htr_tables.cell_metrics import match_spans

    hits = both = 0
    for heat, rows in zip(heats, targets, strict=True):
        middle = np.sort((rows[:, 0] + rows[:, 2])[rows[:, 4] < AFTER]) / 2 * WIDE
        found = rows_of(read_map(heat), RowParams4()) + 0.5
        low, high = (middle[0], middle[-1]) if len(middle) else (0, 0)
        if (rows[:, 4] == BEFORE).any():
            found = found[found > low - 6]
        if (rows[:, 4] == AFTER).any():
            found = found[found < high + 6]
        real, ours = spans(middle), spans(found)
        hits += sum(v >= level for _, _, v in match_spans(real, ours))
        both += len(real) + len(ours)
    return 2 * hits / max(1, both)
