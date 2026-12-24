"""Tune, run and store M2 under protocol v1. Output goes to `runs/1.4`; M1 is read from `runs/1.3`.

neighbours  references ranked and placed by M1, for every page and every held-out fold
grid        every listed configuration on those neighbours
predict     out-of-fold predictions of M2 with the configuration chosen on the other folds
isolate     repeats 20 predictions from images while annotation files cannot be opened
develop     configuration from all five folds, development split, meant to be run once
timing      one process, one thread: seconds and memory per page

M1 is not tuned again: for each held-out fold it keeps the configuration chosen without that fold.
"""

import argparse
import json
import pickle
import statistics
import time
from collections.abc import Sequence
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.benchmark import read_manifest
from htr_tables.consensus import Ballot, M2Params, agree
from htr_tables.contracts import Prediction, to_dict
from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments.common import (
    close_annotations,
    criterion,
    image_files,
    peak_memory,
    quiet_worker,
    save_pickle,
    write_predictions,
)
from htr_tables.experiments.retrieval_study import index_for, own_pool, pooled, prediction, world
from htr_tables.joint_retrieval import Index, Match, retrieve, verify, weight
from htr_tables.layouts import Layout
from htr_tables.metrics import PageScore, score_page
from htr_tables.splits import FOLDS, check_references, reference_pool

RUNS = Path("runs/1.4")
KEEP = 66  # everything that reaches stage 2 of M1
FULL = FOLDS  # row of the grid with M1 as chosen on all five folds
Neighbours = list[tuple[Match, ...]]


def configurations() -> dict[str, M2Params]:
    """Written down before the run. At most 50 (protocol 5.3). The first listed wins ties."""
    changes: dict[str, dict[str, Any]] = {"5 equal": {}}
    changes |= {f"{k} equal": {"neighbours": k} for k in (3, 7, 10)}  # 10: protocol 4
    for vote in ("score", "sharp"):
        changes |= {f"{k} {vote}": {"neighbours": k, "vote": vote} for k in (3, 5, 7)}
    changes |= {f"{k} medoid": {"neighbours": k, "pick": "medoid"} for k in (3, 5, 7)}
    changes |= {f"{k} median": {"neighbours": k, "median": True} for k in (3, 5, 7)}
    for spread in ("volume", "group"):
        changes |= {f"{k} one per {spread}": {"neighbours": k, "spread": spread} for k in (3, 5, 7)}
    changes |= {
        "5 tight 0.02": {"tight": 0.02},
        "5 tight 0.04": {"tight": 0.04},
        "7 tight 0.02": {"neighbours": 7, "tight": 0.02},
        "5 pattern at once": {"steps": False},
        "7 pattern at once": {"neighbours": 7, "steps": False},
        "5 halves": {"halves": True},
        "7 halves": {"neighbours": 7, "halves": True},
        "5 near 0.05": {"near": 0.05},
        "5 near 0.10": {"near": 0.10},
        "7 near 0.05": {"neighbours": 7, "near": 0.05},
        "5 score, medoid": {"vote": "score", "pick": "medoid"},
        "5 sharp, medoid": {"vote": "sharp", "pick": "medoid"},
        "5 median around the medoid": {"median": True, "pick": "medoid"},
        "7 median around the medoid": {"neighbours": 7, "median": True, "pick": "medoid"},
        "5 one per volume, medoid": {"spread": "volume", "pick": "medoid"},
        "5 one per group, medoid": {"spread": "group", "pick": "medoid"},
        "7 halves, medoid": {"neighbours": 7, "halves": True, "pick": "medoid"},
        "7 one per volume, halves": {"neighbours": 7, "spread": "volume", "halves": True},
    }
    if len(changes) > 50:
        raise ValueError("protocol v1 allows 50 configurations")
    return {name: replace(M2Params(), **change) for name, change in changes.items()}


ONE = M2Params(neighbours=1)  # M1 itself; stored beside the grid as a check, never chosen


def m1_selection() -> list[str]:
    """M1 configuration for each held-out fold, and last the one for all folds."""
    chosen = m1._selection(m1.RUNS)
    return [chosen[str(h)] for h in range(FOLDS)] + [chosen["None"]]


def sources() -> list[tuple[str, str]]:
    """Volume and source group of every reference."""
    return [(r.document_id, r.group_id) for r in world().records]


def _neighbours_page(job: tuple[int, str]) -> dict[int, tuple[Match, ...]]:
    i, name = job
    w, index = world(), index_for(m1.configurations()[name])
    query, own = w.layouts[i], w.records[i].fold or 0
    held = [h for h, n in enumerate(m1_selection()) if n == name]
    if (weight(query.support, index.params) > 0).sum() < 3:
        return dict.fromkeys(held, ())
    coarse = index.coarse(query)
    known: dict[int, Match] = {}
    result: dict[int, tuple[Match, ...]] = {}
    for h in held:
        pool = w.pools[i, own if h == FULL else h]
        found = verify(index, query, pool, coarse, known, KEEP)
        result[h] = tuple(replace(m, pairs=()) for m in found.matches) if found.best else ()
    return result


def neighbours(out: Path) -> None:
    names = sorted(set(m1_selection()))
    pages = range(len(world().records))
    rows = pooled(_neighbours_page, [(i, n) for n in names for i in pages], 16)
    for h in range(FOLDS + 1):
        found = [row[h] for row in rows if h in row]
        if len(found) != len(pages):
            raise ValueError("neighbours are missing")
        save_pickle(out / f"neighbours-{h}.pkl", found)


def load_neighbours(held: int, out: Path = RUNS) -> Neighbours:
    with (out / f"neighbours-{held}.pkl").open("rb") as file:  # own data
        return pickle.load(file)


def own_neighbours(out: Path = RUNS) -> Neighbours:
    """What each page sees when it is scored: parameters and pool without its own fold."""
    by_fold = [load_neighbours(h, out) for h in range(FOLDS)]
    return [by_fold[r.fold or 0][i] for i, r in enumerate(world().records)]


def answer(
    query: Layout, matches: Sequence[Match], index: Index, params: M2Params, who: Sequence
) -> tuple[Prediction, Ballot | None]:
    tables, ballot = agree(index, query, matches, who, params)
    used = [index.page_ids[r] for r in ballot.rows] if ballot else []
    return prediction(query, tables, used, "M2"), ballot


def _grid_page(
    job: tuple[int, list[tuple[Match, ...]]],
) -> tuple[list[list[float]], list[tuple[PageScore, Ballot | None]]]:
    """F1 for each held-out fold and setting; full scores where the held-out fold is its own."""
    i, matches = job
    w, listed = world(), [ONE, *configurations().values()]
    index, who = index_for(m1.M1Params()), sources()  # only the annotated tables are used
    f1, own, seen = [], [], {}
    for h, near in enumerate(matches):
        row = []
        for params in listed:
            guess, ballot = answer(w.layouts[i], near, index, params, who)
            if guess.tables not in seen:
                seen[guess.tables] = score_page(w.truths[i], guess)
            score = seen[guess.tables]
            row.append(score.f1())
            if h == (w.records[i].fold or 0):
                own.append((score, ballot))
        f1.append(row)
    return f1, own


def grid(out: Path) -> None:
    text = json.dumps({n: asdict(c) for n, c in configurations().items()}, indent=1)
    (out / "configurations.json").write_text(text, encoding="utf-8")
    found = [load_neighbours(h, out) for h in range(FOLDS + 1)]
    jobs = [(i, [f[i] for f in found]) for i in range(len(world().records))]
    del found
    rows = pooled(_grid_page, jobs, 16)
    # page, held-out fold, setting; setting 0 is M1
    f1 = np.array([r[0] for r in rows])
    save_pickle(out / "grid.pkl", {"f1": f1, "own": [r[1] for r in rows]})


def load_grid(out: Path = RUNS) -> dict[str, Any]:
    with (out / "grid.pkl").open("rb") as file:
        return pickle.load(file)


def chosen(out: Path = RUNS) -> dict[int | None, str]:
    """Best setting per held-out fold, by the criterion of protocol 5.2 on the other folds."""
    records, f1, names = world().records, load_grid(out)["f1"], list(configurations())
    printed = np.array([r.material == "printed" for r in records])
    fold = np.array([r.fold for r in records])
    result: dict[int | None, str] = {}
    for h in (*range(FOLDS), None):
        use = fold != h  # all pages when h is None
        rows = f1[use, FULL if h is None else h, 1:]
        result[h] = names[int(np.argmax([criterion(v, printed[use]) for v in rows.T]))]
    return result


def predict_out_of_fold(out: Path) -> None:
    w, selection, near = world(), chosen(out), own_neighbours(out)
    (out / "selection.json").write_text(
        json.dumps({str(k): v for k, v in selection.items()}, indent=1), encoding="utf-8"
    )
    index, who, listed = index_for(m1.M1Params()), sources(), configurations()
    guesses, ballots = [], []
    for i, r in enumerate(w.records):
        guess, ballot = answer(w.layouts[i], near[i], index, listed[selection[r.fold]], who)
        check_references(guess.references, reference_pool(r, w.records, r.fold))
        guesses.append(guess)
        ballots.append(ballot)
    write_predictions(guesses, out, "M2-oof")
    save_pickle(out / "M2-oof.ballots.pkl", ballots)


def isolate(out: Path, pages: int = 20) -> None:
    """Repeat predictions from images, with only allowed references loaded and the rest closed."""
    w, images, first = world(), image_files(), m1_selection()
    selection = m1._selection(out)
    stored = {}
    for line in (out / "M2-oof.jsonl").read_text(encoding="utf-8").splitlines():
        data = json.loads(line)
        stored[data["page_id"]] = data
    who, prepared = sources(), []
    sample = range(0, len(w.records), len(w.records) // pages)[:pages]
    for i in sample:
        rows, fold = np.flatnonzero(own_pool(i)), w.records[i].fold or 0
        index = Index([w.references[j] for j in rows], m1.configurations()[first[fold]])
        params = configurations()[selection[str(fold)]]
        prepared.append((i, index, [who[j] for j in rows], params))
    attempts = close_annotations(also=("layouts.pkl", "truths.pkl"))
    for i, index, known, params in prepared:
        page = w.records[i].page_id
        query = m1.layout_of(images[page], "unnamed")
        found = retrieve(index, query, np.ones(len(index.counts), bool), KEEP)
        again, _ = answer(query, found.matches if found.best else (), index, params, known)
        if json.loads(json.dumps(to_dict(again)))["tables"] != stored[page]["tables"]:
            raise SystemExit(f"{page}: prediction differs without annotations")
    print(f"identical predictions on {len(prepared)} pages; attempts to open: {len(attempts)}")


def _develop_page(job: tuple[Path, str, str]) -> dict[str, tuple[Prediction, Ballot | None]]:
    path, page_id, group = job
    w, index = world(), index_for(m1.configurations()[m1_selection()[FULL]])
    query = m1.layout_of(path, page_id)
    found = retrieve(index, query, np.array([r.group_id != group for r in w.records]), KEEP)
    near = found.matches if found.best else ()
    selected = configurations()[m1._selection(RUNS)["None"]]
    listed = {"M2-dev": selected, "M2a-dev": configurations()["5 equal"]}
    return {k: answer(query, near, index, p, sources()) for k, p in listed.items()}


def develop(out: Path) -> None:
    if (out / "M2-dev.jsonl").exists():
        raise SystemExit("the development split is scored once per frozen method")
    images = image_files()
    records = [r for r in read_manifest() if r.split == "dev"]
    rows = pooled(_develop_page, [(images[r.page_id], r.page_id, r.group_id) for r in records])
    for name in rows[0]:
        write_predictions((row[name][0] for row in rows), out, name)
        save_pickle(out / f"{name}.ballots.pkl", [row[name][1] for row in rows])


def timing(out: Path, pages: int = 120) -> None:
    quiet_worker()
    w, images, who = world(), image_files(), sources()
    index = Index(w.references, m1.configurations()[m1_selection()[FULL]])
    params = configurations()[m1._selection(out)["None"]]
    total, extra = [], []
    for i in range(0, len(w.records), len(w.records) // pages)[:pages]:
        start = time.perf_counter()
        query = m1.layout_of(images[w.records[i].page_id], "timed")
        found = retrieve(index, query, own_pool(i), KEEP)
        middle = time.perf_counter()
        answer(query, found.matches if found.best else (), index, params, who)
        end = time.perf_counter()
        total.append(end - start)
        extra.append(end - middle)
    report = {
        "pages": len(total),
        "median s": round(statistics.median(total), 3),
        "p95 s": round(float(np.percentile(total, 95)), 3),
        "median s, vote and copy only": round(statistics.median(extra), 4),
        "peak memory MB, whole process": round(peak_memory() / 1e6),
    }
    (out / "timing.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


COMMANDS = {
    "neighbours": neighbours,
    "grid": grid,
    "predict": predict_out_of_fold,
    "isolate": isolate,
    "develop": develop,
    "timing": timing,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=list(COMMANDS))
    args = parser.parse_args()
    RUNS.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    COMMANDS[args.command](RUNS)
    print(f"{args.command}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
