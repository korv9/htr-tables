"""Nested evaluation of M5. Output goes to the ignored folder `runs/1.5.2`. CPU only.

graphs    candidates, inputs and labels of every page for each outer fold, with the settings and
          references of Sprint 1.5 for that pair of folds
values    learned values: for the outer fold, and for each inner fold with that fold left out too
grid      the path of M4 with every listed setting
select    the choice on inner folds and its predictions on the outer fold
"""

import argparse
import json
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments import routing_study as m3
from htr_tables.experiments.common import criterion, load_pickle, save_pickle, write_predictions
from htr_tables.experiments.consensus_study import sources
from htr_tables.experiments.fusion_study import RUNS as M4RUNS
from htr_tables.experiments.fusion_study import finish, graph_of, m3_gains
from htr_tables.experiments.retrieval_study import index_for, pooled, world
from htr_tables.fusion import M4Params
from htr_tables.learned import M5Params, fit, inputs, value
from htr_tables.metrics import PageScore, score_page
from htr_tables.separators import partners_of
from htr_tables.splits import FOLDS

RUNS = Path("runs/1.5.2")
MODELS = {
    "logistic, C 0.1": M5Params("logistic", 0.1),
    "logistic, C 1": M5Params("logistic", 1.0),
    "boosting, 7 leaves": M5Params("boosting", 0.05, 7),
    "boosting, 15 leaves": M5Params("boosting", 0.05, 15),
}


def configurations() -> dict[str, tuple[str, M4Params]]:
    """Model and path. At most 50."""
    listed = {}
    for name in MODELS:
        for scale in (2.0, 4.0):
            for price in (0.4, 0.5):
                for near in (1.0, 2.0):
                    listed[f"{name}, scale {scale:g}, price {price}, columns {near:g}"] = (
                        name,
                        M4Params(voters=10, neighbours=near, low=0.45, high=0.65, price=price,
                                 learned=scale),
                    )  # fmt: skip
    return listed


def _graphs(job: tuple) -> dict[int, dict[str, Any]]:
    i, plus, near, gains, names, seen = job
    w, who, index = world(), sources(), index_for(m1.M1Params())
    query = w.layouts[i]
    result: dict[int, dict[str, Any]] = {}
    for held, matches in near.items():
        plain, diagnosis = plus[names[held]]
        guess, _ = m3.voted(query, matches, index, who)
        base = m3.decide(plain, guess, gains[held])
        answers = {"M0+": plain.tables, "M2-5": guess.tables, "M3": base.tables}
        graph = graph_of(
            query, diagnosis, plain.tables, matches, answers, seen, index, who, 0.006
        )  # fmt: skip
        result[held] = {"graph": graph, "base": base, "x": inputs(graph, query),
                        "y": partners_of(w.truths[i], graph, query)}  # fmt: skip
    return result


def page_jobs() -> list[tuple]:
    """What the graphs of a page are made from, for every outer fold."""
    records = world().records
    plus, near = (load_pickle(m3.RUNS / f"{n}.pkl")["rows"] for n in ("plus", "near"))
    kept, chosen = load_pickle(m3.RUNS / "select.pkl"), m3.settings(records)["M0+"]
    seen = np.load(M4RUNS / "rulings.npz")["vertical"]
    return [
        (i, plus[i], near[i], m3_gains(i, r.fold or 0, kept),
         {h: chosen[r.fold or 0, h] for h in range(FOLDS)}, seen[i])
        for i, r in enumerate(records)
    ]  # fmt: skip


def graphs(out: Path) -> None:
    save_pickle(out / "graphs.pkl", pooled(_graphs, page_jobs(), 8))


def _values(job: tuple[int, int | None, str, np.ndarray, np.ndarray, np.ndarray, list]) -> tuple:
    held, inner, name, x, y, weight, test = job
    model = fit(MODELS[name], x, y, weight)
    return held, inner, name, [value(model, t) for t in test]


def values(out: Path) -> None:
    pages: Any = load_pickle(out / "graphs.pkl")
    fold = np.array([r.fold for r in world().records])
    jobs, places = [], {}
    for held in range(FOLDS):
        for inner in (None, *(f for f in range(FOLDS) if f != held)):
            train = np.flatnonzero((fold != held) & (fold != inner))
            test = np.flatnonzero(fold == (held if inner is None else inner))
            rows = [pages[i][held] for i in train]
            x, y = np.concatenate([p["x"] for p in rows]), np.concatenate([p["y"] for p in rows])
            # Every page counts the same, however many candidates it has.
            weight = np.concatenate([np.full(len(p["y"]), 20 / max(1, len(p["y"]))) for p in rows])
            places[held, inner] = test
            for name in MODELS:
                jobs.append((held, inner, name, x, y, weight, [pages[i][held]["x"] for i in test]))
    kept: list[dict[tuple[int, str], np.ndarray]] = [{} for _ in fold]
    for held, inner, name, found in pooled(_values, jobs, 1):
        for i, v in zip(places[held, inner], found, strict=True):
            kept[i][held, name] = v
    save_pickle(out / "values.pkl", kept)


def _page(job: tuple) -> dict[int, dict[str, Any]]:
    i, pages, learned = job
    w = world()
    query, own = w.layouts[i], w.records[i].fold
    result: dict[int, dict[str, Any]] = {}
    for held, page in pages.items():
        known: dict[tuple, PageScore] = {}
        scores, predictions = {}, {}
        for name, (model, params) in configurations().items():
            graph = replace(page["graph"], learned=learned[held, model])
            found = replace(finish(graph, params, query, page["base"]), method="M5")
            if found.tables not in known:
                known[found.tables] = score_page(w.truths[i], found)
            scores[name], predictions[name] = known[found.tables], found
        result[held] = {"f1": [s.f1() for s in scores.values()],
                        "right": [s.structure_right for s in scores.values()]}  # fmt: skip
        if held == own:
            result[held] |= {"scores": scores, "predictions": predictions}
    return result


def grid(out: Path) -> None:
    pages, learned = load_pickle(out / "graphs.pkl"), load_pickle(out / "values.pkl")
    jobs = [(i, p, v) for i, (p, v) in enumerate(zip(pages, learned, strict=True))]
    save_pickle(out / "grid.pkl", pooled(_page, jobs, 8))


def select(out: Path) -> None:
    rows: Any = load_pickle(out / "grid.pkl")
    records = world().records
    names, fold = list(configurations()), np.array([r.fold for r in records])
    printed = np.array([r.material == "printed" for r in records])
    result: dict[str, Any] = {}
    for held in range(FOLDS):
        use = np.flatnonzero(fold != held)
        entry: dict[str, Any] = {}
        for measure in ("f1", "right"):
            found = np.array([rows[i][held][measure] for i in use], float)
            inner = {n: criterion(found[:, k], printed[use]) for k, n in enumerate(names)}
            entry[measure] = {"inner": inner, "M5": max(names, key=inner.__getitem__)}
            for kind in ("logistic", "boosting"):
                same = [n for n in names if n.startswith(kind)]
                entry[measure][kind] = max(same, key=inner.__getitem__)
        result[str(held)] = entry
    (out / "m5-selection.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    best = [result[str(r.fold)]["f1"]["M5"] for r in records]
    write_predictions(
        [rows[i][int(fold[i])]["predictions"][n] for i, n in enumerate(best)], out, "M5-oof"
    )


COMMANDS = {"graphs": graphs, "values": values, "grid": grid, "select": select}


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=list(COMMANDS))
    parser.add_argument("--workers", type=int, default=1, help="processes; about 400 MB each")
    args = parser.parse_args()
    m1.WORKERS = args.workers
    RUNS.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    COMMANDS[args.command](RUNS)
    print(f"{args.command}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
