"""Nested evaluation of table divisions and band refinement. Output: ignored `runs/1.5.4`.

cache   lines read from the stored maps of M6b, for the inner and the outer pages of each network
run     every listed setting on the inner fold, the choice there, and the choice on the outer fold

The networks and the maps are those of Sprint 1.5.3; nothing is trained except the small
regression of P4, on the inner fold. Settings and rules: docs/experiments/extension-1.5.4.md.
"""

import argparse
import json
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise, product
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables import bands as bd
from htr_tables.contracts import Prediction, Table
from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments.common import criterion, load_pickle, save_pickle
from htr_tables.experiments.neural_study import alone, list_rows
from htr_tables.experiments.retrieval_study import index_for, own_pool, pooled, world
from htr_tables.experiments.routing_study import RUNS as M3RUNS
from htr_tables.experiments.validation_study import PILOT, networks
from htr_tables.experiments.validation_study import RUNS as M6RUNS
from htr_tables.fusion import Graph, middle_of
from htr_tables.joint_retrieval import transfer
from htr_tables.layouts import _at as place_at
from htr_tables.metrics import PageScore, score_page
from htr_tables.partition import (
    FOLD,
    NEAR,
    NOBODY,
    Advice,
    PartitionParams,
    choose,
    decoder,
    features,
    paths,
    place,
    reach,
)  # fmt: skip
from htr_tables.partition import Path as Division
from htr_tables.separators import LINE, heat_graph

RUNS = Path("runs/1.5.4")
FOLDS_RUN = "folds-modal-gpu-15c6cad8"
FEW = 5  # references that give advice, as in M2-5


def refinements() -> dict[str, bd.BandParams]:
    return {f"{way} {n}": bd.BandParams(n, way) for way in ("path", "centre") for n in bd.COUNTS}


def configurations() -> dict[str, dict[str, dict[str, Any]]]:
    """Listed settings per variant. Price and sides of a line come from Sprint 1.5.3, per fold."""
    two = {"alike": (0.0, 2.0, 4.0, 8.0), "sliver": (0.0, 0.5, 1.0)}
    three = {"alike": (0.0, 4.0), "sliver": (0.0, 0.5, 1.0), "votes": (2.0, 4.0),
             "places": (0.0, 2.0), "trust": (0.0, 0.6)}  # fmt: skip
    only = {"votes": (1.0, 2.0, 4.0), "places": (0.0, 2.0), "trust": (0.0, 0.6)}

    def every(kind: str, grid: Mapping[str, Sequence[float]]) -> dict[str, dict[str, Any]]:
        rows = [dict(zip(grid, v, strict=True)) for v in product(*grid.values())]
        return {" ".join(f"{k} {v:g}" for k, v in r.items()): {"kind": kind, **r} for r in rows}

    return {
        "P0": {"as it was": {"kind": "P0"}},
        "P1": every("P1", {"alike": (0.3, 0.4, 0.5, 0.6, 0.7)}),
        "P2": every("P2", two),
        "P3": every("P3", three),
        "P3 references only": every("P3", only),
        "P4": {"regression": {"kind": "P4", "sliver": 0.5}},
        # Controls
        "usual count": every("P3", {"votes": (1.0, 2.0, 4.0)}),
        "central cut": {"always": {"kind": "central"}},
    }


@dataclass(frozen=True)
class Seen:
    """What is kept of one page from one network."""

    graph: Graph
    ends: np.ndarray
    places: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]  # per refinement


def _seen(job: tuple[int, np.ndarray]) -> tuple[int, Seen]:
    i, heat = job
    heat, layout = heat.astype(np.float32) / 255, world().layouts[i]
    graph = heat_graph(heat, layout)
    ends = reach(heat[LINE], graph, layout)
    new = {n: bd.refine_all(heat[LINE], graph, ends, layout, p) for n, p in refinements().items()}
    return i, Seen(graph, ends, new)


def cache(out: Path) -> None:
    rows, records = list_rows(), world().records
    for held, (inner, _, file) in networks(PILOT, FOLDS_RUN).items():
        data = np.load(file)
        heats = dict(zip(data["pages"].tolist(), data["heats"], strict=True))
        use = [i for i, r in enumerate(records) if r.fold in (held, inner)]
        done = pooled(_seen, [(i, heats[rows[records[i].page_id]]) for i in use], 4)
        save_pickle(out / f"seen-{held}.pkl", {"inner": inner, "pages": dict(done)})


def cuts(tables: Sequence[Table], middle: float, width: int) -> list[float]:
    return [(place_at(a.boundaries[-1], middle) + place_at(b.boundaries[0], middle)) / 2 / width
            for a, b in pairwise(tables)]  # fmt: skip


def advice_of(i: int, held: int, near: Sequence[Any]) -> Advice:
    """The best references on this page. The index holds no page of the query's group or fold."""
    layout, index = world().layouts[i], index_for(m1.M1Params())
    best = near[:FEW]
    placed = [transfer(m, index.references[m.row], layout) for m in best]
    found = [c for t in placed for c in cuts(t, middle_of(layout), layout.size[0])]
    return Advice(tuple(m.tables for m in best), tuple(found), best[0].score if best else 0.0)


def chance_advice(i: int, held: int, seed: int) -> Advice:
    """Control: references drawn at random from those allowed, where they lie on their own page."""
    w, rng = world(), np.random.default_rng((seed, i))
    allowed = [k for k in np.flatnonzero(own_pool(i)) if w.records[k].fold != held]
    drawn = rng.choice(allowed, FEW, replace=False)
    counts = tuple(len(w.truths[k].tables) for k in drawn)
    found: list[float] = []
    for k in drawn:
        layout = w.layouts[k]
        found += cuts(w.truths[k].tables, middle_of(layout), layout.size[0])
    return Advice(counts, tuple(found), 1.0)


def central_cut(graph: Graph, params: PartitionParams) -> Division:
    """Control: the lines of M6b, cut in two at the line or gap nearest the usual fold."""
    path = choose(graph, replace(params, kind="P0", alike=0.0, sliver=0.0))
    lines = sorted({k for t in path for k in t})
    if len(lines) < 4:
        return path
    options = [(a, a) for a in range(1, len(lines) - 1)]
    options += [(a, a + 1) for a in range(1, len(lines) - 2)
                if graph.x[lines[a + 1]] - graph.x[lines[a]] < NEAR]  # fmt: skip
    x = graph.x[lines]
    a, b = min(options, key=lambda o: abs((x[o[0]] + x[o[1]]) / 2 - FOLD))
    return tuple(lines[: a + 1]), tuple(lines[b:])


def answer(i: int, seen: Seen, path: Division, bands: str = "") -> tuple[Prediction, PageScore]:
    truth, layout, graph = world().truths[i], world().layouts[i], seen.graph
    if bands:
        x, slope, _ = seen.places[bands]
        graph = bd.moved(graph, x, slope)
    found = Prediction(truth.page_id, *layout.size, "M6b-P", "R",
                       tuple(place(path, graph, seen.ends, layout)))  # fmt: skip
    return found, score_page(truth, found)


def line_settings(held: int) -> tuple[float, float]:
    chosen = json.loads((M6RUNS / "selection.json").read_text("utf-8"))
    return alone()[chosen[str(held)]["setting"]]


def _evidence(job: tuple) -> dict[str, Any]:
    """Features for P4, and the score of every listed setting on an inner page."""
    i, held, seen, near, line, all_lines = job
    advice, result = advice_of(i, held, near), {}
    for variant, listed in configurations().items():
        if variant == "P4":
            continue
        for label, values in listed.items():
            result[variant, label] = _one(i, held, seen, advice, variant, values, line, "")[1]
    for name, setting in all_lines.items():  # the choice of price and sides again, by structure
        path = choose(seen.graph, PartitionParams("P0", *setting))
        result["P0 S", name] = answer(i, seen, path)[1]
    base = choose(seen.graph, PartitionParams("P0", *line))
    for name in refinements():
        result["bands", name] = answer(i, seen, base, name)[1]
    return {"scores": result, "features": _inputs(seen, line, advice),
            "tables": len(world().truths[i].tables)}  # fmt: skip


def _inputs(seen: Seen, line: tuple[float, float], advice: Advice) -> list[float] | None:
    values = configurations()["P4"]["regression"]
    found = paths(seen.graph, decoder(*line), values["sliver"])
    return features(found, seen.graph, advice) if len(found) > 1 else None


def _one(i: int, held: int, seen: Seen, advice: Advice, variant: str, values: Mapping[str, Any],
         line: tuple[float, float], bands: str, learned: float | None = None,
         ) -> tuple[Prediction, PageScore]:  # fmt: skip
    if variant == "central cut":
        path = central_cut(seen.graph, PartitionParams("P0", *line))
    else:
        if variant == "usual count":  # two tables, in every pool of references of this data
            advice = Advice((2,) * FEW, (), 1.0)
        elif not variant.startswith("P3") and variant != "random references":
            advice = NOBODY
        params = PartitionParams(price=line[0], sides=line[1], **values)
        path = choose(seen.graph, params, advice, learned)
    return answer(i, seen, path, bands)


def best_of(scores: Mapping[str, Sequence[PageScore]], printed: np.ndarray, floor: float) -> str:
    """Most whole pages, mean of printed and hand-drawn, among settings that keep boundary F1.

    `floor` is the F1 of P0. The first listed wins a tie, and it is the simplest.
    """

    def mean(name: str, value: str) -> float:
        rows = [s.f1() if value == "f1" else float(s.structure_right) for s in scores[name]]
        return criterion(np.array(rows), printed)

    good = [n for n in scores if mean(n, "f1") >= floor - 1e-9] or list(scores)
    return max(good, key=lambda n: (round(mean(n, "structure"), 9), round(mean(n, "f1"), 9)))


def _outer(job: tuple) -> dict[str, Any]:
    i, held, seen, near, line, picked, probability, other = job
    advice, listed, result = advice_of(i, held, near), configurations(), {}
    band = picked["bands"]
    for variant in listed:
        values = listed[variant][picked[variant]]
        learned = probability if variant == "P4" else None
        result[variant] = _one(i, held, seen, advice, variant, values, line, "", learned)
        if variant in ("P0", "P2", "P3", "P4"):
            name = f"{variant} + bands"
            result[name] = _one(i, held, seen, advice, variant, values, line, band, learned)
    for name in refinements():  # every number of bands on the frozen decoder, none chosen
        result[f"P0 + {name}"] = _one(
            i, held, seen, advice, "P0", listed["P0"]["as it was"], line, name
        )
    for name, line_ in (("P0 S", other), ("P2 S", other), ("P3 S", other)):
        variant = name[:2]
        values = listed[variant][picked[variant]]
        result[name] = _one(i, held, seen, advice, variant, values, line_, "")
    anyone = {**listed["P3"][picked["P3"]], "trust": 0.0}
    chance = [
        _one(i, held, seen, chance_advice(i, held, s), "random references", anyone, line, "")
        for s in range(5)
    ]
    bends = seen.places[band][2]
    return {"answers": result, "random references": [s for _, s in chance],
            "bend": bends[~np.isnan(bends)].tolist(), "kept": float(np.isnan(bends).mean())
            if len(bends) else 0.0}  # fmt: skip


def run(out: Path) -> None:
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    records, near = world().records, load_pickle(M3RUNS / "near.pkl")["rows"]
    chosen: dict[int, Any] = {}
    done: dict[int, Any] = {}
    for held in range(5):
        stored: Any = load_pickle(out / f"seen-{held}.pkl")
        line, pages = line_settings(held), stored["pages"]
        inner = [i for i in pages if records[i].fold == stored["inner"]]
        rows = pooled(_evidence, [(i, held, pages[i], near[i][held], line, alone())
                                  for i in inner], 4)  # fmt: skip
        printed = np.array([records[i].material == "printed" for i in inner])
        table: dict[str, dict[str, list[PageScore]]] = {}
        for key in rows[0]["scores"]:
            table.setdefault(key[0], {})[key[1]] = [r["scores"][key] for r in rows]
        base = np.array([s.f1() for s in table["P0"]["as it was"]])
        floor = criterion(base, printed)
        picked = {v: best_of(s, printed, floor) for v, s in table.items()} | {"P4": "regression"}
        use = [r for r in rows if r["features"] is not None]
        model = make_pipeline(StandardScaler(), LogisticRegression(C=0.3))
        model.fit([r["features"] for r in use], [r["tables"] > 1 for r in use])
        outer = [i for i in pages if records[i].fold == held]
        inputs = [_inputs(pages[i], line, advice_of(i, held, near[i][held])) for i in outer]
        chance = [None if x is None else float(model.predict_proba([x])[0, 1]) for x in inputs]
        work = [(i, held, pages[i], near[i][held], line, picked, p, alone()[picked["P0 S"]])
                for i, p in zip(outer, chance, strict=True)]  # fmt: skip
        done |= dict(zip(outer, pooled(_outer, work, 4), strict=True))
        inside = {v: {n: [criterion(np.array([s.f1() for s in p]), printed),
                          criterion(np.array([float(s.structure_right) for s in p]), printed)]
                      for n, p in s.items()} for v, s in table.items()}  # fmt: skip
        chosen[held] = {"inner fold": stored["inner"], "line": line, "picked": picked,
                        "inner F1 and structure": inside,
                        "regression": model[-1].coef_[0].round(3).tolist()}  # fmt: skip
        print(held, picked)
    (out / "selection.json").write_text(json.dumps(chosen, indent=1), encoding="utf-8")
    save_pickle(out / "outer.pkl", done)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("step", choices=("cache", "run"))
    parser.add_argument("--workers", type=int, default=5)
    args = parser.parse_args()
    m1.WORKERS = args.workers
    RUNS.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    {"cache": cache, "run": run}[args.step](RUNS)
    print(f"{args.step}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
