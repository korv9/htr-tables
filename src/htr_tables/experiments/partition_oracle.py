"""Where M6b divides tables wrongly, and what perfect knowledge would give. `oracle`, `post-hoc`.

True tables and forms are read here to explain errors. Nothing here makes an answer that a method
may use. Output: `runs/1.5.4/anatomy.json`.
"""

import json
from collections import Counter
from collections.abc import Sequence
from dataclasses import replace
from itertools import pairwise
from typing import Any

import numpy as np

from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments.baseline_report import MATERIALS
from htr_tables.experiments.common import load_pickle
from htr_tables.experiments.consensus_report import FIVE, STRUCTURE
from htr_tables.experiments.partition_report import COUNT, EVERY, Pages, mean_of, seen_pages
from htr_tables.experiments.partition_study import RUNS, _inputs, advice_of, answer, line_settings
from htr_tables.experiments.retrieval_study import forms, pooled, world
from htr_tables.experiments.routing_study import RUNS as M3RUNS
from htr_tables.experiments.validation_report import F1, M6, Validation
from htr_tables.experiments.validation_study import RUNS as M6RUNS
from htr_tables.fusion import LEFT, RIGHT, middle_of
from htr_tables.layouts import _at as place_at
from htr_tables.metrics import PRIMARY, PageScore
from htr_tables.partition import FOLD, NEAR, SLIVER, cuts_of, decoder, paths

GEOMETRY, REFERENCES = (0, 1, 2, 3, 4), (5, 6, 7)  # columns of `partition.features`


def _told(job: tuple) -> dict[str, PageScore | None]:
    """The page with the true number of tables, or the true sides, given to the frozen decoder."""
    i, held, seen, wanted = job
    truth, layout, graph = world().truths[i], world().layouts[i], seen.graph
    params, k = decoder(*line_settings(held)), len(truth.tables)

    def best(own: Any, number: int) -> tuple:  # noqa: ANN401
        found = paths(own, params)
        return found[number - 1][0] if 0 < number <= len(found) else ()

    result: dict[str, PageScore | None] = {"true number": answer(i, seen, best(graph, k))[1]}
    result["number of M2-5"] = answer(i, seen, best(graph, wanted))[1]
    roles = np.zeros_like(graph.roles)
    if len(graph.x):
        for table in truth.tables:
            for line, role in ((table.boundaries[0], LEFT), (table.boundaries[-1], RIGHT)):
                at = place_at(line, middle_of(layout)) / layout.size[0]
                roles[0, int(np.abs(graph.x - at).argmin()), role] = 1
        roles[0, :, 1] = np.maximum(0, 1 - roles[0, :, LEFT] - roles[0, :, RIGHT])
    result["true sides"] = answer(i, seen, best(replace(graph, roles=roles), k))[1]
    return result


def kind_of(true: Sequence[int], found: Sequence[int]) -> str:
    """Lines per table, true and found, for a page where no line is missing or far from a true."""
    if len(true) != len(found):
        return f"{len(true)} read as {len(found)}"
    extra = sum(found) - sum(true)
    return "same number, extra line" if extra > 0 else "same number, line too few or shared"


def anatomy(v: "Pages") -> dict[str, Any]:
    """The 128 pages of experiment 0020, where every line lies within 2% of a true line."""
    errors: Any = load_pickle(M6RUNS / "errors.pkl")
    known, usual = forms(), {}
    by_form: dict[str, Counter] = {}
    for i, form in enumerate(known):
        if form is not None:
            by_form.setdefault(form, Counter())[len(v.true_places(i))] += 1
    for form, counts in by_form.items():
        usual[form] = counts.most_common(1)[0][0]
    result: dict[str, Any] = {}
    for m in MATERIALS:
        kinds: Counter = Counter()
        facts: Counter = Counter()
        cases = 0
        for i in v.at(EVERY, m):
            score = v.scores[M6][i]
            right = not errors[i]["wrong"] and all(
                np.abs(x["away"]).max() <= PRIMARY for x in errors[i]["lines"]
            )
            if not right or score.structure_right:
                continue
            cases += 1
            true, found = v.true_places(i), v.found_places(i)
            shape = [len(t) for t in true], [len(t) for t in found]
            kinds[kind_of(*shape)] += 1
            form = known[i]
            if form is not None and len(true) != usual[form]:
                facts["annotated with another number of tables than most pages of the form"] += 1
            if len(true) == len(found):
                lines = [sorted(x for t in side for x in t) for side in (true, found)]
                thin = [
                    any(b - a < SLIVER and abs((a + b) / 2 - FOLD) < NEAR
                        for a, b in pairwise(s)) for s in lines
                ]  # fmt: skip
                facts["same number, and a narrow column at the fold only in the annotation"] += (
                    thin[0] and not thin[1])  # fmt: skip
                facts["same number, and a narrow column at the fold only in the answer"] += (
                    thin[1] and not thin[0])  # fmt: skip
            outer = [(true[0][0], found[0][0]), (true[-1][-1], found[-1][-1])] if true else []
            facts["first or last line of the page more than 2% away"] += any(
                abs(a - b) > PRIMARY for a, b in outer)  # fmt: skip
            facts["references have the true number of tables"] += v.scores[FIVE][
                i
            ].table_count_right
        result[m] = {"pages": cases, "kinds": dict(kinds.most_common()), "facts": dict(facts)}
    return result


def conditions(v: Validation) -> dict[str, Any]:
    """Is a wrong number of tables more common on some scans, forms or source groups?"""
    seen = np.load(RUNS / "evidence.npz")
    light = seen["brightness"].astype(float)
    traits = {
        "brightness of the page": light.mean((1, 2)),
        "spread of brightness": light.std((1, 2)),
        "ink": seen["ink"].astype(float).mean((1, 2)),
        "width over height": np.array([a.size[0] / a.size[1] for a in world().layouts]),
    }
    result, rng = {}, np.random.default_rng(0)
    for m in MATERIALS:
        rows = v.at(EVERY, m)
        wrong = np.array([not v.scores[M6][i].table_count_right for i in rows])
        parts = {}
        for name, values in traits.items():
            rank = np.argsort(np.argsort(values[rows], kind="stable"), kind="stable")
            part = rank * 4 // len(rows)
            parts[name] = [round(float(wrong[part == q].mean()), 3) for q in range(4)]
        _, at = np.unique(v.group[rows], return_inverse=True)

        def worst(hit: np.ndarray, at: np.ndarray = at) -> float:
            count = np.sort(np.bincount(at, weights=hit))[::-1]
            return float(count[: max(1, len(count) // 10)].sum() / hit.sum())

        chance = [worst(rng.permutation(wrong)) for _ in range(1000)]
        result[m] = {
            "wrong number of tables, by quarter from low to high": parts,
            "share of these pages in the tenth of the groups with most": round(worst(wrong), 3),
            "the same if errors fell at random: mean, 95%": [
                round(float(np.mean(chance)), 3), round(float(np.quantile(chance, 0.95)), 3)],
        }  # fmt: skip
    for m in ("printed, known", "printed, rare", "printed, absent"):
        rows = v.at(EVERY, m)
        result[m] = {"pages": len(rows), "wrong number of tables": round(float(np.mean(
            [not v.scores[M6][i].table_count_right for i in rows])), 3)}  # fmt: skip
    return result


def ablation(v: Validation, stored: dict[int, Any], near: Any) -> dict[str, Any]:  # noqa: ANN401
    """P4 with geometry only and with references only. Made after its result was known."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    names = {
        "P4 geometry": GEOMETRY,
        "P4 references": REFERENCES,
        "P4 again": GEOMETRY + REFERENCES,
    }
    scores: dict[str, dict[int, PageScore]] = {n: {} for n in names}
    for held in EVERY:
        pages, line = stored[held]["pages"], line_settings(held)
        rows = {i: _inputs(pages[i], line, advice_of(i, held, near[i][held])) for i in pages}
        fold = {i: world().records[i].fold for i in pages}
        inner = [i for i in pages if fold[i] == stored[held]["inner"] and rows[i] is not None]
        real = [len(world().truths[i].tables) > 1 for i in inner]
        for name, use in names.items():
            model = make_pipeline(StandardScaler(), LogisticRegression(alpha=1 / 0.3))
            model.fit(np.array([rows[i] for i in inner], float)[:, use], real)
            for i in (i for i in pages if fold[i] == held):
                found = paths(pages[i].graph, decoder(*line), 0.5)
                row = rows[i]
                path = () if not found or max(t for _, t in found) <= 0 else found[0][0]
                if path and row is not None:
                    chance = model.predict_proba(np.array([row], float)[:, use])[0, 1]
                    path = found[int(chance > 0.5)][0]
                scores[name][i] = answer(i, pages[i], path)[1]
    for name, found_ in scores.items():
        v.scores[name] = [found_[i] for i in range(len(v.records))]
    result: dict[str, Any] = {
        n: {m: {k: mean_of(v, n, k, m)
                for k in (F1, STRUCTURE, COUNT)} for m in MATERIALS} for n in names
    }  # fmt: skip
    result["P4 minus P4 geometry, averaged"] = {
        k: v.balanced("P4 again", "P4 geometry", k, EVERY) for k in (F1, STRUCTURE, COUNT)
    }
    return result


def main() -> None:
    m1.WORKERS = 5
    stored = {h: seen_pages(h) for h in EVERY}
    near = load_pickle(M3RUNS / "near.pkl")["rows"]
    v = Pages()
    folds = [int(r.fold or 0) for r in v.records]
    five = [s.tables_found for s in v.scores[FIVE]]
    jobs = [(i, f, stored[f]["pages"][i], five[i]) for i, f in enumerate(folds)]
    told = pooled(_told, jobs, 8)
    oracle: dict[str, Any] = {}
    kept = (F1, STRUCTURE, COUNT)
    for name in told[0]:
        v.scores[name] = [t[name] for t in told]
    for name in (M6, *told[0]):
        oracle[name] = {m: {k: mean_of(v, name, k, m) for k in kept} for m in MATERIALS}
    gaps = [c for i in range(len(folds)) for c in cuts_of(
        *_as_path(v.true_places(i)))]  # fmt: skip
    votes = {
        m: {
            "always two tables": round(
                float(np.mean([len(v.true_places(i)) == 2 for i in v.at(EVERY, m)])), 4
            ),
            "M2-5": mean_of(v, FIVE, COUNT, m),
        }
        for m in MATERIALS
    }
    result = {
        "the 128 pages of 0020": anatomy(v),
        "conditions": conditions(v),
        "given to the decoder of M6b": oracle,
        "right number of tables without looking at the lines": votes,
        "true division, share of the image width: 5%, median, 95%": np.percentile(
            gaps, (5, 50, 95)).round(3).tolist(),
        "P4 in parts": ablation(v, stored, near),
    }  # fmt: skip
    (RUNS / "anatomy.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(json.dumps(result, indent=1))


def _as_path(tables: list[list[float]]) -> tuple[tuple[tuple[int, ...], ...], np.ndarray]:
    path, start = [], 0
    for t in tables:
        path.append(tuple(range(start, start + len(t))))
        start += len(t)
    return tuple(path), np.array([x for t in tables for x in t])


if __name__ == "__main__":
    main()
