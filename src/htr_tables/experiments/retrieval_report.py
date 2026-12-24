"""Numbers and aggregate figures of Sprint 1.3 from the stored runs. Contains no page images."""

import json
import pickle
from collections import Counter
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from htr_tables.benchmark import read_manifest, truths
from htr_tables.contracts import Prediction, read_predictions
from htr_tables.dataset import ROOT
from htr_tables.experiments.baseline_report import (
    AQUA,
    BLUE,
    FIGURES,
    MATERIALS,
    ORANGE,
    VALUES,
    Report,
    auroc,
    failures,
    rounded,
    spearman,
)
from htr_tables.experiments.baseline_study import RUNS as BEFORE
from htr_tables.experiments.baseline_study import load_grid as load_old_grid
from htr_tables.experiments.common import criterion
from htr_tables.experiments.quality import MUTED, style
from htr_tables.experiments.retrieval_study import (
    RUNS,
    configurations,
    forms,
    load_grid,
    own_pool,
    world,
)
from htr_tables.joint_retrieval import Match, Retrieval
from htr_tables.layouts import as_reference
from htr_tables.metrics import PageScore, score_page, summarise
from htr_tables.splits import FOLDS

OUT = Path("benchmark/results-1.3.json")
Values = dict[str, Callable[[PageScore], float]]
MEASURES: Values = {
    **{k: VALUES[k] for k in ("boundary F1 @2%", "structure right", "column counts right")},
    "table count right": lambda s: float(s.table_count_right),
    "table IoU": VALUES["table IoU"],
}
SIMPLE = {
    "nearest, automatic, aligned": "simple copy (1.2)",
    "joint search, automatic": "joint search per table (1.2)",
}
ORACLES = ("true box", "true box to choose", "true box to place", "true table count")
ABLATIONS = tuple(configurations())[1:10]
POOR = 0.8


def stored(name: str) -> Any:  # noqa: ANN401
    with (RUNS / f"{name}.retrieval.pkl").open("rb") as file:
        return pickle.load(file)


class Study(Report):
    def __init__(self) -> None:
        w = world()
        super().__init__(w.records, w.truths)
        for name in ("M0-oof", "M0+-oof", *SIMPLE):
            self.load(name, BEFORE)
        for name in ("M1-oof", "most frequent template", *ORACLES):
            self.load(name, RUNS)
        self.seeds = []
        for seed in range(5):
            name = f"random reference {seed}"
            self.load(name, RUNS)
            self.seeds.append(self.scores.pop(name))
        self.found: list[Retrieval] = stored("M1-oof")

    def values(self, name: str, value: Callable[[PageScore], float]) -> np.ndarray:
        if name == "random reference":
            return np.mean([[value(s) for s in row] for row in self.seeds], axis=0)
        return np.array([value(s) for s in self.scores[name]])

    def versus(self, a: str, b: str, rows: Sequence[int] | None = None) -> dict:
        """Paired differences for every measure and material."""
        from htr_tables.bootstrap import compare

        result: dict[str, Any] = {}
        for m in MATERIALS:
            use = [i for i in self.rows(m) if rows is None or i in set(rows)]
            groups = [self.records[i].group_id for i in use]
            result[m] = {}
            for label, value in MEASURES.items():
                x, y = (self.values(n, value)[use] for n in (a, b))
                c = compare(x.tolist(), y.tolist(), groups)
                result[m][label] = rounded(
                    {
                        "difference": c.difference,
                        "low": c.low,
                        "high": c.high,
                        "one-sided low": c.lower_one_sided,
                        "pages": c.pages,
                        "groups": c.groups,
                        "effective groups": c.effective_groups,
                        "verdict": c.verdict if c.groups >= 30 else "too few groups",
                    }
                )
        return result


def complementarity(r: Study) -> dict:
    """ORACLE diagnostic: what if somebody always picked the better finished prediction?"""
    result: dict[str, Any] = {}
    a, b = (r.values(n, VALUES["boundary F1 @2%"]) for n in ("M0+-oof", "M1-oof"))
    p, q = (r.values(n, VALUES["structure right"]) > 0 for n in ("M0+-oof", "M1-oof"))
    for m in (*MATERIALS, "all"):
        rows = np.array(range(len(a)) if m == "all" else r.rows(m))
        x, y, s, t = a[rows], b[rows], p[rows], q[rows]
        result[m] = rounded(
            {
                "pages": len(rows),
                "M0+ has higher F1": np.mean(x > y + 1e-9),
                "M1 has higher F1": np.mean(y > x + 1e-9),
                "equal F1": np.mean(abs(x - y) <= 1e-9),
                "M0+ higher by more than 0.05": np.mean(x > y + 0.05),
                "M1 higher by more than 0.05": np.mean(y > x + 0.05),
                "both F1 below 0.8": np.mean((x < POOR) & (y < POOR)),
                "both structures right": np.mean(s & t),
                "only M0+ structure right": np.mean(s & ~t),
                "only M1 structure right": np.mean(t & ~s),
                "neither structure right": np.mean(~s & ~t),
                "oracle selector F1": np.maximum(x, y).mean(),
                "oracle selector structure right": np.mean(s | t),
                "M0+ F1": x.mean(),
                "M1 F1": y.mean(),
                "F1 gain over M0+": np.maximum(x, y).mean() - x.mean(),
                "F1 gain over M1": np.maximum(x, y).mean() - y.mean(),
                "structure gain over M0+": np.mean(s | t) - s.mean(),
                "structure gain over M1": np.mean(s | t) - t.mean(),
            }
        )
    return result


def _counts(m: Match) -> tuple[int, ...]:
    return tuple(len(t.lines) for t in world().references[m.row].tables)


def signals(r: Study) -> dict[str, np.ndarray]:
    """What M1 and M0+ know about a page without its annotation."""
    texts = (BEFORE / "M0+-oof.diagnosis.jsonl").read_text(encoding="utf-8").splitlines()
    seen = {d["page_id"]: d for d in map(json.loads, texts)}
    plain = {p.page_id: p for p in read_predictions(BEFORE / "M0+-oof.jsonl")[0]}
    rows = []
    for record, layout, found in zip(r.records, world().layouts, r.found, strict=True):
        d, own = seen[record.page_id], plain[record.page_id].tables
        good = [v["support"] for v in d["lines"] if v["accepted"]]
        best, others = found.best, found.matches[1:]
        one, two = found.hypothesis(1), found.hypothesis(2)
        counts = [_counts(m) for m in found.matches[:5]]
        lines = len(best.pairs) if best else 0
        rows.append(
            {
                "retrieval score": best.score if best else 0.0,
                "margin to the second reference": best.score - others[0].score
                if best and others
                else 0.0,
                "margin between one and two tables": abs(one.score - two.score)
                if one and two
                else 0.0,
                "residual of the alignment": best.residual if best else 0.02,
                "matched boundaries": lines,
                "share of reference boundaries matched": lines / best.boundaries if best else 0.0,
                "unexplained rulings": best.unexplained if best else 1.0,
                "change of scale": abs(np.log(best.scale)) if best else 1.0,
                "same column pattern among the five best": Counter(counts).most_common(1)[0][1]
                if counts
                else 0,
                "mean support of M0+ lines": float(np.mean(good)) if good else 0.0,
                "candidate rulings": len(layout.x),
                "likeness of the two halves": d["agreement"] or 0.0,
                "difference in number of boundaries": abs(
                    sum(len(t.boundaries) for t in own) - (best.boundaries if best else 0)
                ),
                "different number of tables": float(len(own) != (best.tables if best else 0)),
            }
        )
    return {k: np.array([row[k] for row in rows], float) for k in rows[0]}


def predictors(r: Study, seen: dict[str, np.ndarray]) -> dict:
    """How well one signal alone tells where M1 is better. Measured on development data."""
    f1 = VALUES["boundary F1 @2%"]
    gain = r.values("M1-oof", f1) - r.values("M0+-oof", f1)
    own, right = r.values("M1-oof", f1), r.values("M1-oof", VALUES["structure right"]) > 0
    result: dict[str, Any] = {}
    for name, value in seen.items():
        result[name] = {}
        for m in (*MATERIALS, "all"):
            rows = np.array(range(len(gain)) if m == "all" else r.rows(m))
            differ = rows[np.abs(gain[rows]) > 1e-9]
            result[name][m] = rounded(
                {
                    "AUROC, M1 has higher F1": auroc(value[differ], gain[differ] > 0),
                    "rank correlation with the gain": spearman(value[rows], gain[rows]),
                    "rank correlation with F1 of M1": spearman(value[rows], own[rows]),
                    "AUROC, F1 of M1 below 0.8": auroc(value[rows], own[rows] < POOR),
                }
                | (
                    {"AUROC, structure of M1 right": auroc(value[rows], right[rows])}
                    if right[rows].any()
                    else {}
                )
            )
    return result


def sweep(r: Study, score: np.ndarray) -> list[dict]:
    """M1 above a retrieval score, M0+ below. All thresholds are shown and none is chosen."""
    f1, structure = VALUES["boundary F1 @2%"], VALUES["structure right"]
    points = []
    for threshold in np.linspace(0.3, 1.0, 15):
        use = score >= threshold
        point: dict[str, Any] = {"threshold": threshold}
        for m in MATERIALS:
            rows = r.rows(m)
            point[m] = {
                "M1 used": use[rows].mean(),
                "F1": np.where(use, r.values("M1-oof", f1), r.values("M0+-oof", f1))[rows].mean(),
                "structure right": np.where(
                    use, r.values("M1-oof", structure), r.values("M0+-oof", structure)
                )[rows].mean(),
            }
        points.append(rounded(point))
    return points


def unknown_forms(r: Study, seen: dict[str, np.ndarray]) -> dict:
    """Can M1 tell that a form is missing from the references? Forms are used for scoring only."""
    form, w = forms(), world()
    names = np.array([f or "" for f in form])
    rows = [i for i, f in enumerate(form) if f]
    copies = {i: int((own_pool(i) & (names == form[i])).sum()) for i in rows}
    present = [i for i in rows if copies[i]]
    absent = [i for i in rows if not copies[i]]
    removed: dict[int, Retrieval] = stored("form removed")
    guesses = {p.page_id: p for p in read_predictions(RUNS / "form removed.jsonl")[0]}
    f1, structure = VALUES["boundary F1 @2%"], VALUES["structure right"]
    own, old = r.values("M1-oof", f1), r.values("M0+-oof", f1)
    right = r.values("M1-oof", structure)
    hidden = {i: score_page(r.pages[i], guesses[r.records[i].page_id]) for i in present}

    def score(found: Retrieval) -> float:
        return found.best.score if found.best else 0.0

    same = [i for i in present if (b := r.found[i].best) is not None and form[b.row] == form[i]]
    result: dict[str, Any] = {
        "pages with a catalogued form": len(rows),
        "form in the pool": len(present),
        "form absent": len(absent),
        "nearest reference has the same form, where possible": len(same) / len(present),
        "F1 of M1, form in the pool": own[present].mean(),
        "F1 of M1, form absent": own[absent].mean(),
        "F1 of M0+, form in the pool": old[present].mean(),
        "F1 of M0+, form absent": old[absent].mean(),
        "structure of M1 right, form in the pool": right[present].mean(),
        "structure of M1 right, form absent": right[absent].mean(),
        "F1 of M1, form removed": np.mean([hidden[i].f1() for i in present]),
        "structure of M1 right, form removed": np.mean(
            [hidden[i].structure_right for i in present]
        ),
        "median score, form in the pool": np.median([score(r.found[i]) for i in present]),
        "median score, form removed": np.median([score(removed[i]) for i in present]),
        "median score, form absent": np.median([score(r.found[i]) for i in absent]),
        "AUROC, form naturally absent": {
            k: auroc(
                np.r_[v[absent], v[present]],
                np.r_[np.ones(len(absent)), np.zeros(len(present))] > 0,
            )
            for k, v in seen.items()
        },
        "AUROC of a low score, form removed against present": 1
        - auroc(
            np.array([score(removed[i]) for i in present] + [score(r.found[i]) for i in present]),
            np.r_[np.ones(len(present)), np.zeros(len(present))] > 0,
        ),
    }
    result["wrong form chosen although present"] = {
        "pages": len(present) - len(same),
        "F1 of M1": own[[i for i in present if i not in set(same)]].mean(),
        "F1 of M1, right form": own[same].mean(),
        "structure right, right form": right[same].mean(),
    }
    limits = ((0, 0), (1, 5), (6, 20), (21, 60), (61, 999))
    result["by number of references with the same form"] = {
        f"{a} to {b}" if b else "none": {
            "pages": len(use),
            "F1 of M1": own[use].mean(),
            "F1 of M0+": old[use].mean(),
            "structure of M1 right": right[use].mean(),
            "median score": np.median(seen["retrieval score"][use]),
        }
        for a, b in limits
        if (use := [i for i in rows if a <= copies[i] <= b])
    }
    score_all = seen["retrieval score"]
    result["by retrieval score"] = {
        m: [
            {
                "score from": low,
                "pages": len(use),
                "F1 of M1": own[use].mean(),
                "F1 of M0+": old[use].mean(),
                "structure of M1 right": right[use].mean(),
            }
            for low in np.arange(0.2, 1.0, 0.1)
            if (use := [i for i in r.rows(m) if low <= score_all[i] < low + 0.1])
        ]
        for m in MATERIALS
    }
    assert len(w.records) == len(form)
    return rounded(result)


def limits(r: Study) -> dict:
    """The gap to the oracle and what closes parts of it. The parts are not additive."""
    result: dict[str, Any] = {
        f"{name} minus automatic": r.versus(name, "M1-oof") for name in ORACLES
    }
    f1 = VALUES["boundary F1 @2%"]
    counted = r.values("M1-oof", MEASURES["table count right"]) > 0
    for label, mask in (("right", counted), ("wrong", ~counted)):
        rows = np.flatnonzero(mask).tolist()
        gap = r.values("true box", f1) - r.values("M1-oof", f1)
        result[f"mean gap to true box, table count {label}"] = rounded(
            {
                m: {"pages": len(k), "gap": gap[k].mean()}
                for m in MATERIALS
                if (k := [i for i in r.rows(m) if i in set(rows)])
            }
        )
    form = {p.page_id: p for p in read_predictions(RUNS / "true form.jsonl")[0]}
    use = [i for i, rec in enumerate(r.records) if rec.page_id in form]
    truth_known = [score_page(r.pages[i], form[r.records[i].page_id]) for i in use]
    result["true form, pages where the pool has it"] = rounded(
        {
            "pages": len(use),
            **{
                f"{k}, {n}": v
                for k, value in MEASURES.items()
                for n, v in (
                    ("true form", np.mean([value(s) for s in truth_known])),
                    ("automatic", r.values("M1-oof", value)[use].mean()),
                    ("M0+", r.values("M0+-oof", value)[use].mean()),
                )
            },
        }
    )
    return result


def selection_ceiling(r: Study) -> dict:
    """ORACLE: the best of the ten references that M1 ranked highest."""
    from htr_tables.experiments.retrieval_study import prediction
    from htr_tables.joint_retrieval import transfer

    w, best, right = world(), [], []
    for i, found in enumerate(r.found):
        scores = [
            score_page(
                r.pages[i],
                prediction(w.layouts[i], transfer(m, w.references[m.row], w.layouts[i]), (), "ten"),
            )
            for m in found.matches[:10]
        ]
        best.append(max((s.f1() for s in scores), default=0.0))
        right.append(any(s.structure_right for s in scores))
    return rounded(
        {
            m: {
                "best F1 among ten": np.array(best)[r.rows(m)].mean(),
                "a right structure among ten": np.array(right)[r.rows(m)].mean(),
            }
            for m in MATERIALS
        }
    )


def _patterns(r: Study) -> list[tuple[int, ...]]:
    """Annotated number of boundaries in each table, left to right."""
    return [
        tuple(len(t.lines) for t in as_reference(layout, page.tables).tables)
        for layout, page in zip(world().layouts, r.pages, strict=True)
    ]


def hypotheses(r: Study) -> dict:
    """Post-hoc: is one table against two decided well, and does the comparison help?"""
    from htr_tables.experiments.retrieval_study import prediction
    from htr_tables.joint_retrieval import transfer

    w = world()
    old, new = (r.scores[n] for n in ("M0+-oof", "M1-oof"))
    result: dict[str, Any] = {}
    for m in MATERIALS:
        rows = [i for i in r.rows(m) if r.found[i].best]
        margin, forced = {}, []
        for i in rows:
            one, two = (r.found[i].hypothesis(c) for c in (1, 2))
            margin[i] = abs(one.score - two.score) if one and two else np.inf
            match = r.found[i].hypothesis(old[i].tables_found) or r.found[i].best
            assert match is not None
            tables = transfer(match, w.references[match.row], w.layouts[i])
            forced.append(score_page(r.pages[i], prediction(w.layouts[i], tables, (), "forced")))
        bands = {}
        for low, high in ((0, 0.02), (0.02, 0.05), (0.05, 0.1), (0.1, np.inf)):
            use = [i for i in rows if low <= margin[i] < high]
            wrong = sum(not new[i].table_count_right for i in use)
            bands[f"margin {low} to {high}"] = {"pages": len(use), "table count wrong": wrong}
        result[m] = {
            "count wrong with M0+, right with M1": sum(
                new[i].table_count_right and not old[i].table_count_right for i in rows
            ),
            "count right with M0+, wrong with M1": sum(
                old[i].table_count_right and not new[i].table_count_right for i in rows
            ),
            "count wrong with both": sum(
                not old[i].table_count_right and not new[i].table_count_right for i in rows
            ),
            "M1 told to use the count of M0+": rounded(
                {
                    "boundary F1 @2%": np.mean([s.f1() for s in forced]),
                    "structure right": np.mean([s.structure_right for s in forced]),
                }
            ),
            "by margin": bands,
        }
    return result


def annotation_variants(r: Study) -> dict:
    """How alike are the annotated patterns of one printed form? Uses the catalogue."""
    form, true = forms(), _patterns(r)
    members: dict[str, list[int]] = {}
    for i, name in enumerate(form):
        if name:
            members.setdefault(name, []).append(i)
    common = [rows for rows in members.values() if len(rows) >= 5]
    pages = sum(map(len, common))
    typical = sum(Counter(true[i] for i in rows).most_common(1)[0][1] for rows in common)
    tables = sum(Counter(len(true[i]) for i in rows).most_common(1)[0][1] for rows in common)
    off: Counter[str] = Counter()
    for i, found in enumerate(r.found):
        if found.best and form[i] and form[found.best.row] == form[i]:
            a, b = true[i], _counts(found.best)
            if a == b:
                off["same pattern"] += 1
            elif len(a) != len(b):
                off["different number of tables"] += 1
            else:
                worst = max(abs(x - y) for x, y in zip(a, b, strict=True))
                off["1 or 2 boundaries" if worst <= 2 else "3 or more boundaries"] += 1
    return {
        "forms with at least 5 pages": len(common),
        "pages": pages,
        "share with the commonest pattern of their form": round(typical / pages, 4),
        "share with the commonest number of tables of their form": round(tables / pages, 4),
        "distinct patterns per form, median": float(
            np.median([len({true[i] for i in rows}) for rows in common])
        ),
        "reference of the right form against the page": dict(off),
    }


def consensus(r: Study) -> dict:
    """Do several references know the column pattern better than the nearest? Counts only."""
    from htr_tables.bootstrap import compare

    result: dict[str, Any] = {}
    true = _patterns(r)
    for m in MATERIALS:
        result[m] = {}
        groups = [r.records[i].group_id for i in r.rows(m)]
        single: list[float] = []
        for k in (1, 3, 5, 10):
            hits: list[float] = []
            tables = 0
            for i in r.rows(m):
                near = r.found[i].matches[:k]
                if not near:
                    hits.append(0.0)
                    continue
                votes: Counter[tuple[int, ...]] = Counter()
                for match in near:
                    votes[_counts(match)] += 1
                top = max(votes.values())
                pattern = next(p for q in near if votes[p := _counts(q)] == top)
                hits.append(float(pattern == true[i]))
                tables += len(pattern) == len(true[i])
            n = len(r.rows(m))
            result[m][f"{k} references"] = {
                "column pattern right": float(np.mean(hits)),
                "table count right": tables / n,
            }
            if k == 1:
                single = hits
            else:
                c = compare(hits, single, groups)
                result[m][f"{k} references"] |= {
                    "pattern, minus one reference": c.difference,
                    "low": c.low,
                    "high": c.high,
                }
    return rounded(result)


def missing_evidence(r: Study, guesses: dict[str, Prediction]) -> dict:
    """Of the true boundaries that M1 misses, how many have no visible ruling?"""
    result = {}
    for m in MATERIALS:
        seen: dict[bool, list[bool]] = {True: [], False: []}
        for i in r.rows(m):
            layout = world().layouts[i]
            truth = as_reference(layout, r.pages[i].tables).lines
            placed = as_reference(layout, guesses[r.records[i].page_id].tables).lines
            wide = max(
                (t.lines[-1] - t.lines[0] for t in as_reference(layout, r.pages[i].tables).tables),
                default=1.0,
            )
            strong = layout.x[layout.support > 0.4]
            for x in truth.tolist():
                near = len(placed) and np.abs(placed - x).min() <= 0.02 * wide
                ruled = len(strong) and np.abs(strong - x).min() <= 0.01
                seen[bool(near)].append(bool(ruled))
        result[m] = {
            "missed boundaries": len(seen[False]),
            "missed without a visible ruling": 1 - float(np.mean(seen[False])),
            "found without a visible ruling": 1 - float(np.mean(seen[True])),
        }
    return rounded(result)


def budgets(r: Study) -> dict:
    """Out-of-fold criterion when only the first or random N listed settings are allowed."""
    printed = np.array([rec.material == "printed" for rec in r.records])
    folds = np.array([rec.fold for rec in r.records])
    new = np.array([[[s.f1() for s in page] for page in c] for c in load_grid()])
    old = np.array([[s.f1() for s in row] for row in load_old_grid(BEFORE)["M0+"]])
    tables = {"M0+": np.repeat(old[:, :, None], FOLDS, axis=2), "M1": new}
    result: dict[str, Any] = {}
    rng = np.random.default_rng(0)
    for name, grid in tables.items():
        result[name] = {"listed": len(grid), "first listed only": None}
        for size in (1, 5, 10, 20, 30, len(grid)):
            if size > len(grid):
                continue
            results = []
            for _ in range(1 if size in (1, len(grid)) else 100):
                rest = rng.permutation(np.arange(1, len(grid)))[: size - 1]
                some = np.sort(np.r_[0, rest]).astype(int)
                score = np.zeros(len(folds))
                for held in range(FOLDS):
                    out = folds != held
                    means = [criterion(grid[c, out, held], printed[out]) for c in some]
                    pick = some[int(np.argmax(means))]
                    score[~out] = grid[pick, ~out, held]
                results.append([score[printed].mean(), score[~printed].mean()])
            mean = np.mean(results, axis=0)
            result[name][f"{size} settings"] = {"printed": mean[0], "hand-drawn": mean[1]}
        del result[name]["first listed only"]
    return rounded(result)


def ablations(r: Study) -> dict:
    grid, names = load_grid(), list(configurations())
    own = [[p[rec.fold or 0] for p, rec in zip(c, r.records, strict=True)] for c in grid]
    r.scores["design"] = own[0]
    result = {}
    for name in ABLATIONS:
        r.scores[name] = own[names.index(name)]
        result[name] = r.versus(name, "design")
    result["shortlist 10"] = {}
    r.scores["shortlist 10"] = own[names.index("shortlist 10")]
    result["shortlist 10"] = r.versus("shortlist 10", "design")
    return result


def development() -> dict:
    records = [r for r in read_manifest() if r.split == "dev"]
    study = Report(records, truths(ROOT, records))
    study.load("M0+-dev", BEFORE)
    study.load("M1-dev", RUNS)
    return {
        "methods": {n: study.table(n) for n in study.scores},
        "M1 minus M0+": {
            m: {
                k: study.difference("M1-dev", "M0+-dev", v, study.rows(m))
                for k, v in MEASURES.items()
            }
            for m in MATERIALS
        },
    }


def build() -> tuple[dict, Study, dict[str, np.ndarray]]:
    r = Study()
    seen = signals(r)
    guesses = {p.page_id: p for p in read_predictions(RUNS / "M1-oof.jsonl")[0]}
    main = ("M0-oof", "M0+-oof", *SIMPLE, "most frequent template", "M1-oof")
    result: dict[str, Any] = {
        "selection": json.loads((RUNS / "selection.json").read_text(encoding="utf-8")),
        "out of fold": {n: r.table(n) for n in main},
        "random reference, mean of five seeds": {
            m: rounded(
                {
                    k: float(np.mean([v[k] for v in rows]))
                    for k in summarise([r.seeds[0][0]])
                    if all(k in v for v in rows)
                }
            )
            for m in MATERIALS
            if (rows := [summarise([s[i] for i in r.rows(m)]) for s in r.seeds])
        },
        "oracle": {n: r.table(n) for n in ORACLES},
        "folds 0-2, seen while exploring": r.table("M1-oof", lambda p: (p.fold or 0) < 3),
        "folds 3-4": r.table("M1-oof", lambda p: (p.fold or 0) >= 3),
        "M0+, folds 0-2": r.table("M0+-oof", lambda p: (p.fold or 0) < 3),
        "M0+, folds 3-4": r.table("M0+-oof", lambda p: (p.fold or 0) >= 3),
        "differences": {
            f"M1 minus {label}": r.versus("M1-oof", name)
            for name, label in (
                ("M0+-oof", "M0+"),
                ("M0-oof", "M0"),
                *SIMPLE.items(),
                ("most frequent template", "most frequent template"),
                ("random reference", "random reference"),
            )
        },
        "M1 minus M0+, folds 3-4": r.versus(
            "M1-oof", "M0+-oof", [i for i, p in enumerate(r.records) if (p.fold or 0) >= 3]
        ),
        "limits": limits(r),
        "best of ten references": selection_ceiling(r),
        "missing image evidence": missing_evidence(r, guesses),
        "complementarity": complementarity(r),
        "signals": predictors(r, seen),
        "threshold on the retrieval score": sweep(r, seen["retrieval score"]),
        "unknown forms": unknown_forms(r, seen),
        "patterns among several references": consensus(r),
        "one table or two": hypotheses(r),
        "variants within a form": annotation_variants(r),
        "ablations, minus the design": ablations(r),
        "budgets": budgets(r),
        "failure categories, share of pages": categories(r, guesses),
    }
    for name in ("timing", "descriptors"):
        if (RUNS / f"{name}.json").exists():
            result[name] = json.loads((RUNS / f"{name}.json").read_text(encoding="utf-8"))
    if (RUNS / "M1-dev.jsonl").exists():
        result["development split"] = development()
    return result, r, seen


def categories(r: Study, guesses: dict[str, Prediction]) -> dict:
    found = [failures(t, guesses[t.page_id], []) for t in r.pages]
    result: dict[str, Any] = {}
    for m in MATERIALS:
        rows = r.rows(m)
        counts = Counter(c for i in rows for c in found[i])
        result[m] = rounded({k: v / len(rows) for k, v in sorted(counts.items())})
    return result


def figures(result: dict, r: Study, seen: dict[str, np.ndarray], out: Path = FIGURES) -> None:
    f1 = VALUES["boundary F1 @2%"]
    tables = result["out of fold"] | {
        "random reference": result["random reference, mean of five seeds"]
    }
    bars = (
        ("random reference", "Random reference"),
        ("most frequent template", "Most frequent"),
        ("nearest, automatic, aligned", "Simple copy (1.2)"),
        ("M0+-oof", "M0+"),
        ("M1-oof", "M1"),
    )
    figure, axes = plt.subplots(2, 3, figsize=(12, 5.4), layout="constrained", sharey=True)
    for row, m in zip(axes, MATERIALS, strict=True):
        for axis, k in zip(
            row, ("boundary F1 @2%", "structure right", "table count right"), strict=True
        ):
            values = [tables[n][m][k] for n, _ in bars]
            colours = [BLUE if n == "M1-oof" else "#b9c2cc" for n, _ in bars]
            drawn = axis.barh(range(len(bars)), values, color=colours, height=0.7)
            axis.bar_label(drawn, [f"{v:.2f}" for v in values], padding=3, fontsize=9)
            axis.set_yticks(range(len(bars)), [label for _, label in bars])
            axis.set_xlim(0, 1.1)
            style(axis, f"{m}: {k}", "Mean over pages")
            axis.xaxis.grid(False)
    figure.savefig(out / "m1_comparison.png", dpi=130)
    plt.close(figure)

    a, b = r.values("M0+-oof", f1), r.values("M1-oof", f1)
    right = [r.values(n, VALUES["structure right"]) > 0 for n in ("M0+-oof", "M1-oof")]
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.9), layout="constrained")
    kinds = (
        ("neither structure right", ~right[0] & ~right[1], "#c3c9d1"),
        ("only M0+ right", right[0] & ~right[1], ORANGE),
        ("only M1 right", ~right[0] & right[1], BLUE),
        ("both right", right[0] & right[1], AQUA),
    )
    for axis, m in zip(axes, MATERIALS, strict=True):
        rows = np.array(r.rows(m))
        axis.plot([0, 1], [0, 1], color=MUTED, lw=1)
        for label, mask, colour in kinds:
            k = rows[mask[rows]]
            axis.scatter(
                a[k], b[k], s=22, color=colour, ec="white", lw=0.5, label=f"{label} ({len(k)})"
            )
        axis.set_ylabel("Boundary F1 of M1", color=MUTED)
        axis.legend(frameon=False, fontsize=8, loc="lower left")
        style(axis, f"{m}: above the line M1 is better", "Boundary F1 of M0+")
    figure.savefig(out / "m1_complementarity.png", dpi=130)
    plt.close(figure)

    figure, axes = plt.subplots(1, 2, figsize=(10, 3.6), layout="constrained", sharey=True)
    for axis, m in zip(axes, MATERIALS, strict=True):
        bins = [v for v in result["unknown forms"]["by retrieval score"][m] if v["pages"] >= 5]
        x = [v["score from"] + 0.05 for v in bins]
        for k, label, colour in (
            ("F1 of M1", "M1", BLUE),
            ("F1 of M0+", "M0+", ORANGE),
            ("structure of M1 right", "M1, structure right", AQUA),
        ):
            axis.plot(
                x,
                [v[k] for v in bins],
                color=colour,
                lw=2,
                marker="o",
                ms=8,
                mec="white",
                label=label,
            )
        axis.set_xticks(x, [f"{v['score from']:.1f}+\n{v['pages']}" for v in bins])
        axis.set_ylim(0, 1)
        style(axis, m, "Retrieval score, and number of pages")
    axes[0].set_ylabel("Mean F1, or share right", color=MUTED)
    axes[1].legend(frameon=False, fontsize=9)
    figure.savefig(out / "m1_score_and_quality.png", dpi=130)
    plt.close(figure)

    figure, axes = plt.subplots(1, 2, figsize=(11, 3.4), layout="constrained")
    steps = (
        ("M0+-oof", "M0+"),
        ("M1-oof", "M1"),
        ("selector", "Better of the two (oracle)"),
        ("true box", "M1 in true outlines (oracle)"),
    )
    for axis, k, key in zip(
        axes,
        ("boundary F1 @2%", "structure right"),
        ("oracle selector F1", "oracle selector structure right"),
        strict=True,
    ):
        for shift, m, colour in ((-0.19, MATERIALS[0], BLUE), (0.19, MATERIALS[1], ORANGE)):
            values = [
                result["complementarity"][m][key]
                if n == "selector"
                else (result["out of fold"] | result["oracle"])[n][m][k]
                for n, _ in steps
            ]
            drawn = axis.barh(np.arange(len(steps)) + shift, values, 0.36, color=colour, label=m)
            axis.bar_label(drawn, [f"{v:.2f}" for v in values], padding=3, fontsize=9)
        axis.set_yticks(range(len(steps)), [label for _, label in steps])
        axis.invert_yaxis()
        axis.set_xlim(0, 1.1)
        style(axis, k, "Mean over pages")
        axis.xaxis.grid(False)
    axes[1].legend(frameon=False, loc="lower right")
    figure.savefig(out / "m1_potential.png", dpi=130)
    plt.close(figure)

    old = Report(r.records, r.pages)
    for n in ("nearest, true box, aligned", "nearest, automatic, aligned"):
        old.load(n, BEFORE)
    figure, axes = plt.subplots(1, 2, figsize=(10, 3.4), layout="constrained", sharey=True)
    for axis, m in zip(axes, MATERIALS, strict=True):
        use = r.rows(m)
        before = [
            old.scores["nearest, true box, aligned"][i].f1()
            - old.scores["nearest, automatic, aligned"][i].f1()
            for i in use
        ]
        now = r.values("true box", f1)[use] - b[use]
        for v, label, colour in ((before, "Sprint 1.2, simple copy", ORANGE), (now, "M1", BLUE)):
            axis.hist(
                v,
                np.linspace(-1, 1, 41),
                histtype="step",
                lw=2,
                color=colour,
                label=f"{label}: mean {np.mean(v):+.2f}",
            )
        axis.set_ylim(0, 700)  # room for the legend above the tallest bar
        axis.legend(frameon=False, fontsize=8, loc="upper right")
        style(axis, m, "F1 lost by not knowing the true outlines (oracle)")
    axes[0].set_ylabel("Pages", color=MUTED)
    figure.savefig(out / "m1_outline_gap.png", dpi=130)
    plt.close(figure)


def main() -> None:
    result, r, seen = build()
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    figures(result, r, seen)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
