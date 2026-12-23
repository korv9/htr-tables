"""Place each chosen line again, from its own neighbourhood in the map of lines.

M6b already reads its lines from 32 horizontal bands, at 1,200 pixels sideways, and fits a straight
line through the centre of each band (`separators.upright_lines`, `rulings.refine`). This module
asks whether a second look helps: at the map's own 1,024 pixels, only between the ends of the line,
with more or fewer bands, and with a path that may bend before a straight line is laid through it.

A line in the output is always straight, because the annotation has straight lines only. How far the
path bends is reported, so that curved lines can be found.
"""

from dataclasses import dataclass, replace

import numpy as np

from htr_tables.fusion import Graph, middle_of
from htr_tables.layouts import Layout

COUNTS = (8, 16, 32, 64)


@dataclass(frozen=True)
class BandParams:
    bands: int = 32
    way: str = "path"  # path: dynamic programming; centre: weighted mean in every band
    reach: int = 6  # map pixels to each side; 2% of a table is 9 to 10
    stiff: float = 0.15  # price per pixel that the path moves from one band to the next
    floor: float = 0.2  # of the map; weaker marks are not evidence
    least: float = 0.5  # share of the bands with evidence, or the line stays where it was
    furthest: float = 6.0  # map pixels that a line may move at either end


def _profile(heat: np.ndarray, centre: np.ndarray, rows: np.ndarray, p: BandParams) -> tuple:
    """Mark per band and sideways step, and the exact distance of every pixel from the line."""
    steps = np.arange(-p.reach, p.reach + 1)
    at = np.rint(centre).astype(int)[:, None] + steps
    seen = heat[rows[:, None], at.clip(0, heat.shape[1] - 1)] * ((at >= 0) & (at < heat.shape[1]))
    seen = np.where(seen > p.floor, seen, 0.0)
    away = at - centre[:, None]
    parts = np.array_split(np.arange(len(rows)), min(p.bands, len(rows)))
    mass = np.stack([seen[k].sum(0) for k in parts])
    where = np.stack([(seen[k] * away[k]).sum(0) for k in parts])
    y = np.array([rows[k].mean() for k in parts])
    size = np.array([len(k) for k in parts])
    return mass, where, y, size


def _smooth_path(score: np.ndarray, stiff: float) -> np.ndarray:
    """Best step per band; moving costs `stiff` per pixel. Bands without evidence follow."""
    n, wide = score.shape
    move = stiff * np.abs(np.arange(wide)[:, None] - np.arange(wide)[None])
    best, back = score[0], np.zeros((n, wide), int)
    for b in range(1, n):
        come = best[:, None] - move
        back[b] = come.argmax(0)
        best = come.max(0) + score[b]
    path = [int(best.argmax())]
    for b in range(n - 1, 0, -1):
        path.append(int(back[b, path[-1]]))
    return np.array(path[::-1])


def _robust_line(y: np.ndarray, x: np.ndarray, weight: np.ndarray) -> tuple[float, float]:
    """x = a + b * y. Points far from the line lose weight (Huber), three rounds."""
    w = weight.copy()
    a = b = 0.0
    for _ in range(4):
        b, a = np.polyfit(y, x, 1, w=np.sqrt(w))
        off = np.abs(x - a - b * y)
        limit = max(0.5, 1.5 * float(np.median(off)))
        w = weight * np.minimum(1, limit / np.maximum(off, 1e-9))
    return float(a), float(b)


def refined(
    heat: np.ndarray, x: float, slope: float, ends: np.ndarray, layout: Layout, p: BandParams
) -> tuple[float, float, float] | None:
    """New place and slope, as in a `Graph`, and how far the path bends in map pixels.

    None when there is too little evidence or the line would move too far: keep the old one.
    """
    tall, wide = heat.shape
    width, height = layout.size
    top, bottom = ends if not np.isnan(ends[0]) else (layout.top * height, layout.bottom * height)
    rows = np.arange(max(0, int(top / height * tall)), min(tall, int(bottom / height * tall) + 1))
    if len(rows) < 20:
        return None
    down = (rows + 0.5) / tall * height - middle_of(layout)
    centre = (x * width + slope * down) / width * wide - 0.5
    mass, where, y, size = _profile(heat, centre, rows, p)
    if p.way == "path":
        path = _smooth_path(mass / size[:, None], p.stiff)
        near = np.abs(np.arange(mass.shape[1])[None] - path[:, None]) <= 2
        mass, where = mass * near, where * near
    total = mass.sum(1)
    use = total > 0.1 * size
    if use.mean() < p.least or use.sum() < 3:
        return None
    off = where.sum(1)[use] / total[use]
    a, b = _robust_line(y[use], off, total[use])
    if max(abs(a + b * rows[0]), abs(a + b * rows[-1])) > p.furthest:
        return None
    bend = float(np.sqrt(np.mean((off - a - b * y[use]) ** 2)))
    # `off` is a distance from the old line, so its fit is added to that line.
    per_row = b * tall / height * width / wide  # page pixels sideways per page pixel downwards
    row = middle_of(layout) / height * tall - 0.5
    return x + (a + b * row) / wide, slope + per_row, bend


def refine_all(heat: np.ndarray, graph: Graph, ends: np.ndarray, layout: Layout, p: BandParams
               ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:  # fmt: skip
    """Place, slope and bend of every candidate; bend is nan where the old line was kept."""
    x, slope, bend = graph.x.copy(), graph.slope.copy(), np.full(len(graph.x), np.nan)
    for k in range(len(x)):
        new = refined(heat, float(x[k]), float(slope[k]), ends[k], layout, p)
        if new is not None:
            x[k], slope[k], bend[k] = new
    return x, slope, bend


def moved(graph: Graph, x: np.ndarray, slope: np.ndarray) -> Graph:
    """The same candidates at new places. Their order and values stay."""
    return replace(graph, x=x, slope=slope)
