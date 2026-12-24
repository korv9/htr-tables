"""Nested evaluation of M4. Output goes to the ignored folder `runs/1.5.1`.

rulings   ruling evidence of every page, once, from the images
grid      every listed setting on every page, for each outer fold the page may be used with
select    the choice on inner folds, and its predictions on the outer fold
isolate   repeats 20 pages from images while annotation files cannot be opened
develop   development split, meant to be run once
timing    one process, one thread: seconds and memory per page

Settings of M0+ and M1, references and the choices of M3 are those of Sprint 1.5 for the same pair
of folds. So nothing of outer fold k shapes what is chosen for fold k.
"""

import argparse
import json
import time
from collections.abc import Mapping, Sequence
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.baselines import RIDGE, Diagnosis, M0PlusParams
from htr_tables.benchmark import read_manifest
from htr_tables.consensus import M2Params, neighbours
from htr_tables.contracts import Prediction, Table, to_dict
from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments import routing_study as m3
from htr_tables.experiments.common import (
    close_annotations,
    criterion,
    image_files,
    load_pickle,
    peak_memory,
    quiet_worker,
    save_pickle,
    write_predictions,
)
from htr_tables.experiments.consensus_study import sources
from htr_tables.experiments.retrieval_study import index_for, own_pool, pooled, world
from htr_tables.fusion import Graph, M4Params, build, draw, fuse
from htr_tables.joint_retrieval import Index, Match, retrieve, transfer
from htr_tables.layouts import Layout
from htr_tables.metrics import PageScore, score_page
from htr_tables.rulings import find_masks, read_grey, shrink, summarise
from htr_tables.splits import FOLDS

RUNS = Path("runs/1.5.1")
FAMILIES = ("M4a", "M4b", "M4c")
TEN = M2Params(neighbours=10)
STEP = 0.005  # a richer family must win by this much, as in Sprint 1.5


def configurations() -> dict[str, M4Params]:
    """At most 50, frozen before folds 3 and 4 were scored. The first one wins a tie."""
    listed: dict[str, M4Params] = {}
    for frame in ("M3", "M2-5"):
        for join in (0.006, 0.004):
            listed[f"M4a, {frame}, join {join}"] = M4Params("union", join=join, frame=frame)
    alone = M4Params("single", voters=10, votes=1.5, own=0.0)
    for frame in ("M3", "M2-5"):
        for price in (1.2, 1.5, 1.8):
            listed[f"M4b, {frame}, price {price}"] = replace(alone, price=price, frame=frame)
    listed["M4b, M3, equal weights"] = M4Params("single", price=1.3)
    listed["M4b, M3, five voters"] = replace(alone, price=1.5, voters=5)
    base = M4Params("path", voters=10, own=0.0, neighbours=2.0)
    for low, high in ((0.45, 0.65), (0.5, 0.65), (0.5, 0.7)):
        for votes, price in ((1.0, 1.8), (1.5, 2.2), (1.5, 2.5), (2.0, 2.6)):
            for near in (2.0, 3.0):
                name = f"M4c, trust {low}-{high}, votes {votes:g}, price {price}, columns {near:g}"
                listed[name] = replace(
                    base, low=low, high=high, votes=votes, price=price, neighbours=near
                )
    a = replace(base, low=0.45, high=0.65)
    b = replace(a, votes=1.5, price=2.2)
    for label, p in (("votes 1", replace(a, price=1.8)), ("votes 1.5", b)):
        listed |= {
            f"M4c, {label}, margin 1": replace(p, margin=1.0),
            f"M4c, {label}, five voters": replace(p, voters=5),
            f"M4c, {label}, stay 0.5": replace(p, stay=0.5),
            f"M4c, {label}, join 0.004": replace(p, join=0.004),
            f"M4c, {label}, tables of M2-5": replace(p, count="M2-5"),
        }
    listed["M4c, votes 1.5, clear rulings count more"] = replace(b, visual=1.5, price=2.7)
    listed["M4c, votes 1.5, own lines count"] = replace(b, own=0.3)
    return listed


def ablations() -> dict[str, M4Params]:
    """Choose nothing. Each takes one part away from one fixed setting."""
    p = M4Params("path", voters=10, own=0.0, neighbours=2.0, low=0.45, high=0.65, votes=1.5,
                 price=2.2)  # fmt: skip
    return {
        "fixed setting": p,
        "only moved to rulings": replace(p, kind="redraw"),
        "no visual support": replace(p, visual=0.0, price=1.35),
        "no votes for lines": replace(p, votes=0.0, price=1.0),
        "no votes for columns": replace(p, neighbours=0.0),
        "always believe the references": replace(p, low=-2.0, high=-1.0),
        "never believe their columns": replace(p, low=2.0, high=3.0),
        "any number of tables": replace(p, count="free"),
        "price of thin columns": replace(p, narrow=1.0),
    }


def family(name: str) -> str:
    return name[:3]


def _rulings(path: Path) -> np.ndarray:
    image = read_grey(path)
    seen = summarise(find_masks(shrink(image), (image.shape[1], image.shape[0]), RIDGE))
    return (seen.vertical * 255).round().astype(np.uint8)


def rulings(out: Path) -> None:
    images = image_files()
    found = pooled(_rulings, [images[r.page_id] for r in world().records], 16)
    np.savez_compressed(out / "rulings.npz", vertical=np.stack(found))


def graph_of(
    query: Layout,
    diagnosis: Diagnosis,
    plain: Sequence[Table],
    matches: Sequence[Match],
    answers: Mapping[str, Sequence[Table]],
    seen: np.ndarray,
    index: Index,
    who: Sequence[tuple[str, str]],
    join: float,
) -> Graph:
    near = neighbours(matches, who, TEN)
    placed = [transfer(m, index.references[m.row], query) for m in near]
    score = float(np.mean([m.score for m in near[:5]])) if near else 0.0
    return build(query, diagnosis, plain, placed, score, seen / 255, dict(answers), join)


def finish(graph: Graph, params: M4Params, query: Layout, base: Prediction) -> Prediction:
    """`base` is the answer of M3, kept when the path gives nothing better."""
    path, gain = fuse(graph, params)
    tables = draw(path, graph, query, base.tables) if path else []
    if not tables:
        return replace(base, method="M4")
    return replace(base, method="M4", tables=tuple(tables), decision="accepted", reason="",
                   confidence=gain)  # fmt: skip


def _page(job: tuple) -> dict[int, dict[str, Any]]:
    """Scores of all settings for one page, for every outer fold; more for its own fold."""
    i, plus, near, gains, names, seen = job
    w, who, index = world(), sources(), index_for(m1.M1Params())  # only annotated tables are used
    query, own, result = w.layouts[i], w.records[i].fold, {}
    known: dict[tuple, PageScore] = {}
    for held, matches in near.items():
        plain, diagnosis = plus[names[held]]
        guess, _ = m3.voted(query, matches, index, who)
        base = m3.decide(plain, guess, gains[held])
        answers = {"M0+": plain.tables, "M2-5": guess.tables, "M3": base.tables}
        listed = configurations() | (ablations() if held == own else {})
        graphs: dict[float, Graph] = {}
        scores: dict[str, PageScore] = {}
        predictions = {}
        for name, p in listed.items():
            if p.join not in graphs:
                graphs[p.join] = graph_of(
                    query, diagnosis, plain.tables, matches, answers, seen, index, who, p.join
                )
            found = finish(graphs[p.join], p, query, base)
            if found.tables not in known:
                known[found.tables] = score_page(w.truths[i], found)
            scores[name] = known[found.tables]
            predictions[name] = found
        result[held] = {"f1": [s.f1() for s in scores.values()],
                        "right": [s.structure_right for s in scores.values()]}  # fmt: skip
        if held == own:
            result[held] |= {"scores": scores, "predictions": predictions, "graph": graphs[0.006]}
    return result


def m3_gains(i: int, fold: int, kept: dict[str, Any]) -> dict[int, float]:
    """Preference of M3 for one page under each outer fold; inner choices for the other folds."""
    chosen = kept["selected"]
    return {
        h: float((kept["gains"][chosen[h]] if h == fold else kept["inner gains"][h, chosen[h]])[i])
        for h in range(FOLDS)
    }


def grid(out: Path) -> None:
    records = world().records
    plus, near = (load_pickle(m3.RUNS / f"{n}.pkl")["rows"] for n in ("plus", "near"))
    kept, chosen = load_pickle(m3.RUNS / "select.pkl"), m3.settings(records)["M0+"]
    seen = np.load(out / "rulings.npz")["vertical"]
    jobs = [
        (i, plus[i], near[i], m3_gains(i, r.fold or 0, kept),
         {h: chosen[r.fold or 0, h] for h in range(FOLDS)}, seen[i])
        for i, r in enumerate(records)
    ]  # fmt: skip
    save_pickle(out / "grid.pkl", {"names": list(configurations()), "rows": pooled(_page, jobs, 8)})


def simplest_good(inner: Mapping[str, float]) -> str:
    """Best of the simplest family; a richer family needs STEP more."""
    best = ""
    for f in FAMILIES:
        top = max((n for n in inner if family(n) == f), key=inner.__getitem__)
        if not best or inner[top] >= inner[best] + STEP:
            best = top
    return best


def select(out: Path) -> None:
    listed = configurations()
    if len(listed) > 50:
        raise ValueError("protocol v1 allows 50 configurations")
    data, records = load_pickle(out / "grid.pkl"), world().records
    fold = np.array([r.fold for r in records])
    printed = np.array([r.material == "printed" for r in records])
    names, rows = data["names"], data["rows"]
    result: dict[str, Any] = {}
    for held in (*range(FOLDS), None):
        use = np.flatnonzero(fold != held)
        entry: dict[str, Any] = {}
        for measure in ("f1", "right"):
            # Without an outer fold, a page counts as when its own fold is held out.
            values = np.array(
                [rows[i][int(fold[i]) if held is None else held][measure] for i in use], float
            )
            inner = {n: criterion(values[:, k], printed[use]) for k, n in enumerate(names)}
            entry[measure] = {"inner": inner, "M4": simplest_good(inner)}
            for f in FAMILIES:
                entry[measure][f] = max((n for n in names if family(n) == f), key=inner.__getitem__)
        result[str(held)] = entry
    (out / "selection.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    best = [result[str(r.fold)]["f1"]["M4c"] for r in records]
    write_predictions(
        [rows[i][int(fold[i])]["predictions"][n] for i, n in enumerate(best)], out, "M4c-oof"
    )


def chosen(out: Path, held: int | None, name: str = "M4c", measure: str = "f1") -> str:
    data = json.loads((out / "selection.json").read_text(encoding="utf-8"))
    return data[str(held)][measure][name]


def one_page(
    path: Path,
    plus: M0PlusParams,
    index: Index,
    allowed: np.ndarray,
    who: Sequence[tuple[str, str]],
    router: Any,  # noqa: ANN401
    params: M4Params,
) -> tuple[Prediction, dict[str, float]]:
    """The whole system on one image. The steps of M3 are repeated here to reach its parts."""
    base, _, spent = m3.one_page(path, plus, index, allowed, who, router)
    start = time.perf_counter()
    plain, diagnosis = m3.predict(path, "unnamed", plus)
    query = m1.layout_of(path, "unnamed")
    found = retrieve(index, query, allowed, m3.KEEP)
    matches = found.matches if found.best else ()
    guess, _ = m3.voted(query, matches, index, who)
    seen = _rulings(path)
    ready = time.perf_counter()
    answers = {"M0+": plain.tables, "M2-5": guess.tables, "M3": base.tables}
    graph = graph_of(
        query, diagnosis, plain.tables, matches, answers, seen, index, who, params.join
    )
    built = time.perf_counter()
    result = finish(graph, params, query, base)
    done = time.perf_counter()
    return result, {"M3": spent["all"], "repeated steps": ready - start, "graph": built - ready,
                    "path": done - built}  # fmt: skip


def isolate(out: Path, pages: int = 20) -> None:
    w, images, who = world(), image_files(), sources()
    text = (out / "M4c-oof.jsonl").read_text(encoding="utf-8").splitlines()
    stored = {d["page_id"]: d for d in map(json.loads, text)}
    systems = {h: m3._system(h, m3.RUNS) for h in range(FOLDS)}
    prepared = []
    for i in range(0, len(w.records), len(w.records) // pages)[:pages]:
        fold = w.records[i].fold or 0
        plus, params, router = systems[fold]
        near = np.flatnonzero(own_pool(i))
        index = Index([w.references[j] for j in near], params)
        best = configurations()[chosen(out, fold)]
        prepared.append(
            (w.records[i].page_id, plus, index, [who[j] for j in near], router, best)
        )  # fmt: skip
    attempts = close_annotations(also=("layouts.pkl", "truths.pkl"))
    for page, plus, index, known, router, best in prepared:
        everything = np.ones(len(index.counts), bool)
        again, _ = one_page(images[page], plus, index, everything, known, router, best)
        data = json.loads(json.dumps(to_dict(again)))
        if any(data[k] != stored[page][k] for k in ("tables", "decision")):
            raise SystemExit(f"{page}: answer differs without annotations")
    print(f"identical answers on {len(prepared)} pages; attempts to open: {len(attempts)}")


def develop(out: Path) -> None:
    """The development split has been scored for M0+ to M3 before. M4 is scored once."""
    if (out / "M4c-dev.jsonl").exists():
        raise SystemExit("the development split is scored once per frozen method")
    w, images, who = world(), image_files(), sources()
    plus, params, router = m3._system(None, m3.RUNS)
    index, best, answers = Index(w.references, params), configurations()[chosen(out, None)], []
    for r in (r for r in read_manifest() if r.split == "dev"):
        allowed = np.array([t.group_id != r.group_id for t in w.records])
        found, _ = one_page(images[r.page_id], plus, index, allowed, who, router, best)
        answers.append(replace(found, page_id=r.page_id))
    write_predictions(answers, out, "M4c-dev")


def timing(out: Path, pages: int = 120) -> None:
    quiet_worker()
    w, images, who = world(), image_files(), sources()
    plus, params, router = m3._system(None, m3.RUNS)
    index, best, spent = Index(w.references, params), configurations()[chosen(out, None)], []
    for i in range(0, len(w.records), len(w.records) // pages)[:pages]:
        path = images[w.records[i].page_id]
        spent.append(one_page(path, plus, index, own_pool(i), who, router, best)[1])
    report: dict[str, Any] = {"pages": len(spent)}
    for k in spent[0]:
        times = [s[k] for s in spent]
        report[k] = {"median s": round(float(np.median(times)), 5),
                     "p95 s": round(float(np.percentile(times, 95)), 5)}  # fmt: skip
    report["peak memory MB, whole process"] = round(peak_memory() / 1e6)
    (out / "timing.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


def settings(out: Path) -> None:
    text = json.dumps({n: asdict(c) for n, c in configurations().items()}, indent=1)
    (out / "configurations.json").write_text(text, encoding="utf-8")


COMMANDS = {"settings": settings, "rulings": rulings, "grid": grid, "select": select,
            "isolate": isolate, "develop": develop, "timing": timing}  # fmt: skip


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
