"""The left part of a Stockholm ward ledger, read by classical image processing.

SOURCE-SPECIFIC. It knows one printed form (`LedgerForm`) and is no general method: nothing in the
M0 to M6 chain may import it, and a result of it is never zero-shot.

Ported from `ledger_table.py` (method v3) of the owner's swedish-historical-htr at `b791713`; see
docs/engineering.md. Same arithmetic, so stored results can be repeated exactly. New here: the form
is data, and the answer is a `CellPage`.

1. Columns: a template of offsets is laid over the vertical rulings in four bands.
2. Header: the strongest double rule gives the first row line.
3. Rows: printed row numbers predict where the rulings lie, and one chain is chosen for all rows.
   Lines that strike out entries are often stronger than the rulings; the numbers are not moved.
4. Cells: confidence from the lines; separate flags for what is written.
"""

import argparse
import itertools
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path

import cv2
import numpy as np

from htr_tables.cells import CellPage, Flag, Grid, Provenance, RowLine, build
from htr_tables.contracts import Boundary, Table

VERSION = "ledger-v3"


class LedgerError(ValueError):
    """The page does not look like the form."""


@dataclass(frozen=True)
class LedgerForm:
    """Measures of one printed form at one scan resolution, in pixels."""

    name: str
    boundaries: tuple[int, ...]  # offsets from the line between columns 1 and 2
    rows: int
    first_row: float  # height of row 1, which is taller
    dates: tuple[int, int]  # boundaries left and right of the date columns
    quiet: tuple[tuple[int, int], ...]  # pairs of boundaries with little writing between them
    double_rule: tuple[int, int] = (15, 25)  # distance within the rule above the header
    header: tuple[int, int] = (100, 130)  # from there to the first row line
    pitch: tuple[int, int] = (40, 52)  # searched height of a row
    search: int = 1100  # the template lies left of this


# Measured on folios of ledger 07393 at 100 pixels per inch. Boundaries 0 to 7 enclose columns 1-7.
WARD_LEDGER = LedgerForm("stockholm-ward-ledger-1878", (-618, 0, 93, 125, 173, 220, 246, 273), 27,
                         58.0, dates=(3, 6), quiet=((1, 2), (4, 7)))  # fmt: skip


@dataclass
class Line:
    """x = at + lean * y for a column, y = at + lean * x for a row."""

    at: float
    lean: float
    bands: int  # in how many bands the ruling was seen; 0: interpolated
    spread: float = 0.0

    def __call__(self, t: float) -> float:
        return self.at + self.lean * t


@dataclass
class Found:
    columns: list[Line]
    rows: list[Line]
    pitch: float
    doubts: dict[int, set[str]]  # row line: why it is doubted
    numbers: np.ndarray  # centres of the printed row numbers
    offset: float | None  # from a number to its ruling


def embedded_images(pdf: Path) -> list[bytes]:
    """The one picture of each PDF page, byte for byte. Rendering would resample it."""
    import pypdf  # the extra `registers`

    pages = []
    for number, page in enumerate(pypdf.PdfReader(pdf).pages, 1):
        images = list(page.images)
        if len(images) != 1:
            raise LedgerError(f"{pdf.name} page {number}: {len(images)} images, not one")
        pages.append(bytes(images[0].data or b""))
    return pages


def decode(data: bytes) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise LedgerError("the picture cannot be decoded")
    return image


def _box(width: int, height: int) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_RECT, (width, height))


def ink_of(image: np.ndarray) -> np.ndarray:
    grey = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return cv2.adaptiveThreshold(
        grey, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 10
    )


def ruling_masks(ink: np.ndarray, length: int = 40) -> tuple[np.ndarray, np.ndarray]:
    """Horizontal and vertical. Gaps of 9 pixels are closed first, for dotted rulings."""
    closed = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, _box(9, 1))
    return (
        cv2.morphologyEx(closed, cv2.MORPH_OPEN, _box(length, 1)),
        cv2.morphologyEx(ink, cv2.MORPH_OPEN, _box(1, length)),
    )


def _peaks(profile: np.ndarray, least: float, apart: int) -> list[int]:
    p = profile
    seen = [i for i in range(1, len(p) - 1) if p[i] >= least and p[i - 1] <= p[i] >= p[i + 1]]
    keep: list[int] = []
    for i in sorted(seen, key=lambda i: -p[i]):
        if all(abs(i - j) >= apart for j in keep):
            keep.append(i)
    return sorted(keep)


def _nearest(profile: np.ndarray, guess: float, window: int, least: float) -> int | None:
    low, high = max(0, int(guess) - window), min(len(profile), int(guess) + window + 1)
    if low >= high:
        return None
    i = low + int(np.argmax(profile[low:high]))
    return i if profile[i] >= least else None


def _columns(vertical: np.ndarray, form: LedgerForm, bands: int = 4) -> list[Line]:
    offsets, width = form.boundaries, min(vertical.shape[1], form.search)
    edges = np.linspace(300, min(vertical.shape[0] - 20, 1350), bands + 1).astype(int)
    points: list[list[tuple[float, float]]] = [[] for _ in offsets]
    shifts = range(5 - offsets[0], width - offsets[-1] - 5)
    if not shifts:
        raise LedgerError("the picture is too narrow for the form")
    for top, low in itertools.pairwise(edges):
        profile = vertical[top:low, :width].sum(0) / 255 / (low - top)
        smooth = np.convolve(profile, np.ones(5), "same")
        best = max(shifts, key=lambda s: sum(smooth[s + o] for o in offsets))
        for k, offset in enumerate(offsets):
            x = _nearest(smooth, best + offset, 6, 0.6)
            if x is not None:
                points[k].append(((top + low) / 2, float(x)))
    leans = [np.polyfit([y for y, _ in p], [x for _, x in p], 1)[0] for p in points if len(p) > 1]
    lean = float(np.median(leans)) if leans else 0.0
    lines = []
    for k, p in enumerate(points):
        if not p:
            raise LedgerError(f"column boundary {k} not found")
        ys, xs = (np.array(v) for v in zip(*p, strict=True))
        if len(p) == 1:
            lines.append(Line(float(xs[0] - lean * ys[0]), lean, 1))
            continue
        b, a = np.polyfit(ys, xs, 1)
        lines.append(Line(float(a), float(b), len(p), float(np.abs(a + b * ys - xs).max())))
    return lines


def chain(
    profile: np.ndarray,
    starts: dict[int, float],
    steps: Sequence[float],
    window: int,
    weight: float,
    expected: Sequence[float | None] | None = None,
    pull: float = 0.0,
) -> list[int]:
    """Best places for all lines together: evidence, less a penalty on uneven steps and, where a
    place is expected, a capped penalty on the distance to it."""
    score, back = dict(starts), []
    for k, step in enumerate(steps):
        aim = expected[k] if expected is not None else None
        following: dict[int, float] = {}
        came: dict[int, int] = {}
        for y, s in score.items():
            for d in range(int(step) - window, int(step) + window + 1):
                t = y + d
                v = s + (float(profile[t]) if t < len(profile) else 0.0) - weight * (d - step) ** 2
                if aim is not None:
                    v -= pull * min((t - aim) ** 2, 100.0)
                if v > following.get(t, -1e9):
                    following[t], came[t] = v, y
        score = following
        back.append(came)
    path = [max(score, key=lambda y: score[y])]
    for came in reversed(back):
        path.append(came[path[-1]])
    return path[::-1]


def _header(profile: np.ndarray, form: LedgerForm) -> tuple[int, float]:
    seen = _peaks(profile, 0.3, 12)
    near, far = form.double_rule
    pairs = [(profile[p] + profile[q], p) for p in seen for q in seen
             if p < 400 and near <= q - p <= far]  # fmt: skip
    if not pairs:
        raise LedgerError("no double rule above the header")
    top = max(pairs)[1]
    window = profile[top + form.header[0] : top + form.header[1] + 1]
    if not window.size:
        raise LedgerError("the header lies outside the picture")
    first = top + form.header[0] + int(np.argmax(window))
    start = first + 60
    body = profile[start : min(len(profile), start + 20 * 46)]
    body = body - body.mean()
    if len(body) <= form.pitch[1]:
        raise LedgerError("too little of the table is in the picture")
    lags = range(*form.pitch)
    return first, float(max(lags, key=lambda g: float(np.dot(body[:-g], body[g:]))))


def row_numbers(
    ink: np.ndarray, side: Line, first: float, pitch: float, rows: int
) -> tuple[np.ndarray, np.ndarray]:
    """Centres of the printed numbers left of the first column, and how much ink each has."""
    height = ink.shape[0]
    xs = np.round([side(y) for y in range(height)]).astype(int)
    raw = np.array([ink[y, max(0, x - 13) : max(0, x - 3)].sum() / 255 for y, x in enumerate(xs)])
    profile = np.minimum(np.convolve(raw, np.ones(5) / 5, "same"), 4.0)
    starts = {y: float(profile[y]) for y in range(int(first) + 35, min(height, int(first) + 76))}
    if not starts:
        raise LedgerError("no room for rows below the header")
    centres, strength = [], []
    for y in chain(profile, starts, [pitch] * (rows - 1), 8, 0.05):
        low, high = max(0, y - 5), min(height, y + 6)
        w = profile[low:high]
        c = float((np.arange(low, high) * w).sum() / w.sum()) if w.sum() > 0 else float(y)
        centres.append(c)
        strength.append(float(profile[min(height - 1, round(c))]))
    return np.array(centres), np.array(strength)


def number_offset(profile: np.ndarray, numbers: np.ndarray, reach: float = 15.0) -> float | None:
    """From number to ruling: the commonest difference. Strikes lie at a new height in every row,
    rulings do not, so the commonest is safer than the median or the strongest."""
    away = (np.array(_peaks(profile, 0.25, 3), float)[None, :] - numbers[:, None]).ravel()
    away = away[np.abs(away) <= reach]
    if not away.size:
        return None
    places = np.arange(-reach, reach + 0.01, 0.5)
    density = np.exp(-0.5 * (away[None, :] - places[:, None]) ** 2).sum(1)
    best = int(np.argmax(density))
    return float(places[best]) if density[best] >= 8 else None


def _band(mask: np.ndarray, x0: int, x1: int) -> tuple[np.ndarray, float]:
    return mask[:, x0:x1].sum(1) / 255 / max(1, x1 - x0), (x0 + x1) / 2


def jumps(image: np.ndarray, step: int = 40) -> list[int]:
    """Places where the row rulings jump up or down between strips: folds and joined pictures."""
    dark = 255 - cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)
    y0, y1 = 250, min(1350, dark.shape[0] - 1)
    profiles = []
    for x in range(0, dark.shape[1] - step, step):
        p = np.median(dark[y0:y1, x : x + step], axis=1)
        profiles.append(np.clip(p - cv2.blur(p.reshape(-1, 1), (1, 15)).ravel(), 0, None))
    found = []
    for i, (a, b) in enumerate(itertools.pairwise(profiles), 1):

        def fit(s: int, a: np.ndarray = a, b: np.ndarray = b) -> float:
            return float(np.dot(a[10:-10], np.roll(b, s)[10:-10]))

        shift = max(range(-10, 11), key=fit)
        size = float(np.linalg.norm(a) * np.linalg.norm(b)) or 1.0
        if abs(shift) >= 3 and fit(shift) / size >= 0.25:
            found.append(i * step)
    return found


def find(image: np.ndarray, form: LedgerForm = WARD_LEDGER) -> Found:
    """Lines of the form in one picture. Raises LedgerError when the form is not there."""
    ink = ink_of(image)
    flat, upright = ruling_masks(ink)
    columns, height = _columns(upright, form), ink.shape[0]
    middle = height / 2
    bands = [_band(flat, int(columns[a](middle)) + 4, int(columns[b](middle)) - 4)
             for a, b in form.quiet]  # fmt: skip
    first, pitch = _header(np.clip(np.mean([b[0] for b in bands], axis=0), 0, 1), form)
    # Right of the dates, where strikes usually end. It stops before a fold: rows jump there.
    x0 = int(columns[-1](middle)) + 6
    x1 = min([x0 + 200, flat.shape[1], *(j - 4 for j in jumps(image) if j > x0)])
    if x1 - x0 >= 60:
        bands.append(_band(flat, x0, x1))
    profile = np.clip(np.mean([b[0] for b in bands], axis=0), 0, 1)
    numbers, strength = row_numbers(ink, columns[0], first, pitch, form.rows)
    usable = (strength >= 1.0) & (numbers < height - 2)
    offset = number_offset(profile, numbers[usable]) if usable.sum() >= 10 else None
    expected = [float(n + offset) if offset is not None and u else None
                for n, u in zip(numbers, usable, strict=True)]  # fmt: skip
    path = chain(profile, {first: 0.0}, [form.first_row] + [pitch] * (form.rows - 1), 6, 0.02,
                 expected, 0.05)  # fmt: skip
    points = []
    for y in path:
        near = [_nearest(p, y, 3, 0.25) if y < height - 2 else None for p, _ in bands]
        points.append([(b[1], float(n), i) for i, (b, n) in enumerate(zip(bands, near, strict=True))
                       if n is not None])  # fmt: skip
    leans = [np.polyfit([p[0] for p in ps], [p[1] for p in ps], 1)[0]
             for ps in points if len(ps) > 1 and ps[-1][0] - ps[0][0] > 150]  # fmt: skip
    lean = float(np.median(leans)) if leans else 0.0
    centre = float(np.mean([b[1] for b in bands]))
    rows, doubts = [], {}
    for k, (y, ps) in enumerate(zip(path, points, strict=True)):
        why = set()
        if ps:
            at = float(np.median([py - lean * px for px, py, _ in ps]))
            spread = max(abs(py - (at + lean * px)) for px, py, _ in ps)
            rows.append(Line(at, lean, len(ps), round(spread, 1)))
            if spread > 4:
                why.add("bands disagree")
            if [i for _, _, i in ps] == [1]:
                why.add("dates only")
        else:
            rows.append(Line(y - lean * centre, lean, 0))
            why.add("interpolated")
        aim = expected[k - 1] if k else None
        if aim is not None and abs(rows[k](centre) - aim) > 6:
            why.add("number disagrees")
        if y >= height - 2:
            why.add("outside")
        if why:
            doubts[k] = why
    return Found(columns, rows, pitch, doubts, numbers, offset)


# --- what is written ---------------------------------------------------------------------------

LOSS = {"interpolated": 0.3, "bands disagree": 0.3, "number disagrees": 0.4, "dates only": 0.1}
EMPTY = 0.012  # share of ink below which a cell counts as empty
WRITING = (8, -8, 14)  # wider, lower top, lower bottom: clerks wrote on the lower line


def _lines_mask(shape: tuple[int, ...], found: Found) -> np.ndarray:
    mask = np.zeros(shape[:2], np.uint8)
    high, wide = shape[:2]
    for c in found.columns:
        cv2.line(mask, (round(c(0)), 0), (round(c(high)), high), 255, 7)
    for r in found.rows:
        cv2.line(mask, (0, round(r(0))), (wide, round(r(wide))), 255, 7)
    return mask


def writing_box(
    polygon: np.ndarray, size: tuple[int, int]
) -> tuple[int, int, int, int]:  # x0, y0, x1, y1
    """Where the writing of a cell stands: moved down, since tails cross the lower line."""
    (x0, y0), (x1, y1) = np.floor(polygon.min(0)), np.ceil(polygon.max(0))
    side, top, low = WRITING
    return (max(0, int(x0) - side), max(0, int(y0) - top),
            min(size[0], int(x1) + side), min(size[1], int(y1) + low))  # fmt: skip


def cut_strokes(writing: np.ndarray, box: tuple[int, int, int, int], pad: int = 15) -> bool:
    """A stroke that lies mostly inside the box, 40 to 95%, crosses its edge."""
    x0, y0, x1, y1 = box
    left, top = max(0, x0 - pad), max(0, y0 - pad)
    part = writing[top : y1 + pad, left : x1 + pad]
    count, labels, stats, _ = cv2.connectedComponentsWithStats(part, connectivity=8)
    inside = np.zeros(labels.shape, bool)
    inside[y0 - top : y1 - top, x0 - left : x1 - left] = True
    for i in range(1, count):
        area = stats[i, cv2.CC_STAT_AREA]
        if area >= 15 and 0.4 <= ((labels == i) & inside).sum() / area < 0.95:
            return True
    return False


def second_entry(writing: np.ndarray, found: Found, row: int, form: LedgerForm) -> float:
    """Share of the date columns with ink 3 to 16 pixels below row `row` (from 1). A second person
    of the same printed row was written there. Long tails and strikes count too, so this only asks
    for a look; a row is never divided."""
    if row >= form.rows:
        return 0.0
    low = found.rows[row]
    x0, x1 = (int(found.columns[k](low.at)) for k in form.dates)
    hits = 0
    for x in range(x0 + 3, x1 - 3):
        a, b = int(low(x) + 3), int(low(x) + 16)
        hits += bool(0 <= a < b <= writing.shape[0] and writing[a:b, x].any())
    return hits / max(1, x1 - x0 - 6)


def struck(ink: np.ndarray, found: Found, row: int) -> bool:
    """A stroke of 150 pixels or more inside column 1 of the row, away from the rulings."""
    top, low = found.rows[row - 1], found.rows[row]
    ends = [(c, _cross(r, c)) for r in (top, low) for c in found.columns[:2]]
    corners = np.array([(c(y), y) for c, y in ends], np.float32)
    (left, high), (right, deep) = corners.min(0), corners.max(0)
    x0, x1, y0, y1 = int(left) + 10, int(right) - 10, int(high) + 7, int(deep) - 7
    if x1 - x0 < 150 or y1 <= y0:
        return False
    return bool(cv2.morphologyEx(ink[y0:y1, x0:x1], cv2.MORPH_OPEN, _box(150, 1)).any())


def _cross(row: Line, column: Line) -> float:
    return (row.at + row.lean * column.at) / (1 - row.lean * column.lean)


def _ink_share(ink: np.ndarray, rulings: np.ndarray, polygon: np.ndarray) -> float:
    q = polygon.astype(np.float32).copy()
    q[[0, 1], 1] -= WRITING[1]
    q[[2, 3], 1] += WRITING[2]
    mask = np.zeros(ink.shape, np.uint8)
    cv2.fillConvexPoly(mask, q.astype(np.int32), 255)
    free = cv2.bitwise_and(mask, cv2.bitwise_not(rulings))
    area = int(free.sum() / 255)
    return float(cv2.bitwise_and(ink, free).sum() / 255 / area) if area else 0.0


def read_page(
    image: np.ndarray, page_id: str, document_id: str, form: LedgerForm = WARD_LEDGER
) -> CellPage:
    """Cells of columns 1 to 7. Confidence is about the lines; 0.8 or more counts as consistent.

    Consistent is not correct: v3 has accepted a cell with a wrong line without any sign of it.
    """
    found = find(image, form)
    high, wide = image.shape[:2]
    ink = ink_of(image)
    rulings = _lines_mask(ink.shape, found)
    writing = cv2.bitwise_and(ink, cv2.bitwise_not(rulings))
    lines = tuple(RowLine((0.0, r(0)), (float(wide), r(wide))) for r in found.rows)
    ends = [(_cross(found.rows[0], c), _cross(found.rows[-1], c)) for c in found.columns]
    sides = [((c(a), a), (c(b), b)) for c, (a, b) in zip(found.columns, ends, strict=True)]
    outline = (sides[0][0], sides[-1][0], sides[-1][1], sides[0][1])
    table = Table(outline, tuple(Boundary(*s) for s in sides[1:-1]))
    cells, refused = build([Grid(table, lines)], (wide, high))
    done = []
    for cell in cells:
        row, polygon = cell.row + 1, np.array(cell.polygon, np.float32)
        sure = 1.0
        for k in (row - 1, row):
            sure -= sum(LOSS.get(w, 0.0) for w in found.doubts.get(k, ()))
            sure -= 0.1 if found.rows[k].bands == 1 else 0.0
        sure -= 0.2 * sum(found.columns[k].spread > 3 for k in (cell.col, cell.col + 1))
        tall = float(np.mean([polygon[3, 1] - polygon[0, 1], polygon[2, 1] - polygon[1, 1]]))
        flags: set[Flag] = set()
        if abs(tall - (form.first_row if row == 1 else found.pitch)) > 6:
            sure -= 0.3
            flags.add("odd_height")
        (x0, y0), (x1, y1) = np.floor(polygon.min(0)), np.ceil(polygon.max(0))
        if y1 > high - 1 or y0 < 0 or x0 < 0 or x1 > wide - 1:
            sure = 0.0
            flags.add("outside_image")
        else:
            if cut_strokes(writing, writing_box(polygon, (wide, high))):
                flags.add("cut_writing")
            if second_entry(writing, found, row, form) >= 0.3:
                flags.add("possible_second_entry")
            if struck(ink, found, row):
                flags.add("struck_through")
            if _ink_share(ink, rulings, polygon) < EMPTY:
                flags.add("little_ink")
        sure = max(0.0, round(sure, 2))
        if sure < 0.8:
            flags.add("uncertain_row")
        done.append(replace(cell, confidence=sure, flags=tuple(sorted(flags))))
    source = Provenance(VERSION, form.name)
    return CellPage(page_id, document_id, wide, high, "predicted", source, (Grid(table, lines),),
                    tuple(done), refused)  # fmt: skip


def main() -> None:
    from htr_tables.cells import to_json
    from htr_tables.registry import root

    parser = argparse.ArgumentParser(description="Cells of the ward ledger, columns 1 to 7")
    parser.add_argument("--out", type=Path, default=Path("runs/ledger-07393"))
    args = parser.parse_args()
    pdf = root("rotemansarkivet") / "rotemansarkivet-78-79.pdf"
    args.out.mkdir(parents=True, exist_ok=True)
    for folio, data in enumerate(embedded_images(pdf)[1:], 1):  # page 1 is the cover
        page = read_page(decode(data), f"07393-f{folio:03d}", "SE_SSA_0032-H07393")
        (args.out / f"{page.page_id}.json").write_text(to_json(page), "utf-8", newline="\n")
        sure = sum((c.confidence or 0) >= 0.8 for c in page.cells)
        print(f"{page.page_id}: {len(page.cells)} cells, {sure} with consistent lines")


if __name__ == "__main__":
    main()
