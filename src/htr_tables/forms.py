"""Is the number of columns the one that similar annotated pages have?

The nearest annotated pages are found as for M6b-P4, by the lines on the page. No form name is
used. If enough of them agree on the number of columns in each table, that is what the page should
have. A page with another number is flagged, and may be read again: the best path through the lines
that M6b saw, with exactly those numbers. Where no form is recognised nothing happens.
"""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from htr_tables.fusion import FAR, INNER, LEFT, RIGHT, Graph, M4Params, worth
from htr_tables.partition import Path

ASKED = 5  # nearest references


@dataclass(frozen=True)
class FormParams:
    votes: int = 4  # references of ASKED that must agree
    score: float = 0.5  # least retrieval score of the best one
    loss: float = 1.0  # most that the new path may be worth less than the old one


def expected(
    patterns: Sequence[tuple[int, ...]], score: float, params: FormParams
) -> tuple[int, ...] | None:
    """Columns per table that the references agree on, or None if the form is not recognised."""
    if not patterns or score < params.score:
        return None
    pattern, votes = Counter(patterns[:ASKED]).most_common(1)[0]
    return pattern if votes >= params.votes and pattern else None


def value_of_path(graph: Graph, params: M4Params, path: Path) -> float:
    value, column, gap = worth(graph, params)
    total, before = 0.0, -1
    for table in path:
        for k, i in enumerate(table):
            role = LEFT if k == 0 else RIGHT if k == len(table) - 1 else INNER
            total += float(value[i, role])
            if before >= 0:
                total += float((column if k else gap)[before, i])
            before = i
    return total


def exact_path(graph: Graph, params: M4Params, columns: Sequence[int]) -> tuple[Path, float]:
    """The best path with exactly these numbers of columns, left to right."""
    n = len(graph.x)
    lines = [c + 1 for c in columns]
    if n < 2 or min(lines, default=0) < 2 or sum(lines) - len(lines) + 1 > n:
        return (), FAR
    value, column, gap = worth(graph, params)
    steps = [(k, k == 0, k == m - 1) for m in lines for k in range(m)]
    best, came = value[:, LEFT].astype(float).copy(), []
    earlier = np.triu(np.ones((n, n), bool), 1)
    for _, opens, closes in steps[1:]:
        # The right side of one table may be the left side of the next.
        link = np.where(earlier | np.eye(n, dtype=bool), gap, FAR) if opens else np.where(
            earlier, column, FAR)  # fmt: skip
        role = LEFT if opens else RIGHT if closes else INNER
        reach = best[:, None] + link
        came.append(reach.argmax(0))
        best = reach.max(0) + value[:, role]
    i = int(best.argmax())
    if best[i] < FAR / 2:
        return (), FAR
    order = [i]
    for back in came[::-1]:
        order.append(int(back[order[-1]]))
    order, path = order[::-1], []
    for m in lines:
        path.append(tuple(order[:m]))
        order = order[m:]
    return tuple(path), float(best[i])
