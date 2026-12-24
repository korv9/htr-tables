"""M0 and M0+: tables and columns from rulings alone. No reference pages, no annotations.

`predict` is the whole automatic path: it gets an image and settings, nothing else. Positions inside
this module are working pixels (see `rulings`); returned tables are in pixels of the original image.
"""

import time
from dataclasses import dataclass, field, replace
from itertools import pairwise
from pathlib import Path

import cv2
import numpy as np

from htr_tables.contracts import Boundary, Prediction, Table
from htr_tables.rulings import (
    BANDS,
    WIDTH,
    Candidate,
    Evidence,
    ImageParams,
    Masks,
    Scores,
    band_centres,
    find_masks,
    pick_lines,
    read_grey,
    refine,
    score_lines,
    shrink,
    summarise,
)

ADAPTIVE = ImageParams()
RIDGE = ImageParams(ridge=True)
WEAKEST = 0.15  # candidates with less support than this are not even listed


@dataclass(frozen=True)
class M0Params:
    image: ImageParams = ADAPTIVE
    peak: float = 0.5  # share of the table height a column line must cover
    area: float = 0.05  # smallest table, share of the page


@dataclass(frozen=True)
class M0PlusParams:
    image: ImageParams = RIDGE
    support: float = 0.4  # share of the table height that a ruling must cover
    relative: float = 0.6  # the same, relative to the better rulings of the page
    gap: int = 10  # closest distance between two rulings
    twin: float = 0.8  # support relative to a stronger ruling within 2 gaps, to be kept
    slant: float = 0.03  # largest departure from the slant expected at that place
    beyond: float = 0.6  # an outer line covering this much above and below is a paper edge
    empty: float = 0.3  # an outer column with less than this share of the usual ink is margin
    open_ink: float = 0.3  # ink beyond the last ruling, relative to the table: an open column
    repeat: float = 0.35  # an opening is two tables if its halves' inner lines agree this much
    fold: float = 0.02  # price, in agreement, of every ruling dropped at the fold
    contact: float = 0.0  # crossing rulings beside the line, relative to the table
    # Switches for ablations
    guided: bool = True  # search again close to the slant of the page
    refit: bool = True  # least-squares fit of every line
    tilted: bool = True  # allow slanted lines at all
    broken: bool = True  # add up the pieces of a ruling, instead of taking the longest one


@dataclass(frozen=True)
class Line:
    """One candidate with its diagnostic signals. None of them is a calibrated probability."""

    position: float  # at half the page height
    slope: float
    support: float  # share of the table height covered by ruling
    beyond: float  # the same above and below the table
    contacts: float  # horizontal rulings beside the line, relative to the table
    accepted: bool
    reason: str  # why it was rejected, or "paper_edge" when it closes an open column


@dataclass(frozen=True)
class Slant:
    """Expected slope of a ruling as a linear function of its place on the page."""

    change: float
    middle: float

    def at[T: (float, np.ndarray)](self, position: T) -> T:
        return self.change * (position / WIDTH - 0.5) + self.middle


@dataclass
class Diagnosis:
    """What was seen and decided on one page, in working pixels."""

    lines: list[Line] = field(default_factory=list)
    top: float = 0.0
    bottom: float = 0.0
    slant: float = 0.0  # median slope of the accepted lines
    agreement: float | None = None  # likeness of the two halves of an opening
    paper: tuple[float, float] = (0.0, float(WIDTH))
    layout: str = ""  # one table, two tables, or empty
    failure: str = ""


def m0(masks: Masks, params: M0Params) -> list[Table]:
    """Connected rulings give the tables; the vertical projection of each gives its columns."""
    height, width = masks.grey.shape
    lines = cv2.morphologyEx(
        cv2.max(masks.vertical, masks.horizontal), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)
    )
    count, _, stats, _ = cv2.connectedComponentsWithStats(lines)
    sx, sy = masks.scale
    tables = []
    for left, top, w, h, _ in sorted(stats[1:count].tolist()):
        if w * h < params.area * width * height or w < 16 or h < 8:
            continue
        cover = (masks.vertical[top : top + h, left : left + w] > 0).mean(0)
        edges = np.flatnonzero(np.diff(np.r_[False, cover >= params.peak, False]))
        middles = [(a + b) / 2 for a, b in edges.reshape(-1, 2).tolist()]
        x0, y0, x1, y1 = left * sx, top * sy, (left + w) * sx, (top + h) * sy
        inner = [(left + m) * sx for m in middles if 8 <= m <= w - 8]  # not the outer sides
        tables.append(
            Table(
                ((x0, y0), (x1, y0), (x1, y1), (x0, y1)),
                tuple(Boundary((x, y0), (x, y1)) for x in inner),
            )
        )
    return tables


def m0_plus(
    evidence: Evidence, params: M0PlusParams, scores: Scores | None = None
) -> tuple[list[Table], Diagnosis]:
    """`scores` may be given when several settings are tried on the same evidence."""
    diagnosis = Diagnosis(paper=paper_edges(evidence))
    scores = scores or score_lines(evidence)
    upright = None if params.tilted else np.zeros(WIDTH)
    candidates = pick_lines(scores, WEAKEST, params.gap, upright)
    central = [c for c in candidates if 0.1 < c.position / WIDTH < 0.9]
    best = max((float(c.support.mean()) for c in central), default=0.0)
    strong = [c for c in central if c.support.mean() > min(0.4, 0.7 * best)] if best > 0.25 else []
    if not strong:
        diagnosis.failure = "no_rulings"
        return [], diagnosis
    first, last = _extent(strong)
    if last - first < 3:
        diagnosis.failure = "rulings_too_short"
        return [], diagnosis
    rows = slice(first, last + 1)
    band = evidence.height / BANDS
    diagnosis.top, diagnosis.bottom = first * band, (last + 1) * band

    expected = _slant(candidates, [_support(c, rows, params) for c in candidates])
    if params.guided and params.tilted:
        slants = expected.at(np.arange(WIDTH))
        candidates = pick_lines(scores, WEAKEST, params.gap, slants, params.slant)
    if params.refit:
        candidates = _apart([refine(refine(c, evidence), evidence) for c in candidates], params.gap)
    if not candidates:
        diagnosis.failure = "no_rulings"
        return [], diagnosis

    lines = _suppress_twins(_judge(evidence, candidates, rows, expected, params), params)
    diagnosis.lines = lines = _trim(evidence, lines, rows, params)
    kept = [line for line in lines if line.accepted]
    if not kept:
        diagnosis.failure = "all_lines_rejected"
        return [], diagnosis
    diagnosis.slant = float(np.median([line.slope for line in kept]))
    kept = _close_open_columns(evidence, kept, rows, diagnosis.paper, expected, params)
    if len(kept) < 2:
        diagnosis.failure = "one_line_only"
        return [], diagnosis
    return [
        _table(evidence, part, diagnosis) for part in _split(evidence, kept, diagnosis, params)
    ], (diagnosis)


def paper_edges(evidence: Evidence) -> tuple[float, float]:
    """Where the paper starts and ends sideways: the first columns nearly as bright as the page."""
    level = 0.6 * float(np.median(evidence.brightness))
    bright = np.flatnonzero((evidence.brightness > level).mean(0) > 0.5)
    return (float(bright[0]), float(bright[-1] + 1)) if len(bright) else (0.0, float(WIDTH))


def _extent(lines: list[Candidate]) -> tuple[int, int]:
    """First and last band of the table: where most of the strong rulings start and stop."""
    covered = [np.flatnonzero(line.support > 0.5) for line in lines]
    covered = [c for c in covered if len(c)]
    if not covered:
        return 0, BANDS - 1
    return int(np.median([c[0] for c in covered])), int(np.median([c[-1] for c in covered]))


def _apart(lines: list[Candidate], gap: int) -> list[Candidate]:
    """Two candidates on one thick ruling end in the same place once fitted: keep the stronger."""
    kept: list[Candidate] = []
    for line in sorted(lines, key=lambda c: (-float(c.support.mean()), c.position)):
        if all(abs(line.position - other.position) >= gap for other in kept):
            kept.append(line)
    return sorted(kept, key=lambda c: c.position)


def _support(line: Candidate, rows: slice, params: M0PlusParams) -> float:
    covered = line.support[rows]
    if params.broken:
        return float(covered.mean())
    ends = np.flatnonzero(np.diff(np.r_[False, covered > 0.5, False])).reshape(-1, 2)
    return max((float(covered[a:b].sum()) for a, b in ends), default=0.0) / len(covered)


def _slant(candidates: list[Candidate], support: list[float]) -> Slant:
    """Slope as a linear function of position, fitted twice so that stray lines drop out."""
    x = np.array([c.position for c in candidates]) / WIDTH - 0.5
    y = np.array([c.slope for c in candidates])
    good = np.array(support) > 0.5
    model = np.array([0.0, float(np.median(y[good])) if good.any() else 0.0])
    for limit in (0.02, 0.01):
        close = good & (np.abs(np.polyval(model, x) - y) < limit)
        if close.sum() >= 4:
            model = np.polyfit(x[close], y[close], 1, w=np.array(support)[close] ** 2)
    return Slant(float(model[0]), float(model[1]))


def _judge(
    evidence: Evidence,
    candidates: list[Candidate],
    rows: slice,
    expected: Slant,
    params: M0PlusParams,
) -> list[Line]:
    """Accept or reject every candidate on its own signals."""
    outside = np.r_[0 : max(0, rows.start - 1), min(BANDS, rows.stop + 1) : BANDS]
    usual = float(np.median(evidence.crossing[rows].mean(0))) + 1e-3
    support = [_support(c, rows, params) for c in candidates]
    level = max(params.support, params.relative * float(np.quantile(support, 0.75)))
    paper = paper_edges(evidence)
    lines = []
    for c, s in zip(candidates, support, strict=True):
        contacts = _beside(evidence, evidence.crossing, c, rows) / usual
        reason = ""
        if s < level:
            reason = "weak_support"
        elif abs(c.slope - expected.at(c.position)) > params.slant:
            reason = "odd_slant"
        elif not paper[0] - 2 <= c.position <= paper[1] + 2:
            reason = "outside_paper"
        elif contacts < params.contact:
            reason = "no_crossing"
        beyond = float(c.support[outside].mean()) if len(outside) else 0.0
        lines.append(Line(c.position, c.slope, s, beyond, contacts, not reason, reason))
    return lines


def _beside(evidence: Evidence, values: np.ndarray, line: Candidate, rows: slice) -> float:
    """Mean value in the strips on both sides of a slanted line; the larger one counts."""
    path = line.position + line.slope * (band_centres(evidence) - evidence.height / 2)
    index = np.arange(BANDS)[:, None]
    sides = []
    for offsets in (np.arange(-22, -7), np.arange(8, 23)):
        columns = np.clip(np.rint(path[:, None] + offsets).astype(int), 0, WIDTH - 1)
        sides.append(float(values[index, columns][rows].mean()))
    return max(sides)


def _suppress_twins(lines: list[Line], params: M0PlusParams) -> list[Line]:
    """Writing beside a ruling often forms a weaker line parallel to it."""
    result = []
    for line in lines:
        stronger = max(
            (
                other.support
                for other in lines
                if other.accepted and 0 < abs(other.position - line.position) < 2 * params.gap
            ),
            default=0.0,
        )
        weak = line.accepted and line.support < params.twin * stronger
        result.append(replace(line, accepted=False, reason="twin") if weak else line)
    return result


def _column(line: Line) -> int:
    """Index of the pixel column under a line; a fitted line can end just outside the image."""
    return min(WIDTH - 1, max(0, int(line.position)))


def _trim(evidence: Evidence, lines: list[Line], rows: slice, params: M0PlusParams) -> list[Line]:
    """Drop paper edges and margins from the outside in, until a side looks like a table side."""
    lines = list(lines)
    filled = (evidence.ink + evidence.crossing)[rows].mean(0)
    dark = 0.6 * float(np.median(evidence.brightness[rows]))
    down = band_centres(evidence)[rows] - evidence.height / 2
    index = np.arange(BANDS)[rows][:, None]
    for inwards in (1, -1):
        order = [i for i, line in enumerate(lines) if line.accepted][::inwards]
        if len(order) < 4:
            continue
        a, b = sorted(_column(lines[i]) for i in (order[0], order[-1]))
        usual = float(np.median(filled[a : b + 1])) + 1e-6
        for i, following in list(pairwise(order))[: len(order) // 2]:
            line = lines[i]
            a, b = sorted(_column(lines[j]) for j in (i, following))
            path = np.rint(line.position + line.slope * down).astype(int)[:, None]
            columns = np.clip(path + inwards * np.arange(6, 16), 0, WIDTH - 1)
            if line.beyond > params.beyond:
                reason = "runs_past_table"
            elif float(evidence.brightness[index, columns].mean()) < dark:
                reason = "dark_inside"
            elif (
                float(filled[min(a + 4, WIDTH - 1) : max(b - 3, a + 5)].mean())
                < params.empty * usual
            ):
                reason = "empty_outer_column"
            else:
                break
            lines[i] = replace(line, accepted=False, reason=reason)
    return lines


def _close_open_columns(
    evidence: Evidence,
    kept: list[Line],
    rows: slice,
    paper: tuple[float, float],
    expected: Slant,
    params: M0PlusParams,
) -> list[Line]:
    """Tables often leave an outer side unruled. If there is writing, the paper edge closes it."""
    filled = (evidence.ink + evidence.crossing)[rows].mean(0)
    usual = float(np.median(filled[_column(kept[0]) : _column(kept[-1]) + 1])) + 1e-6
    ends: list[list[Line]] = []
    for edge, line in zip(paper, (kept[0], kept[-1]), strict=True):
        a, b = sorted((int(edge), _column(line)))
        wide = b - a >= 0.02 * WIDTH
        written = wide and float(filled[a + 6 : b - 6].mean()) >= params.open_ink * usual
        added = Line(edge, expected.at(edge), 0.0, 0.0, 0.0, True, "paper_edge")
        ends.append([added] if written else [])
    return [*ends[0], *kept, *ends[1]]


def _split(
    evidence: Evidence, kept: list[Line], diagnosis: Diagnosis, params: M0PlusParams
) -> list[list[Line]]:
    """One table, or the two tables of an opening, cut where both halves look most alike."""
    diagnosis.layout = "one table"
    if evidence.size[0] < 1.1 * evidence.size[1]:  # a single page, not an opening
        return [kept]
    middle = (kept[0].position + kept[-1].position) / 2
    near = [i for i, line in enumerate(kept) if abs(line.position - middle) <= 0.06 * WIDTH]
    options = []
    for i in near:  # last line of the left table
        for j in near:  # first line of the right table; lines between them are the fold
            wide = kept[j].position - kept[i].position
            if 0 <= wide <= 0.06 * WIDTH and i >= 1 and len(kept) - j >= 2:
                left, right = ([k.position for k in part] for part in (kept[: i + 1], kept[j:]))
                alike = agreement(left, right)
                price = params.fold * (2 if i == j else j - i - 1)
                options.append((alike - price, alike, i, j))
    if not options:
        return [kept]
    _, diagnosis.agreement, i, j = max(options, key=lambda o: o[0])
    if diagnosis.agreement < params.repeat:
        return [kept]
    diagnosis.layout = "two tables"
    return [kept[: i + 1], kept[j:]]


def agreement(left: list[float], right: list[float], tolerance: float = 0.03) -> float:
    """F1 between the inner lines of two tables, each scaled to run from 0 to 1.

    The outer lines are left out: after scaling they always agree, which would make any two
    tables with few columns look alike.
    """
    a, b = ([(x - side[0]) / (side[-1] - side[0]) for x in side[1:-1]] for side in (left, right))
    if not a and not b:
        return 1.0
    i = j = hits = 0
    while i < len(a) and j < len(b):
        if abs(a[i] - b[j]) <= tolerance:
            hits, i, j = hits + 1, i + 1, j + 1
        elif a[i] < b[j]:
            i += 1
        else:
            j += 1
    return 2 * hits / (len(a) + len(b))


def _table(evidence: Evidence, lines: list[Line], diagnosis: Diagnosis) -> Table:
    sx, sy = evidence.size[0] / WIDTH, evidence.size[1] / evidence.height
    top, bottom = diagnosis.top, diagnosis.bottom
    ends = []
    for line in lines:
        above, below = (
            line.position + line.slope * (y - evidence.height / 2) for y in (top, bottom)
        )
        ends.append(Boundary((above * sx, top * sy), (below * sx, bottom * sy)))
    left, right = ends[0], ends[-1]
    return Table((left.top, right.top, right.bottom, left.bottom), tuple(ends[1:-1]))


def predict(
    path: Path, page_id: str, params: M0Params | M0PlusParams
) -> tuple[Prediction, Diagnosis]:
    """Image in, tables out. A page without a usable table gives an explicit failure."""
    start = time.perf_counter()
    image = read_grey(path)
    return predict_grey(image, page_id, params, start=start)


def predict_grey(
    image: np.ndarray, page_id: str, params: M0Params | M0PlusParams, *, start: float | None = None
) -> tuple[Prediction, Diagnosis]:
    """Run the same detector on a decoded greyscale page. Path-based timings include decoding."""
    if start is None:
        start = time.perf_counter()
    masks = find_masks(shrink(image), (image.shape[1], image.shape[0]), params.image)
    if isinstance(params, M0Params):
        method, tables, diagnosis = "M0", m0(masks, params), Diagnosis()
        diagnosis.failure = "" if tables else "no_connected_rulings"
    else:
        method = "M0+"
        tables, diagnosis = m0_plus(summarise(masks), params)
    prediction = Prediction(
        page_id=page_id,
        width=image.shape[1],
        height=image.shape[0],
        method=method,
        setting="R",
        tables=tuple(tables),
        decision="direct" if tables else "failed",
        reason="" if tables else "extraction_failed",
        seconds=time.perf_counter() - start,
    )
    return prediction, diagnosis
