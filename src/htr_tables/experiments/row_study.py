"""R4 against R3 on outer fold 3. Output: `runs/1.5.6`.

outlines  tables of M6b-P4 for folds 3 and 4, from the one network that saw neither
choose    settings of R4 on fold 4
score     R4 on fold 3, beside what was stored for R3 in 1.5.5
look      post-hoc: what would right places, or right counts, of row lines give? (oracle)
forms     is the number of columns what similar pages have? All folds, annotated rows (oracle)
isolate   R4 again from image to cells on a few pages, with annotation files closed
"""

import argparse
import json
import time
import zipfile
from collections.abc import Iterator, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from functools import lru_cache
from itertools import product
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.cell_metrics import paired
from htr_tables.cell_truth import FEW, row_count, row_lines
from htr_tables.cells import Grid
from htr_tables.contracts import GroundTruth, Table
from htr_tables.experiments import worker
from htr_tables.experiments.cell_study import (
    Outcome,
    _score,
    annotated,
    as_cells,
    outcome,
    row_hits,
    with_true_rows,
)
from htr_tables.experiments.common import (
    at_once,
    close_annotations,
    image_files,
    load_pickle,
    quiet_worker,
    save_pickle,
)
from htr_tables.experiments.neural import HELD, INNER
from htr_tables.experiments.neural_study import list_rows
from htr_tables.experiments.partition_report import seen_pages
from htr_tables.experiments.partition_study import (
    _inputs,
    _one,
    advice_of,
    configurations,
    line_settings,
)
from htr_tables.experiments.retrieval_study import world
from htr_tables.experiments.routing_study import RUNS as M3RUNS
from htr_tables.forms import ASKED, FormParams, exact_path, expected, value_of_path
from htr_tables.partition import decoder, paths, place
from htr_tables.row_maps import RowMap, RowParams4, map_grid, read_map, rows_of
from htr_tables.splits import FOLDS

WORKERS = 8
RUNS = Path("runs/1.5.6")
OUTER = Path("runs/1.5.4/outer.pkl")


def p4_tables() -> dict[int, tuple[Table, ...]]:
    """M6b-P4 on folds 3 and 4 from the network and the regression of outer fold 3.

    The regression was fitted on fold 4, so the number of tables is a little too good there.
    Fold 4 only chooses settings of R4.
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    records, near = world().records, load_pickle(M3RUNS / "near.pkl")["rows"]
    stored, line = seen_pages(HELD), line_settings(HELD)
    pages = stored["pages"]
    advice = {i: advice_of(i, HELD, near[i][HELD]) for i in pages}
    inputs = {i: _inputs(pages[i], line, advice[i]) for i in pages}
    inner = [i for i in pages if records[i].fold == INNER and inputs[i] is not None]
    model = make_pipeline(StandardScaler(), LogisticRegression(C=0.3))
    model.fit([inputs[i] for i in inner], [len(world().truths[i].tables) > 1 for i in inner])
    result = {}
    for i in pages:
        chance = None if inputs[i] is None else float(model.predict_proba([inputs[i]])[0, 1])
        result[i] = _one(i, HELD, pages[i], advice[i], "P4", configurations()["P4"]["regression"],
                         line, "", chance)[0].tables  # fmt: skip
    return result


def outlines(out: Path) -> None:
    found, records, rows = p4_tables(), world().records, list_rows()
    outer: Any = load_pickle(OUTER)
    for i, tables in found.items():
        if records[i].fold == HELD and tables != outer[i]["answers"]["P4"][0].tables:
            raise ValueError("P4 on the outer fold differs from the stored answer")
    save_pickle(out / "p4.pkl", found)
    text = {str(rows[records[i].page_id]): [t.outline for t in v] for i, v in sorted(found.items())}
    (out / "outlines.json").write_text(json.dumps(text), encoding="utf-8")
    print(len(found), "pages,", sum(map(len, found.values())), "tables; outer fold as stored")


# ---------------------------------------------------------------- R4


def settings() -> list[RowParams4]:
    return [RowParams4(p, s, e) for p, s, e in product((0.2, 0.3, 0.4, 0.5), (0.0, 0.15, 0.3),
                                                       (0.0, 0.5))]  # fmt: skip


STARTS = ("ImageNet", "M6b")


def _folders() -> dict[str, Path]:
    folder = worker.HERE / (RUNS / "pilot.txt").read_text("utf-8").strip()
    jobs = [json.loads(f.read_text("utf-8")) for f in sorted((folder / "jobs").glob("*.json"))]
    return {STARTS[int(j["job"]["args"]["begin"] is not None)]:
            folder / "files" / j["value"]["key"] for j in jobs}  # fmt: skip


def _blocks(file: Path, size: int = 32) -> Iterator[np.ndarray]:
    """The maps a few tables at a time. Unpacked at once they take 3.5 GB per network."""
    with zipfile.ZipFile(file) as packed, packed.open("heats.npy") as stream:
        np.lib.format.read_magic(stream)
        shape, _, kind = np.lib.format.read_array_header_1_0(stream)
        one = int(np.prod(shape[1:])) * kind.itemsize
        for k in range(0, shape[0], size):
            n = min(size, shape[0] - k)
            yield np.frombuffer(stream.read(n * one), kind).reshape(n, *shape[1:])


@lru_cache(maxsize=2)
def pilot(start: str) -> dict[tuple[str, int, int], RowMap]:
    """What was read from the maps of one network, by kind of outline, page and table."""
    stored = RUNS / f"maps-{start}.pkl"
    if not stored.exists():
        file = _folders()[start] / "heats.npz"
        at = {row: i for i, r in enumerate(world().records)
              if (row := list_rows()[r.page_id]) >= 0}  # fmt: skip
        data = np.load(file)
        names = [(str(k), at[int(p)], int(t)) for k, (p, t) in
                 zip(data["kinds"], data["places"], strict=True)]  # fmt: skip
        found: list[RowMap] = []
        with ProcessPoolExecutor(at_once(4), initializer=quiet_worker) as pool:
            for block in _blocks(file):
                found += pool.map(read_map, block, chunksize=4)
        save_pickle(stored, dict(zip(names, found, strict=True)))
    result: dict[tuple[str, int, int], RowMap] = load_pickle(stored)
    return result


def maps_of(start: str, kind: str, tables: dict[int, Sequence[Table]]) -> dict[int, list[RowMap]]:
    read = pilot(start)
    return {i: [read[kind, i, t] for t in range(len(v))] for i, v in tables.items()}


def cells_from(tables: Sequence[Table], maps: Sequence[RowMap], params: RowParams4) -> list[Grid]:
    return [map_grid(t, m, rows_of(m, params)) for t, m in zip(tables, maps, strict=True)]


def _try(job: tuple) -> list[tuple[Outcome, tuple[int, int, int]]]:
    i, tables, maps = job
    result = []
    for p in settings():
        found = cells_from(tables, maps, p)
        result.append((outcome(annotated()[i], found)[0], row_hits(i, found)))
    return result


def choose(out: Path) -> None:
    tables = {
        i: v for i, v in load_pickle(out / "p4.pkl").items() if world().records[i].fold == INNER
    }
    printed = np.array([world().records[i].material == "printed" for i in tables])
    rows, best = [], None
    for start in STARTS:
        maps = maps_of(start, "found", tables)
        with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
            done = list(pool.map(_try, [(i, tables[i], maps[i]) for i in tables], chunksize=4))
        for k, p in enumerate(settings()):
            here = [d[k][0] for d in done]
            use = np.array([o.true > 0 for o in here])
            both = np.array([(o.placed[1] + o.linked) / 2 / max(1, o.true) for o in here])
            cells = float(np.mean([both[use & m].mean() for m in (printed, ~printed)]))
            hits = np.array([d[k][1] for d in done])
            f1 = float(np.mean([2 * hits[m, 0].sum() / hits[m, 1:].sum()
                                for m in (printed, ~printed)]))  # fmt: skip
            scores = {"cells": round(cells, 5), "row F1": round(f1, 5)}
            rows.append({"start": start, **asdict(p), **scores})
            if best is None or rows[-1]["cells"] > best["cells"]:
                best = rows[-1]
    by_rows = max(rows, key=lambda r: r["row F1"])
    text = {"chosen": best, "by row F1": by_rows, "tried": rows}
    (out / "row-selection.json").write_text(json.dumps(text, indent=1), encoding="utf-8")
    print(best, by_rows, sep="\n")
    for start in STARTS:
        print(start, max((r for r in rows if r["start"] == start), key=lambda r: r["cells"]))


def _params(row: Mapping[str, Any]) -> RowParams4:
    return RowParams4(row["price"], row["spacing"], row["ends"])


def score(out: Path) -> None:
    """Every configuration on outer fold 3. R3 and the oracles without R4 are those of 1.5.5."""
    held = [i for i, r in enumerate(world().records) if r.fold == HELD]
    p4 = {i: load_pickle(out / "p4.pkl")[i] for i in held}
    true = {i: annotated()[i].tables for i in held}
    chosen = json.loads((out / "row-selection.json").read_text("utf-8"))
    best, other = chosen["chosen"], STARTS[1 - STARTS.index(chosen["chosen"]["start"])]
    second = max((r for r in chosen["tried"] if r["start"] == other), key=lambda r: r["cells"])
    wanted = {"P4 + R4": (best, "found", p4), "oracle columns + R4": (best, "true", true),
              "P4 + R4, by row F1": (chosen["by row F1"], "found", p4),
              "P4 + R4, other start": (second, "found", p4)}  # fmt: skip
    grids: dict[int, dict[str, list[Grid]]] = {i: {} for i in held}
    for name, (row, kind, tables) in wanted.items():
        maps = maps_of(row["start"], kind, tables)
        for i in held:
            grids[i][name] = cells_from(tables[i], maps[i], _params(row))
    save_pickle(out / "rows.pkl", grids)
    with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
        found = list(pool.map(_score, [(annotated()[i], grids[i]) for i in held], chunksize=4))
    save_pickle(out / "scores.pkl", dict(zip(held, found, strict=True)))


def repaired(truth: GroundTruth, found: Sequence[Grid], what: str) -> list[Grid]:
    """Post-hoc oracle. "place": found lines move to the annotated line they stand for, lines
    too many and missing stay as they are. "count": lines too many go and missing ones come,
    the others stay where they were found."""
    result = list(found)
    for t, p in paired(truth.tables, [g.table for g in found]):
        table, real, ours = truth.tables[t], row_lines(truth.tables[t]), list(found[p].lines)
        if row_count(table) < FEW:
            continue
        middle = sum(x for x, _ in table.outline) / 4
        a, b = (np.array([v.at(middle) for v in q]) for q in (real, ours))
        away = np.abs(a[:, None] - b[None])
        near, back = away.argmin(1), away.argmin(0)
        pair = {
            k: int(near[k])
            for k in range(len(a))
            if back[near[k]] == k and away[k, near[k]] <= 0.5 * float(np.median(np.diff(a)))
        }
        if what == "place":
            for k, j in pair.items():
                ours[j] = real[k]
        else:
            ours = [ours[pair[k]] if k in pair else real[k] for k in range(len(a))]
        ours.sort(key=lambda v: v.at(middle))
        result[p] = Grid(found[p].table, tuple(ours))
    return result


def _look(job: tuple[GroundTruth, dict[str, list[Grid]]]) -> dict[str, Outcome]:
    truth, found = job
    return {f"{name}, {what} right": outcome(truth, repaired(truth, g, what))[0]
            for name, g in found.items() for what in ("place", "count")}  # fmt: skip


def look(out: Path) -> None:
    """Post-hoc, after the result was seen: what would right places or right counts give?"""
    new, old = load_pickle(out / "rows.pkl"), load_pickle(Path("runs/1.5.5/rows.pkl"))
    jobs = [(annotated()[i], {"P4 + R4": new[i]["P4 + R4"], "P4 + R3": old[i]["P4 + R3"]})
            for i in new]  # fmt: skip
    with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
        save_pickle(
            out / "look.pkl", dict(zip(new, pool.map(_look, jobs, chunksize=4), strict=True))
        )


# ---------------------------------------------------------------- number of columns


def form_settings() -> list[FormParams]:
    return [FormParams(v, s, x) for v, s, x in product((3, 4, 5), (0.5, 0.6), (1.0, 3.0, 1e9))]


def _form_page(job: tuple) -> dict[str, Any]:
    i, seen, near, line, now = job
    truths, graph = world().truths, seen.graph
    where = {r.page_id: k for k, r in enumerate(world().records)}
    patterns = [columns_of(truths[where[m.page_id]].tables) for m in near[:ASKED]]
    top = float(near[0].score) if near else 0.0
    decode, sliver = decoder(*line), configurations()["P4"]["regression"]["sliver"]
    # P4 is one of these paths: the one with its number of tables.
    same = [path for path, _ in paths(graph, decode, sliver) if len(path) == len(now)]
    old = value_of_path(graph, decode, same[0]) if same else 0.0
    if same and columns_of(now) != tuple(len(t) - 1 for t in same[0]):
        raise ValueError(f"{world().records[i].page_id}: the stored answer is not one of the paths")
    base = outcome(annotated()[i], with_true_rows(now, annotated()[i].tables))[0]
    result: dict[str, Any] = {"now": columns_of(now), "true": columns_of(truths[i].tables),
                              "patterns": patterns, "score": top, "base": base,
                              "tried": {}}  # fmt: skip
    made: dict[tuple[int, ...], tuple] = {}
    for p in form_settings():
        goal = expected(patterns, top, p)
        flag = goal is not None and goal != result["now"]
        after = base
        tables: Sequence[Table] = now
        if flag and goal is not None:
            if goal not in made:
                path, worth_ = exact_path(graph, decode, goal)
                new = place(path, graph, seen.ends, world().layouts[i]) if path else []
                rows = with_true_rows(new, annotated()[i].tables)
                made[goal] = (new, worth_, outcome(annotated()[i], rows)[0] if new else base)
            new, worth_, cells = made[goal]
            if new and old - worth_ <= p.loss:
                after, tables = cells, new
        result["tried"][p] = (goal, flag, after, tables)
    return result


def columns_of(tables: Sequence[Table]) -> tuple[int, ...]:
    return tuple(len(t.boundaries) - 1 for t in sorted(tables, key=lambda t: t.outline[0][0]))


def forms(out: Path) -> None:
    records, near, outer = (
        world().records,
        load_pickle(M3RUNS / "near.pkl")["rows"],
        load_pickle(OUTER),
    )
    done: dict[int, Any] = {}
    for held in range(FOLDS):
        pages, line = seen_pages(held)["pages"], line_settings(held)
        mine = [i for i, r in enumerate(records) if r.fold == held]
        jobs = [(i, pages[i], near[i][held], line, outer[i]["answers"]["P4"][0].tables)
                for i in mine]  # fmt: skip
        with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
            done |= dict(zip(mine, pool.map(_form_page, jobs, chunksize=4), strict=True))
    save_pickle(out / "forms.pkl", done)


# ---------------------------------------------------------------- without annotations


def weights_of(start: str) -> Path:
    return _folders()[start] / "best.pt"


def isolate(out: Path, pages: int = 12) -> None:
    """Fold 3 again on this computer from image, stored columns and weights, with every annotation
    file closed. The maps come from a CPU, so they may differ a little from those of the GPU."""
    import torch

    from htr_tables.row_maps import table_array
    from htr_tables.segmenter import M6Params, Pages, heats, network

    stored, p4 = load_pickle(out / "rows.pkl"), load_pickle(out / "p4.pkl")
    best = json.loads((out / "row-selection.json").read_text("utf-8"))["chosen"]
    images, records = image_files(), world().records
    weights = weights_of(best["start"])
    chosen = np.random.default_rng(6).choice(sorted(stored), pages, replace=False).tolist()
    close_annotations(("truths.pkl",))
    net = network(M6Params(encoder="resnet18"))
    net.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
    worst, other, times = 0.0, 0, []
    for i in chosen:
        start = time.perf_counter()
        data = np.fromfile(images[records[i].page_id], np.uint8)
        grey = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
        if grey is None:
            raise ValueError(f"{records[i].page_id}: the image cannot be read")
        arrays = np.stack([table_array(grey, t.outline) for t in p4[i]])
        maps = heats(net, Pages(torch.from_numpy(arrays), [], []), batch=2)
        again = cells_from(p4[i], [read_map(h) for h in maps], _params(best))
        times.append(time.perf_counter() - start)
        size = (grey.shape[1], grey.shape[0])
        ours, theirs = as_cells(again, size)[0], as_cells(stored[i]["P4 + R4"], size)[0]
        if np.array_equal(ours.place, theirs.place):
            worst = max(worst, float(np.abs(ours.shape - theirs.shape).max(initial=0)))
        else:
            other += 1
    result = {"pages": pages, "pages with other cell numbers": other,
              "largest difference in pixels on the rest": round(worst, 2),
              "seconds per page, median": round(float(np.median(times)), 2)}  # fmt: skip
    (out / "isolated.json").write_text(json.dumps(result), encoding="utf-8")
    print(result)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    stages = {f.__name__: f for f in (outlines, choose, score, look, forms, isolate)}
    parser.add_argument("stage", choices=stages)
    args = parser.parse_args(argv)
    RUNS.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    stages[args.stage](RUNS)
    print(f"{args.stage}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
