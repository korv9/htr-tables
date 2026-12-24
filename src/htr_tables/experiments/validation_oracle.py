"""Where the errors of M6b come from. **Oracle:** uses the annotation of the page being read.

Writes `runs/1.5.3/errors.pkl`. For every outer page: each true line and each line of the answer,
with what the map, the reading of lines, the ruling and the other methods say about it; and what
the same reading makes of a map without any error.
"""

import argparse
import json
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.contracts import Prediction, Table, read_predictions
from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments.common import image_files, load_pickle, save_pickle
from htr_tables.experiments.consensus_study import sources
from htr_tables.experiments.fusion_study import RUNS as M4RUNS
from htr_tables.experiments.learned_study import RUNS as M5RUNS
from htr_tables.experiments.neural_study import alone, list_rows
from htr_tables.experiments.retrieval_study import RUNS as M1RUNS
from htr_tables.experiments.retrieval_study import index_for, pooled, world
from htr_tables.experiments.routing_study import RUNS as M3RUNS
from htr_tables.experiments.routing_study import voted
from htr_tables.experiments.validation_study import RUNS, networks
from htr_tables.fusion import support_at
from htr_tables.geometry import from_quad
from htr_tables.layouts import Layout
from htr_tables.metrics import PRIMARY, positions, score_page
from htr_tables.separators import (
    LINE,
    TALL,
    WIDE,
    bands_of,
    distances,
    heat_graph,
    heat_tables,
    line_rows,
    partners,
)

AROUND = 12  # map pixels to each side of a true line


def _ends(tables: Sequence[Table], frame: Any) -> np.ndarray:  # noqa: ANN401
    found = positions([b for t in tables for b in t.boundaries], frame)
    return np.array(found, float).reshape(-1, 2)


def _nearest(line: np.ndarray, others: np.ndarray) -> np.ndarray:
    """Signed distance at the top and the bottom to the closest line."""
    if not len(others):
        return np.array([np.inf, np.inf])
    away = others - line
    return away[np.abs(away).max(1).argmin()]


def _ridge(heat: np.ndarray, row: np.ndarray) -> tuple[float, float]:
    """Centre of the map around a true line, and its width at half height, in map pixels."""
    x0, y0, x1, y1, _ = row
    rows = np.arange(max(0, int(y0 * TALL)), min(TALL, int(np.ceil(y1 * TALL))))
    if not len(rows):
        return np.nan, np.nan
    y = (rows + 0.5) / TALL
    centre = (x0 + (x1 - x0) * (y - y0) / max(1e-3, y1 - y0)) * WIDE - 0.5
    offsets = np.arange(-AROUND, AROUND + 1)
    at = np.rint(centre).astype(int)[:, None] + offsets
    part = heat[rows[:, None], at.clip(0, WIDE - 1)] * ((at >= 0) & (at < WIDE))
    use = part.max(1) > 0.4
    if use.sum() < 5:
        return np.nan, np.nan
    exact = at - centre[:, None]  # distance from the true line, below one pixel
    core = part[use] * (part[use] > 0.5 * part[use].max(1, keepdims=True))
    middle = (core * exact[use]).sum(1) / core.sum(1)
    return float(np.median(middle)), float(np.median((core > 0).sum(1)))


def _ruling_near(
    ink: np.ndarray, layout: Layout, x: float, slope: float, width: float
) -> tuple[float, float]:
    """Where is the ruling closest to this line? Offset as a share of the table width, and support.

    Looks 4% to each side. Offset is nan without a ruling that covers half of the height.
    """
    steps = np.linspace(-0.04, 0.04, 65)
    seen = np.array([support_at(ink, layout, x + d * width, slope, reach=1)[0] for d in steps])
    if seen.max() < 0.5:
        return np.nan, float(seen.max())
    good = steps[seen >= 0.8 * seen.max()]  # of several strong rulings the nearest
    centre = good[np.abs(good).argmin()]
    part = np.abs(steps - centre) <= 0.004
    return float((steps[part] * seen[part]).sum() / seen[part].sum()), float(seen.max())


def _page(job: tuple) -> dict[str, Any]:
    i, heat, setting, answer, others, ink, near = job
    w = world()
    truth, layout = w.truths[i], w.layouts[i]
    five, _ = voted(layout, near, index_for(m1.M1Params()), sources())
    others = {**others, "M2-5": five}
    heat, (price, sides) = heat.astype(np.float32) / 255, alone()[setting]
    graph, band, ink = heat_graph(heat, layout), bands_of(heat[LINE]), ink / 255
    far = distances(truth, graph, layout)  # from true lines to the lines read from the map
    everything = np.ones(len(graph.x), bool)
    middle = (layout.top + layout.bottom) / 2 * layout.size[1]
    lines, wrong = [], []
    rows = line_rows(truth)
    start = 0
    for t, table in enumerate(truth.tables):
        frame = from_quad(table.outline, uses_reference=True)
        real, ours = np.array(positions(table.boundaries, frame)), _ends(answer.tables, frame)
        read = partners(far[t], everything)
        there = {n: _ends(p.tables, frame) for n, p in others.items()}
        width = (table.boundaries[-1].top[0] - table.boundaries[0].top[0]) / layout.size[0] * WIDE
        for k, b in enumerate(table.boundaries):
            slope = (b.bottom[0] - b.top[0]) / max(1.0, b.bottom[1] - b.top[1])
            x = (b.top[0] + slope * (middle - b.top[1])) / layout.size[0]
            centre, thick = _ridge(heat[LINE], rows[start + k])
            lines.append({
                "side": k in (0, len(real) - 1), "away": _nearest(real[k], ours),
                "map": support_at(band, layout, x, slope)[0], "read": read[k] >= 0,
                "ruling": support_at(ink, layout, x, slope)[0], "centre": centre, "thick": thick,
                "drawn at": _ruling_near(ink, layout, x, slope, width / WIDE),
                "table, map pixels": width,
                "others": {n: bool(np.abs(_nearest(real[k], v)).max() <= PRIMARY)
                           for n, v in there.items()},
            })  # fmt: skip
        start += len(table.boundaries)
        inside = ours[(ours.mean(1) > -0.02) & (ours.mean(1) < 1.02)] if len(ours) else ours
        for line in inside:
            away = _nearest(line, real)
            if np.abs(away).max() <= PRIMARY:
                continue
            x = float(from_line(line, table, middle)) / layout.size[0]
            slope = lean(line, table)
            wrong.append({"away": away, "map": support_at(band, layout, x, slope)[0],
                          "ruling": support_at(ink, layout, x, slope)[0]})  # fmt: skip
    # Could a perfect choice among the lines that were read give the whole page?
    whole = all(min(p, default=0) >= 0 and len(set(p)) == len(p)
                for p in (partners(f, everything) for f in far))  # fmt: skip
    perfect = _perfect(rows)
    clean = heat_tables(perfect, layout, price, sides)
    page = Prediction(
        truth.page_id, layout.size[0], layout.size[1], "perfect map", "R", tuple(clean)
    )
    return {"page": i, "lines": lines, "wrong": wrong, "all lines were read": whole,
            "perfect map": score_page(truth, page)}  # fmt: skip


def _bottom(line: np.ndarray, table: Table) -> tuple[tuple[float, float], tuple[float, float]]:
    """A line given in the frame of a table, back on the page. Tables are almost rectangles."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = table.outline
    return ((ax + line[0] * (bx - ax), ay + line[0] * (by - ay)),
            (dx + line[1] * (cx - dx), dy + line[1] * (cy - dy)))  # fmt: skip


def lean(line: np.ndarray, table: Table) -> float:
    (x0, y0), (x1, y1) = _bottom(line, table)
    return (x1 - x0) / max(1.0, y1 - y0)


def from_line(line: np.ndarray, table: Table, y: float) -> float:
    (x0, y0), _ = _bottom(line, table)
    return x0 + lean(line, table) * (y - y0)


def _perfect(rows: np.ndarray) -> np.ndarray:
    import torch

    from htr_tables.segmenter import M6Params, draw_targets, pad_rows

    torch.set_num_threads(1)
    return draw_targets(pad_rows([rows]), M6Params())[0][0].numpy()


def analyse(experiments: Sequence[str], folds: Sequence[int]) -> None:
    w, rows = world(), list_rows()
    chosen = json.loads((RUNS / "selection.json").read_text("utf-8"))
    files = {"M0+": Path("runs/1.2/M0+-oof.jsonl"), "M3": M3RUNS / "M3-oof.jsonl",
             "M4c": M4RUNS / "M4c-oof.jsonl", "M5": M5RUNS / "M5-oof.jsonl",
             "M1": M1RUNS / "M1-oof.jsonl"}  # fmt: skip
    others = {n: {p.page_id: p for p in read_predictions(f)[0]}
              for n, f in files.items()}  # fmt: skip
    near = load_pickle(M3RUNS / "near.pkl")["rows"]
    ink = np.load(M4RUNS / "rulings.npz")["vertical"]
    target = RUNS / "errors.pkl"
    done: Any = load_pickle(target) if target.exists() else {}
    for held, (_, _, file) in networks(*experiments).items():
        if held not in folds:
            continue
        setting, stored = (
            chosen[str(held)]["setting"],
            load_pickle(RUNS / f"fold-{held}.pkl")["pages"],
        )
        data = np.load(file)
        heats = dict(zip(data["pages"].tolist(), data["heats"], strict=True))
        work = []
        for i, r in enumerate(w.records):
            if r.fold == held:
                known = {n: a[r.page_id] for n, a in others.items()}
                heat = heats[rows[r.page_id]]
                work.append((i, heat, setting, stored[i][setting][0], known, ink[i], near[i][held]))
        for page in pooled(_page, work, 8):
            done[page["page"]] = page
    save_pickle(target, done)


def look(count: int) -> None:
    """Crops around lines 2 to 4% off, for this computer only: **restricted, never published**.

    Green is the annotation, orange the answer. Files go to the ignored `runs/1.5.3/look`.
    """
    import cv2

    w, files = world(), image_files()
    stored: dict[int, dict[str, Any]] = load_pickle(RUNS / "errors.pkl")
    chosen = json.loads((RUNS / "selection.json").read_text("utf-8"))
    folder = RUNS / "look"
    folder.mkdir(parents=True, exist_ok=True)
    cases = [
        (i, k) for i, p in sorted(stored.items()) for k, x in enumerate(p["lines"])
        if PRIMARY < np.abs(x["away"]).max() <= 2 * PRIMARY
    ]  # fmt: skip
    for i, k in cases[:: max(1, len(cases) // count)][:count]:
        held = w.records[i].fold
        page = load_pickle(RUNS / f"fold-{held}.pkl")["pages"][i][chosen[str(held)]["setting"]][0]
        image = cv2.imread(str(files[w.records[i].page_id]))
        if image is None:
            raise ValueError(f"page {i}: not a readable image")
        real = [b for t in w.truths[i].tables for b in t.boundaries]
        ours = [b for t in page.tables for b in t.boundaries]
        for lines, colour in ((real, (60, 170, 0)), (ours, (0, 120, 255))):
            for b in lines:
                ends = [tuple(int(v) for v in p) for p in (b.top, b.bottom)]
                cv2.line(image, ends[0], ends[1], colour, 3)
        x, y = (int(sum(p) / 2) for p in zip(real[k].top, real[k].bottom, strict=True))
        half = image.shape[1] // 12
        crop = image[max(0, y - half) : y + half, max(0, x - half) : x + half]
        cv2.imwrite(str(folder / f"{i}-{k}.png"), crop)
    print(f"{len(cases)} cases, crops in {folder}")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("experiments", nargs="*", help="folders in runs/cloud")
    parser.add_argument("--folds", type=int, nargs="*", default=list(range(5)))
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--look", type=int, default=0, help="draw this many local crops instead")
    args = parser.parse_args()
    if args.look:
        look(args.look)
        return
    m1.WORKERS = args.workers
    start = time.perf_counter()
    analyse(args.experiments, args.folds)
    print(f"errors: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
