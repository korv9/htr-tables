"""M4: choose single column lines from several answers, instead of one whole answer.

Candidates are the rulings that M0+ saw, the lines it drew, and the lines of the retrieved
references where they land on the query. Lines that fall together form one candidate. A page is
then a path from left to right: left side, inner lines, right side, for one table after another.

M4a   joins the lines of M0+ and M2-5 inside the tables of a chosen answer
M4b   judges every candidate by itself inside those tables
M4c   finds the path with the largest sum over lines and over columns, exactly

Lines are drawn where the ruling is, if there is one. Without a ruling they are drawn at the median
place of the references.

A column between two lines is an edge, and references vote for it: "these two lines are neighbours".
The best path is the longest path in a graph without cycles, the method of weighted interval
scheduling. No annotation of the query is used anywhere in this module.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from itertools import pairwise

import numpy as np

from htr_tables.baselines import Diagnosis
from htr_tables.contracts import Boundary, Table
from htr_tables.layouts import Layout
from htr_tables.layouts import _at as place_at
from htr_tables.rulings import BANDS, WIDTH

LEFT, INNER, RIGHT = 0, 1, 2
FAR = -1e9
APART = 0.003  # two lines of one answer this far apart are two, share of the image width
CLEAR = 0.4  # a ruling with less support draws no other line to itself; M0+ asks for the same


@dataclass(frozen=True)
class M4Params:
    kind: str = "path"  # union, single or path; redraw
    join: float = 0.006  # lines closer than this are one candidate, share of the image width
    voters: int = 5  # references that vote
    # Worth of one line
    visual: float = 1.0  # ruling under the line, relative to the page
    votes: float = 1.0  # share of the references with a line here
    own: float = 0.5  # M0+ drew the line
    price: float = 1.0  # of every line
    # Worth of one column (path only)
    neighbours: float = 1.0  # share of the voters for whom these two lines are neighbours
    narrow: float = 0.0  # price of a column thinner than the thinnest of the references
    # How far the references are believed: 0 below `low`, 1 above `high`, by mean score
    low: float = 0.5
    high: float = 0.7
    stay: float = 0.0  # worth of a column that the answer of M3 has: every change must pay for it
    margin: float = 0.0  # keep the answer of M3 as it is unless the path is worth this much more
    learned: float = 0.0  # above 0: a line is worth this much times (its learned value - price)
    count: str = "M3"  # answer that gives the number of tables, or "free" (path only)
    frame: str = "M3"  # answer that gives the tables, for union and single


@dataclass(frozen=True)
class Graph:
    """Candidates of one page and what speaks for them. Arrays run from left to right."""

    x: np.ndarray  # at the middle of the ruled height, share of the image width
    slope: np.ndarray  # sideways pixels per pixel downwards
    ruled: np.ndarray  # share of the ruled height covered by a ruling
    longest: np.ndarray  # longest unbroken piece, share of the ruled height
    seen: np.ndarray  # M0+ listed a ruling here, accepted or not
    roles: np.ndarray  # voter, candidate, role: 1 where the voter has such a line
    columns: tuple[tuple[tuple[int, int], ...], ...]  # per voter, neighbours in one table
    gaps: tuple[tuple[tuple[int, int], ...], ...]  # per voter, right side to next left side
    score: float  # mean retrieval score of the references, 0 without any
    answers: dict[str, tuple[tuple[int, ...], ...]] = field(default_factory=dict)
    # Voter 0 is M0+; the others are references, best first.
    learned: np.ndarray | None = None  # value of each candidate from a trained model, 0 to 1


def middle_of(layout: Layout) -> float:
    return (layout.top + layout.bottom) / 2 * layout.size[1]


def support_at(
    rulings: np.ndarray, layout: Layout, x: float, slope: float, reach: int = 3
) -> tuple[float, float]:
    """Covered share and longest covered piece of the ruled height, along a slanted line.

    `rulings` holds the share of each band (rows) and working pixel (columns) that is ruling.
    """
    working = layout.size[1] * WIDTH / layout.size[0]
    centres = (np.arange(BANDS) + 0.5) * working / BANDS
    rows = (centres > layout.top * working) & (centres < layout.bottom * working)
    if not rows.any():
        return 0.0, 0.0
    path = x * WIDTH + slope * (centres - (layout.top + layout.bottom) / 2 * working)
    near = np.clip(np.rint(path[:, None] + np.arange(-reach, reach + 1)).astype(int), 0, WIDTH - 1)
    covered = rulings[np.arange(BANDS)[:, None], near].max(1)[rows]
    ends = np.flatnonzero(np.diff(np.r_[False, covered > 0.5, False])).reshape(-1, 2)
    longest = max((b - a for a, b in ends.tolist()), default=0)
    return float(covered.mean()), longest / len(covered)


def build(
    layout: Layout,
    diagnosis: Diagnosis,
    plain: Sequence[Table],
    placed: Sequence[Sequence[Table]],
    score: float,
    rulings: np.ndarray,
    answers: dict[str, Sequence[Table]],
    join: float,
) -> Graph:
    """`placed` are the references on the query; `answers` are whole answers to look up later."""
    middle, width = middle_of(layout), layout.size[0]
    shift = middle * WIDTH / width - layout.size[1] * WIDTH / width / 2
    marks = sorted(
        ((v.position + v.slope * shift) / WIDTH, -v.support, v.slope)
        for v in diagnosis.lines
        if v.support >= CLEAR
    )
    centres = [(x, slope) for x, _, slope in marks]
    fixed = len(centres)

    def places(tables: Sequence[Table]) -> list[list[float]]:
        return [[place_at(b, middle) / width for b in t.boundaries] for t in tables]

    voters = [places(plain), *(places(t) for t in placed)]
    whole = {name: places(t) for name, t in answers.items()}
    lines = sorted(x for v in (*voters, *whole.values()) for t in v for x in t)
    # Lines away from every ruling join each other, from left to right.
    loose = [x for x in lines if not fixed or min(abs(x - c) for c, _ in centres) > join]
    while loose:
        together = [x for x in loose if x - loose[0] <= 2 * join]
        place = float(np.median(together))
        centres.append((place, layout.slope(place)))
        loose = loose[len(together) :]
    # The two sides at the fold of an opening may lie closer than `join`. They stay two lines.
    for v in (*voters, *whole.values()):
        ends = sorted(x for t in v for x in t)
        for a, b in pairwise(ends):
            at = [min(range(len(centres)), key=lambda i: abs(centres[i][0] - c)) for c in (a, b)]
            if at[0] == at[1] and b - a >= APART:
                shared = centres[at[0]][0]
                other = a if abs(a - shared) > abs(b - shared) else b
                if abs(other - shared) >= APART:
                    centres.append((other, layout.slope(other)))
    order = sorted(range(len(centres)), key=lambda i: centres[i][0])
    x = np.array([centres[i][0] for i in order])
    slope = np.array([centres[i][1] for i in order])
    seen = np.array([i < fixed for i in order], bool)

    def nodes(tables: list[list[float]]) -> tuple[tuple[int, ...], ...]:
        result = []
        for table in tables:
            near = [int(np.abs(x - v).argmin()) for v in sorted(table)]
            result.append(tuple(dict.fromkeys(near)))  # two lines on one ruling are one
        return tuple(t for t in result if len(t) > 1)

    paths = [nodes(v) for v in voters]
    roles = np.zeros((len(paths), len(x), 3))
    columns, gaps = [], []
    for k, path in enumerate(paths):
        for table in path:
            roles[k, table[0], LEFT] = roles[k, table[-1], RIGHT] = 1
            roles[k, list(table[1:-1]), INNER] = 1
        columns.append(tuple((a, b) for t in path for a, b in pairwise(t)))
        gaps.append(tuple((s[-1], t[0]) for s, t in pairwise(path)))
    pairs = zip(x.tolist(), slope.tolist(), strict=True)
    measured = np.array([support_at(rulings, layout, a, b) for a, b in pairs], float)
    ruled, longest = measured.reshape(-1, 2)[:, 0], measured.reshape(-1, 2)[:, 1]
    return Graph(
        x, slope, ruled, longest, seen, roles, tuple(columns), tuple(gaps), score,
        {name: nodes(t) for name, t in whole.items()},
    )  # fmt: skip


def trust(score: float, params: M4Params) -> float:
    return float(np.clip((score - params.low) / (params.high - params.low), 0, 1))


def worth(graph: Graph, params: M4Params) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Values of candidates by role, of columns, and of gaps between tables."""
    n, t = len(graph.x), trust(graph.score, params)
    others = graph.roles[1 : params.voters + 1]
    count = len(others)
    share = others.sum(0) / count if count else np.zeros((n, 3))
    own = graph.roles[0]
    drawn = graph.ruled[own.any(1)]
    level = max(0.3, float(np.median(drawn)) if len(drawn) else 0.0)
    line = (
        params.visual * np.minimum(1, graph.ruled / level)
        + params.votes * np.minimum(1, share.sum(1))
        + params.own * own.any(1)
        - params.price
    )
    if params.learned:
        if graph.learned is None:
            raise ValueError("no learned values for these candidates")
        line = params.learned * (graph.learned - params.price)
    believed = t * share + (1 - t) * own
    value = np.repeat(line[:, None], 3, axis=1)
    # A side of a table is more than a line: somebody must say that the table ends here.
    for role in (LEFT, RIGHT):
        value[:, role] += params.neighbours * (believed[:, role] - 0.5)
    column, gap = np.zeros((n, n)), np.full((n, n), -params.neighbours)
    weights = [1 - t, *([t / count] * count if count else [])]
    voters = range(min(len(graph.columns), params.voters + 1))
    for k, w in zip(voters, weights, strict=True):
        for a, b in graph.columns[k]:
            column[a, b] += params.neighbours * w
        for a, b in graph.gaps[k]:
            gap[a, b] += params.neighbours * w
    if params.learned:  # a line shared by two tables is one line, and is paid for once
        gap[np.diag_indices(n)] -= line
    for table in graph.answers.get("M3", ()):
        for a, b in pairwise(table):
            column[a, b] += params.stay
    if params.narrow:
        widths = [
            graph.x[b] - graph.x[a] for k in voters if k == 0 or t > 0 for a, b in graph.columns[k]
        ]
        least = 0.8 * min(widths, default=0.0)
        column -= params.narrow * ((graph.x[None] - graph.x[:, None]) < least)
    return value, column, gap


def value_of(path: Sequence[Sequence[int]], graph: Graph, params: M4Params) -> float:
    value, column, gap = worth(graph, params)
    total = 0.0
    for table in path:
        total += value[table[0], LEFT] + value[table[-1], RIGHT]
        total += sum(value[i, INNER] for i in table[1:-1])
        total += sum(column[a, b] for a, b in pairwise(table))
    return total + sum(gap[s[-1], t[0]] for s, t in pairwise(path))


def best_path(
    graph: Graph, params: M4Params, tables: int | None = None
) -> tuple[tuple[tuple[int, ...], ...], float]:
    """The path worth most, with this many tables or with any number. Exact.

    A state is a candidate, its role and how many tables have begun. Every state is reached from
    finished states to its left, so one pass is enough.
    """
    n, most = len(graph.x), tables or 3
    if n < 2:
        return (), 0.0
    value, column, gap = worth(graph, params)
    best = np.full((most, n, 3), FAR)
    came: dict[tuple[int, int, int], tuple[int, int, int] | None] = {}
    for c in range(most):
        for i in range(n):
            if c == 0:
                best[c, i, LEFT], came[c, i, LEFT] = value[i, LEFT], None
            else:  # the right side of one table may be the left side of the next
                ends = best[c - 1, : i + 1, RIGHT] + gap[: i + 1, i]
                last = int(ends.argmax())
                best[c, i, LEFT] = ends[last] + value[i, LEFT]
                came[c, i, LEFT] = c - 1, last, RIGHT
            if i:
                inside = best[c, :i, :2] + column[:i, i, None]  # from a line of the same table
                before, role = divmod(int(inside.argmax()), 2)
                for end in (INNER, RIGHT):
                    best[c, i, end] = inside[before, role] + value[i, end]
                    came[c, i, end] = c, before, role
    ends = best[:, :, RIGHT] if tables is None else best[tables - 1 :, :, RIGHT]
    c, i = divmod(int(ends.argmax()), n)
    total = float(ends[c, i])
    if total < FAR / 2:
        return (), 0.0
    path: list[list[int]] = []
    state: tuple[int, int, int] | None = (c + most - len(ends), i, RIGHT)
    while state is not None:
        _, i, role = state
        if role == RIGHT:
            path.append([])
        path[-1].append(i)
        state = came[state]
    return tuple(tuple(t[::-1]) for t in path[::-1]), total


def _inside(graph: Graph, params: M4Params, chosen: np.ndarray) -> tuple[tuple[int, ...], ...]:
    """The tables of a given answer, with the chosen candidates between their sides."""
    return tuple(
        (t[0], *(i for i in range(t[0] + 1, t[-1]) if chosen[i]), t[-1])
        for t in graph.answers[params.frame]
    )


def fuse(graph: Graph, params: M4Params) -> tuple[tuple[tuple[int, ...], ...] | None, float]:
    """Candidates per table, or None to keep the answer of M3; and the gain over that answer."""
    if params.kind == "union":
        both = {i for name in ("M0+", "M2-5") for t in graph.answers[name] for i in t}
        chosen = np.isin(np.arange(len(graph.x)), list(both))
        return _inside(graph, params, chosen) or None, 0.0
    if params.kind == "single":
        value, _, _ = worth(graph, params)
        return _inside(graph, params, value[:, INNER] > 0) or None, 0.0
    if params.kind == "redraw":  # for an ablation: M3 with its lines moved to the rulings
        return graph.answers["M3"] or None, 0.0
    if params.kind != "path":
        raise ValueError(f"unknown kind: {params.kind}")
    wanted = None if params.count == "free" else len(graph.answers[params.count]) or None
    path, total = best_path(graph, params, wanted)
    kept = value_of(graph.answers["M3"], graph, params) if graph.answers["M3"] else -math.inf
    gain = total - kept
    return (path if path and gain >= params.margin - 1e-9 else None), gain


def draw(
    path: Sequence[Sequence[int]], graph: Graph, layout: Layout, base: Sequence[Table]
) -> list[Table]:
    """Candidates as tables. Top and bottom come from the nearest table of `base`."""
    middle, width = middle_of(layout), layout.size[0]
    heights = []
    for t in base:
        sides = [place_at(b, middle) / width for b in t.external]
        ys = [p[1] for p in t.outline]
        heights.append((sum(sides) / 2, (ys[0] + ys[1]) / 2, (ys[2] + ys[3]) / 2))
    if not heights:
        heights = [(0.5, layout.top * layout.size[1], layout.bottom * layout.size[1])]
    tables = []
    for table in path:
        centre = (graph.x[table[0]] + graph.x[table[-1]]) / 2
        _, top, bottom = min(heights, key=lambda h: abs(h[0] - centre))
        ends = [
            Boundary(
                (graph.x[i] * width + graph.slope[i] * (top - middle), top),
                (graph.x[i] * width + graph.slope[i] * (bottom - middle), bottom),
            )
            for i in table
        ]
        a, b = ends[0], ends[-1]
        try:
            tables.append(Table((a.top, b.top, b.bottom, a.bottom), tuple(ends[1:-1])))
        except ValueError:  # the sides cross within the table
            continue
    return tables
