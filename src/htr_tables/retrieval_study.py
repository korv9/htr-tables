"""Tune, run and store M1 and its controls under protocol v1. Output goes to `runs/1.3`.

layouts   ruling candidates of every training page, from images only
grid      every listed configuration on all training pages, with the pools of nested selection
predict   out-of-fold predictions of M1 with parameters chosen on the other folds
controls  the same method with a random reference or the most frequent template
isolate   repeats 20 predictions while annotation files cannot be opened
develop   parameters from all five folds, development split, meant to be run once
timing    one process, one thread: seconds and memory per page

Runs can be interrupted: `layouts` and `grid` continue where they stopped.
"""

import argparse
import json
import pickle
import statistics
import time
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables import catalogue
from htr_tables.baseline_study import (
    choose,
    close_annotations,
    image_files,
    peak_memory,
    quiet_worker,
)
from htr_tables.baselines import M0PlusParams, predict
from htr_tables.benchmark import read_manifest, truths
from htr_tables.contracts import GroundTruth, Prediction, Setting, Table, to_dict
from htr_tables.dataset import ROOT
from htr_tables.joint_retrieval import (
    Index,
    M1Params,
    Retrieval,
    retrieve,
    transfer,
    verify,
    weight,
)
from htr_tables.layouts import Layout, ReferenceLayout, as_reference, read_layout
from htr_tables.metrics import PageScore, f1, match, score_page
from htr_tables.splits import FOLDS, PageRecord, check_references, reference_pool

RUNS = Path("runs/1.3")
WORKERS = 3
SEEDS = 5  # of the random reference (protocol 4)
EVIDENCE = M0PlusParams()  # fixed: rulings are read with the design of M0+, never tuned here


def configurations() -> dict[str, M1Params]:
    """The design, one change at a time, and a few combinations. At most 50 (protocol 5.3)."""
    changes: dict[str, dict[str, Any]] = {
        "design": {},
        "stage 1 only": {"verify": False},
        "no refit": {"refit": False},
        "no movement of single tables": {"piecewise": False},
        "no price for scale": {"stretch": 0.0},
        "no price for proportions": {"shape": 0.0},
        "all boundaries weigh the same": {"unseen": 1.0},
        "rulings outside are free": {"outside": 0.0},
        "no change of scale": {"largest": 1.02},
        "no shift": {"furthest": 0.01},
        "support 0.2 to 0.6": {"faint": 0.2, "clear": 0.6},
        "support 0.3 to 0.7": {"faint": 0.3, "clear": 0.7},
        "coarse 0.015": {"coarse": 0.015},
        "coarse 0.03": {"coarse": 0.03},
        "fine 0.007": {"fine": 0.007},
        "fine 0.014": {"fine": 0.014},
        "outside 0.25": {"outside": 0.25},
        "outside 0.8": {"outside": 0.8},
        "unseen 0.25": {"unseen": 0.25},
        "scale to 1.2": {"largest": 1.2},
        "scale to 1.6": {"largest": 1.6},
        "stretch 0.25": {"stretch": 0.25},
        "shape 0.25": {"shape": 0.25},
        "shape 0.5": {"shape": 0.5},
        "shortlist 10": {"shortlist": 10},
        "shortlist 100": {"shortlist": 100},
        "shape 0.25, outside 0.8": {"shape": 0.25, "outside": 0.8},
        "shape 0.25, unseen 1": {"shape": 0.25, "unseen": 1.0},
        "shape 0.25, unseen 0.25": {"shape": 0.25, "unseen": 0.25},
        "shape 0.25, support 0.2 to 0.6": {"shape": 0.25, "faint": 0.2, "clear": 0.6},
    }
    if len(changes) > 50:
        raise ValueError("protocol v1 allows 50 configurations")
    return {name: replace(M1Params(), **change) for name, change in changes.items()}


@dataclass
class World:
    """Everything a worker needs. Truth is used for references and for scoring only."""

    records: list[PageRecord]
    truths: list[GroundTruth]
    layouts: list[Layout]
    references: list[ReferenceLayout]
    pools: np.ndarray  # query, held-out fold, reference: may it be used?


_world: World | None = None
_index: tuple[M1Params, Index] | None = None


def load(out: Path = RUNS) -> World:
    records = [r for r in read_manifest() if r.split == "train"]
    kept = out / "truths.pkl"
    if not kept.exists():
        _save(kept, [_without_cells(t) for t in truths(ROOT, records)])
    with kept.open("rb") as file:  # own data, read back by this module only
        pages = pickle.load(file)
    layouts = load_layouts(out / "layouts.pkl", [r.page_id for r in records])
    references = [as_reference(v, t.tables) for v, t in zip(layouts, pages, strict=True)]
    return World(records, pages, layouts, references, allowed_rows(records))


def _without_cells(truth: GroundTruth) -> GroundTruth:
    """Cells take most of the memory of a worker, and only columns are studied here."""
    return replace(truth, tables=tuple(replace(t, cells=()) for t in truth.tables))


def allowed_rows(records: Sequence[PageRecord]) -> np.ndarray:
    """The rule of `splits.reference_pool` as a table; a test compares the two."""
    fold = np.array([r.fold for r in records])
    group = np.array([r.group_id for r in records])
    other = (fold[:, None] != fold) & (group[:, None] != group)
    return np.stack([other & (fold != held) for held in range(FOLDS)], axis=1)


def world() -> World:
    global _world
    if _world is None:
        _world = load()
    return _world


def index_for(params: M1Params) -> Index:
    global _index
    if _index is None or _index[0] != params:
        _index = params, Index(world().references, params)
    return _index[1]


def pooled(work: Callable[[Any], Any], jobs: Sequence[Any], chunk: int = 8) -> list[Any]:
    with ProcessPoolExecutor(WORKERS, initializer=quiet_worker) as pool:
        return list(pool.map(work, jobs, chunksize=chunk))


def layout_of(path: Path, page_id: str) -> Layout:
    guess, seen = predict(path, page_id, EVIDENCE)
    return read_layout(page_id, (guess.width, guess.height), seen)


def _layout_job(job: tuple[Path, str]) -> Layout:
    return layout_of(*job)


def load_layouts(path: Path, page_ids: Sequence[str]) -> list[Layout]:
    with path.open("rb") as file:  # own data, read back by this module only
        found = pickle.load(file)
    return [found[p] for p in page_ids]


def layouts(out: Path) -> None:
    target = out / "layouts.pkl"
    if target.exists():
        print("layouts exist already")
        return
    images = image_files()
    records = [r for r in read_manifest() if r.split == "train"]
    found = pooled(_layout_job, [(images[r.page_id], r.page_id) for r in records])
    _save(target, {v.page_id: v for v in found})


def _save(path: Path, value: object) -> None:
    """Write beside the target first, so that an interrupted run leaves no half file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_bytes(pickle.dumps(value))
    part.replace(path)


def prediction(
    query: Layout, tables: Sequence[Table], used: Sequence[str], name: str, setting: Setting = "R"
) -> Prediction:
    return Prediction(
        query.page_id,
        *query.size,
        name,
        setting,
        tuple(tables),
        decision="direct" if tables else "failed",
        reason="" if tables else "extraction_failed",
        references=tuple(used),
        uses_reference=setting == "O-box",
    )


def answer(query: Layout, found: Retrieval, index: Index, name: str = "M1") -> Prediction:
    if found.best is None:
        return prediction(query, (), (), name)
    tables = transfer(found.best, index.references[found.best.row], query)
    return prediction(query, tables, (found.best.page_id,), name)


def _grid_page(job: tuple[int, str]) -> list[PageScore]:
    """Scores for the five possible held-out folds; stage 1 is shared between them."""
    i, name = job
    w, index = world(), index_for(configurations()[name])
    query, result, known = w.layouts[i], [], {}  # type: ignore[var-annotated]
    if (weight(query.support, index.params) > 0).sum() < 3:
        return [score_page(w.truths[i], prediction(query, (), (), "M1"))] * FOLDS
    coarse = index.coarse(query)
    for held in range(FOLDS):
        found = verify(index, query, w.pools[i, held], coarse, known)
        result.append(score_page(w.truths[i], answer(query, found, index)))
    return result


def grid(out: Path) -> None:
    listed = configurations()
    folder = out / "grid"
    folder.mkdir(parents=True, exist_ok=True)
    text = json.dumps({n: asdict(c) for n, c in listed.items()}, indent=1)
    (out / "configurations.json").write_text(text, encoding="utf-8")
    pages = range(len(load(out).records))  # also writes truths.pkl before the workers want it
    with ProcessPoolExecutor(WORKERS, initializer=quiet_worker) as pool:
        for k, name in enumerate(listed):
            target = folder / f"{k:02d}.pkl"
            if target.exists():
                continue
            start = time.perf_counter()
            rows = list(pool.map(_grid_page, [(i, name) for i in pages], chunksize=16))
            _save(target, {"name": name, "scores": rows})
            print(f"{k:02d} {name}: {time.perf_counter() - start:.0f} s", flush=True)


def load_grid(out: Path = RUNS) -> list[list[list[PageScore]]]:
    """Scores by configuration, page and held-out fold."""
    result = []
    for k, name in enumerate(configurations()):
        with (out / "grid" / f"{k:02d}.pkl").open("rb") as file:
            stored = pickle.load(file)
        if stored["name"] != name:
            raise ValueError(f"grid {k} holds {stored['name']!r}, expected {name!r}")
        result.append(stored["scores"])
    return result


def chosen(records: Sequence[PageRecord], out: Path = RUNS) -> dict[int | None, str]:
    """Best configuration per held-out fold, never having seen that fold as query or reference."""
    scores, names = load_grid(out), list(configurations())
    result: dict[int | None, str] = {}
    for held in range(FOLDS):
        rows = [[page[held] for page in config] for config in scores]
        result[held] = names[choose(rows, records, held)]
    own = [[p[r.fold or 0] for p, r in zip(config, records, strict=True)] for config in scores]
    result[None] = names[choose(own, records, None)]
    return result


def own_pool(i: int) -> np.ndarray:
    """References of a page when it is scored: other folds, other source groups."""
    w = world()
    return w.pools[i, w.records[i].fold or 0]


def write(predictions: Iterable[Prediction], out: Path, name: str) -> None:
    text = "\n".join(json.dumps(to_dict(p)) for p in predictions) + "\n"
    (out / f"{name}.jsonl").write_text(text, encoding="utf-8")


def _predict_page(job: tuple[int, str]) -> tuple[Prediction, Retrieval]:
    i, name = job
    w, index = world(), index_for(configurations()[name])
    found = retrieve(index, w.layouts[i], own_pool(i))
    guess = answer(w.layouts[i], found, index)
    fold = w.records[i].fold
    check_references(guess.references, reference_pool(w.records[i], w.records, fold))
    return guess, found


def forms() -> list[str | None]:
    """Catalogued form of every training page, or None. For conditions and analysis only."""
    known = catalogue.forms(catalogue.fetch(ROOT))
    return [
        (known.get(r.page_id) or known.get(r.document_id)) if r.material == "printed" else None
        for r in world().records
    ]


def by_fold(records: Sequence[PageRecord], selection: dict[int | None, str]) -> list:
    """Jobs in an order that lets a worker reuse its index."""
    return sorted(((i, selection[r.fold]) for i, r in enumerate(records)), key=lambda j: j[1])


def predict_out_of_fold(out: Path) -> None:
    records = [r for r in read_manifest() if r.split == "train"]
    selection = chosen(records, out)
    (out / "selection.json").write_text(
        json.dumps({str(k): v for k, v in selection.items()}, indent=1), encoding="utf-8"
    )
    jobs = by_fold(records, selection)
    rows = pooled(_predict_page, jobs, 16)
    order = {i: row for (i, _), row in zip(jobs, rows, strict=True)}
    write((order[i][0] for i in range(len(records))), out, "M1-oof")
    _save(out / "M1-oof.retrieval.pkl", [order[i][1] for i in range(len(records))])


def most_frequent(references: Sequence[ReferenceLayout], allowed: np.ndarray) -> int:
    """Row of the control "most frequent template" of protocol 4."""
    rows = np.flatnonzero(allowed)
    patterns = {i: tuple(len(t.lines) - 1 for t in references[i].tables) for i in rows.tolist()}
    counts = Counter(p for p in patterns.values() if p)
    pattern = min(counts, key=lambda p: (-counts[p], p))
    same = [i for i, p in patterns.items() if p == pattern]
    shares = [
        [[(x - t.lines[0]) / (t.lines[-1] - t.lines[0]) for x in t.lines]
         for t in references[i].tables]
        for i in same
    ]  # fmt: skip

    def alike(a: list[list[float]], b: list[list[float]]) -> float:
        hits = sum(
            len(match([(x, x) for x in u], [(x, x) for x in v], 0.02))
            for u, v in zip(a, b, strict=True)
        )
        return f1(hits, sum(map(len, a)), sum(map(len, b)))

    means = [statistics.fmean(alike(a, b) for b in shares) for a in shares]
    return same[int(np.argmax(means))]


def _control_page(job: tuple[int, str, int]) -> list[Prediction]:
    i, name, common = job
    w, index = world(), index_for(configurations()[name])
    pool = np.flatnonzero(own_pool(i) & (index.counts > 0))
    rows = [("most frequent template", common)]
    for seed in range(SEEDS):
        drawn = np.random.default_rng([seed, i]).choice(pool)
        rows.append((f"random reference {seed}", int(drawn)))
    result = []
    for label, row in rows:
        only = np.zeros(len(w.records), bool)
        only[row] = True
        found = retrieve(index, w.layouts[i], only)
        result.append(answer(w.layouts[i], found, index, label))
    return result


def controls(out: Path) -> None:
    w = world()
    selection = {int(k): v for k, v in _selection(out).items() if k != "None"}
    fold = np.array([r.fold for r in w.records])
    common = {f: most_frequent(w.references, fold != f) for f in range(FOLDS)}
    jobs = [(i, selection[r.fold or 0], common[r.fold or 0]) for i, r in enumerate(w.records)]
    order = sorted(range(len(jobs)), key=lambda i: jobs[i][1])
    rows = dict(zip(order, pooled(_control_page, [jobs[i] for i in order], 16), strict=True))
    for k in range(1 + SEEDS):
        write((rows[i][k] for i in range(len(jobs))), out, rows[0][k].method)


def _selection(out: Path) -> dict[str, str]:
    return json.loads((out / "selection.json").read_text(encoding="utf-8"))


def isolate(out: Path, pages: int = 20) -> None:
    """Repeat predictions from images, with only allowed references loaded and the rest closed."""
    w, images = world(), image_files()
    selection = _selection(out)
    stored = {}
    for line in (out / "M1-oof.jsonl").read_text(encoding="utf-8").splitlines():
        data = json.loads(line)
        stored[data["page_id"]] = data
    sample = range(0, len(w.records), len(w.records) // pages)[:pages]
    prepared = []
    for i in sample:
        params = configurations()[selection[str(w.records[i].fold)]]
        rows = np.flatnonzero(own_pool(i))
        prepared.append((i, Index([w.references[j] for j in rows], params)))
    attempts = close_annotations(also=("layouts.pkl", "truths.pkl"))
    for i, index in prepared:
        query = layout_of(images[w.records[i].page_id], "unnamed")
        again = answer(query, retrieve(index, query, np.ones(len(index.counts), bool)), index)
        same = json.loads(json.dumps(to_dict(again)))["tables"]
        if same != stored[w.records[i].page_id]["tables"]:
            raise SystemExit(f"{w.records[i].page_id}: prediction differs without annotations")
    print(f"identical predictions on {len(prepared)} pages; attempts to open: {len(attempts)}")


def _develop_page(job: tuple[Path, str, str, str]) -> tuple[Prediction, Retrieval]:
    path, page_id, group, name = job
    w, index = world(), index_for(configurations()[name])
    query = layout_of(path, page_id)
    allowed = np.array([r.group_id != group for r in w.records])
    found = retrieve(index, query, allowed)
    return answer(query, found, index), found


def develop(out: Path) -> None:
    target = out / "M1-dev.jsonl"
    if target.exists():
        raise SystemExit(f"{target}: the development split is scored once per frozen method")
    images, name = image_files(), _selection(out)["None"]
    records = [r for r in read_manifest() if r.split == "dev"]
    rows = pooled(
        _develop_page, [(images[r.page_id], r.page_id, r.group_id, name) for r in records]
    )
    write((p for p, _ in rows), out, "M1-dev")
    _save(out / "M1-dev.retrieval.pkl", [r for _, r in rows])


def timing(out: Path, pages: int = 120) -> None:
    quiet_worker()
    w, images = world(), image_files()
    name = _selection(out)["None"]
    report: dict[str, Any] = {"pages": pages, "references": len(w.records)}
    sample = range(0, len(w.records), len(w.records) // pages)[:pages]
    for label, params in (
        ("M1", configurations()[name]),
        ("M1, stage 1 only", replace(configurations()[name], verify=False)),
    ):
        start = time.perf_counter()
        index = Index(w.references, params)
        report[f"{label}: seconds to build the index"] = round(time.perf_counter() - start, 2)
        seconds, search = [], []
        for i in sample:
            start = time.perf_counter()
            query = layout_of(images[w.records[i].page_id], "timed")
            middle = time.perf_counter()
            answer(query, retrieve(index, query, own_pool(i)), index)
            end = time.perf_counter()
            seconds.append(end - start)
            search.append(end - middle)
        report[label] = {
            "median s": round(statistics.median(seconds), 3),
            "p95 s": round(float(np.percentile(seconds, 95)), 3),
            "median s, search only": round(statistics.median(search), 3),
        }
    report["peak memory MB, whole process"] = round(peak_memory() / 1e6)
    (out / "timing.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


COMMANDS = {
    "layouts": layouts,
    "grid": grid,
    "predict": predict_out_of_fold,
    "controls": controls,
    "isolate": isolate,
    "develop": develop,
    "timing": timing,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=list(COMMANDS))
    parser.add_argument("--out", type=Path, default=RUNS)
    args = parser.parse_args()
    start = time.perf_counter()
    COMMANDS[args.command](args.out)
    print(f"{args.command}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
