"""What limits M1? ORACLE and analysis code of Sprint 1.3. Imported by nothing.

Every condition uses the parameters chosen for the fold and starts from the same reference pool.

true box            reference and columns chosen and placed in the annotated outlines
true box to choose  reference chosen in the annotated outlines, placed automatically
true box to place   reference chosen automatically, placed in the annotated outlines
true table count    only references with the annotated number of tables
true form           only references of the catalogued form; pages where the pool has one
form removed        not an oracle: the same pages after their form is taken out of the pool. The
                    catalogue makes the condition, and the method is not told

`descriptors` compares simple descriptions of a page by how well they find the same form.
"""

import json
import time
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import numpy as np

from htr_tables.contracts import GroundTruth, Prediction, Setting, Table
from htr_tables.experiments.common import image_files, save_pickle, write_predictions
from htr_tables.experiments.nearest_reference import Reference as Shares
from htr_tables.experiments.nearest_reference import transfer as place_shares
from htr_tables.experiments.retrieval_study import (
    EVIDENCE,
    RUNS,
    _selection,
    answer,
    by_fold,
    configurations,
    forms,
    index_for,
    own_pool,
    pooled,
    prediction,
    world,
)
from htr_tables.joint_retrieval import Index, Retrieval, curve, pair_up, retrieve, weight
from htr_tables.layouts import Layout, ReferenceLayout, as_reference
from htr_tables.rulings import BANDS, find_masks, read_grey, shrink, summarise

SHORTLIST = 30
SETTINGS: dict[str, Setting] = {
    "true box": "O-box",
    "true box to choose": "O-box",
    "true box to place": "O-box",
    "true table count": "O-box",
    "true form": "O-form",
    "form removed": "R",
}


def _frames(reference: ReferenceLayout, boxes: Sequence[tuple[float, float]]) -> np.ndarray:
    """Boundaries of the reference when every table fills its true outline."""
    placed = []
    for table, (left, right) in zip(reference.tables, boxes, strict=True):
        lines = np.array(table.lines)
        wide = max(1e-9, float(lines[-1] - lines[0]))
        placed.append(left + (lines - lines[0]) / wide * (right - left))
    return np.concatenate(placed)


def best_in_boxes(
    index: Index, query: Layout, truth: GroundTruth, allowed: np.ndarray
) -> int | None:
    """Reference that explains the rulings best when its tables fill the true outlines."""
    boxes = [(t.lines[0], t.lines[-1]) for t in as_reference(query, truth.tables).tables]
    rows = np.flatnonzero(allowed & (index.counts == len(boxes)))
    if not len(rows) or not boxes:
        return None
    mass = weight(query.support, index.params)
    inside = np.zeros(len(query.x), bool)
    for left, right in boxes:
        inside |= (query.x > left - 0.01) & (query.x < right + 0.01)
    x, mass = query.x[inside], mass[inside]
    placed = {row: _frames(index.references[row], boxes) for row in rows.tolist()}

    def score(row: int, hits: float) -> float:
        return 2 * hits / (float(index.weights[row].sum() + mass.sum()) + 1e-9)

    quick = {
        row: score(row, float((curve(x, mass, p, 0.01) * index.weights[row]).sum()))
        for row, p in placed.items()
    }
    short = sorted(quick, key=lambda row: (-quick[row], row))[:SHORTLIST]
    exact = {
        row: score(row, pair_up(placed[row], index.weights[row], x, mass, 0.01)[1]) for row in short
    }
    return max(short, key=lambda row: (exact[row], -row))


def put_in_boxes(reference: ReferenceLayout, truth: GroundTruth) -> list[Table]:
    """Inner boundaries as shares of table width, inside the annotated outlines."""
    tables = []
    ordered = sorted(truth.tables, key=lambda t: t.outline[0][0])
    for table, true in zip(reference.tables, ordered, strict=True):
        first, last = table.lines[0], table.lines[-1]
        shares = tuple((x - first) / max(1e-9, last - first) for x in table.lines[1:-1])
        found = Shares(reference.layout.page_id, np.empty(0), tuple((s, s) for s in shares))
        tables.append(place_shares(found, true.outline, (0.0, 1.0), uses_reference=True))
    return tables


def _only(row: int, size: int) -> np.ndarray:
    mask = np.zeros(size, bool)
    mask[row] = True
    return mask


def _page(job: tuple[int, str, str | None, list[bool]]) -> dict[str, tuple[Prediction, Retrieval]]:
    i, name, form, same = job
    w, index = world(), index_for(configurations()[name])
    query, truth, pool = w.layouts[i], w.truths[i], own_pool(i)
    size, nothing = len(w.records), Retrieval(None, failure="not_applicable")
    plain = retrieve(index, query, pool)
    result = {}

    def boxed(label: str, row: int | None) -> None:
        if row is None:
            result[label] = answer(query, plain, index, label), nothing
            return
        tables = put_in_boxes(index.references[row], truth)
        used = (index.page_ids[row],)
        result[label] = prediction(query, tables, used, label, "O-box"), nothing

    row = best_in_boxes(index, query, truth, pool)
    boxed("true box", row)
    placed = plain if row is None else retrieve(index, query, _only(row, size))
    result["true box to choose"] = answer(query, placed, index, "true box to choose"), placed
    own = plain.best
    fits = own is not None and own.tables == len(truth.tables)
    boxed("true box to place", own.row if own and fits else None)
    counted = retrieve(index, query, pool & (index.counts == len(truth.tables)))
    result["true table count"] = answer(query, counted, index, "true table count"), counted
    if form:
        mask = np.array(same)
        if (pool & mask).any():
            known = retrieve(index, query, pool & mask)
            result["true form"] = answer(query, known, index, "true form"), known
        without = retrieve(index, query, pool & ~mask)
        result["form removed"] = answer(query, without, index, "form removed"), without
    return result


def _profiles(job: tuple[Path, str]) -> dict[str, np.ndarray]:
    """Descriptions of the whole image that need no table. Unit length each."""
    path, _ = job
    image = read_grey(path)
    seen = summarise(find_masks(shrink(image), (image.shape[1], image.shape[0]), EVIDENCE.image))
    middle = slice(BANDS // 4, 3 * BANDS // 4)
    upright = seen.vertical[middle].mean(0).reshape(300, 4).max(1)
    upright = np.convolve(upright, [0.25, 0.5, 0.25], "same")
    padded = np.abs(np.fft.rfft(upright - upright.mean(), 1024)) ** 2
    shift_free = np.fft.irfft(padded)[1:300]
    level = seen.crossing.mean(1)
    found = {"vertical profile": upright, "distances between rulings": shift_free,
             "horizontal ruling profile": level}  # fmt: skip
    return {k: (v / (np.linalg.norm(v) + 1e-9)).astype(np.float32) for k, v in found.items()}


def column_widths(tables: Sequence[Sequence[float]]) -> np.ndarray:
    """Smoothed histogram of log column widths, relative to the median. Free of scale and shift."""
    widths = [np.diff(np.asarray(t)) for t in tables if len(t) > 1]
    joined = np.concatenate(widths) if widths else np.empty(0)
    joined = joined[joined > 1e-4]
    if not len(joined):
        return np.zeros(24, np.float32)
    ratios = np.log2(joined / np.median(joined))
    counts = np.histogram(np.clip(ratios, -2.99, 2.99), 24, (-3, 3))[0].astype(float)
    counts = np.convolve(counts, [0.25, 0.5, 0.25], "same")
    return (counts / np.linalg.norm(counts)).astype(np.float32)


def descriptors(out: Path) -> None:
    """Share of catalogued pages whose nearest references carry the same form."""
    w, form, images = world(), forms(), image_files()
    seen = pooled(_profiles, [(images[r.page_id], r.page_id) for r in w.records])
    stacks = {k: np.stack([s[k] for s in seen]) for k in seen[0]}
    stacks["column widths from rulings"] = np.stack(
        [column_widths([v.x[v.support > 0.5].tolist()]) for v in w.layouts]
    )
    index = index_for(configurations()[_selection(out)["None"]])
    names = np.array([f or "" for f in form])
    queries = [i for i, f in enumerate(form) if f and (own_pool(i) & (names == f)).any()]
    ranks: dict[str, list[int]] = {k: [] for k in (*stacks, "M1, stage 1", "M1, stage 2")}
    for i in queries:
        pool = own_pool(i)
        orders = {k: np.argsort(-np.where(pool, s @ s[i], -9), kind="stable")
                  for k, s in stacks.items()}  # fmt: skip
        coarse = index.coarse(w.layouts[i])[0]
        orders["M1, stage 1"] = np.argsort(-np.where(pool, coarse, -9), kind="stable")
        found = retrieve(index, w.layouts[i], pool, keep=60)
        orders["M1, stage 2"] = np.array([m.row for m in found.matches])
        for k, order in orders.items():
            hits = np.flatnonzero(names[order] == form[i])
            ranks[k].append(int(hits[0]) if len(hits) else len(names))
    report = {
        k: {f"same form within first {n}": round(float(np.mean(np.array(v) < n)), 3)
            for n in (1, 5, 30)}
        for k, v in ranks.items()
    }  # fmt: skip
    result = {"pages": len(queries), "descriptors": report}
    (out / "descriptors.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))


def main() -> None:
    start = time.perf_counter()
    w, form = world(), forms()
    selection: dict[int | None, str] = {
        int(k): v for k, v in _selection(RUNS).items() if k != "None"
    }
    jobs = [
        (i, name, form[i], [f == form[i] for f in form] if form[i] else [])
        for i, name in by_fold(w.records, selection)
    ]
    rows = dict(zip((j[0] for j in jobs), pooled(_page, jobs, 16), strict=True))
    labels = dict.fromkeys(k for row in rows.values() for k in row)
    for label in labels:
        have = [i for i in range(len(w.records)) if label in rows[i]]
        # A page keeps the label of its run, also where the condition could not be applied.
        setting = SETTINGS[label]
        write_predictions((replace(rows[i][label][0], setting=setting) for i in have), RUNS, label)
        save_pickle(RUNS / f"{label}.retrieval.pkl", {i: rows[i][label][1] for i in have})
        print(label, len(have))
    descriptors(RUNS)
    print(f"{time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
