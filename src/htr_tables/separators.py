"""Column lines as something to segment: page arrays, targets, and lines read from a heat map.

Pages are brought to one size, WIDE x TALL. A line is almost upright, so pixels are kept sideways
and saved downwards. A thin line fades when many pixels become one; the second channel therefore
keeps the darkest pixel sideways. Needs no deep-learning library.
"""

import itertools
import math
from collections.abc import Sequence

import cv2
import numpy as np

from htr_tables.contracts import Boundary, GroundTruth, Table
from htr_tables.fusion import Graph, M4Params, best_path, draw, middle_of
from htr_tables.geometry import from_quad
from htr_tables.layouts import Layout
from htr_tables.metrics import PRIMARY, match, positions
from htr_tables.rulings import BANDS, WIDTH, Evidence, band_centres, pick_lines, refine, score_lines

WIDE, TALL = 1024, 640
CHANNELS = 3  # of a page: mean, darkest sideways, paper removed
LINE, LEFT, RIGHT = 0, 1, 2  # of a heat map: any column line, left side, right side of a table
# Pretrained weights that the owner approved, by hash.
WEIGHTS = {  # timm/resnet18.a1_in1k at revision 491b427b, Apache-2.0
    "resnet18.a1_in1k.safetensors": (
        "80c49dee3da4822c009c5a7fe591e9223c5a2cfcf95a4067ca4dfb5a7b89c612"
    )
}
VERSION = "1"  # of `page_array` and `line_rows`; part of the names of stored pages


def page_array(image: np.ndarray) -> np.ndarray:
    """Grey page of any size to channels x TALL x WIDE, 8 bits."""
    if image.ndim != 2 or min(image.shape) < 16:
        raise ValueError("expected a grey image of at least 16 x 16 pixels")
    many = max(1, math.ceil(image.shape[1] / WIDE))
    way = cv2.INTER_AREA if image.shape[1] > WIDE else cv2.INTER_LINEAR
    mean = cv2.resize(image, (WIDE, TALL), interpolation=way)
    dark = cv2.resize(cv2.erode(image, np.ones((1, many), np.uint8)), (WIDE, TALL),
                      interpolation=way)  # fmt: skip
    paper = cv2.GaussianBlur(cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((15, 25), np.uint8)),
                             (0, 0), 12)  # fmt: skip
    return np.stack([mean, dark, cv2.divide(dark, paper, scale=255)])


def line_rows(truth: GroundTruth) -> np.ndarray:
    """One row per line: x at the top, y, x at the bottom, y, all as shares of the page; role."""
    w, h, rows = truth.width, truth.height, []
    for table in truth.tables:
        lines = table.boundaries
        for k, b in enumerate(lines):
            role = LEFT if k == 0 else RIGHT if k == len(lines) - 1 else LINE
            rows.append((b.top[0] / w, b.top[1] / h, b.bottom[0] / w, b.bottom[1] / h, role))
    return np.array(rows, np.float32).reshape(-1, 5)


def bands_of(heat: np.ndarray) -> np.ndarray:
    """One heat map, 0 to 1, as the array that M4 reads rulings from: BANDS x WIDTH."""
    wide = cv2.resize(heat.astype(np.float32), (WIDTH, heat.shape[0]))
    edges = np.linspace(0, heat.shape[0], BANDS + 1).astype(int)
    return np.stack([wide[a:b].mean(0) for a, b in itertools.pairwise(edges)])


def upright_lines(heat: np.ndarray, size: tuple[int, int], least: float = 0.2) -> list[tuple]:
    """Lines in one heat map: place and slope in working pixels, and share of the height covered.

    The height is where the page has any lines, since they do not reach the edges of the paper.
    """
    band = bands_of(heat)
    height = round(size[1] * WIDTH / size[0])
    empty = np.zeros_like(band)
    seen = Evidence(size, height, band, empty, empty, empty)
    strong = np.sort(band, axis=1)[:, -3:].mean(1)
    used = max(1, int((strong > 0.3).sum()))
    low = least * used / BANDS
    # One line also gives weaker peaks beside it, at other slopes. Strongest first, each line takes
    # its pixels away, and a later one must stand on what is left.
    picked = pick_lines(score_lines(seen), low, 3)
    left, down = np.pad(band, ((0, 0), (4, 4))), band_centres(seen) - height / 2
    rows, near = np.arange(BANDS)[:, None], np.arange(9)[None]
    found = []
    for line in sorted(picked, key=lambda v: -float(v.support.sum())):
        better = refine(line, seen)
        at = np.rint(better.position - 0.5 + better.slope * down).astype(int)
        path = np.clip(at, 0, WIDTH - 1)[:, None] + near
        support = float(left[rows, path[:, 3:6]].max(1).sum()) / used
        if support >= least:
            left[rows, path] = 0
            found.append((better.position, better.slope, min(1.0, support)))
    return sorted(found)


def found_lines(
    heat: np.ndarray, truth_rows: np.ndarray, size: tuple[int, int], least: Sequence[float]
) -> np.ndarray:
    """Hits, lines found and true lines at each threshold; within 1% of the page width.

    A quick measure for early stopping. Tables are not formed, so it is not boundary F1.
    """
    lines, real = upright_lines(heat, size, min(least)), np.unique(truth_rows[:, :4], axis=0)
    height = size[1] * WIDTH / size[0]
    if not len(real):
        return np.array([[0, sum(v[2] >= t for v in lines), 0] for t in least])
    top, bottom = float(np.median(real[:, 1])), float(np.median(real[:, 3]))
    true = []
    for x0, y0, x1, y1 in sorted(real.tolist()):
        slope = (x1 - x0) / max(1e-6, y1 - y0)
        true.append((x0 + slope * (top - y0), x0 + slope * (bottom - y0)))
    result = []
    for t in least:
        there = sorted(
            tuple((p + s * (y - 0.5) * height) / WIDTH for y in (top, bottom))
            for p, s, v in lines
            if v >= t
        )
        result.append((len(match(sorted(true), there, 0.01)), len(there), len(true)))
    return np.array(result)


# --- a page from the network alone ---------------------------------------------------------------


def _shift(layout: Layout) -> float:
    """From half the page height, where rulings are placed, to the middle of the table."""
    return (middle_of(layout) - layout.size[1] / 2) * WIDTH / layout.size[0]


def side_shares(heats: np.ndarray, x: np.ndarray, layout: Layout) -> np.ndarray:
    """How far the network says that a table begins or ends at each candidate: a voter's roles."""
    roles = np.zeros((len(x), 3))
    for role, k in ((LEFT, 0), (RIGHT, 2)):  # the places of the sides in a graph of M4
        for p, s, v in upright_lines(heats[role], layout.size):
            at = (p + s * _shift(layout)) / WIDTH
            if len(x):
                near = int(np.abs(x - at).argmin())
                if abs(x[near] - at) < 0.008:
                    roles[near, k] = max(roles[near, k], v)
    roles[:, 1] = np.maximum(0, 1 - roles[:, 0] - roles[:, 2])
    return roles


def free_gaps(n: int) -> tuple[tuple[int, int], ...]:
    """A table may end at any candidate and the next begin there or at one of the next three."""
    return tuple((a, b) for a in range(n) for b in range(a, min(n, a + 4)))


def heat_graph(heats: np.ndarray, layout: Layout) -> Graph:
    """Candidates from the heat maps only. Voter 0 is the network: its roles are shares."""
    lines = sorted(
        ((p + s * _shift(layout)) / WIDTH, s, v)
        for p, s, v in upright_lines(heats[LINE], layout.size)
    )
    x, slope, line = np.array(lines, float).reshape(-1, 3).T
    return Graph(x, slope, line, line, np.ones(len(x), bool), side_shares(heats, x, layout)[None],
                 ((),), (free_gaps(len(x)),), 0.0, {"M3": ()}, line)  # fmt: skip


def heat_tables(heats: np.ndarray, layout: Layout, price: float, sides: float) -> list[Table]:
    """Tables from the network alone: no reference, no filter, any number of tables."""
    graph = heat_graph(heats, layout)
    if len(graph.x) < 2:
        return []
    params = M4Params(voters=0, neighbours=sides, low=2.0, high=3.0, price=price, learned=4.0,
                      count="free")  # fmt: skip
    path, total = best_path(graph, params)
    return place(path, graph, heats, layout) if total > 0 else []


def place(path: Sequence, graph: Graph, heats: np.ndarray, layout: Layout) -> list[Table]:
    """Chosen candidates as tables, as high as the network marks their lines."""
    base = []
    for table in path:
        top, bottom = _reach(heats[LINE], graph, layout, table)
        a, b = (graph.x[k] * layout.size[0] for k in (table[0], table[-1]))
        base.append(Table(((a, top), (b, top), (b, bottom), (a, bottom)), ()))
    return draw(path, graph, layout, base) if base else []


def _reach(heat: np.ndarray, graph: Graph, layout: Layout, table: Sequence[int]) -> tuple:
    """Where the lines of a table begin and end: medians, in pixels of the page."""
    tall, wide = heat.shape
    y = (np.arange(tall) + 0.5) / tall * layout.size[1]
    ends = []
    for k in table:
        x = graph.x[k] * layout.size[0] + graph.slope[k] * (y - middle_of(layout))
        at = np.clip(np.rint(x / layout.size[0] * wide - 0.5).astype(int), 1, wide - 2)
        rows = np.arange(tall)
        on = np.flatnonzero(np.max([heat[rows, at + d] for d in (-1, 0, 1)], axis=0) > 0.4)
        if len(on) > tall // 20:
            ends.append((y[on[0]], y[on[-1]]))
    if not ends:
        return layout.top * layout.size[1], layout.bottom * layout.size[1]
    top, bottom = np.median(ends, axis=0)
    return (float(top), float(bottom)) if bottom - top > 0.05 * layout.size[1] else (
        layout.top * layout.size[1], layout.bottom * layout.size[1])  # fmt: skip


# --- labels --------------------------------------------------------------------------------------


def distances(truth: GroundTruth, graph: Graph, layout: Layout) -> list[np.ndarray]:
    """For each true table: from its lines (rows) to the candidates, as in the metric."""
    middle, width = middle_of(layout), layout.size[0]
    result = []
    for table in truth.tables:
        frame = from_quad(table.outline, uses_reference=True)
        top, bottom = table.outline[0][1], table.outline[3][1]
        lines = [
            Boundary(
                (x * width + s * (top - middle), top), (x * width + s * (bottom - middle), bottom)
            )
            for x, s in zip(graph.x.tolist(), graph.slope.tolist(), strict=True)
        ]
        a = np.array(positions(table.boundaries, frame))
        b = np.array(positions(lines, frame)).reshape(-1, 2)
        result.append(np.abs(a[:, None] - b[None]).max(2))
    return result


def partners(far: np.ndarray, pool: np.ndarray) -> list[int]:
    """Nearest candidate of the pool for each true line, or -1 beyond 2% of the table width."""
    away = np.where(pool, far, np.inf)
    return [int(row.argmin()) if len(row) and row.min() <= PRIMARY else -1 for row in away]


def partners_of(truth: GroundTruth, graph: Graph, layout: Layout) -> np.ndarray:
    """Labels for training: is a candidate the nearest one to a true line?"""
    everything = np.ones(len(graph.x), bool)
    near = [k for f in distances(truth, graph, layout) for k in partners(f, everything)]
    return np.isin(np.arange(len(graph.x)), near)
