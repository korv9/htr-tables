"""M1: find the annotated opening whose columns explain the rulings of the query best.

Reference and position are searched together. No table outline of the query is needed, automatic
or true: a candidate is a reference with a scale and a shift, and it is judged by how many of its
boundaries lie on rulings and how many rulings it leaves unexplained. The number of tables comes
with the reference.

Stage 1 compares every reference at every position on a coarse grid. Stage 2 matches lines one to
one, in order, for the best references and fits the position again. References are annotated by
people, so this is retrieval from labelled examples and not an unsupervised method.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from htr_tables.contracts import Boundary, Table
from htr_tables.layouts import Layout, ReferenceLayout

BINS = 300


@dataclass(frozen=True)
class M1Params:
    faint: float = 0.0  # support at which a ruling starts to count
    clear: float = 1.0  # support from which it counts in full
    coarse: float = 0.02  # tolerance of stage 1, share of the image width
    fine: float = 0.01  # tolerance of stage 2
    outside: float = 0.5  # weight of rulings outside the reference tables
    unseen: float = 0.5  # weight of a reference boundary that has no ruling in its own image
    largest: float = 1.35  # largest change of scale, and its inverse
    furthest: float = 0.15  # largest shift of the centre, share of the image width
    stretch: float = 0.1  # price of a change of scale: this times |log scale|
    shape: float = 0.1  # price of a change of proportions: this times |log(tall / wide)|
    shortlist: int = 30  # references that reach stage 2
    # Switches for ablations
    verify: bool = True  # stage 2 at all
    refit: bool = True  # least-squares position from the matched lines
    piecewise: bool = True  # let the tables of an opening move a little on their own


@dataclass(frozen=True)
class Match:
    """One reference placed on the query: x_query = centre + scale * (x_reference - 0.5)."""

    row: int  # in the index
    page_id: str
    tables: int
    score: float  # soft F1 between boundaries and rulings, 0 to 1. Not a probability
    scale: float
    centre: float
    places: tuple[tuple[float, float], ...]  # scale and centre per table
    boundaries: int
    pairs: tuple[tuple[int, int], ...]  # matched reference boundary and query ruling
    residual: float  # root mean square distance of the pairs, share of the image width
    unexplained: float  # share of the ruling weight of the query without a boundary


@dataclass(frozen=True)
class Retrieval:
    best: Match | None
    matches: tuple[Match, ...] = ()  # best first, one per reference
    failure: str = ""

    def hypothesis(self, tables: int) -> Match | None:
        """Best match that says there are this many tables."""
        return next((m for m in self.matches if m.tables == tables), None)


def weight(support: np.ndarray, params: M1Params) -> np.ndarray:
    return np.clip((support - params.faint) / (params.clear - params.faint), 0, 1)


def curve(x: np.ndarray, mass: np.ndarray, places: np.ndarray, tolerance: float) -> np.ndarray:
    """At each place the heaviest ruling nearby, falling to nothing at the tolerance."""
    if not len(x):
        return np.zeros(places.shape)
    near = 1 - np.abs(places[..., None] - x) / tolerance
    return (np.clip(near, 0, None) * mass).max(-1)


class Index:
    """All reference layouts of one experiment. Pools are chosen by row at query time."""

    def __init__(self, references: Sequence[ReferenceLayout], params: M1Params) -> None:
        self.references, self.params = tuple(references), params
        self.page_ids = [r.layout.page_id for r in references]
        self.counts = np.array([len(r.tables) for r in references])
        self.lines, self.weights, self.owners = [], [], []
        self.tall = np.array([_tall(r.layout) for r in references])
        self.combs = np.zeros((len(references), BINS), np.float32)
        for i, r in enumerate(references):
            annotated, mass = r.lines, weight(r.layout.support, params)
            w = params.unseen + (1 - params.unseen) * curve(
                r.layout.x, mass, annotated, params.fine
            )
            owner = np.repeat(np.arange(len(r.tables)), [len(t.lines) for t in r.tables])
            self.lines.append(annotated)
            self.weights.append(w)
            self.owners.append(owner)
            place = np.clip(self.lines[i] * BINS - 0.5, 0, BINS - 1.001)  # between two bins
            low = place.astype(int)
            np.add.at(self.combs[i], low, w * (1 - (place - low)))
            np.add.at(self.combs[i], low + 1, w * (place - low))
        self.total = np.array([w.sum() for w in self.weights])
        self.first = np.array([x.min() if len(x) else 0.0 for x in self.lines])
        self.last = np.array([x.max() if len(x) else 1.0 for x in self.lines])

    def coarse(self, query: Layout) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Best score, scale and centre of every reference on the coarse grid."""
        p = self.params
        mass = weight(query.support, p)
        steps = max(1, round(np.log(p.largest) / 0.02))
        scales = np.exp(np.linspace(-1, 1, 2 * steps + 1) * np.log(p.largest))
        reach = max(1, round(p.furthest / 0.01))
        centres = 0.5 + np.linspace(-1, 1, 2 * reach + 1) * p.furthest
        scale, centre = (a.ravel() for a in np.meshgrid(scales, centres, indexing="ij"))
        bins = (np.arange(BINS) + 0.5) / BINS - 0.5
        ticks = np.linspace(-1, 2, 3 * 600 + 1)
        heights = curve(query.x, mass, ticks, p.coarse)
        seen = np.interp(centre[:, None] + scale[:, None] * bins, ticks, heights)
        hits = seen.astype(np.float32) @ self.combs.T
        # Ruling weight to the left of every tick, so that a sum over a span is two look-ups.
        below = np.r_[0.0, np.cumsum(mass)][np.searchsorted(query.x, ticks)].astype(np.float32)
        ends = [
            below[np.rint((centre[:, None] + scale[:, None] * (e - 0.5) + m + 1) * 600).astype(int)]
            for e, m in ((self.first, -p.coarse), (self.last, p.coarse))
        ]
        inside = ends[1] - ends[0]
        found = p.outside * below[-1] + (1 - p.outside) * inside
        score = 2 * hits / (self.total.astype(np.float32) + found + 1e-6)
        score -= (p.stretch * np.abs(np.log(scale))[:, None]).astype(np.float32)
        change = np.log(_tall(query) / self.tall)
        score -= (p.shape * np.abs(change - np.log(scale)[:, None])).astype(np.float32)
        top = score.argmax(0)
        return score[top, np.arange(len(self.page_ids))], scale[top], centre[top]


def _tall(layout: Layout) -> float:
    """Height of the ruled area as a share of the image width."""
    return max(1e-3, (layout.bottom - layout.top) * layout.size[1] / layout.size[0])


def pair_up(
    reference: np.ndarray, value: np.ndarray, x: np.ndarray, mass: np.ndarray, tolerance: float
) -> tuple[list[tuple[int, int]], float]:
    """One-to-one matching from left to right with the largest sum of value * mass * closeness.

    A boundary or a ruling without a partner costs nothing here; the score charges for both.
    """
    gain = np.clip(1 - np.abs(reference[:, None] - x) / tolerance, 0, None) * value[:, None] * mass
    rows, columns = gain.shape
    best = np.zeros((rows + 1, columns + 1))
    for i in range(rows):
        diagonal = np.maximum(best[i, 1:], best[i, :-1] + gain[i])
        best[i + 1, 1:] = np.maximum.accumulate(diagonal)
    pairs, i, j = [], rows, columns
    while i and j:
        if best[i, j] == best[i, j - 1]:
            j -= 1
        elif best[i, j] == best[i - 1, j]:
            i -= 1
        else:
            pairs.append((i - 1, j - 1))
            i, j = i - 1, j - 1
    return pairs[::-1], float(best[-1, -1])


def _fit(
    a: np.ndarray, b: np.ndarray, w: np.ndarray, scale: float, centre: float, loose: float
) -> tuple[float, float]:
    """Weighted least squares held near the present place by two weak springs.

    With few or bunched pairs the springs win, so a table cannot be stretched by one bad pair.
    """
    a = a - 0.5
    design = np.c_[a * w, w]
    aim = np.r_[(b - centre - scale * a) * w, 0.0, 0.0]
    design = np.r_[design, [[loose, 0.0]], [[0.0, loose]]]
    change, move = np.linalg.lstsq(design, aim, rcond=None)[0].tolist()
    return scale + change, centre + move


def _verify(index: Index, row: int, query: Layout, scale: float, centre: float) -> Match:
    p = index.params
    lines, value = index.lines[row], index.weights[row]
    mass = weight(query.support, p)
    if p.verify:
        near = np.linspace(-0.01, 0.01, 5)
        grid = [(scale * np.exp(d), centre + m) for d in near for m in near]
        places = np.array([c + s * (lines - 0.5) for s, c in grid])
        scale, centre = grid[int((curve(query.x, mass, places, p.fine) * value).sum(1).argmax())]
    owner = index.owners[row]
    places_ = [(scale, centre)] * len(index.references[row].tables)

    def put() -> np.ndarray:
        s, c = np.array(places_, float)[owner].T
        return c + s * (lines - 0.5)

    wide = max(p.fine, 0.015)
    if p.verify and p.refit:
        for step in range(3):
            pairs, _ = pair_up(put(), value, query.x, mass, wide if step == 0 else p.fine)
            if len(pairs) < 3:
                break
            i, j = np.array(pairs).T
            w = np.sqrt(value[i] * mass[j])
            if step < 2 or not p.piecewise:
                scale, centre = _fit(lines[i], query.x[j], w, scale, centre, 0.02)
                places_ = [(scale, centre)] * len(places_)
            else:
                for t in range(len(places_)):
                    k = owner[i] == t
                    if k.sum() >= 3:
                        middle = float(lines[owner == t].mean()) - 0.5
                        own = _fit(
                            lines[i][k] - middle,
                            query.x[j][k],
                            w[k],
                            scale,
                            centre + scale * middle,
                            0.3,
                        )
                        places_[t] = own[0], own[1] - own[0] * middle
    placed = put()
    pairs, hits = pair_up(placed, value, query.x, mass, p.fine)
    first, last = placed.min() - p.fine, placed.max() + p.fine
    inside = float(mass[(query.x >= first) & (query.x <= last)].sum())
    found = inside + p.outside * (float(mass.sum()) - inside)
    away = [placed[i] - query.x[j] for i, j in pairs]
    return Match(
        row=row,
        page_id=index.page_ids[row],
        tables=len(places_),
        score=2 * hits / (float(value.sum()) + found + 1e-9)
        - p.stretch * abs(np.log(scale))
        - p.shape * abs(np.log(_tall(query) / index.tall[row] / scale)),
        scale=scale,
        centre=centre,
        places=tuple(places_),
        boundaries=len(lines),
        pairs=tuple(pairs),
        residual=float(np.sqrt(np.mean(np.square(away)))) if away else 1.0,
        unexplained=1 - float(mass[[j for _, j in pairs]].sum()) / (float(mass.sum()) + 1e-9),
    )


def retrieve(index: Index, query: Layout, allowed: np.ndarray, keep: int = 10) -> Retrieval:
    """`allowed` marks the rows of the index that this query may use."""
    if (weight(query.support, index.params) > 0).sum() < 3:
        return Retrieval(None, failure="too_few_rulings")
    score, scale, centre = index.coarse(query)
    return verify(index, query, allowed, (score, scale, centre), {}, keep)


def verify(
    index: Index,
    query: Layout,
    allowed: np.ndarray,
    coarse: tuple[np.ndarray, np.ndarray, np.ndarray],
    known: dict[int, Match],
    keep: int = 10,
) -> Retrieval:
    """Stage 2. `known` remembers verified references when pools are tried in turn."""
    score, scale, centre = coarse
    rows = np.flatnonzero(allowed & (index.counts > 0))
    if not len(rows):
        return Retrieval(None, failure="empty_pool")
    order = rows[np.argsort(-score[rows], kind="stable")]
    short = order[: index.params.shortlist].tolist()
    for tables in (1, 2):  # both hypotheses are always examined
        short += order[index.counts[order] == tables][:3].tolist()
    for row in dict.fromkeys(short):
        if row not in known:
            known[row] = _verify(index, row, query, float(scale[row]), float(centre[row]))
    found = [known[row] for row in dict.fromkeys(short)]
    if index.params.verify:
        found.sort(key=lambda m: (-m.score, m.row))
    if len(found[0].pairs) < 3:
        return Retrieval(None, tuple(found[:keep]), "too_few_matches")
    ones = [next((m for m in found if m.tables == t), None) for t in (1, 2)]
    extra = [m for m in ones if m is not None and m not in found[:keep]]
    return Retrieval(found[0], (*found[:keep], *extra))


def transfer(match: Match, reference: ReferenceLayout, query: Layout) -> list[Table]:
    """The reference columns on the query, with the slant and the ruled height of the query."""
    width, height = query.size
    ruled = (query.bottom - query.top) * height
    middle = (query.top + query.bottom) / 2 * height
    tables = []
    for table, (scale, centre) in zip(reference.tables, match.places, strict=True):
        top = query.top * height + float(np.clip(table.top, -0.3, 0.3)) * ruled
        bottom = query.bottom * height + float(np.clip(table.bottom, -0.3, 0.3)) * ruled
        ends = []
        for line in table.lines:
            x = centre + scale * (line - 0.5)
            slope = query.slope(x)
            ends.append(
                Boundary(
                    (x * width + slope * (top - middle), top),
                    (x * width + slope * (bottom - middle), bottom),
                )
            )
        left, right = ends[0], ends[-1]
        tables.append(Table((left.top, right.top, right.bottom, left.bottom), tuple(ends[1:-1])))
    return tables
