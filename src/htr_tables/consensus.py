"""M2: let several retrieved references agree on the structure before one of them is copied.

M1 ranks annotated openings and places each of them on the query. M2 takes the first few, asks how
many tables they have, then which column pattern, and builds the answer from the references that
agree. Every reference is already placed, so their boundaries can be compared on the query itself.
Boundaries of different patterns are never averaged.

The method knows the volume and source group of the references, never those of the query.
"""

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from htr_tables.contracts import Boundary, Table
from htr_tables.joint_retrieval import Index, Match, transfer
from htr_tables.layouts import Layout

SHARP = 0.02  # drop in score that divides a sharp vote by e
CLOSE = 0.02  # largest distance to a representative for the median, share of the table width


@dataclass(frozen=True)
class M2Params:
    neighbours: int = 5
    vote: str = "equal"  # equal (M2a), or by similarity (M2b): score, sharp
    pick: str = "first"  # of the winning group: first in rank, or medoid (M2c)
    median: bool = False  # median position over references that agree with the representative
    spread: str = "any"  # at most one reference per: volume, group
    tight: float = 0.0  # if set, a group must also agree on positions, share of the table width
    steps: bool = True  # settle the number of tables before the column pattern
    halves: bool = False  # vote on each table of an opening by itself
    near: float = math.inf  # largest drop in score below the best reference


@dataclass(frozen=True)
class Ballot:
    """How the vote went. Known without any annotation of the query."""

    rows: tuple[int, ...]  # references that voted, in the index, best first
    patterns: tuple[tuple[int, ...], ...]  # boundaries per table, for each voter
    representative: tuple[int, ...]  # references copied: one, or one per table
    share: float  # of the votes for the winning group
    table_share: float  # of the votes for the winning number of tables
    entropy: float  # over groups, 0 when all agree, 1 when all differ
    groups: int  # structural groups among the voters


def neighbours(
    matches: Sequence[Match], sources: Sequence[tuple[str, str]], params: M2Params
) -> list[Match]:
    """The first `neighbours` matches that the limits allow. Fewer when the pool has no more."""
    place = {"any": None, "volume": 0, "group": 1}[params.spread]
    taken: list[Match] = []
    seen = set()
    for m in sorted(matches, key=lambda m: (-m.score, m.row)):
        if len(taken) == params.neighbours or matches[0].score - m.score > params.near:
            break
        source = m.row if place is None else sources[m.row][place]
        if source not in seen:
            seen.add(source)
            taken.append(m)
    return taken


def positions(tables: Sequence[Table], width: int) -> np.ndarray:
    """Middle of every boundary, left to right within each table, as a share of the image width."""
    return np.array([(b.top[0] + b.bottom[0]) / 2 / width for t in tables for b in t.boundaries])


def group(placed: Sequence[Sequence[Table]], width: int, tight: float) -> list[int]:
    """Structural group of every opening. The pattern is the number of boundaries per table.

    With `tight`, an opening also needs all its boundaries near those of the first member.
    """
    leaders: list[tuple[tuple[int, ...], np.ndarray]] = []
    result = []
    for tables in placed:
        pattern, x = _pattern(tables), positions(tables, width)
        for k, (other, y) in enumerate(leaders):
            if pattern == other and (not tight or np.abs(x - y).max() <= tight * _span(tables, y)):
                result.append(k)
                break
        else:
            result.append(len(leaders))
            leaders.append((pattern, x))
    return result


def _pattern(tables: Sequence[Table]) -> tuple[int, ...]:
    return tuple(len(t.boundaries) for t in tables)


def _span(tables: Sequence[Table], x: np.ndarray) -> float:
    """Median width of the tables; `x` holds all boundaries of the opening."""
    ends = np.cumsum([0, *_pattern(tables)])
    return float(np.median([x[b - 1] - x[a] for a, b in itertools.pairwise(ends)]))


def elect(labels: Sequence[int], weights: Sequence[float]) -> tuple[int, dict[int, float]]:
    """Label with the largest sum. In a tie, the one whose first member comes first."""
    total: dict[int, float] = {}
    for label, w in zip(labels, weights, strict=True):
        total[label] = total.get(label, 0.0) + w
    best = max(total.values())
    return next(k for k, v in total.items() if v >= best - 1e-9), total


def medoid(places: Sequence[np.ndarray]) -> int:
    """Member with the smallest mean distance to the others; the first one in a tie."""
    mean = [float(np.mean([np.abs(a - b).mean() for b in places])) for a in places]
    return next(i for i, v in enumerate(mean) if v <= min(mean) + 1e-12)


def _weights(near: Sequence[Match], vote: str) -> list[float]:
    if vote == "equal":
        return [1.0] * len(near)
    if vote == "score":
        return [max(m.score, 1e-6) for m in near]
    if vote == "sharp":
        return [math.exp((m.score - near[0].score) / SHARP) for m in near]
    raise ValueError(f"unknown vote: {vote}")


def _middle(tables: Sequence[Sequence[Table]]) -> list[Table]:
    """Coordinate-wise median of openings with one pattern."""

    def point(points: Sequence[tuple[float, float]]) -> tuple[float, float]:
        x, y = np.median(np.array(points), axis=0).tolist()
        return x, y

    result = []
    for same in zip(*tables, strict=True):
        a, b, c, d = (point([t.outline[k] for t in same]) for k in range(4))
        inner = tuple(
            Boundary(point([v.top for v in line]), point([v.bottom for v in line]))
            for line in zip(*(t.internal for t in same), strict=True)
        )
        result.append(Table((a, b, c, d), inner))
    return result


def _build(placed: Sequence[Sequence[Table]], width: int, params: M2Params) -> tuple[int, list]:
    """Representative of openings with one pattern, and the geometry to use."""
    x = [positions(t, width) for t in placed]
    chosen = medoid(x) if params.pick == "medoid" else 0
    if params.median:
        limit = CLOSE * _span(placed[chosen], x[chosen])
        close = [t for t, y in zip(placed, x, strict=True) if np.abs(y - x[chosen]).max() <= limit]
        if len(close) >= 3:
            return chosen, _middle(close)
    return chosen, list(placed[chosen])


def agree(
    index: Index,
    query: Layout,
    matches: Sequence[Match],
    sources: Sequence[tuple[str, str]],
    params: M2Params,
) -> tuple[list[Table], Ballot | None]:
    """`matches` come from M1, best first. `sources` gives volume and group per reference."""
    near = neighbours(matches, sources, params)
    if not near:
        return [], None
    placed = [transfer(m, index.references[m.row], query) for m in near]
    weights = _weights(near, params.vote)
    labels = group(placed, query.size[0], params.tight)
    counts = [len(t) for t in placed]
    tables, by_count = elect(counts, weights)
    use = [i for i, c in enumerate(counts) if c == tables or not params.steps]
    winner, _ = elect([labels[i] for i in use], [weights[i] for i in use])
    members = [i for i in use if labels[i] == winner]
    chosen, built = _build([placed[i] for i in members], query.size[0], params)
    copied = [near[members[chosen]].row]
    if params.halves and params.steps and tables > 1:
        parts = [_half(placed, use, weights, t, query.size[0], params) for t in range(tables)]
        separate = [t for _, t in parts]
        # Halves from different references are used only when they do not run into each other.
        if all(_apart(a, b) for a, b in itertools.pairwise(separate)):
            built, copied = separate, [near[i].row for i, _ in parts]
    total: dict[int, float] = elect(labels, weights)[1]
    shares = np.array(list(total.values())) / sum(weights)
    return built, Ballot(
        rows=tuple(m.row for m in near),
        patterns=tuple(_pattern(t) for t in placed),
        representative=tuple(copied),
        share=total[winner] / sum(weights),
        table_share=by_count[tables] / sum(weights),
        entropy=abs(float(-(shares * np.log(shares)).sum())) / math.log(max(2, len(near))),
        groups=len(total),
    )


def _half(
    placed: Sequence[Sequence[Table]],
    use: Sequence[int],
    weights: Sequence[float],
    t: int,
    width: int,
    params: M2Params,
) -> tuple[int, Table]:
    single = [[placed[i][t]] for i in use]
    labels = group(single, width, params.tight)
    winner, _ = elect(labels, [weights[i] for i in use])
    members = [k for k, label in enumerate(labels) if label == winner]
    chosen, built = _build([single[k] for k in members], width, params)
    return use[members[chosen]], built[0]


def _apart(left: Table, right: Table) -> bool:
    a, b = left.external[1], right.external[0]
    return a.top[0] <= b.top[0] and a.bottom[0] <= b.bottom[0]
