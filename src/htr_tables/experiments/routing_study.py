"""Nested evaluation of M3 under protocol v1. Output goes to the ignored folder `runs/1.5`.

inputs    settings of M0+ and M1 for every pair of folds, and both answers they give
rows      features and scores: for each outer fold, pages that never met that fold
select    every listed router on inner folds, the choice, and its predictions on the outer fold
quality   is the chosen answer good? A separate model, fitted the same way
ablate    other inputs for two fixed settings, and permuted inputs
isolate   repeats 20 pages from images while annotation files cannot be opened
develop   router from all five folds, development split, meant to be run once
timing    one process, one thread: seconds and memory per page

Outer fold k is evaluated once. A training page in fold j has answers whose settings were chosen
without folds j and k and whose references come from neither. Only then is a router fitted.
Files carry a key of what they depend on, and are used again only when the key is the same.
"""

import argparse
import hashlib
import json
import pickle
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.baselines import Diagnosis, M0PlusParams, predict
from htr_tables.benchmark import read_manifest
from htr_tables.consensus import M2Params, agree
from htr_tables.contracts import Prediction, to_dict
from htr_tables.experiments import baseline_study as lines
from htr_tables.experiments import retrieval_study as m1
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
from htr_tables.joint_retrieval import Index, Match, retrieve, verify, weight
from htr_tables.metrics import PageScore, score_page
from htr_tables.routing import (
    CORE,
    FEATURES,
    IMAGE,
    JUDGED,
    JUDGES,
    OF_LINES,
    WIDE,
    Outcome,
    Router,
    columns,
    configurations,
    describe,
    fit,
    fit_judge,
    matrix,
    simplest_good,
)
from htr_tables.rulings import read_grey, shrink
from htr_tables.splits import FOLDS, PageRecord

RUNS = Path("runs/1.5")
VOTES = M2Params()  # M2-5: five equal votes, fixed by the owner after Sprint 1.4
KEEP = 10  # references kept per page
CODE = (
    "baselines", "consensus", "joint_retrieval", "layouts", "metrics", "rulings",
)  # fmt: skip


@dataclass(frozen=True)
class Rows:
    """What one outer fold needs. `x`, `f1` and `right` are in the order of the training pages."""

    held: int | None
    key: str
    x: np.ndarray
    f1: np.ndarray  # M0+, M2-5
    right: np.ndarray
    fold: np.ndarray
    printed: np.ndarray
    group: np.ndarray
    met: tuple[tuple[int, ...], ...]  # folds that a page's references or settings could come from

    def outcome(self, use: np.ndarray) -> Outcome:
        return Outcome(self.f1[use], self.right[use])


def digest(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:16]


def code_key() -> str:
    folder = Path(__file__).parents[1]
    return digest(*(hashlib.sha256((folder / f"{n}.py").read_bytes()).hexdigest() for n in CODE))


def allowed_folds(own: int, held: int | None) -> tuple[int, ...]:
    """Folds that may shape the answer of a page in fold `own` when `held` is the outer fold."""
    return tuple(f for f in range(FOLDS) if f not in (own, held))


def pick(f1: np.ndarray, use: np.ndarray, printed: np.ndarray) -> int:
    """Protocol 5.2 on the pages in `use`; `f1` has one row per setting."""
    return int(np.argmax([criterion(row[use], printed[use]) for row in f1]))


def settings(records: Sequence[PageRecord]) -> dict[str, dict[tuple[int, int | None], str]]:
    """Setting of M0+ and M1 for a page in fold `own` with outer fold `held`.

    The outer fold is absent from scores and references. The page's own fold is absent from the
    scores. While choosing M1, its pages may still have been references for others: that can
    touch inner folds only, never the outer one.
    """
    fold = np.array([r.fold for r in records])
    printed = np.array([r.material == "printed" for r in records])
    plus = np.array([[s.f1() for s in row] for row in lines.load_grid(lines.RUNS)["M0+"]])
    grid = np.array(
        [[[s.f1() for s in page] for page in setting] for setting in m1.load_grid()]
    )  # setting, page, held-out fold
    names = list(lines.configurations("M0+")), list(m1.configurations())
    result: dict[str, dict[tuple[int, int | None], str]] = {"M0+": {}, "M1": {}}
    for held in (*range(FOLDS), None):
        for own in range(FOLDS):
            use = np.isin(fold, allowed_folds(own, held))
            # Without an outer fold, a page is treated as when its own fold is held out.
            scores = grid[:, :, own if held is None else held]
            result["M0+"][own, held] = names[0][pick(plus, use, printed)]
            result["M1"][own, held] = names[1][pick(scores, use, printed)]
    return result


def _plus_page(job: tuple[Path, str, tuple[str, ...]]) -> dict[str, tuple[Prediction, Diagnosis]]:
    path, page_id, names = job
    params = lines.configurations("M0+")
    return {n: predict(path, page_id, params[n]) for n in names}


def _look(path: Path) -> tuple[float, ...]:
    """Contrast, spread, width and proportions: the separate image group."""
    image = read_grey(path)
    grey = shrink(image, 600)
    low, high = np.percentile(grey, [5, 95])
    return float(high - low), float(grey.std()), float(image.shape[1]), image.shape[1] / len(image)


def _near_page(job: tuple[int, str, tuple[int, ...]]) -> dict[int, tuple[Match, ...]]:
    """References of one page for several outer folds, with one setting of M1."""
    i, name, held = job
    w, index = world(), index_for(m1.configurations()[name])
    query = w.layouts[i]
    if (weight(query.support, index.params) > 0).sum() < 3:
        return dict.fromkeys(held, ())
    coarse, known, result = index.coarse(query), {}, {}  # type: ignore[var-annotated]
    for h in held:
        found = verify(index, query, w.pools[i, h], coarse, known, KEEP)
        result[h] = found.matches if found.best else ()
    return result


def inputs(out: Path) -> None:
    w, images = world(), image_files()
    chosen, fold = settings(w.records), [r.fold or 0 for r in w.records]
    pairs = [(own, held) for held in (*range(FOLDS), None) for own in range(FOLDS)]
    text = {m: {f"own {o}, outer {h}": v[o, h] for o, h in pairs} for m, v in chosen.items()}
    (out / "settings.json").write_text(json.dumps(text, indent=1), encoding="utf-8")
    key = digest(code_key(), text)
    if not _have(out / "plus.pkl", key):
        jobs = []
        for r, own in zip(w.records, fold, strict=True):
            names = {chosen["M0+"][own, h] for h in (*range(FOLDS), None)}
            jobs.append((images[r.page_id], r.page_id, tuple(sorted(names))))
        save_pickle(out / "plus.pkl", {"key": key, "rows": pooled(_plus_page, jobs)})
        print("lines done", flush=True)
    if not _have(out / "look.pkl", "1"):
        rows = pooled(_look, [images[r.page_id] for r in w.records], 16)
        save_pickle(out / "look.pkl", {"key": "1", "rows": rows})
    if not _have(out / "near.pkl", key):
        wanted: dict[tuple[str, int], list[int]] = {}
        for i, own in enumerate(fold):
            for h in range(FOLDS):  # with h == own, the pool is that of the page when scored
                wanted.setdefault((chosen["M1"][own, h], i), []).append(h)
        near = [(name, i, tuple(h)) for (name, i), h in sorted(wanted.items())]
        found = pooled(_near_page, [(i, name, h) for name, i, h in near], 16)
        rows: list[dict[int, tuple[Match, ...]]] = [{} for _ in fold]  # type: ignore[no-redef]
        for (_, i, _), row in zip(near, found, strict=True):
            rows[i] |= row
        save_pickle(out / "near.pkl", {"key": key, "rows": rows})


def _have(path: Path, key: str) -> bool:
    return path.exists() and load_pickle(path)["key"] == key


def voted(query: Any, matches: Sequence[Match], index: Index, who: Sequence) -> tuple:  # noqa: ANN401
    tables, ballot = agree(index, query, matches, who, VOTES)
    used = [index.page_ids[r] for r in ballot.rows] if ballot else []
    return m1.prediction(query, tables, used, "M2-5"), ballot


def _rows_page(job: tuple) -> dict[int, tuple[dict[str, float], list[PageScore]]]:
    i, plus, near, look, names = job
    w, who, index = world(), sources(), index_for(m1.M1Params())  # only annotated tables are used
    groups, result = [g for _, g in who], {}
    seen: dict[tuple, PageScore] = {}
    for held, matches in near.items():
        plain, diagnosis = plus[names[held]]
        guess, ballot = voted(w.layouts[i], matches, index, who)
        row = describe(w.layouts[i], diagnosis, plain, matches, ballot, guess, groups, look)
        for p in (plain, guess):
            if p.tables not in seen:
                seen[p.tables] = score_page(w.truths[i], p)
        result[held] = row, [seen[plain.tables], seen[guess.tables]]
    return result


def rows(out: Path) -> None:
    """For outer fold k, the rows of fold k itself are what the frozen router is tested on."""
    w = world()
    records, fold = w.records, np.array([r.fold for r in w.records])
    chosen = settings(records)
    plus, near, look = (load_pickle(out / f"{n}.pkl") for n in ("plus", "near", "look"))
    jobs = [
        (i, plus["rows"][i], near["rows"][i], look["rows"][i],
         {h: chosen["M0+"][int(fold[i]), h] for h in range(FOLDS)})
        for i in range(len(records))
    ]  # fmt: skip
    found = pooled(_rows_page, jobs, 16)
    who = {f: sorted({r.group_id for r in records if r.fold == f}) for f in range(FOLDS)}
    scores = {}
    for held in (*range(FOLDS), None):
        page = [found[i][int(fold[i]) if held is None else held] for i in range(len(records))]
        met = tuple(allowed_folds(int(f), held) for f in fold)
        shaped = {f: who[f] for f in range(FOLDS) if f != held}
        table = Rows(
            held, digest(near["key"], held, shaped, sorted(FEATURES)), matrix([p[0] for p in page]),
            np.array([[s.f1() for s in p[1]] for p in page]),
            np.array([[float(s.structure_right) for s in p[1]] for p in page]),
            fold, np.array([r.material == "printed" for r in records]),
            np.array([r.group_id for r in records]), met,
        )  # fmt: skip
        save_pickle(out / f"rows-{held}.pkl", vars(table))
        scores[held] = [p[1] for p in page]
    # Full scores of what each page gets when it is evaluated.
    save_pickle(out / "own-scores.pkl", scores[None])


def load_rows(held: int | None, out: Path = RUNS) -> Rows:
    with (out / f"rows-{held}.pkl").open("rb") as file:  # own data
        table = Rows(**pickle.load(file))
    if table.held != held:
        raise ValueError("rows belong to another outer fold")
    return table


def value(table: Rows, use: np.ndarray, choice: np.ndarray) -> float:
    """Criterion of protocol 5.2 for the chosen answers."""
    return criterion(table.f1[use, choice], table.printed[use])


def inner_choices(table: Rows, name: str) -> np.ndarray:
    """Preference on each training page by a router fitted without the page's fold."""
    result = np.full(len(table.x), np.nan)
    for fold in range(FOLDS):
        if fold == table.held:
            continue
        test = table.fold == fold
        train = ~test & (table.fold != table.held)
        if set(table.group[train]) & set(table.group[test | (table.fold == table.held)]):
            raise ValueError("a source group is on both sides")
        router = fit(configurations()[name], table.x[train], table.outcome(train))
        result[test] = router.gain(table.x[test])
    return result


def _inner_job(job: tuple[int | None, str]) -> np.ndarray:
    held, name = job
    return inner_choices(load_rows(held), name)


def fit_outside(table: Rows, name: str) -> Router:
    """Router for the outer fold, from all pages outside it."""
    train = table.fold != table.held
    return fit(configurations()[name], table.x[train], table.outcome(train))


def select(out: Path) -> None:
    listed = list(configurations())
    if len(listed) > 50:
        raise ValueError("protocol v1 allows 50 configurations")
    text = json.dumps({n: asdict(c) for n, c in configurations().items()}, indent=1)
    (out / "configurations.json").write_text(text, encoding="utf-8")
    folds: list[int | None] = [*range(FOLDS), None]
    jobs = [(held, name) for held in folds for name in listed]
    found = dict(zip(jobs, pooled(_inner_job, jobs, 4), strict=True))
    inner: dict[int | None, dict[str, float]] = {}
    gains = {name: np.full(len(world().records), np.nan) for name in listed}
    for held in folds:
        table = load_rows(held)
        use = np.flatnonzero(table.fold != held)
        inner[held] = {n: value(table, use, (found[held, n][use] > 0).astype(int)) for n in listed}
        if held is None:
            continue
        test = table.fold == held
        for name in listed:
            gains[name][test] = fit_outside(table, name).gain(table.x[test])
    selected = {h: simplest_good(v) for h, v in inner.items()}
    if any(np.isnan(g).any() for g in gains.values()):
        raise ValueError("a page has no decision")
    save_pickle(out / "select.pkl", {"inner": inner, "gains": gains, "selected": selected,
                               "inner gains": found})  # fmt: skip
    kept = {str(k): v for k, v in selected.items()}
    (out / "selection.json").write_text(json.dumps(kept, indent=1), encoding="utf-8")
    fold = np.array([r.fold for r in world().records])
    own = np.array([gains[selected[int(f)]][i] for i, f in enumerate(fold)])
    write_predictions(final(out, own), out, "M3-oof")


def quality(out: Path) -> None:
    """Is the chosen answer good? Fitted on training pages with choices from inner folds."""
    kept = load_pickle(out / "select.pkl")
    result = {kind: np.full((len(world().records), len(JUDGED)), np.nan) for kind in JUDGES}
    for held in range(FOLDS):
        table, name = load_rows(held), kept["selected"][held]
        test = table.fold == held
        gain = np.where(test, kept["gains"][name], kept["inner gains"][held, name])
        choice = (gain > 0).astype(int)
        for kind in JUDGES:
            judge = fit_judge(kind, table.x[~test], choice[~test], table.outcome(~test))
            result[kind][test] = judge(table.x[test], choice[test])
    save_pickle(out / "quality.pkl", result)


def subsets() -> dict[str, tuple[str, ...]]:
    """Inputs for ablations, listed before the run. Nothing is chosen from them."""
    groups = {n: f.group for n, f in FEATURES.items()}
    kept = {f"core without {n}": tuple(c for c in CORE if c != n) for n in CORE}
    wide = {
        f"all without {g}": tuple(n for n in WIDE if groups[n] != g)
        for g in dict.fromkeys(groups[n] for n in WIDE)
    }
    before = {
        "before M2-5: M0+ only": OF_LINES[:2],
        "before the vote's answer: retrieval only": tuple(
            n for n in WIDE if FEATURES[n].needs == "retrieval"
        ),
    }
    return {"core": CORE, "all": WIDE, **kept, **wide, **before,
            "all and image": WIDE + IMAGE, "image only": IMAGE}  # fmt: skip


ABLATED = ("logistic, weighted, C 0.1", "ridge, alpha 10")


def ablate(out: Path, repeats: int = 20) -> None:
    """Two fixed linear settings with other inputs, and permuted inputs on the outer folds."""
    n, rng = len(world().records), np.random.default_rng(0)
    gains = {(m, k): np.full(n, np.nan) for m in ABLATED for k in subsets()}
    names = (*ABLATED, "forest, gain, depth 5")
    mixed = {(m, f): np.full((repeats, n), np.nan) for m in names for f in CORE}
    weights: dict[str, list[list[float]]] = {m: [] for m in ABLATED}
    for held in range(FOLDS):
        table = load_rows(held)
        train, test = table.fold != held, table.fold == held
        for m, k in gains:
            params = replace(configurations()[m], inputs=subsets()[k])
            router = fit(params, table.x[train], table.outcome(train))
            gains[m, k][test] = router.gain(table.x[test])
        for m in names:
            router = fit_outside(table, m)
            if m in ABLATED:
                weights[m].append(np.ravel(router.parts.steps[-1][1].coef_).tolist())
            for f in CORE:
                for t in range(repeats):
                    x = table.x[test].copy()
                    x[:, columns([f])[0]] = rng.permutation(x[:, columns([f])[0]])
                    mixed[m, f][t, test] = router.gain(x)
    save_pickle(out / "ablate.pkl", {"gains": gains, "permuted": mixed, "weights": weights})


def final(out: Path, gain: np.ndarray) -> list[Prediction]:
    """The finished answers, with the decision written on them."""
    w = world()
    chosen, plus, near = (
        settings(w.records)["M0+"],
        load_pickle(out / "plus.pkl"),
        load_pickle(out / "near.pkl"),
    )
    who, index = sources(), index_for(m1.M1Params())
    result = []
    for i, r in enumerate(w.records):
        own = r.fold or 0
        plain = plus["rows"][i][chosen[own, own]][0]
        guess, _ = voted(w.layouts[i], near["rows"][i][own], index, who)
        result.append(decide(plain, guess, float(gain[i])))
    return result


def decide(plain: Prediction, guess: Prediction, gain: float) -> Prediction:
    """`confidence` is the preference for M2-5. It is not a probability of being right."""
    if gain > 0 and guess.tables:
        return replace(guess, method="M3", decision="accepted", confidence=gain)
    if not plain.tables:
        return replace(plain, method="M3", confidence=gain)
    return replace(plain, method="M3", decision="fallback", reason="low_structural_confidence",
                   confidence=gain)  # fmt: skip


def one_page(
    path: Path, plus: M0PlusParams, index: Index, allowed: np.ndarray, who: Sequence, router: Router
) -> tuple[Prediction, np.ndarray, dict[str, float]]:
    """The whole system on one image, as it would be used. Seconds per step beside it."""
    start = time.perf_counter()
    plain, diagnosis = predict(path, "unnamed", plus)
    a = time.perf_counter()
    query = m1.layout_of(path, "unnamed")
    found = retrieve(index, query, allowed, KEEP)
    near = found.matches if found.best else ()
    guess, ballot = voted(query, near, index, who)
    b = time.perf_counter()
    x = matrix([describe(query, diagnosis, plain, near, ballot, guess, [g for _, g in who])])
    c = time.perf_counter()
    result = decide(plain, guess, float(router.gain(x)[0]))
    d = time.perf_counter()
    spent = {"M0+": a - start, "M2-5": b - a, "features": c - b, "router": d - c, "all": d - start}
    return result, x[0], spent


def _system(held: int | None, out: Path) -> tuple[M0PlusParams, Any, Router]:
    """Settings and router of an outer fold. Image measures are not read for a listed router."""
    w = world()
    chosen, name = settings(w.records), load_pickle(out / "select.pkl")["selected"][held]
    if held is None:
        names = lines.chosen("M0+", w.records, lines.RUNS)[None], m1.chosen(w.records)[None]
    else:
        names = chosen["M0+"][held, held], chosen["M1"][held, held]
    return (
        lines.configurations("M0+")[names[0]],  # type: ignore[return-value]
        m1.configurations()[names[1]],
        fit_outside(load_rows(held, out), name),
    )


def isolate(out: Path, pages: int = 20) -> None:
    w, images, who = world(), image_files(), sources()
    text = (out / "M3-oof.jsonl").read_text(encoding="utf-8").splitlines()
    stored = {d["page_id"]: d for d in map(json.loads, text)}
    systems = {h: _system(h, out) for h in range(FOLDS)}
    prepared = []
    for i in range(0, len(w.records), len(w.records) // pages)[:pages]:
        fold = w.records[i].fold or 0
        plus, params, router = systems[fold]
        near = np.flatnonzero(own_pool(i))
        index = Index([w.references[j] for j in near], params)
        prepared.append((w.records[i].page_id, plus, index, [who[j] for j in near], router))
    attempts = close_annotations(also=("layouts.pkl", "truths.pkl"))
    for page, plus, index, known, router in prepared:
        everything = np.ones(len(index.counts), bool)
        again, _, _ = one_page(images[page], plus, index, everything, known, router)
        data = json.loads(json.dumps(to_dict(again)))
        same = [data[k] == stored[page][k] for k in ("tables", "decision")]
        if not all(same) or abs(data["confidence"] - stored[page]["confidence"]) > 1e-9:
            raise SystemExit(f"{page}: answer differs without annotations")
    print(f"identical answers on {len(prepared)} pages; attempts to open: {len(attempts)}")


def develop(out: Path) -> None:
    """The development split has been scored for M0+, M1 and M2 before. M3 is scored once."""
    if (out / "M3-dev.jsonl").exists():
        raise SystemExit("the development split is scored once per frozen method")
    w, images, who = world(), image_files(), sources()
    records = [r for r in read_manifest() if r.split == "dev"]
    plus, params, router = _system(None, out)
    index, answers, seen = Index(w.references, params), [], []
    for r in records:
        allowed = np.array([t.group_id != r.group_id for t in w.records])
        answer, x, _ = one_page(images[r.page_id], plus, index, allowed, who, router)
        answers.append(replace(answer, page_id=r.page_id))
        seen.append(x)
    write_predictions(answers, out, "M3-dev")
    save_pickle(out / "M3-dev.features.pkl", np.array(seen))


def timing(out: Path, pages: int = 120) -> None:
    quiet_worker()
    w, images, who = world(), image_files(), sources()
    plus, params, router = _system(None, out)
    index, spent = Index(w.references, params), []
    for i in range(0, len(w.records), len(w.records) // pages)[:pages]:
        path = images[w.records[i].page_id]
        spent.append(one_page(path, plus, index, own_pool(i), who, router)[2])
    report: dict[str, Any] = {"pages": len(spent)}
    for k in spent[0]:
        times = [s[k] for s in spent]
        report[k] = {
            "median s": round(float(np.median(times)), 5),
            "p95 s": round(float(np.percentile(times, 95)), 5),
        }
    table = load_rows(None, out)
    report["seconds to fit"] = {}
    for name in configurations():
        start = time.perf_counter()
        fit_outside(table, name)
        report["seconds to fit"][name] = round(time.perf_counter() - start, 3)
    report["peak memory MB, whole process"] = round(peak_memory() / 1e6)
    (out / "timing.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


COMMANDS = {"inputs": inputs, "rows": rows, "select": select, "quality": quality, "ablate": ablate,
            "isolate": isolate, "develop": develop, "timing": timing}  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=list(COMMANDS))
    parser.add_argument("--workers", type=int, default=1, help="processes; about 250 MB each")
    args = parser.parse_args()
    m1.WORKERS = args.workers
    RUNS.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    COMMANDS[args.command](RUNS)
    print(f"{args.command}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
