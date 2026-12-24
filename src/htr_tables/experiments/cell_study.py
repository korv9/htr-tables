"""Cells from predicted columns, with annotated and with automatic rows. Output: `runs/1.5.5`.

grids     evidence for rows on every page, on the tables of M6b-P4 and (oracle) on annotated ones
rows      for each outer fold: fit on three folds, choose settings on the inner fold, apply
score     every configuration against the annotated cells of every page
harm      one simulated error at a time in annotated grids
quality   which found cells can be trusted: rules and a small model
loose     the same for a looser target, after the fact
isolate   repeats automatic pages while annotation files cannot be opened

Names of configurations say what they were given: anything with `oracle` used true coordinates.
"""

import argparse
import json
import time
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from functools import lru_cache
from itertools import product
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.benchmark import truths
from htr_tables.cell_metrics import (
    FOREIGN,
    LEVELS,
    CellMatch,
    Cells,
    match_cells,
    match_spans,
    overlaps,
    page_grits,
    paired,
)
from htr_tables.cell_metrics import area as area_of
from htr_tables.cell_truth import FEW, row_count, row_lines, true_cells, unused
from htr_tables.cells import Grid, RowLine, build
from htr_tables.contracts import Boundary, GroundTruth, Prediction, Table, prediction_from_dict
from htr_tables.experiments.common import (
    at_once,
    close_annotations,
    image_files,
    load_pickle,
    quiet_worker,
    save_pickle,
)
from htr_tables.experiments.partition_report import seen_pages
from htr_tables.experiments.retrieval_study import world
from htr_tables.fusion import middle_of
from htr_tables.geometry import iou
from htr_tables.layouts import _at as place_at
from htr_tables.rows import (
    RowEvidence,
    RowParams,
    features,
    find_rows,
    grid,
    read_rows,
    worth,
)
from htr_tables.rulings import read_grey
from htr_tables.splits import FOLDS

RUNS = Path("runs/1.5.5")
DATA = Path("data/finnish-migration")
WORKERS = 8
RULES = ("R0", "R1", "R2")
KINDS = (*RULES, "R3")
MAIN = "P4 + R3"
SURE = 0.75  # IoU of a correct cell
SAME = 0.5  # IoU from which two cells count as the same place
NEAR = 0.01  # two methods agree on a line within this share of the table width


def inner_of(held: int) -> int:
    return (held + 1) % FOLDS


def settings(kind: str) -> list[RowParams]:
    """All that may be chosen from, simplest first. At most 24 per method and fold."""
    if kind == "R0":
        return [
            RowParams("R0", p, shift=s) for p, s in product((0.3, 0.4, 0.5, 0.6), (0, 0.2, 0.27))
        ]
    if kind == "R1":
        return [RowParams("R1", p, c, shift=s)
                for p, c, s in product((0.2, 0.4, 0.6), (0.5, 1.0), (0, 0.2, 0.27))]  # fmt: skip
    if kind == "R2":
        return [RowParams("R2", p, c, w, s) for p, c, w, s in
                product((-0.1, 0.1, 0.3), (0.5, 1.0), (0.5, 1.0), (0.2, 0.27))]  # fmt: skip
    return [RowParams("R3", p, c) for p, c in product((0.5, 0.65, 0.8), (0.3, 0.6, 1.0))]


@lru_cache(maxsize=1)
def annotated() -> list[GroundTruth]:
    """Training pages with their cells. Development and test pages are not read."""
    path = RUNS / "truths.pkl"
    if not path.exists():
        save_pickle(path, truths(DATA, world().records))
    return load_pickle(path)


def _lines(path: str) -> list[Prediction]:
    rows = [prediction_from_dict(json.loads(v))
            for v in Path(path).read_text("utf-8").splitlines()]  # fmt: skip
    found = {p.page_id: p for p in rows}
    return [found[r.page_id] for r in world().records]


@lru_cache(maxsize=1)
def columns() -> dict[str, list[tuple[Table, ...]]]:
    """Stored out-of-fold tables of the methods compared. Nothing is predicted again."""
    outer = load_pickle(Path("runs/1.5.4/outer.pkl"))
    each = range(len(world().records))
    result = {"M0+": [p.tables for p in _lines("runs/1.2/M0+-oof.jsonl")],
              "M3": [p.tables for p in _lines("runs/1.5/M3-oof.jsonl")]}  # fmt: skip
    for name, stored in (("M6b", "P0"), ("P4", "P4")):
        result[name] = [outer[i]["answers"][stored][0].tables for i in each]
    return result


# ---------------------------------------------------------------- rows


def _look(job: tuple[Path, tuple[Table, ...], tuple[Table, ...]]) -> tuple:
    cv2.setNumThreads(1)
    path, ours, real = job
    grey = read_grey(path)
    return [read_rows(grey, t) for t in ours], [read_rows(grey, t) for t in real]


def grids(out: Path) -> None:
    images, records = image_files(), world().records
    jobs = [(images[r.page_id], columns()["P4"][i], annotated()[i].tables)
            for i, r in enumerate(records)]  # fmt: skip
    with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
        found = list(pool.map(_look, jobs, chunksize=8))
    save_pickle(out / "evidence.pkl", {"P4": [f[0] for f in found], "true": [f[1] for f in found]})


def examples(pages: Sequence[int], evidence: Sequence[Sequence[RowEvidence]]) -> tuple:
    """Heights in training tables, labelled: at an annotated row line or not.

    Heights near a line but not at it are left out, as are the unused parts of tables.
    """
    x, y, rng = [], [], np.random.default_rng(0)
    for i in pages:
        tables = annotated()[i].tables
        for t, p in paired(tables, columns()["P4"][i]):
            if row_count(tables[t]) < FEW:
                continue
            e = evidence[i][p]
            at = np.array([e.from_image(v) for v in row_lines(tables[t])])
            heights = np.arange(e.height) + 0.5
            far = np.abs(heights[:, None] - at).min(1) / e.pitch
            use = np.ones(e.height, bool)
            for r in unused(tables[t]):
                use &= (heights < at[r] + 0.2 * e.pitch) | (heights > at[r + 1] - 0.2 * e.pitch)
            line = far < 0.08
            use &= line | ((far > 0.12) & (rng.random(e.height) < 0.12))
            x.append(features(e)[use])
            y.append(line[use])
    return np.concatenate(x), np.concatenate(y)


def row_hits(i: int, found: Sequence[Grid]) -> tuple[int, int, int]:
    """Rows found at the level, annotated rows and rows found. Unused parts do not count."""
    truth = annotated()[i].tables
    hits = 0
    pairs = paired(truth, [g.table for g in found])
    for t, p in pairs:
        real, ours = _spans(truth[t], row_lines(truth[t])), _spans(truth[t], found[p].lines)
        ours, real = _asked(ours, real, unused(truth[t]))
        hits += sum(v >= SURE for _, _, v in match_spans(real, ours))
    return hits, *_row_totals(truth, found)


def _spans(table: Table, lines: Sequence[RowLine]) -> np.ndarray:
    """Rows as intervals of height, at the middle of the annotated table."""
    middle = (table.outline[0][0] + table.outline[1][0]) / 2
    y = np.array([v.at(middle) for v in lines])
    return np.stack([y[:-1], y[1:]], axis=1) if len(y) > 1 else np.zeros((0, 2))


def _asked(ours: np.ndarray, real: np.ndarray, rest: set[int]) -> tuple[np.ndarray, np.ndarray]:
    for r in rest:
        shared = np.minimum(ours[:, 1], real[r, 1]) - np.maximum(ours[:, 0], real[r, 0])
        ours = ours[shared <= 0.5 * np.ptp(ours, 1)]
    return ours, real[[r for r in range(len(real)) if r not in rest]]


def _f1(counts: np.ndarray) -> float:
    return float(2 * counts[:, 0].sum() / max(1, counts[:, 1:].sum()))


def _fold(job: tuple[int, Path]) -> dict[str, Any]:
    from sklearn.ensemble import HistGradientBoostingClassifier

    held, out = job
    records, inner, tables = world().records, inner_of(held), columns()["P4"]
    stored = load_pickle(out / "evidence.pkl")
    ours, real = stored["P4"], stored["true"]
    where = {k: [i for i, r in enumerate(records) if r.fold == k] for k in range(FOLDS)}
    learn = [i for k in range(FOLDS) if k not in (held, inner) for i in where[k]]
    x, y = examples(learn, ours)
    model = HistGradientBoostingClassifier(max_iter=250, learning_rate=0.08, random_state=0)
    model.fit(x, y)
    printed = np.array([records[i].material == "printed" for i in where[inner]])
    chosen, tried = {}, {}
    for kind in KINDS:
        scores = {}
        memo: dict[tuple, list] = {}
        for p in settings(kind):
            key = (p.shift, p.writing) if kind != "R3" else ()
            if key not in memo:
                memo[key] = [[worth(e, p, model) for e in ours[i]] for i in where[inner]]
            counts = np.array([
                row_hits(i, [grid(t, e, find_rows(e, p, v))
                             for t, e, v in zip(tables[i], ours[i], values, strict=True)])
                for i, values in zip(where[inner], memo[key], strict=True)
            ])  # fmt: skip
            scores[p] = (_f1(counts[printed]) + _f1(counts[~printed])) / 2
        best = max(scores, key=lambda p: scores[p])  # a tie goes to the first listed
        chosen[kind], tried[kind] = best, {str(p): round(v, 4) for p, v in scores.items()}
    pages: dict[int, dict[str, list[Grid]]] = {}
    for i in where[held]:
        pages[i] = {}
        for kind, p in chosen.items():
            pages[i][f"P4 + {kind}"] = _automatic(tables[i], ours[i], p, model)
        pages[i]["oracle columns + R3"] = _automatic(
            annotated()[i].tables, real[i], chosen["R3"], model)  # fmt: skip
    save_pickle(out / f"row-model-{held}.pkl", (chosen["R3"], model))
    return {"held": held, "pages": pages, "tried": tried, "examples": len(y),
            "chosen": {k: asdict(p) for k, p in chosen.items()}}  # fmt: skip


def _automatic(tables: Sequence[Table], evidence: Sequence[RowEvidence], params: RowParams,
               model: Any) -> list[Grid]:  # noqa: ANN401  # fmt: skip
    result = []
    for t, e in zip(tables, evidence, strict=True):
        value = worth(e, params, model)
        result.append(grid(t, e, find_rows(e, params, value), value))
    return result


def rows(out: Path) -> None:
    annotated()
    with ProcessPoolExecutor(at_once(FOLDS, 1.3)) as pool:
        done = list(pool.map(_fold, [(k, out) for k in range(FOLDS)]))
    save_pickle(out / "rows.pkl", {i: p for d in done for i, p in d["pages"].items()})
    text = {d["held"]: {k: d[k] for k in ("chosen", "examples", "tried")} for d in done}
    (out / "row-selection.json").write_text(json.dumps(text, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- scores


def as_cells(found: Sequence[Grid], size: tuple[int, int]) -> tuple[Cells, tuple]:
    cells, refused = build(found, size)
    shape = np.array([c.polygon for c in cells], float).reshape(-1, 4, 2)
    place = np.array([(c.table, c.row, c.col) for c in cells], int).reshape(-1, 3)
    return Cells(shape, place, np.zeros(len(cells), bool)), refused


def with_true_rows(tables: Sequence[Table], truth: Sequence[Table]) -> list[Grid]:
    """Oracle. Every table gets the annotated rows of the table it overlaps most."""
    if not truth:  # a page of headings only: one undivided row
        return [Grid(t, (RowLine(*t.outline[:2]), RowLine(*t.outline[:1:-1]))) for t in tables]
    result = []
    for table in tables:
        best = max(truth, key=lambda t: iou(t.outline, table.outline))
        result.append(Grid(table, row_lines(best)))
    return result


@dataclass(frozen=True)
class Outcome:
    """One page under one configuration. Counts over annotated cells unless said otherwise."""

    true: int  # annotated cells that count
    found: int  # cells found, less those in unused parts
    hits: tuple[int, ...]  # partner with at least LEVELS overlap
    placed: tuple[int, ...]  # of those, table, row and column number right
    linked: int  # SURE overlap, right variable, and its row holds one person
    column_right: int  # among cells with SAME overlap
    row_right: int
    together: int
    foreign: int  # SAME overlap, more than FOREIGN of the crop from other cells
    wrong_variable: int  # SAME overlap, another column number: silent
    wrong_person: int  # SAME overlap, in a row of mostly another person: silent
    missing: int  # no partner, or less than 0.1 overlap
    merged: int  # shares its found cell with another annotated cell, both more than half in it
    split: int  # two or more found cells lie mainly inside it
    refused: int
    overlap: float  # sum of IoU
    grits: float  # twice the similarity, to be divided by true + found
    rows: tuple[tuple[int, int, int], ...]  # hits, true and found, per LEVELS
    columns: tuple[tuple[int, int, int], ...]
    column_index: int  # annotated columns whose partner (SAME) has the same number
    row_index: int
    tables: tuple[int, int]
    histogram: tuple[int, ...]  # annotated cells by IoU, 20 steps


def outcome(truth: GroundTruth, found: Sequence[Grid]) -> tuple[Outcome, CellMatch, Cells, Cells]:
    real = true_cells(truth.tables)
    ours, refused = as_cells(found, (truth.width, truth.height))
    m = match_cells(real, ours)
    use = m.counted
    i, j, shared = overlaps(real.shape, ours.shape)
    inside = shared > 0.5 * area_of(real.shape)[i]
    crowd = np.bincount(j[inside], minlength=len(ours))
    merged = np.zeros(len(real), bool)
    merged[i[inside & (crowd[j] > 1)]] = True
    within = shared > 0.5 * area_of(ours.shape)[j]
    pieces = np.bincount(i[within], minlength=len(real))
    same, sure = m.iou >= SAME, m.iou >= SURE
    tables = [g.table for g in found]
    pairs = paired(truth.tables, tables)
    similar, _, _ = page_grits(real, ours, m.asked, pairs)
    row_counts, column_counts = [[0, 0, 0] for _ in LEVELS], [[0, 0, 0] for _ in LEVELS]
    right_rows = right_columns = 0
    for t, p in pairs:
        table, lines = truth.tables[t], row_lines(truth.tables[t])
        a, b = _asked(_spans(table, found[p].lines), _spans(table, lines), unused(table))
        # `_asked` drops rows, so numbers are compared on the full lists.
        every = match_spans(_spans(table, lines), _spans(table, found[p].lines))
        right_rows += sum(x == y and v >= SAME and x not in unused(table) for x, y, v in every)
        spans = match_spans(b, a)
        middle = (table.outline[0][1] + table.outline[3][1]) / 2
        wide = [np.array([place_at(v, middle) for v in q.boundaries]) for q in (table, tables[p])]
        across = match_spans(*(np.stack([v[:-1], v[1:]], axis=1) for v in wide))
        right_columns += sum(x == y and v >= SAME for x, y, v in across)
        for k, level in enumerate(LEVELS):
            row_counts[k][0] += sum(v >= level for _, _, v in spans)
            column_counts[k][0] += sum(v >= level for _, _, v in across)
    n_rows, m_rows = _row_totals(truth.tables, found)
    for k in range(len(LEVELS)):
        row_counts[k][1:] = [n_rows, m_rows]
        column_counts[k][1:] = [sum(len(t.boundaries) - 1 for t in q)
                                for q in (truth.tables, tables)]  # fmt: skip
    counts = Outcome(
        true=int(use.sum()),
        found=int(m.asked.sum()),
        hits=tuple(int((m.iou[use] >= v).sum()) for v in LEVELS),
        placed=tuple(int((m.placed & (m.iou >= v))[use].sum()) for v in LEVELS),
        linked=int((sure & m.column & m.together)[use].sum()),
        column_right=int((same & m.column)[use].sum()),
        row_right=int((same & m.row)[use].sum()),
        together=int((same & m.together)[use].sum()),
        foreign=int((same & (m.foreign > FOREIGN))[use].sum()),
        wrong_variable=int((same & ~m.column)[use].sum()),
        wrong_person=int((same & ~m.together)[use].sum()),
        missing=int((m.iou[use] < 0.1).sum()),
        merged=int(merged[use].sum()),
        split=int((pieces > 1)[use].sum()),
        refused=len(refused),
        overlap=float(m.iou[use].sum()),
        grits=2 * similar,
        rows=tuple((a, b, c) for a, b, c in row_counts),
        columns=tuple((a, b, c) for a, b, c in column_counts),
        column_index=right_columns,
        row_index=right_rows,
        tables=(len(truth.tables), len(tables)),
        histogram=tuple(np.histogram(m.iou[use], 20, (0, 1 + 1e-9))[0].tolist()),
    )
    return counts, m, real, ours


def _row_totals(truth: Sequence[Table], found: Sequence[Grid]) -> tuple[int, int]:
    pairs = dict(paired(truth, [g.table for g in found]))
    m = sum(len(_asked(_spans(truth[t], found[p].lines), _spans(truth[t], row_lines(truth[t])),
                       unused(truth[t]))[0]) for t, p in pairs.items())  # fmt: skip
    used = set(pairs.values())
    return (sum(row_count(t) - len(unused(t)) for t in truth),
            m + sum(g.rows for p, g in enumerate(found) if p not in used))  # fmt: skip


def _score(job: tuple[GroundTruth, dict[str, list[Grid]]]) -> dict[str, Outcome]:
    truth, found = job
    return {name: outcome(truth, g)[0] for name, g in found.items()}


def score(out: Path) -> None:
    automatic = load_pickle(out / "rows.pkl")
    names = {"M0+": "B: M0+", "M3": "C: M3", "M6b": "D: M6b", "P4": "E: P4"}
    jobs = []
    for i, truth in enumerate(annotated()):
        found = {"A: oracle rows + oracle columns": [Grid(t, row_lines(t)) for t in truth.tables]}
        for method, name in names.items():
            found[f"oracle rows + {name}"] = with_true_rows(columns()[method][i], truth.tables)
        jobs.append((truth, found | automatic[i]))
    with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
        save_pickle(out / "scores.pkl", list(pool.map(_score, jobs, chunksize=8)))


# ---------------------------------------------------------------- simulated errors


def _shifted(b: Boundary, by: float) -> Boundary:
    return Boundary((b.top[0] + by, b.top[1]), (b.bottom[0] + by, b.bottom[1]))


def _between(a: Boundary, b: Boundary) -> Boundary:
    mix = [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
           for p, q in ((a.top, b.top), (a.bottom, b.bottom))]  # fmt: skip
    return Boundary(mix[0], mix[1])


def _tables_of(sides: Sequence[Boundary]) -> Table:
    a, b = sides[0], sides[-1]
    return Table((a.top, b.top, b.bottom, a.bottom), tuple(sides[1:-1]))


def simulate(name: str, truth: GroundTruth, rng: np.random.Generator) -> list[Grid] | None:
    """Annotated grids with one error at a random place, or None if the page has no room for it."""
    given = [Grid(t, row_lines(t)) for t in truth.tables]
    fit = [k for k, g in enumerate(given) if g.columns > 3 and g.rows > 4]
    if not fit:
        return None
    k = int(rng.choice(fit))
    sides, lines = list(given[k].table.boundaries), list(given[k].lines)
    width = sides[-1].top[0] - sides[0].top[0]
    c, r = int(rng.integers(1, len(sides) - 1)), int(rng.integers(1, len(lines) - 1))
    if name == "column line missing":
        del sides[c]
    elif name == "column line extra":
        sides.insert(c, _between(sides[c - 1], sides[c]))
    elif name == "column line 2% off":
        sides[c] = _shifted(sides[c], 0.02 * width * float(rng.choice([-1, 1])))
    elif name == "row line missing":
        del lines[r]
    elif name == "row line extra":
        a, b = lines[r - 1], lines[r]
        lines.insert(r, RowLine(((a.left[0], (a.left[1] + b.left[1]) / 2)),
                                ((a.right[0], (a.right[1] + b.right[1]) / 2))))  # fmt: skip
    elif name == "first row missed":
        del lines[0]
    elif name == "outer side missed":
        del sides[0]
    elif name == "tables merged":
        if len(given) != 2:
            return None
        both = [*given[0].table.boundaries, *given[1].table.boundaries]
        both.sort(key=lambda b: b.top[0] + b.bottom[0])
        larger = max(given, key=lambda g: g.rows)
        return [Grid(_tables_of(both), larger.lines)]
    elif name == "table split":
        parts = [Grid(_tables_of(s), tuple(lines)) for s in (sides[: c + 1], sides[c:])]
        return [*given[:k], *parts, *given[k + 1 :]]
    else:
        raise ValueError(f"unknown error: {name}")
    try:
        given[k] = Grid(_tables_of(sides), tuple(lines))
    except ValueError:  # a shifted line crosses its neighbour
        return None
    return given


HARMS = ("column line missing", "column line extra", "column line 2% off", "outer side missed",
         "row line missing", "row line extra", "first row missed", "tables merged",
         "table split")  # fmt: skip


def _harm(job: tuple[int, GroundTruth]) -> dict[str, Outcome]:
    i, truth = job
    result = {}
    for n, name in enumerate(HARMS):
        broken = simulate(name, truth, np.random.default_rng((n, i)))
        if broken is not None:
            result[name] = outcome(truth, broken)[0]
    return result


def harm(out: Path) -> None:
    with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
        done = pool.map(_harm, list(enumerate(annotated())), chunksize=8)
        save_pickle(out / "harm.pkl", list(done))


# ---------------------------------------------------------------- trust


SIGNALS = ("row line above", "row line below", "column line left", "column line right",
           "methods agree left", "methods agree right", "height to usual", "height to row above",
           "height to row below", "width to table", "place in table", "columns", "rows",
           "mean row line of table", "worst row line of table", "mean column line of page",
           "worst column line of page", "tables", "methods agree on tables", "outside image",
           "steadiness of rows")  # fmt: skip


def line_support(i: int, seen: Any) -> np.ndarray:  # noqa: ANN401
    """Places in the image, as shares of the width, and support of every line M6b read."""
    graph = seen["pages"][i].graph
    return np.stack([graph.x, graph.ruled])


def signals(found: Sequence[Grid], support: np.ndarray, others: Sequence[Sequence[Table]],
            size: tuple[int, int], middle: float) -> np.ndarray:  # fmt: skip
    """One row per cell, in the order of `build`. Nothing here comes from annotations."""
    result: list[list[float]] = []
    lines: list[np.ndarray] = []
    for g in found:
        x = np.array([place_at(b, middle) for b in g.table.boundaries]) / size[0]
        gap = np.abs(support[0][None] - x[:, None])
        lines.append(np.where(gap.min(1) < 0.003, support[1][gap.argmin(1)], 0.0))
    page_lines = np.concatenate(lines) if lines else np.zeros(1)
    alike = np.mean([len(o) == len(found) for o in others])
    built, _ = build(found, size)
    for cell in built:
        g, line = found[cell.table], lines[cell.table]
        sure = np.array(g.line_confidence) if g.line_confidence else np.zeros(g.rows + 1)
        width = g.table.outline[1][0] - g.table.outline[0][0]
        x = np.array([place_at(g.table.boundaries[k], middle) for k in (cell.col, cell.col + 1)])
        near = []
        for v in x:
            agree = [
                any(abs(place_at(b, middle) - v) < NEAR * width for t in o for b in t.boundaries)
                for o in others
            ]
            near.append(float(np.mean(agree)))
        centre = (g.table.outline[0][0] + g.table.outline[1][0]) / 2
        tall = np.diff([v.at(centre) for v in g.lines])
        r, usual = cell.row, float(np.median(tall))
        result.append([
            sure[r], sure[r + 1], line[cell.col], line[cell.col + 1], *near, tall[r] / usual,
            tall[r] / tall[r - 1] if r else 1.0, tall[r] / tall[r + 1] if r + 1 < g.rows else 1.0,
            (x[1] - x[0]) / width, (r + 0.5) / g.rows, g.columns, g.rows, float(sure.mean()),
            float(sure.min()), float(page_lines.mean()), float(page_lines.min()), len(found),
            float(alike), float("outside_image" in cell.flags),
            float(np.median(np.abs(tall / usual - 1))),
        ])  # fmt: skip
    return np.array(result, float).reshape(-1, len(SIGNALS))


def _judge(job: tuple) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    truth, found, support, others, middle, level = job
    size = (truth.width, truth.height)
    _, m, _, ours = outcome(truth, found)
    good = np.zeros(len(ours), bool)
    fine = (m.partner >= 0) & m.counted & (m.iou >= level) & m.column & m.together
    good[m.partner[fine]] = True
    return signals(found, support, others, size, middle), good, m.asked


def quality(out: Path) -> None:
    trusted(out / "quality.pkl", SURE)


def loose(out: Path) -> None:
    """Post-hoc: the same judges, asked only for the right person and variable at SAME overlap."""
    trusted(out / "quality-loose.pkl", SAME)


def trusted(target: Path, level: float) -> None:
    """Judges trained on the cells of the four other folds, one per outer fold."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    found, w, known = load_pickle(target.parent / "rows.pkl"), world(), columns()
    support = {}
    for held in range(FOLDS):
        seen = seen_pages(held)
        support.update({i: line_support(i, seen) for i, r in enumerate(w.records)
                        if r.fold == held})  # fmt: skip
    jobs = [(t, found[i][MAIN], support[i], (known["M0+"][i], known["M3"][i]),
             middle_of(w.layouts[i]), level) for i, t in enumerate(annotated())]  # fmt: skip
    with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
        done = list(pool.map(_judge, jobs, chunksize=8))
    page = np.concatenate([np.full(len(d[1]), i) for i, d in enumerate(done)])
    x, good, asked = (np.concatenate([d[k] for d in done]) for k in range(3))
    fold = np.array([r.fold for r in w.records])[page]
    rng = np.random.default_rng(0)
    kept = {
        "row lines": np.minimum(x[:, 0], x[:, 1]),
        "rule": np.minimum(x[:, 0], x[:, 1]) * np.minimum(x[:, 2], x[:, 3])
        * (0.5 + 0.25 * (x[:, 4] + x[:, 5])),
        "logistic": np.zeros(len(x)),
        "boosting": np.zeros(len(x)),
    }  # fmt: skip
    use = np.log1p(np.abs(x)) * np.sign(x)
    cut: dict[str, dict[int, np.ndarray]] = {n: {} for n in kept}
    for held in range(FOLDS):
        train = np.flatnonzero((fold != held) & asked)
        train = np.sort(rng.choice(train, min(len(train), 80_000), replace=False))
        halves = np.isin(page[train] % 2, 0)  # thresholds come from pages the model has not seen
        for name, model in (
            ("logistic", make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))),
            ("boosting", HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15,
                                                        min_samples_leaf=200, random_state=0)),
        ):  # fmt: skip
            model.fit(use[train[halves]], good[train[halves]])
            kept[name][fold == held] = model.predict_proba(use[fold == held])[:, 1]
            cut[name][held] = _thresholds(
                model.predict_proba(use[train[~halves]])[:, 1], good[train[~halves]])  # fmt: skip
        for name in ("row lines", "rule"):
            cut[name][held] = _thresholds(kept[name][train], good[train])
    save_pickle(target, {"page": page, "good": good, "asked": asked, "scores": kept,
                         "thresholds": cut, "signals": x})  # fmt: skip


ASKED = (0.9, 0.95, 0.98)  # share of accepted cells that should be right


def _thresholds(confidence: np.ndarray, good: np.ndarray) -> np.ndarray:
    """Least confidence at which the accepted cells reach each share; above 1 if none does."""
    order = np.argsort(-confidence, kind="stable")
    share = np.cumsum(good[order]) / np.arange(1, len(good) + 1)
    result = []
    for level in ASKED:
        fine = np.flatnonzero(share[200:] >= level)  # a few lucky cells prove nothing
        result.append(confidence[order][200 + fine[-1]] if len(fine) else 1.1)
    return np.array(result)


# ---------------------------------------------------------------- without annotations


def isolate(out: Path, pages: int = 20) -> None:
    """From image and stored columns to cells, with every annotation file closed."""
    stored, images, records = load_pickle(out / "rows.pkl"), image_files(), world().records
    models = {k: load_pickle(out / f"row-model-{k}.pkl") for k in range(FOLDS)}
    tables = columns()["P4"]
    chosen = np.random.default_rng(5).choice(len(records), pages, replace=False).tolist()
    close_annotations(("truths.pkl",))
    worst, times = 0.0, []
    for i in chosen:
        start = time.perf_counter()
        grey = read_grey(images[records[i].page_id])
        params, model = models[records[i].fold]
        again = _automatic(tables[i], [read_rows(grey, t) for t in tables[i]], params, model)
        size = (grey.shape[1], grey.shape[0])
        ours, theirs = as_cells(again, size)[0], as_cells(stored[i][MAIN], size)[0]
        times.append(time.perf_counter() - start)
        if not np.array_equal(ours.place, theirs.place):
            raise RuntimeError(f"cells differ on {records[i].page_id}")
        worst = max(worst, float(np.abs(ours.shape - theirs.shape).max(initial=0)))
    result = {"pages": pages, "largest difference in pixels": worst,
              "seconds per page, median": round(float(np.median(times)), 3)}  # fmt: skip
    (out / "isolated.json").write_text(json.dumps(result), encoding="utf-8")
    print(result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    stages = {f.__name__: f for f in (grids, rows, score, harm, quality, loose, isolate)}
    parser.add_argument("stage", choices=[*stages, "all"])
    parser.add_argument("--out", type=Path, default=RUNS)
    args = parser.parse_args()
    for name, work in stages.items():
        if args.stage in (name, "all"):
            start = time.perf_counter()
            work(args.out)
            print(f"{name}: {time.perf_counter() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
