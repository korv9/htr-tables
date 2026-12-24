"""Numbers and aggregate figures of Sprint 1.5 from the stored runs. Contains no page images.

Annotations, forms and the better method per page are used here to judge, never to choose.
"""

import argparse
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
from htr_tables.bootstrap import compare
from htr_tables.dataset import ROOT
from htr_tables.experiments.baseline_report import (
    AQUA,
    BLUE,
    FIGURES,
    MATERIALS,
    ORANGE,
    Report,
    auroc,
    rounded,
    spearman,
)
from htr_tables.experiments.baseline_study import RUNS as BASE
from htr_tables.experiments.common import load_pickle
from htr_tables.experiments.consensus_report import (
    COHORTS,
    F1,
    FIVE,
    M0,
    MEASURES,
    ONE,
    STRUCTURE,
    TWO,
    Consensus,
    _save,
    average_precision,
    false_alarms,
)
from htr_tables.experiments.consensus_study import RUNS as M2RUNS
from htr_tables.experiments.consensus_study import sources
from htr_tables.experiments.quality import MUTED, style
from htr_tables.experiments.retrieval_report import stored
from htr_tables.experiments.retrieval_study import RUNS as M1RUNS
from htr_tables.experiments.retrieval_study import index_for, world
from htr_tables.experiments.routing_study import (
    RUNS,
    fit_outside,
    load_rows,
    settings,
    subsets,
    voted,
)
from htr_tables.joint_retrieval import M1Params
from htr_tables.routing import (
    AGREEMENT,
    CORE,
    ENTROPY,
    FAMILIES,
    RESIDUAL,
    SCORE,
    SEVERE,
    STEP,
    WIDE,
    Outcome,
    columns,
    configurations,
    describe,
    family,
    fit_judge,
    matrix,
)
from htr_tables.splits import FOLDS

OUT = Path("benchmark/results-1.5.json")
M3, ORACLE = "M3", "oracle: M0+ or M2-5"
POOR, BAD_CHOICE, SMALLEST_GAP = 0.8, 0.2, 0.005
BUDGETS = (0.05, 0.1, 0.2, 0.3, 0.5)
GREY = "#8a94a0"
Rows = Sequence[int]


class Routing(Consensus):
    def __init__(self) -> None:
        super().__init__()
        self.table_ = load_rows(None)
        self.fold, self.group = self.table_.fold, np.array(self.groups)
        self.f1, self.right = self.table_.f1, self.table_.right
        for k, name in enumerate((M0, FIVE)):
            if not np.array_equal(self.f1[:, k], self.values(name, MEASURES[F1])):
                raise ValueError(f"{name}: rows and stored predictions differ")
        self.kept = load_pickle(RUNS / "select.pkl")
        self.choice: dict[str, np.ndarray] = {}
        self.gain = np.empty(len(self.f1))
        for held in range(FOLDS):
            test = self.fold == held
            self.gain[test] = self.kept["gains"][self.kept["selected"][held]][test]
        self.add(M3, self.gain > 0)
        self.best: dict[str, dict[int, str]] = {}
        for f in FAMILIES:
            names = [n for n in configurations() if family(n) == f]
            pick = np.zeros(len(self.f1), int)
            self.best[f] = {}
            for held in range(FOLDS):
                inner = self.kept["inner"][held]
                top = max(names, key=lambda n: inner[n])
                self.best[f][held] = top
                test = self.fold == held
                pick[test] = self.kept["gains"][top][test] > 0
            self.add(f, pick)
        self.add(ORACLE, self.f1[:, 1] > self.f1[:, 0])
        both = self.right * 10 + self.f1  # structure first, then F1
        self.add("oracle by structure", both[:, 1] > both[:, 0])
        self.where: dict[str, np.ndarray] = {
            "all": np.arange(len(self.f1)),
            **{m: np.array(self.rows(m)) for m in MATERIALS},
            **{f"printed, {c}": np.array(self.cohort[c], int) for c in COHORTS},
        }

    def add(self, name: str, choice: np.ndarray) -> None:
        self.choice[name] = np.asarray(choice).astype(int)
        pair = self.scores[M0], self.scores[FIVE]
        self.scores[name] = [pair[c][i] for i, c in enumerate(self.choice[name])]

    def judged(self, name: str, rows: np.ndarray) -> dict:
        """Choice, regret and recovered share on these pages."""
        c, f1 = self.choice[name][rows], self.f1[rows]
        own, top = f1[np.arange(len(rows)), c], f1.max(axis=1)
        regret, differ = top - own, np.abs(f1[:, 1] - f1[:, 0]) > 1e-9
        fixed = f1.mean(axis=0)
        room = float(top.mean() - fixed.max())
        return rounded(
            {
                "pages": len(rows),
                F1: float(own.mean()),
                STRUCTURE: float(self.right[rows, c].mean()),
                "share sent to M2-5": float(c.mean()),
                "right choices without ties": float((own[differ] == top[differ]).mean()),
                "ties": float((~differ).mean()),
                "mean regret": float(regret.mean()),
                "median regret": float(np.median(regret)),
                "p95 regret": float(np.percentile(regret, 95)),
                "worst regret": float(regret.max()),
                "regret above 0.1": float((regret > 0.1).mean()),
                "severe wrong choices": float((regret > BAD_CHOICE).mean()),
                "strongest fixed method": ("M0+", "M2-5")[int(fixed.argmax())],
                "gain over the strongest fixed": float(own.mean() - fixed.max()),
                "room below the oracle": room,
                "recovered share": float((own.mean() - fixed.max()) / room)
                if room >= SMALLEST_GAP
                else None,
            }
        )

    def against(self, a: str, b: str, rows: np.ndarray, value: str = F1) -> dict:
        x, y = (self.values(n, MEASURES[value])[rows] for n in (a, b))
        c = compare(x.tolist(), y.tolist(), self.group[rows].tolist())
        return rounded(
            {"difference": c.difference, "low": c.low, "high": c.high,
             "lower one-sided": c.lower_one_sided, "groups": c.groups,
             "verdict": c.verdict if c.groups >= 30 else "too few groups"}
        )  # fmt: skip


def interval(
    signal: np.ndarray, bad: np.ndarray, cluster: Sequence[str], draws: int = 1000
) -> dict:
    """AUROC with an interval that resamples whole clusters, and what an alarm would cost."""
    rng = np.random.default_rng(0)
    names, where = np.unique(np.array(cluster), return_inverse=True)
    members = [np.flatnonzero(where == k) for k in range(len(names))]
    found = []
    for _ in range(draws):
        rows = np.concatenate([members[k] for k in rng.integers(len(names), size=len(names))])
        if 0 < bad[rows].sum() < len(rows):
            found.append(auroc(signal[rows], bad[rows]))
    return rounded(
        {
            "AUROC": auroc(signal, bad),
            "low": float(np.percentile(found, 2.5)),
            "high": float(np.percentile(found, 97.5)),
            "PR AUC": average_precision(signal, bad),
            "share of cases": float(bad.mean()),
            "cases": int(bad.sum()),
            "false alarms at recall 80%": false_alarms(signal, bad, 0.8),
            "false alarms at recall 90%": false_alarms(signal, bad, 0.9),
        }
    )


def reference(r: Routing) -> dict:
    """What choosing could give at most, before any router. ORACLE rows use the annotation."""
    result: dict[str, Any] = {}
    for place, rows in r.where.items():
        result[place] = {
            n: r.means(n, rows.tolist())
            for n in (M0, ONE, TWO, FIVE, ORACLE, "oracle by structure")
        } | {"pages": len(rows)}
    result["M2-5 minus the original M2"] = {
        m: {v: r.against(FIVE, TWO, r.where[m], v) for v in (F1, STRUCTURE)} for m in MATERIALS
    }
    a, b = (r.values(n, MEASURES[F1]) for n in (FIVE, TWO))
    result["pages where M2-5 and the original M2 differ in F1"] = int((np.abs(a - b) > 1e-9).sum())
    gain = r.f1[:, 1] - r.f1[:, 0]
    result["who wins"] = {
        m: {
            "M2-5 better": int((gain[rows] > 1e-9).sum()),
            "M0+ better": int((gain[rows] < -1e-9).sum()),
            "equal": int((np.abs(gain[rows]) <= 1e-9).sum()),
            "differ by more than 0.1": round(float((np.abs(gain[rows]) > 0.1).mean()), 4),
        }
        for m, rows in ((m, r.where[m]) for m in ("all", *MATERIALS))
    }
    return result


def routers(r: Routing) -> dict:
    late = r.fold >= 3
    names = (M0, FIVE, M3, *FAMILIES)
    r.choice |= {M0: np.zeros(len(r.f1), int), FIVE: np.ones(len(r.f1), int)}
    result: dict[str, Any] = {
        "selected": {str(k): v for k, v in r.kept["selected"].items()},
        "best of each family": {f: {str(k): n for k, n in v.items()} for f, v in r.best.items()},
        "inner scores": {
            str(h): rounded({n: float(v) for n, v in s.items()}) for h, s in r.kept["inner"].items()
        },
        "judged": {n: {p: r.judged(n, rows) for p, rows in r.where.items()} for n in names},
        "all measures": {
            n: {m: r.means(n, r.where[m].tolist()) for m in ("all", *MATERIALS)} for n in names
        },
    }
    pairs = {
        "M3 minus M0+": (M3, M0),
        "M3 minus M2-5": (M3, FIVE),
        "M3 minus rule": (M3, "M3a rule"),
        "logistic minus rule": ("M3b logistic", "M3a rule"),
        "ridge minus rule": ("M3c ridge", "M3a rule"),
        "ridge minus logistic": ("M3c ridge", "M3b logistic"),
        "two qualities minus ridge": ("M3q two qualities", "M3c ridge"),
        "forest minus logistic": ("M3d forest", "M3b logistic"),
        "boosting minus logistic": ("M3e boosting", "M3b logistic"),
        "forest minus rule": ("M3d forest", "M3a rule"),
        "boosting minus rule": ("M3e boosting", "M3a rule"),
        "forest minus ridge": ("M3d forest", "M3c ridge"),
    }
    values = (F1, "boundary F1 @1%", "boundary F1 @3%", STRUCTURE, "column counts right",
              "table count right")  # fmt: skip
    result["differences"] = {
        k: {m: {v: r.against(a, b, r.where[m], v)
                for v in (values if "M3 minus" in k else values[:1])}
            for m in ("all", *MATERIALS)}
        for k, (a, b) in pairs.items()
    }  # fmt: skip
    result["M3 minus M0+, folds 3-4"] = {
        m: r.against(M3, M0, r.where[m][late[r.where[m]]]) for m in MATERIALS
    }
    result["M3 minus M0+, by fold"] = {
        m: [
            round(float(np.diff(r.f1[rows][:, [0, 1]], axis=1)[r.choice[M3][rows] == 1].sum())
                  / len(rows), 4)
            for rows in (r.where[m][r.fold[r.where[m]] == f] for f in range(FOLDS))
        ]
        for m in MATERIALS
    }  # fmt: skip
    # Protocol 6: retrieval must matter.
    r.load("most frequent template", M1RUNS)
    seeds = []
    for seed in range(5):
        r.load(f"random reference {seed}", M1RUNS)
        seeds.append(r.values(f"random reference {seed}", MEASURES[F1]))
    ours, rows = r.values(M3, MEASURES[F1]), r.where[MATERIALS[0]]
    random = compare(
        ours[rows].tolist(), np.mean(seeds, axis=0)[rows].tolist(), r.group[rows].tolist()
    )
    result["protocol conditions, printed"] = {
        "minus random reference": rounded(
            {"difference": random.difference, "low": random.low, "high": random.high}
        ),
        "minus most frequent template": r.against(M3, "most frequent template", rows),
    }
    # Every setting on its own. Shown, never used to choose.
    result["every listed setting"] = {}
    for n in configurations():
        r.add(n, r.kept["gains"][n] > 0)
        result["every listed setting"][n] = {
            m: {k: v for k, v in r.judged(n, r.where[m]).items()
                if k in (F1, STRUCTURE, "share sent to M2-5", "severe wrong choices")}
            for m in ("all", *MATERIALS)
        }  # fmt: skip
    return result


def afterwards(r: Routing) -> dict:
    """Post-hoc: added when the planned numbers had been seen. Chooses nothing."""
    top = np.zeros(len(r.f1), int)
    for held in range(FOLDS):
        inner = r.kept["inner"][held]
        test = r.fold == held
        top[test] = r.kept["gains"][max(inner, key=lambda n: inner[n])][test] > 0
    r.add("M3 without the step", top)
    places = ("printed, known", "printed, rare", "printed, absent")
    return {
        "M3 minus M2-5, by cohort": {
            p: {v: r.against(M3, FIVE, r.where[p], v) for v in (F1, STRUCTURE)} for p in places
        },
        "M3 minus M0+, by cohort": {
            p: {v: r.against(M3, M0, r.where[p], v) for v in (F1, STRUCTURE)} for p in places
        },
        "logistic minus M2-5, printed": {
            v: r.against("M3b logistic", FIVE, r.where[MATERIALS[0]], v) for v in (F1, STRUCTURE)
        },
        "best inner score, no step for complexity": {
            m: r.judged("M3 without the step", r.where[m]) for m in ("all", *MATERIALS)
        },
        "no step minus M3": {
            m: r.against("M3 without the step", M3, r.where[m]) for m in ("all", *MATERIALS)
        },
    }


def mistakes(r: Routing) -> dict:
    """Which pages get the wrong answer? Categories overlap; no page is named."""
    regret = r.f1.max(axis=1) - r.f1[np.arange(len(r.f1)), r.choice[M3]]
    x = r.table_.x
    signal = {n: x[:, columns([n])[0]] for n in (SCORE, ENTROPY, AGREEMENT, RESIDUAL)}
    result: dict[str, Any] = {}
    for m in ("all", *MATERIALS):
        rows = r.where[m]
        for label, picked in (("M2-5 taken, M0+ better", 1), ("M0+ taken, M2-5 better", 0)):
            wrong = rows[(regret[rows] > 1e-9) & (r.choice[M3][rows] == picked)]
            result[f"{m}: {label}"] = {
                "pages": len(wrong),
                "severe": int((regret[wrong] > BAD_CHOICE).sum()),
                "F1 lost over all pages": round(float(regret[wrong].sum() / len(rows)), 4),
                "median regret": round(float(np.median(regret[wrong])), 4) if len(wrong) else None,
                **{f"median {n}": round(float(np.median(v[wrong])), 3) if len(wrong) else None
                   for n, v in signal.items()},
            }  # fmt: skip
    severe = np.flatnonzero(regret > BAD_CHOICE)
    names = np.array([f or "" for f in r.form])
    kind = {i: c for c in COHORTS[:3] + COHORTS[4:] for i in r.cohort[c]}
    result["severe wrong choices"] = {
        "pages": len(severe),
        "source groups": len(set(r.group[severe])),
        "by kind": dict(Counter(kind.get(int(i), "hand-drawn") for i in severe).most_common()),
        "commonest forms": dict(Counter(str(names[i]) for i in severe if names[i]).most_common(5)),
        "right with M2-5 but M0+ taken": int(
            ((r.right[severe, 1] > 0) & (r.choice[M3][severe] == 0)).sum()
        ),
    }
    return result


def calibration(p: np.ndarray, hit: np.ndarray, bins: int = 8) -> dict:
    """Equal numbers of pages per bin. The error is the mean distance, weighted by pages."""
    order = np.argsort(p, kind="stable")
    points = [
        {"predicted": float(p[b].mean()), "observed": float(hit[b].mean()), "pages": len(b)}
        for b in np.array_split(order, bins)
    ]
    error = sum(abs(q["predicted"] - q["observed"]) * q["pages"] for q in points) / len(p)
    return {"points": [rounded(q) for q in points], "calibration error": round(error, 4)}


def quality(r: Routing) -> dict:
    """Task B: is the chosen answer good? Separate from which one to choose."""
    kept = load_pickle(RUNS / "quality.pkl")
    rows_, c = np.arange(len(r.f1)), r.choice[M3]
    f1, right = r.f1[rows_, c], r.right[rows_, c] > 0
    x = r.table_.x
    score, agree = (x[:, columns([n])[0]] for n in (SCORE, AGREEMENT))
    result: dict[str, Any] = {"severe failure means F1 below": SEVERE}
    rng = np.random.default_rng(0)
    for m in ("all", *MATERIALS):
        rows = r.where[m]
        cluster = r.group[rows].tolist()
        targets = {
            "severe failure": f1[rows] < SEVERE,
            "F1 below 0.8": f1[rows] < POOR,
            "structure wrong": ~right[rows],
        }
        here: dict[str, Any] = {k: float(v.mean()) for k, v in targets.items()}
        for kind, q in kept.items():
            q = q[rows]
            here[f"{kind}: expected F1"] = {
                "rank correlation": spearman(q[:, 0], f1[rows]),
                "correlation": float(np.corrcoef(q[:, 0], f1[rows])[0, 1]),
                "root mean square error": float(np.sqrt(np.mean((q[:, 0] - f1[rows]) ** 2))),
                "the same, always the mean": float(np.std(f1[rows])),
                "mean error": float(np.mean(q[:, 0] - f1[rows])),
            }
            for k, target, p in (
                ("structure right", right[rows], q[:, 1]),
                ("severe failure", targets["severe failure"], q[:, 2]),
            ):
                base = float(target.mean())
                here[f"{kind}: {k}"] = {
                    **(interval(p, target, cluster) if 0 < target.sum() < len(rows) else {}),
                    "Brier": float(np.mean((p - target) ** 2)),
                    "Brier, always the share": base * (1 - base),
                    **calibration(p, target.astype(float)),
                }
        signals = {
            "expected F1, linear": -kept["linear"][rows, 0],
            "expected F1, forest": -kept["forest"][rows, 0],
            "chance of severe failure, linear": kept["linear"][rows, 2],
            "chance of wrong structure, linear": -kept["linear"][rows, 1],
            "low mean score of five": -score[rows],
            "M0+ and M2-5 disagree": -agree[rows],
            "small preference of the router": -np.abs(r.gain[rows]),
        }
        here["review"] = {}
        for name, signal in signals.items():
            order = np.argsort(-signal, kind="stable")
            table = {}
            for b in BUDGETS:
                seen = np.zeros(len(rows), bool)
                seen[order[: round(b * len(rows))]] = True
                table[f"{b:.0%}"] = {
                    **{f"{k}: found": float(t[seen].sum() / max(1, t.sum()))
                       for k, t in targets.items()},
                    "severe failure among the unreviewed": float(
                        targets["severe failure"][~seen].mean()),
                    "wrong structure among the unreviewed": float(
                        targets["structure wrong"][~seen].mean()),
                    "reviewed without severe failure": float(
                        (~targets["severe failure"][seen]).mean()),
                    "reviewed with right structure": float(
                        (~targets["structure wrong"][seen]).mean()),
                }  # fmt: skip
            here["review"][name] = table
            if targets["severe failure"].any():
                here["review"][name]["AUROC, severe failure"] = auroc(
                    signal, targets["severe failure"]
                )
        draws = [rng.permutation(len(rows))[: round(0.1 * len(rows))] for _ in range(1000)]
        t = targets["severe failure"]
        if t.any():
            found = [t[d].sum() / t.sum() for d in draws]
            here["random review of 10%: severe failures found, 95% of draws"] = [
                float(np.percentile(found, 2.5)), float(np.percentile(found, 97.5))]  # fmt: skip
        order = np.argsort(-kept["linear"][rows, 0], kind="stable")
        here["risk and coverage, linear"] = [
            {"coverage": q, "mean F1": float(f1[rows][order[: round(q * len(rows))]].mean()),
             "structure right": float(right[rows][order[: round(q * len(rows))]].mean())}
            for q in (0.1, 0.25, 0.5, 0.75, 0.9, 1.0)
        ]  # fmt: skip
        sure = kept["linear"][rows, 0] >= np.quantile(kept["linear"][rows, 0], 0.75)
        here["confident quarter that fails"] = {k: int(v[sure].sum()) for k, v in targets.items()}
        here["pages in the confident quarter"] = int(sure.sum())
        result[m] = _deep(here)
    return result


def _deep(v: Any) -> Any:  # noqa: ANN401
    if isinstance(v, dict):
        return {k: _deep(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_deep(x) for x in v]
    return round(v, 4) if isinstance(v, float) else v


def importance(r: Routing) -> dict:
    kept = load_pickle(RUNS / "ablate.pkl")
    f1, printed = r.f1, r.table_.printed
    n = np.arange(len(f1))

    def worth(gain: np.ndarray) -> dict:
        own = f1[n, (gain > 0).astype(int)]
        return {
            "protocol 5.2": float((own[printed].mean() + own[~printed].mean()) / 2),
            **{m: float(own[r.where[m]].mean()) for m in ("all", *MATERIALS)},
        }

    result: dict[str, Any] = {"inputs": {k: list(v) for k, v in subsets().items()}}
    result["ablations"] = {}
    for (m, k), gain in kept["gains"].items():
        result["ablations"].setdefault(m, {})[k] = rounded(worth(gain))
    result["permuted"] = {}
    names = dict.fromkeys(m for m, _ in kept["permuted"])
    for m in names:
        base = worth(r.kept["gains"][m])["protocol 5.2"]
        result["permuted"][m] = {}
        for f in CORE:
            drop = [base - worth(g)["protocol 5.2"] for g in kept["permuted"][m, f]]
            result["permuted"][m][f] = rounded(
                {"loss": float(np.mean(drop)), "SD": float(np.std(drop))}
            )
    result["standardised weights by outer fold"] = {
        m: {f: [round(w[k], 4) for w in v] for k, f in enumerate(CORE)}
        for m, v in kept["weights"].items()
    }
    x, gain = r.table_.x[:, columns(WIDE)], f1[:, 1] - f1[:, 0]
    result["alone"] = {}
    for k, name in enumerate(WIDE):
        result["alone"][name] = {}
        for m in ("all", *MATERIALS):
            rows = r.where[m][np.abs(gain[r.where[m]]) > 1e-9]
            result["alone"][name][m] = round(auroc(x[rows, k], gain[rows] > 0), 3)
    strong = [
        (WIDE[a], WIDE[b], round(spearman(x[:, a], x[:, b]), 2))
        for a in range(len(WIDE))
        for b in range(a)
    ]
    strong.sort(key=lambda s: -abs(s[2]))
    result["rank correlation above 0.6"] = [s for s in strong if abs(s[2]) > 0.6]
    limits = [fit_outside(load_rows(h), "rule: mean score").parts["limit"] for h in range(FOLDS)]
    result["limit on the mean score, by outer fold"] = [round(v, 4) for v in limits]
    return result


def unknown(r: Routing) -> dict:
    """Pages whose form is missing from the index, naturally or because it was taken out."""
    removed = stored("form removed")
    w, index, who = world(), index_for(M1Params()), sources()
    plus, look = load_pickle(RUNS / "plus.pkl")["rows"], load_pickle(RUNS / "look.pkl")["rows"]
    chosen, groups = settings(w.records)["M0+"], [g for _, g in who]
    present = np.array([*r.cohort["known"], *r.cohort["rare"]])
    absent = np.array(r.cohort["absent"])
    hidden, f1, right = [], [], []
    from htr_tables.metrics import score_page

    for i in present:
        own = int(r.fold[i])
        plain, seen = plus[i][chosen[own, own]]
        found = removed[i]
        near = found.matches if found.best else ()
        guess, ballot = voted(w.layouts[i], near, index, who)
        hidden.append(describe(w.layouts[i], seen, plain, near, ballot, guess, groups, look[i]))
        s = score_page(w.truths[i], guess)
        f1.append((r.f1[i, 0], s.f1()))
        right.append(float(s.structure_right))
    taken = matrix(hidden)
    x, scores = r.table_.x, np.array(f1)
    route, judge = np.zeros(len(present)), np.zeros((len(present), 3))
    for held in range(FOLDS):
        table, name = load_rows(held), r.kept["selected"][held]
        test, train = r.fold[present] == held, table.fold != held
        route[test] = fit_outside(table, name).gain(taken[test])
        choice = (np.nan_to_num(r.kept["inner gains"][held, name][train]) > 0).astype(int)
        known = Outcome(table.f1[train], table.right[train])
        model = fit_judge("linear", table.x[train], choice, known)
        judge[test] = model(taken[test], (route[test] > 0).astype(int))
    q = load_pickle(RUNS / "quality.pkl")["linear"]

    def signals(values: np.ndarray, expected: np.ndarray) -> dict[str, np.ndarray]:
        col = {n: values[:, columns([n])[0]] for n in (SCORE, ENTROPY, RESIDUAL, AGREEMENT)}
        return {
            "low mean score of five": -col[SCORE],
            "entropy of the vote": col[ENTROPY],
            "high residual": col[RESIDUAL],
            "M0+ and M2-5 disagree": -col[AGREEMENT],
            "low expected F1": -expected[:, 0],
            "chance of severe failure": expected[:, 2],
        }

    form = np.array([str(f) for f in r.form])
    here, there = signals(x, q), signals(taken, judge)
    natural = np.r_[absent, present]
    truth = np.r_[np.ones(len(absent)), np.zeros(len(present))] > 0
    both = np.r_[np.ones(len(present)), np.zeros(len(present))] > 0
    badly = present[r.f1[present, 1] < POOR]
    well = present[r.f1[present, 1] >= POOR]
    odd = np.r_[np.ones(len(badly)), np.zeros(len(well))] > 0
    moved = np.where(route > 0, scores[:, 1], scores[:, 0])
    own = r.f1[present, r.choice[M3][present]]
    result: dict[str, Any] = {
        "absent": {"pages": len(absent), "forms": len(set(form[absent])),
                   "source groups": len(set(r.group[absent]))},
        "present": {"pages": len(present), "forms": len(set(form[present]))},
        "naturally absent form, by form": {
            k: interval(v[natural], truth, form[natural].tolist()) for k, v in here.items()},
        "naturally absent form, by source group": {
            k: interval(here[k][natural], truth, r.group[natural].tolist())
            for k in ("low mean score of five", "low expected F1")},
        "low mean score by outer fold": [
            round(auroc(here["low mean score of five"][natural][s], truth[s]), 3)
            if 0 < truth[s].sum() < s.sum() else None
            for s in (r.fold[natural] == f for f in range(FOLDS))],
        "form taken out": {
            k: interval(np.r_[there[k], v[present]], both, form[present].tolist() * 2)
            for k, v in here.items()},
        "known, poorly placed": {
            k: interval(v[np.r_[badly, well]], odd, form[np.r_[badly, well]].tolist())
            for k, v in here.items()},
        "when the form is taken out": rounded({
            "M0+, F1": float(scores[:, 0].mean()), "M2-5, F1": float(scores[:, 1].mean()),
            "M3, F1": float(moved.mean()), "M3 with the form, F1": float(own.mean()),
            "M2-5, structure right": float(np.mean(right)),
            "share sent to M2-5": float((route > 0).mean()),
            "the same with the form": float(r.choice[M3][present].mean()),
            "oracle, F1": float(scores.max(axis=1).mean())}),
        "M3 minus M0+, form taken out": rounded(_vars(compare(
            moved.tolist(), scores[:, 0].tolist(), r.group[present].tolist()))),
        "flagged pages by alarm level": {},
    }  # fmt: skip
    alarm = here["low mean score of five"]
    for recall in (0.8, 0.9):
        cut = np.sort(alarm[absent])[::-1][int(np.ceil(recall * len(absent))) - 1]
        flagged = natural[alarm[natural] >= cut]
        forms_found = set(form[flagged]) & set(form[absent])
        result["flagged pages by alarm level"][f"{recall:.0%} of the pages"] = {
            "flagged": len(flagged),
            "of them unknown": int(np.isin(flagged, absent).sum()),
            "unknown forms with a flagged page": len(forms_found),
            "flagged hand-drawn pages, if included": int(
                (alarm[r.where[MATERIALS[1]]] >= cut).sum()
            ),
        }
    return result


def _vars(c: Any) -> dict:  # noqa: ANN401
    return {"difference": c.difference, "low": c.low, "high": c.high, "groups": c.groups}


def boundaries(r: Routing) -> dict:
    """ORACLE. Limits by kind of freedom, and why lines are wrong."""
    with (RUNS / "oracle.pkl").open("rb") as file:  # own data
        kept = pickle.load(file)
    result: dict[str, Any] = {}
    for m in ("all", *MATERIALS):
        rows = r.where[m]
        here = [kept[i] for i in rows]
        lines = sum(p["lines"] for p in here)
        table: dict[str, Any] = {
            "M3": r.judged(M3, rows)[F1],
            "page": r.judged(ORACLE, rows)[F1],
            "page, structure": r.judged("oracle by structure", rows)[STRUCTURE],
        }
        for key in here[0]:
            if key.startswith(("F1", "structure")):
                table[key] = float(np.mean([p[key] for p in here]))
            if key.startswith("hits"):
                table[f"true lines reached {key[5:]}"] = sum(p[key] for p in here) / lines
        table["same number of tables"] = float(np.mean([p["same number of tables"] for p in here]))
        for name in ("M0+", "M2-5"):
            total: Counter[str] = Counter()
            for p in here:
                total += Counter(p[f"errors {name}"])
            wrong = sum(total[k] for k in ("displaced", "duplicate", "additional", "missing",
                                           "in tables without partner"))  # fmt: skip
            table[f"errors {name}"] = {
                k: total[k] for k in ("true", "found", "hits")
            } | {f"share of errors: {k}": total[k] / wrong
                 for k in ("displaced", "duplicate", "additional", "missing",
                           "in tables without partner")}  # fmt: skip
        for c in ("known", "rare", "absent") if m == MATERIALS[0] else ():
            some = [kept[i] for i in r.cohort[c]]
            table[f"{c}: F1 and structure, both +0%"] = [
                float(np.mean([p[k] for p in some])) for k in ("F1 both +0%", "structure both +0%")
            ]
        result[m] = _deep(table)
        for v in (F1,):
            gap = np.array([p["F1 both +0%"] for p in here]) - r.f1[rows].max(axis=1)
            c_ = compare(gap.tolist(), [0.0] * len(gap), r.group[rows].tolist())
            result[m][f"boundary minus page oracle, {v}"] = rounded(_vars(c_))
    return result


def development() -> dict:
    records = [r for r in read_manifest() if r.split == "dev"]
    study = Report(records, truths(ROOT, records))
    study.load("M0+-dev", BASE)
    study.load("M2a-dev", M2RUNS)
    answers = study.load("M3-dev", RUNS)
    measure: dict[str, Callable] = {k: MEASURES[k] for k in (F1, STRUCTURE)}
    return {
        "methods": {{"M2a-dev": "M2-5"}.get(n, n): study.table(n) for n in study.scores},
        "share sent to M2-5": {
            m: round(float(np.mean([answers[i].decision == "accepted" for i in study.rows(m)])), 4)
            for m in MATERIALS
        },
        **{
            f"M3 minus {b}": {
                m: {k: study.difference("M3-dev", n, v, study.rows(m)) for k, v in measure.items()}
                for m in MATERIALS
            }
            for b, n in (("M0+", "M0+-dev"), ("M2-5", "M2a-dev"))
        },
    }


def build() -> tuple[dict, Routing]:
    r = Routing()
    written = Report(r.records, r.pages)
    written.load("M3-oof", RUNS)
    if [s.f1() for s in written.scores["M3-oof"]] != [s.f1() for s in r.scores[M3]]:
        raise ValueError("written answers and decisions differ")
    result: dict[str, Any] = {
        "settings": len(configurations()),
        "step for a more complex tier": STEP,
        "oracle reference": reference(r),
        "routers": routers(r),
        "post-hoc": afterwards(r),
        "wrong choices": mistakes(r),
        "quality": quality(r),
        "inputs": importance(r),
        "unknown forms": unknown(r),
        "boundary oracle": boundaries(r),
    }
    if (RUNS / "timing.json").exists():
        result["timing"] = json.loads((RUNS / "timing.json").read_text(encoding="utf-8"))
    if (RUNS / "M3-dev.jsonl").exists():
        result["development split"] = development()
    return result, r


def figures(result: dict, r: Routing, out: Path = FIGURES) -> None:
    printed, drawn_ = MATERIALS
    x, gain = r.table_.x, r.f1[:, 1] - r.f1[:, 0]
    score = x[:, columns([SCORE])[0]]

    # Methods side by side, with the ceiling
    names = {M0: "M0+", ONE: "M1", TWO: "M2", FIVE: "M2-5", M3: "M3", ORACLE: "oracle: page"}
    colours = [ORANGE, "#c9d0d8", "#a3adb8", GREY, BLUE, "white"]
    figure, axes = plt.subplots(2, 2, figsize=(11, 6), layout="constrained", sharex="col")
    for line, m in zip(axes, MATERIALS, strict=True):
        for axis, key in zip(line, (F1, STRUCTURE), strict=True):
            values = [r.means(n, r.where[m].tolist())[key] for n in names]
            bars = axis.barh(list(names.values()), values, color=colours, height=0.68)
            bars[-1].set(edgecolor=MUTED, linestyle="--")
            axis.bar_label(bars, [f"{v:.3f}" for v in values], padding=3, fontsize=9)
            axis.invert_yaxis()
            axis.set_xlim(0, 1.1 if key == F1 else 0.7)
            style(axis, f"{m}: {key}", "Mean over pages")
    _save(figure, "m3_comparison.png", out)

    # Similarity against gain, with the decision
    figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained", sharey=True)
    for axis, m in zip(axes, MATERIALS, strict=True):
        axis.axhline(0, color=MUTED, lw=1)
        for taken, colour, label in ((0, ORANGE, "M0+ taken"), (1, BLUE, "M2-5 taken")):
            rows = r.where[m][r.choice[M3][r.where[m]] == taken]
            axis.scatter(score[rows], gain[rows], s=16, color=colour, alpha=0.6, lw=0,
                         label=f"{label} ({len(rows)})")  # fmt: skip
        axis.legend(frameon=False, fontsize=9, loc="upper left")
        style(axis, m, "Mean score of the five nearest references")
    axes[0].set_ylabel("F1 of M2-5 minus F1 of M0+", color=MUTED)
    _save(figure, "m3_routing.png", out)

    # Regret
    figure, axes = plt.subplots(1, 2, figsize=(11, 3.8), layout="constrained", sharey=True)
    lines = ((M0, "always M0+", ORANGE), (FIVE, "always M2-5", GREY), (M3, "M3", BLUE))
    for axis, m in zip(axes, MATERIALS, strict=True):
        rows = r.where[m]
        for n, label, colour in lines:
            lost = np.sort(r.f1[rows].max(axis=1) - r.f1[rows, r.choice[n][rows]])
            axis.plot(
                lost, np.arange(1, len(lost) + 1) / len(lost), color=colour, lw=2, label=label
            )
        axis.axvline(BAD_CHOICE, color=MUTED, lw=1, ls=":")
        axis.set_xlim(0, 0.6)
        axis.set_ylim(0, 1.01)
        style(axis, m, "Regret: F1 lost by the choice. Dotted: severe")
    axes[0].set_ylabel("Share of pages with at most this loss", color=MUTED)
    axes[0].legend(frameon=False, fontsize=9, loc="lower right")
    _save(figure, "m3_regret.png", out)

    # Families against the ceiling
    figure, axes = plt.subplots(1, 3, figsize=(12, 3.6), layout="constrained", sharey=True)
    judged = result["routers"]["judged"]
    listed = [M0, FIVE, *FAMILIES, M3]
    for axis, m in zip(axes, ("all", *MATERIALS), strict=True):
        top = result["oracle reference"][m][ORACLE][F1]
        axis.axvline(top, color=MUTED, lw=1, ls="--")
        for k, n in enumerate(listed):
            v = judged[n][m][F1]
            colour = {M0: ORANGE, FIVE: GREY, M3: BLUE}.get(n, AQUA)
            axis.plot([v, top], [k, k], color="#d9dee4", lw=2, zorder=1)
            axis.plot(v, k, "o", ms=8, color=colour)
            axis.annotate(f"{v:.3f}", (v, k), xytext=(0, 7), textcoords="offset points",
                          ha="center", fontsize=8, color=MUTED)  # fmt: skip
        axis.set_yticks(range(len(listed)), [{M0: "M0+", FIVE: "M2-5"}.get(n, n) for n in listed])
        axis.set_ylim(len(listed) - 0.5, -0.8)
        style(axis, m, "F1. Dashed: oracle")
    _save(figure, "m3_potential.png", out)

    # Inputs
    figure, axis = plt.subplots(figsize=(9, 3.8), layout="constrained")
    permuted = result["inputs"]["permuted"]
    for k, (n, colour) in enumerate(zip(permuted, (BLUE, AQUA, ORANGE), strict=True)):
        at = np.arange(len(CORE)) + (k - 1) * 0.26
        axis.barh(at, [permuted[n][f]["loss"] for f in CORE], 0.24, color=colour, label=n,
                  xerr=[permuted[n][f]["SD"] for f in CORE], ecolor=MUTED)  # fmt: skip
    axis.set_yticks(range(len(CORE)), CORE)
    axis.invert_yaxis()
    axis.axvline(0, color=MUTED, lw=1)
    axis.legend(frameon=False, fontsize=9, loc="lower right")
    style(axis, "Loss when one input is shuffled among the held-out pages",
          "Lower mean of printed and hand-drawn F1. Bars: SD of 20 shuffles")  # fmt: skip
    _save(figure, "m3_inputs.png", out)

    # Calibration
    figure, axes = plt.subplots(1, 2, figsize=(9.5, 4), layout="constrained")
    for axis, key in zip(axes, ("structure right", "severe failure"), strict=True):
        axis.plot([0, 1], [0, 1], color=MUTED, lw=1, ls=":")
        largest = 0.0
        for kind, colour in (("linear", BLUE), ("forest", ORANGE)):
            points = result["quality"]["all"][f"{kind}: {key}"]["points"]
            a, b = ([p[k] for p in points] for k in ("predicted", "observed"))
            largest = max(largest, *a, *b)
            axis.plot(a, b, "o-", color=colour, lw=2, ms=7, mec="white", label=kind)
        axis.set_xlim(0, largest * 1.1)
        axis.set_ylim(0, largest * 1.1)
        style(axis, f"Chance of {key}", "Predicted. Eight groups of equal size, all pages")
    axes[0].set_ylabel("Observed share", color=MUTED)
    axes[0].legend(frameon=False, loc="upper left")
    _save(figure, "m3_calibration.png", out)

    # Review
    figure, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained", sharey=True)
    review = result["quality"]["all"]["review"]
    shown = (("expected F1, linear", BLUE), ("low mean score of five", ORANGE),
             ("small preference of the router", GREY))  # fmt: skip
    for axis, key in zip(axes, ("severe failure", "structure wrong"), strict=True):
        axis.plot([0, 0.5], [0, 0.5], color=MUTED, lw=1, ls=":")
        for n, colour in shown:
            found = [review[n][f"{b:.0%}"][f"{key}: found"] for b in BUDGETS]
            axis.plot((0, *BUDGETS), (0, *found), "o-", color=colour, lw=2, ms=7, mec="white",
                      label=n)  # fmt: skip
        axis.set_xlim(0, 0.52)
        axis.set_ylim(0, 1.02)
        style(axis, f"{key}: share found", "Share of pages reviewed. Dotted: random order")
    axes[1].legend(frameon=False, fontsize=9, loc="upper left")
    _save(figure, "m3_review.png", out)

    # Unknown forms
    kinds = ("naturally absent form, by form", "form taken out", "known, poorly placed")
    figure, axes = plt.subplots(1, 3, figsize=(12, 3.3), layout="constrained", sharey=True)
    for axis, kind in zip(axes, kinds, strict=True):
        found = result["unknown forms"][kind]
        for k, (_, v) in enumerate(found.items()):
            axis.plot([v["low"], v["high"]], [k, k], color=BLUE, lw=2)
            axis.plot(v["AUROC"], k, "o", ms=8, color=BLUE, mec="white")
        axis.axvline(0.5, color=MUTED, lw=1, ls=":")
        axis.set_yticks(range(len(found)), list(found))
        axis.set_ylim(len(found) - 0.5, -0.5)
        axis.set_xlim(0.1, 1)
        style(axis, kind.replace(", by form", ""), "AUROC, 95% interval over forms")
    _save(figure, "m3_unknown_forms.png", out)

    # Freedom
    figure, axes = plt.subplots(1, 2, figsize=(11, 3.6), layout="constrained")
    limits = result["boundary oracle"]
    rows_ = {"M3": ("M3", None), "oracle: page": ("page", "page, structure"),
             "oracle: boundary": ("F1 both +0%", "structure both +0%"),
             "… moved up to 1%": ("F1 both +1%", "structure both +1%"),
             "… moved up to 2%": ("F1 both +2%", "structure both +2%")}  # fmt: skip
    for axis, which, key in ((axes[0], 0, F1), (axes[1], 1, STRUCTURE)):
        for move, m, colour in ((-0.19, printed, BLUE), (0.19, drawn_, ORANGE)):
            values = [
                judged[M3][m][STRUCTURE] if keys[which] is None else limits[m][str(keys[which])]
                for keys in rows_.values()
            ]
            bars = axis.barh(np.arange(5) + move, values, 0.36, color=colour, label=m)
            axis.bar_label(bars, [f"{v:.3f}" for v in values], padding=3, fontsize=8)
        axis.set_yticks(range(5), list(rows_))
        axis.invert_yaxis()
        axis.set_xlim(0, 1.13)
        style(axis, key, "Mean over pages. Oracles use the annotation")
    axes[1].legend(frameon=False, loc="upper right", fontsize=9)
    _save(figure, "m3_boundary_oracle.png", out)

    if "timing" in result:
        t = result["timing"]
        points = {
            label: (t[step]["median s"], n, colour)
            for label, step, n, colour in (
                ("M0+", "M0+", M0, ORANGE), ("M2-5", "M2-5", FIVE, GREY), ("M3", "all", M3, BLUE)
            )
        }  # fmt: skip
        figure, axes = plt.subplots(1, 2, figsize=(9, 3.4), layout="constrained")
        for axis, m in zip(axes, MATERIALS, strict=True):
            for label, (seconds, n, colour) in points.items():
                v = judged[n][m][F1]
                axis.plot(seconds, v, "o", ms=10, color=colour)
                axis.annotate(label, (seconds, v), xytext=(8, 6), textcoords="offset points")
            axis.set_xlim(0, t["all"]["median s"] * 1.3)
            axis.set_ylim(0.5, 1)
            style(axis, m, "Median seconds per page, one process")
        axes[0].set_ylabel("F1", color=MUTED)
        _save(figure, "m3_time.png", out)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.parse_args()
    result, r = build()
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    figures(result, r)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
