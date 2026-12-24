"""Sprint 1.5.15: which dates should a person check first?

results    benchmark/dates-review-v1.json
figures    docs/figures/dates_review.png
"""

import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables import date_norm
from htr_tables.experiments import date_clusters, date_layout, reading
from htr_tables.experiments import reading_study as study
from htr_tables.experiments.date_clusters import gain
from htr_tables.experiments.date_quality import looks
from htr_tables.experiments.date_results import interval, judge, judge_finnish
from htr_tables.experiments.date_study import CELLS, cells, of
from htr_tables.experiments.reading_results import auroc
from htr_tables.files import read, write_whole

OUT = Path("benchmark/dates-review-v1.json")
SHARES = (0.05, 0.1, 0.2)
SETS: dict[str, tuple[str, ...]] = {
    "confidence": ("confidence",), "+ free": ("confidence", "free"),
    "+ other": ("confidence", "other"), "+ place": ("confidence", "place"),
    "+ look": ("confidence", "look"), "all without other": ("confidence", "free", "place", "look"),
    "all": ("confidence", "free", "other", "place", "look"),
}  # fmt: skip


@dataclass(frozen=True)
class Signals:
    """Development cells first. No column but `right` knows the truth."""

    values: dict[str, np.ndarray]
    right: np.ndarray
    groups: list[str]
    pages: list[str]
    known: int  # so many are development cells


def _sure(rows: Sequence[Any]) -> np.ndarray:
    """Log of the chance of being wrong, so that .99 and .999 differ."""
    return np.array([[np.log(1.0005 - a[1]), np.log(1.0005 - a[2])] for a in rows])


def _agree(a: Sequence[Any], b: Sequence[Any], layouts: Sequence[str]) -> np.ndarray:
    def date(text: str, layout: str) -> Any:  # noqa: ANN401
        return date_norm.understood(text, layout) or text

    return np.array([[date(x[0], n) == date(y[0], n), np.log(1.0005 - y[1])]
                     for x, y, n in zip(a, b, layouts, strict=True)], float)  # fmt: skip


def _far(x: np.ndarray, known: int) -> np.ndarray:
    """Distance to development cells; a development cell is not its own neighbour."""
    from sklearn.neighbors import NearestNeighbors

    made = date_clusters.space(x, range(known))
    near = NearestNeighbors(n_neighbors=11).fit(made[:known])
    away = near.kneighbors(made)[0]
    away[:known] = np.c_[away[:known, 1:], away[:known, -1]]
    return np.asarray(away[:, :10].mean(1, keepdims=True))


@lru_cache(1)
def swedish() -> Signals:
    dev, new = of("development", date_layout.PER_VOLUME), of("evaluation")
    which, done = [*dev, *new], reading.known(dataset=CELLS)
    guided, free = (date_layout.answers("fin", w, which, done) for w in ("lower, guided", "lower"))
    other = date_layout.answers("lion", "lower, guided", which, done)
    layouts = [cells()[k].layout for k in which]
    seen = [looks()[k] for k in which]
    look = np.array([[x.contrast, x.sharpness, x.writing, x.above, x.crossed, len(x.rules)]
                     for x in seen], float)  # fmt: skip
    values = {"confidence": _sure(guided), "free": _agree(guided, free, layouts),
              "other": _agree(guided, other, layouts), "look": look,
              "place": _far(date_clusters.features("fin")[which], len(dev))}  # fmt: skip
    right = [bool(judge(cells()[k], g[0]).date) for k, g in zip(which, guided, strict=True)]
    return Signals(values, np.array(right), [cells()[k].volume for k in which],
                   [cells()[k].id for k in which], len(dev))  # fmt: skip


@lru_cache(1)
def finnish() -> Signals:
    dev = date_layout.dated("development", study.PER_PAGE)
    which, done, rows = [*dev, *date_layout.finnish_sample()], reading.known(), study.targets()
    guided, free = (date_layout.finnish_answers("fin", w, False, which, done)
                    for w in ("form", ""))  # fmt: skip
    other = date_layout.finnish_answers("lion", "", False, which, done)
    layouts = [date_layout.FINNISH] * len(which)
    table = date_clusters.embeddings(reading.IMAGES)["fin"]
    seen = np.array([table[json.dumps([rows[k].page, list(rows[k].polygon)])] for k in which])
    values = {"confidence": _sure(guided), "free": _agree(guided, free, layouts),
              "other": _agree(guided, other, layouts), "place": _far(seen, len(dev))}  # fmt: skip
    right = [bool(judge_finnish(rows[k].text, g[0]).date)
             for k, g in zip(which, guided, strict=True)]  # fmt: skip
    return Signals(values, np.array(right), [rows[k].group for k in which],
                   [str(rows[k].page) for k in which], len(dev))  # fmt: skip


def chance(s: Signals, names: Sequence[str], tried: bool = False) -> np.ndarray:
    """That the date of each evaluation cell is right, fitted on development cells.

    `tried`: of the development cells instead, each by a fit without its group.
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold, cross_val_predict
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    x = np.hstack([s.values[n] for n in names if n in s.values])
    made = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    if tried:
        old, truth, groups = x[: s.known], s.right[: s.known], s.groups[: s.known]
        return np.asarray(cross_val_predict(made, old, truth, groups=groups, cv=GroupKFold(5),
                                            method="predict_proba")[:, 1])  # fmt: skip
    made.fit(x[: s.known], s.right[: s.known])
    return np.asarray(made.predict_proba(x[s.known :])[:, 1])


def found_at(sure: np.ndarray, right: np.ndarray, share: float) -> float:
    """Share of all wrong dates among the least sure."""
    few = np.argsort(sure, kind="stable")[: round(share * len(sure))]
    return float((~right[few]).sum() / (~right).sum())


def by_page(sure: np.ndarray, right: np.ndarray, pages: Sequence[str], share: float) -> float:
    """The same when whole pages are taken, the worst first, until so many cells are reached."""
    names, at = np.unique(pages, return_inverse=True)
    risk = np.bincount(at, 1 - sure) / np.bincount(at)
    most, taken, wrong = round(share * len(sure)), 0, 0
    for p in np.argsort(-risk, kind="stable"):
        here = np.flatnonzero(at == p)
        some = here[np.argsort(sure[here], kind="stable")][: most - taken]
        taken, wrong = taken + len(some), wrong + int((~right[some]).sum())
        if taken >= most:
            break
    assert len(names) == len(risk)
    return float(wrong / (~right).sum())


def calibration(sure: np.ndarray, right: np.ndarray) -> float:
    bins = np.minimum((sure * 10).astype(int), 9)
    return float(sum(abs(sure[bins == b].mean() - right[bins == b].mean()) * (bins == b).mean()
                     for b in set(bins.tolist())))  # fmt: skip


def safe(sure: np.ndarray, right: np.ndarray, groups: Sequence[str]) -> float:
    """Largest share of the surest that is 95% right by the lower end of its interval."""
    order, best = np.argsort(-sure, kind="stable"), 0.0
    for share in np.arange(0.05, 1.01, 0.05):
        few = order[: round(share * len(sure))]
        if interval(right[few].astype(float), [groups[k] for k in few])[1] >= 0.95:
            best = float(share)
    return best


def accepted(s: Signals, names: Sequence[str], sure: np.ndarray) -> dict[str, Any]:
    """Added after the results: the limit is set where 95% of the development cells above it are
    right, and then used on the evaluation cells."""
    old, truth = chance(s, names, tried=True), s.right[: s.known]
    order = np.argsort(-old, kind="stable")
    good = np.flatnonzero(truth[order].cumsum() / np.arange(1, len(old) + 1) >= 0.95)
    limit = float(old[order[good[-1]]]) if len(good) else 1.0
    use, right = sure >= limit, s.right[s.known :]
    groups = [g for g, u in zip(s.groups[s.known :], use, strict=True) if u]
    return {"limit": limit, "share": float(use.mean()),
            "right": interval(right[use].astype(float), groups)}  # fmt: skip


def measured(s: Signals) -> dict[str, Any]:
    from sklearn.metrics import average_precision_score

    right, groups, pages = s.right[s.known :], s.groups[s.known :], s.pages[s.known :]
    sure = {n: chance(s, names) for n, names in SETS.items() if set(names) & set(s.values)}
    if "look" not in s.values:
        del sure["+ look"]
    report: dict[str, Any] = {"cells": len(right), "wrong": int((~right).sum()), "sets": {}}
    for n, v in sure.items():
        report["sets"][n] = {
            "AUROC": auroc(v, right), "gain": gain(-v, -sure["confidence"], ~right, groups),
            "average precision for wrong": float(average_precision_score(~right, 1 - v)),
            "calibration error": calibration(v, right),
            "wrong found": {f"{q:.0%}": found_at(v, right, q) for q in SHARES},
            "wrong found by page": {f"{q:.0%}": by_page(v, right, pages, q) for q in SHARES},
            "safe share": safe(v, right, groups), "accepted": accepted(s, SETS[n], v),
            "coverage": [float(right[np.argsort(-v)[: round(q * len(v))]].mean())
                         for q in np.arange(0.1, 1.01, 0.1)],
        }  # fmt: skip
    report["second reader"] = gain(-sure["all"], -sure["all without other"], ~right, groups)
    return report


def results() -> None:
    report = {"swedish": measured(swedish()), "finnish": measured(finnish())}
    write_whole(OUT, report)
    for part, r in report.items():
        print(part, r["cells"], "wrong", r["wrong"], np.round(r["second reader"], 3))
        for n, v in r["sets"].items():
            print(f"  {n:18s} {v['AUROC']:.3f} gain {np.round(v['gain'], 3)} "
                  f"AP {v['average precision for wrong']:.2f} ECE {v['calibration error']:.3f} "
                  f"found {[round(x, 2) for x in v['wrong found'].values()]} "
                  f"page {[round(x, 2) for x in v['wrong found by page'].values()]} "
                  f"safe {v['safe share']:.2f} dev limit {v['accepted']['share']:.2f} "
                  f"{np.round(v['accepted']['right'], 3)}")  # fmt: skip


def figures() -> None:
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY
    from htr_tables.experiments.partition_report import finish, plain

    report = read(OUT)
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), dpi=130)
    for a, part, kind in zip(axes, ("swedish", "finnish"), ("Swedish (DARE)", "Finnish"),
                             strict=True):  # fmt: skip
        r = report[part]
        shares = np.arange(10, 101, 10)
        for n, colour in (("confidence", GREY), ("all", BLUE)):
            y = 100 * np.array(r["sets"][n]["coverage"])
            a.plot(shares, y, "-o", color=colour, lw=2, ms=5,
                   label="confidence alone" if n == "confidence" else "all signals")  # fmt: skip
        a.axhline(95, color="#c9c9c4", lw=1, ls="--")
        a.set(xlabel="Share of dates kept without review, surest first, %", ylim=(50, 101))
        a.set_title(f"{kind}, {r['cells']} dates: right among those kept, %", loc="left",
                    fontsize=10)  # fmt: skip
        plain(a)
        a.grid(axis="y", color="#e6e6e3")
    axes[0].legend(frameon=False, fontsize=9, loc="lower left")
    finish(fig, FIGURES / "dates_review.png")


if __name__ == "__main__":
    {"results": results, "figures": figures}[sys.argv[1]]()
