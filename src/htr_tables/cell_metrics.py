"""Scoring of cells, rows and columns against annotated cells. Definitions: docs/cell-evaluation.md.

Works on arrays of corners, page by page. A true cell can be *ignored*: the annotators mark the
unused part of a table as one tall row, and nothing can be said about rows there.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import cv2
import numpy as np

from htr_tables.cells import ExtractedCell
from htr_tables.contracts import Table
from htr_tables.geometry import Quad, intersection
from htr_tables.metrics import pair_tables

LEVELS = (0.5, 0.75, 0.9)
FOREIGN = 0.25  # share of a crop from other cells that counts as contaminated
SLIVER = 300.0  # square pixels
REST = 3.0  # an outer row this many times taller than the median is unused space


@dataclass(frozen=True)
class Cells:
    """Cells of one page: corners (n x 4 x 2) and place (n x 3: table, row, column)."""

    shape: np.ndarray
    place: np.ndarray
    ignored: np.ndarray  # n booleans; only for annotated cells

    @classmethod
    def from_cells(cls, cells: Sequence[ExtractedCell]) -> "Cells":
        """Convert page cells without excluding any reference positions."""
        shape = np.array([c.polygon for c in cells], float).reshape(-1, 4, 2)
        place = np.array([(c.table, c.row, c.col) for c in cells], int).reshape(-1, 3)
        return cls(shape, place, np.zeros(len(cells), bool))

    def __len__(self) -> int:
        return len(self.shape)


def area(shape: np.ndarray) -> np.ndarray:
    x, y = shape[..., 0], shape[..., 1]
    return np.abs((x * np.roll(y, -1, -1) - np.roll(x, -1, -1) * y).sum(-1)) / 2


def _quad(shape: np.ndarray) -> Quad:
    a, b, c, d = ((float(x), float(y)) for x, y in shape)
    return a, b, c, d


def overlaps(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Pairs (i, j) of convex cells that share area, and the area."""
    if not len(a) or not len(b):
        none = np.zeros(0, int)
        return none, none, np.zeros(0)
    low_a, high_a, low_b, high_b = a.min(1), a.max(1), b.min(1), b.max(1)
    near = (low_a[:, None] < high_b[None]) & (low_b[None] < high_a[:, None])
    i, j = np.nonzero(near.all(2))
    fa, fb = a.astype(np.float32), b.astype(np.float32)
    shared = np.array(
        [cv2.intersectConvexConvex(fa[p], fb[q])[0] for p, q in zip(i, j, strict=True)], float
    )
    # OpenCV can fail on slivers, with more than the whole cell. Those are few: do them exactly.
    for k in np.flatnonzero(np.minimum(area(a)[i], area(b)[j]) < SLIVER):
        shared[k] = intersection(_quad(a[i[k]]), _quad(b[j[k]]))
    kept = shared > 0
    return i[kept], j[kept], shared[kept]


@dataclass(frozen=True)
class CellMatch:
    """Per true cell and per found cell of one page. -1 and 0 mean without a partner."""

    partner: np.ndarray  # of each true cell among the found ones
    iou: np.ndarray  # with the partner
    cover: np.ndarray  # share of the true cell that lies in the partner
    foreign: np.ndarray  # share of the partner that lies in other true cells
    column: np.ndarray  # the partner has the right table and column number
    row: np.ndarray  # the right table and row number
    together: np.ndarray  # the partner's row holds mostly this true row, so persons do not mix
    counted: np.ndarray  # true cells that are not ignored
    asked: np.ndarray  # found cells that do not lie mainly in ignored cells
    found_iou: np.ndarray  # of each found cell with its partner

    @property
    def placed(self) -> np.ndarray:
        return self.column & self.row


def match_cells(truth: Cells, found: Cells) -> CellMatch:
    """One-to-one, largest IoU first, over all tables of the page at once."""
    n, m = len(truth), len(found)
    i, j, shared = overlaps(truth.shape, found.shape)
    size_t, size_f = area(truth.shape), area(found.shape)
    iou = shared / (size_t[i] + size_f[j] - shared)
    partner, back = np.full(n, -1), np.full(m, -1)
    best, best_f, cover = np.zeros(n), np.zeros(m), np.zeros(n)
    inside = np.bincount(j, weights=shared, minlength=m) if m else np.zeros(0)
    own = np.zeros(n)
    for k in np.argsort(-iou, kind="stable"):
        p, q = i[k], j[k]
        if partner[p] < 0 and back[q] < 0:
            partner[p], back[q] = q, p
            best[p] = best_f[q] = iou[k]
            cover[p], own[p] = shared[k] / size_t[p], shared[k]
    has = partner >= 0
    foreign = np.zeros(n)
    foreign[has] = (inside[partner[has]] - own[has]) / size_f[partner[has]]
    column, row, together = (np.zeros(n, bool) for _ in range(3))
    place = found.place[partner[has]]
    same = place == truth.place[has]
    column[has], row[has] = same[:, 0] & same[:, 2], same[:, 0] & same[:, 1]
    # Which true row does each found row hold most cells of?
    if has.any():
        here = truth.place[has][:, 0] * 1000 + truth.place[has][:, 1]
        there = place[:, 0] * 1000 + place[:, 1]
        most = {}
        for r in np.unique(there):
            rows, count = np.unique(here[there == r], return_counts=True)
            most[r] = rows[count.argmax()]
        together[has] = np.array([most[r] for r in there]) == here
    skipped = np.zeros(m)
    if m:
        quiet = truth.ignored[i]
        skipped = np.bincount(j[quiet], weights=shared[quiet], minlength=m) / size_f
    asked = skipped < 0.5
    paired_up = back >= 0
    asked[paired_up] &= ~truth.ignored[back[paired_up]]
    return CellMatch(partner, best, cover, foreign, column, row, together, ~truth.ignored,
                     asked, best_f)  # fmt: skip


def match_spans(truth: np.ndarray, found: np.ndarray) -> list[tuple[int, int, float]]:
    """Pairs of intervals (start, end), one to one, largest overlap first: (i, j, IoU)."""
    if not len(truth) or not len(found):
        return []
    low = np.maximum(truth[:, None, 0], found[None, :, 0])
    high = np.minimum(truth[:, None, 1], found[None, :, 1])
    shared = np.clip(high - low, 0, None)
    long_t, long_f = np.ptp(truth, 1)[:, None], np.ptp(found, 1)[None]
    iou = shared / (long_t + long_f - shared)
    pairs, rows, columns = [], set(), set()
    for k in np.argsort(-iou, axis=None, kind="stable"):
        i, j = divmod(int(k), len(found))
        if iou[i, j] <= 0:
            break
        if i not in rows and j not in columns:
            pairs.append((i, j, float(iou[i, j])))
            rows.add(i)
            columns.add(j)
    return pairs


def _align(worth: np.ndarray) -> np.ndarray:
    """Best sum along a path that never goes back, for many matrices at once (... x n x m)."""
    n, m = worth.shape[-2:]
    best = np.zeros((*worth.shape[:-2], n + 1, m + 1))
    for i in range(n):
        for j in range(m):
            step = best[..., i, j] + worth[..., i, j]
            best[..., i + 1, j + 1] = np.maximum(
                step, np.maximum(best[..., i, j + 1], best[..., i + 1, j])
            )
    return best


def _chosen(worth: np.ndarray) -> tuple[list[int], list[int]]:
    best = _align(worth)
    i, j = worth.shape
    first, second = [], []
    while i and j:
        if best[i, j] == best[i - 1, j]:
            i -= 1
        elif best[i, j] == best[i, j - 1]:
            j -= 1
        else:
            i, j = i - 1, j - 1
            first.append(i)
            second.append(j)
    return first[::-1], second[::-1]


def grits(iou: np.ndarray) -> float:
    """Summed IoU over the most similar substructures of two grids, GriTS for cell location.

    `iou` is rows x columns of the truth x rows x columns found. This is the factored search of
    Smock et al. (2023), and its value the lower bound: the sum over rows and columns that were
    really chosen. GriTS is twice this, divided by the number of cells in both.
    """
    rows = _align(iou.transpose(0, 2, 1, 3))[..., -1, -1]
    columns = _align(iou.transpose(1, 3, 0, 2))[..., -1, -1]
    a, c = _chosen(rows)
    b, d = _chosen(columns)
    p, q, r, s = (np.array(v, int) for v in (a, b, c, d))
    return float(iou[p[:, None], q[None], r[:, None], s[None]].sum())


def page_grits(
    truth: Cells, found: Cells, asked: np.ndarray, pairs: Sequence[tuple[int, int]]
) -> tuple[float, int, int]:
    """Similarity summed over paired tables, and the number of cells in truth and prediction.

    Ignored cells are left out on both sides. Tables without a partner add cells and nothing else.
    """
    total = 0.0
    use_t, use_f = ~truth.ignored, asked
    for t, f in pairs:
        a = np.flatnonzero(use_t & (truth.place[:, 0] == t))
        b = np.flatnonzero(use_f & (found.place[:, 0] == f))
        if not len(a) or not len(b):
            continue
        rows, ra = np.unique(truth.place[a, 1], return_inverse=True)
        again, rb = np.unique(found.place[b, 1], return_inverse=True)
        ca, cb = truth.place[a, 2], found.place[b, 2]
        iou = np.zeros((len(rows), ca.max() + 1, len(again), cb.max() + 1))
        i, j, shared = overlaps(truth.shape[a], found.shape[b])
        both = area(truth.shape[a])[i] + area(found.shape[b])[j] - shared
        iou[ra[i], ca[i], rb[j], cb[j]] = shared / both
        total += grits(iou)
    return total, int(use_t.sum()), int(use_f.sum())


def paired(truth: Sequence[Table], found: Sequence[Table]) -> list[tuple[int, int]]:
    return [(i, j) for i, j, _ in pair_tables(truth, found)]
