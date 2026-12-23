"""How column lines are divided into tables. Works on the lines that M6b has read; no network here.

M6b (P0) divides a page where its maps for table sides say so and looks at nothing else. The
variants compare whole hypotheses, "one table", "two tables" and so on, each the best path with
that many tables, and add evidence that belongs to a hypothesis and not to one line:

P1   geometry only: do the two halves look alike, and is the division near the middle?
P2   the value of the path, plus geometry, plus a price for a sliver of a column at the fold
P3   P2, plus votes of retrieved references on the number of tables and the place of the division
P4   a logistic regression between one and two tables, on the same evidence

The number of tables is not fixed: every hypothesis up to MOST is compared. The data has pages with
none to three. No annotation of the page is used anywhere in this module.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from htr_tables.baselines import agreement
from htr_tables.contracts import Table
from htr_tables.fusion import FAR, INNER, LEFT, RIGHT, Graph, M4Params, draw, middle_of, worth
from htr_tables.layouts import Layout

MOST = 3
FOLD = 0.49  # usual place of the fold, share of the image width; median of training pages
NEAR = 0.05  # how far from it a fold is looked for
SLIVER = 0.025  # a column this thin at the fold may be the fold itself
EVEN = 0.25  # likeness of two halves that speaks neither for nor against a division
Path = tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class PartitionParams:
    kind: str = "P0"
    price: float = 0.3  # of a line, as in M6b
    sides: float = 2.0  # weight of the maps for table sides, as in M6b
    alike: float = 0.0  # worth of two halves that look alike; the least likeness for P1
    sliver: float = 0.0  # price of a sliver at the fold, inside one table
    votes: float = 0.0  # worth of the share of references with this number of tables
    places: float = 0.0  # worth of a division where the references have theirs
    trust: float = 0.0  # references with a lower score are not asked


@dataclass(frozen=True)
class Advice:
    """What the retrieved references say. Empty without references."""

    tables: tuple[int, ...] = ()  # of each reference, best first
    cuts: tuple[float, ...] = ()  # middle of each division, share of the image width
    score: float = 0.0  # of the best reference


NOBODY = Advice()


def decoder(price: float, sides: float) -> M4Params:
    """The setting of the path search of M6b."""
    return M4Params(voters=0, neighbours=sides, low=2.0, high=3.0, price=price, learned=4.0,
                    count="free")  # fmt: skip


def paths(graph: Graph, params: M4Params, sliver: float = 0.0) -> list[tuple[Path, float]]:
    """The best path with exactly 1, 2, ... MOST tables. The same search as `fusion.best_path`.

    `sliver` is paid for a thin column at the fold inside a table that lies on both pages.
    """
    n = len(graph.x)
    if n < 2:
        return []
    value, column, gap = worth(graph, params)
    if sliver:
        middle = (graph.x[None] + graph.x[:, None]) / 2
        thin = (graph.x[None] - graph.x[:, None] < SLIVER) & (np.abs(middle - FOLD) < NEAR)
        single = column - sliver * thin
    result = []
    for wanted in range(1, MOST + 1):
        inside = single if sliver and wanted == 1 else column
        best, came = np.full((wanted, n, 3), FAR), {}
        for c in range(wanted):
            for i in range(n):
                if c == 0:
                    best[c, i, LEFT] = value[i, LEFT]
                else:
                    ends = best[c - 1, : i + 1, RIGHT] + gap[: i + 1, i]
                    last = int(ends.argmax())
                    best[c, i, LEFT] = ends[last] + value[i, LEFT]
                    came[c, i, LEFT] = c - 1, last, RIGHT
                if i:
                    before = best[c, :i, :2] + inside[:i, i, None]
                    a, role = divmod(int(before.argmax()), 2)
                    for end in (INNER, RIGHT):
                        best[c, i, end] = before[a, role] + value[i, end]
                        came[c, i, end] = c, a, role
        i = int(best[-1, :, RIGHT].argmax())
        total = float(best[-1, i, RIGHT])
        if total < FAR / 2:
            break
        path: list[list[int]] = []
        state: tuple[int, int, int] | None = (wanted - 1, i, RIGHT)
        while state is not None:
            _, i, role = state
            if role == RIGHT:
                path.append([])
            path[-1].append(i)
            state = came.get(state)
        result.append((tuple(tuple(t[::-1]) for t in path[::-1]), total))
    return result


def cuts_of(path: Path, x: np.ndarray) -> list[float]:
    return [float(x[a[-1]] + x[b[0]]) / 2 for a, b in pairwise(path)]


def likeness(path: Path, x: np.ndarray) -> float:
    """Do neighbouring tables have the same columns? 0 to 1; 0 for a single table."""
    alike = [agreement(x[list(a)].tolist(), x[list(b)].tolist()) for a, b in pairwise(path)]
    return min(alike, default=0.0)


def features(found: Sequence[tuple[Path, float]], graph: Graph, advice: Advice) -> list[float]:
    """Evidence for two tables against one, for P4."""
    (one, first), (two, second) = found[:2]
    cut = cuts_of(two, graph.x)[0]
    share = float(np.mean([t > 1 for t in advice.tables])) if advice.tables else 0.5
    away = abs(float(np.median(advice.cuts)) - cut) if advice.cuts else 0.1
    return [
        second - first, abs(cut - FOLD), likeness(two, graph.x),
        abs(len(two[0]) - len(two[1])), float(len(one[0])), share, min(away, 0.1),
        advice.score,
    ]  # fmt: skip


def choose(
    graph: Graph, params: PartitionParams, advice: Advice = NOBODY, learned: float | None = None
) -> Path:
    """The division of one page. `learned` is the probability of two tables, for P4."""
    found = paths(graph, decoder(params.price, params.sides), params.sliver)
    if not found or max(t for _, t in found) <= 0:
        return ()
    many = [path for path, _ in found]
    total = np.array([t for _, t in found])
    if params.kind == "P1":
        good = len(many) > 1 and likeness(many[1], graph.x) >= params.alike
        return many[1 if good and abs(cuts_of(many[1], graph.x)[0] - FOLD) <= NEAR else 0]
    if params.kind == "P4" and learned is not None and len(many) > 1:
        return many[int(learned > 0.5)]
    for k, path in enumerate(many):
        if k:
            total[k] += params.alike * (likeness(path, graph.x) - EVEN)
        if advice.tables and advice.score >= params.trust:
            total[k] += params.votes * float(np.mean([t == k + 1 for t in advice.tables]))
            if k and advice.cuts:
                away = [min(abs(c - v) for c in cuts_of(path, graph.x)) for v in advice.cuts]
                total[k] += params.places * float(np.mean([a < 0.02 for a in away]))
    return many[int(total.argmax())]


def reach(heat: np.ndarray, graph: Graph, layout: Layout) -> np.ndarray:
    """Top and bottom of every candidate in the map of lines, in pixels; nan where it is faint."""
    tall, wide = heat.shape
    y = (np.arange(tall) + 0.5) / tall * layout.size[1]
    ends = np.full((len(graph.x), 2), np.nan)
    rows = np.arange(tall)
    for k, (x0, slope) in enumerate(zip(graph.x, graph.slope, strict=True)):
        x = x0 * layout.size[0] + slope * (y - middle_of(layout))
        at = np.clip(np.rint(x / layout.size[0] * wide - 0.5).astype(int), 1, wide - 2)
        on = np.flatnonzero(np.max([heat[rows, at + d] for d in (-1, 0, 1)], axis=0) > 0.4)
        if len(on) > tall // 20:
            ends[k] = y[on[0]], y[on[-1]]
    return ends


def place(path: Path, graph: Graph, ends: np.ndarray, layout: Layout) -> list[Table]:
    """Chosen lines as tables. Gives what `separators.place` gives, from stored ends."""
    base, high = [], layout.size[1]
    for table in path:
        seen = ends[list(table)]
        seen = seen[~np.isnan(seen[:, 0])]
        top, bottom = np.median(seen, axis=0).tolist() if len(seen) else (0.0, 0.0)
        if bottom - top <= 0.05 * high:
            top, bottom = layout.top * high, layout.bottom * high
        a, b = (graph.x[k] * layout.size[0] for k in (table[0], table[-1]))
        base.append(Table(((a, top), (b, top), (b, bottom), (a, bottom)), ()))
    return draw(path, graph, layout, base) if base else []
