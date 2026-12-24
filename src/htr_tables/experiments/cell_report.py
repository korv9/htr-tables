"""Tables, intervals and figures of Sprint 1.5.5, from the outputs of `cell_study`.

Writes `benchmark/results-1.5.5.json` and `docs/figures/cells_*.png`. Figures of tables show an
invented page. Definitions: docs/cell-evaluation.md.
"""

import argparse
import json
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from htr_tables.bootstrap import DRAWS, _times
from htr_tables.cell_metrics import LEVELS, overlaps
from htr_tables.cell_metrics import area as area_of
from htr_tables.cells import Grid, RowLine
from htr_tables.contracts import Boundary, GroundTruth, Table
from htr_tables.experiments.cell_study import (
    ASKED,
    HARMS,
    MAIN,
    RULES,
    RUNS,
    SAME,
    Outcome,
    annotated,
    outcome,
)
from htr_tables.experiments.common import at_once, load_pickle, quiet_worker
from htr_tables.experiments.model_docs import WHOLE, scores
from htr_tables.experiments.partition_report import Division, finish, plain

BLUE, ORANGE, GREY, RED = "#2a78d6", "#eb6834", "#8a8984", "#c0392b"
CHECK = "A: oracle rows + oracle columns"
E = "oracle rows + E: P4"
ORDER = (CHECK, "oracle rows + B: M0+", "oracle rows + C: M3", "oracle rows + D: M6b", E,
         *(f"P4 + {k}" for k in (*RULES, "R3")), "oracle columns + R3")  # fmt: skip
MARGINS = (0.0, 0.15, 0.3)
BUDGETS = (0.05, 0.1, 0.2)
FIGURES = Path("docs/figures")

Rate = Callable[[Outcome], float]
RATES: dict[str, tuple[Rate, Rate]] = {
    "recovered at 0.50": (lambda o: o.hits[0], lambda o: o.true),
    "recovered at 0.75": (lambda o: o.hits[1], lambda o: o.true),
    "recovered at 0.90": (lambda o: o.hits[2], lambda o: o.true),
    "correct": (lambda o: o.placed[1], lambda o: o.true),
    "correct at 0.50": (lambda o: o.placed[0], lambda o: o.true),
    "correct at 0.90": (lambda o: o.placed[2], lambda o: o.true),
    "linked": (lambda o: o.linked, lambda o: o.true),
    "right column number": (lambda o: o.column_right, lambda o: o.hits[0]),
    "right row number": (lambda o: o.row_right, lambda o: o.hits[0]),
    "person kept together": (lambda o: o.together, lambda o: o.hits[0]),
    "wrong variable": (lambda o: o.wrong_variable, lambda o: o.true),
    "wrong person": (lambda o: o.wrong_person, lambda o: o.true),
    "foreign": (lambda o: o.foreign, lambda o: o.true),
    "missing": (lambda o: o.missing, lambda o: o.true),
    "merged": (lambda o: o.merged, lambda o: o.true),
    "split": (lambda o: o.split, lambda o: o.true),
    "mean IoU": (lambda o: o.overlap, lambda o: o.true),
    "precision at 0.75": (lambda o: o.hits[1], lambda o: o.found),
    "GriTS": (lambda o: o.grits, lambda o: o.true + o.found),
    **{f"{what} F1 at {level:.2f}": (
        (lambda o, w=what, k=k: 2 * getattr(o, w)[k][0]),
        (lambda o, w=what, k=k: sum(getattr(o, w)[k][1:])))
       for what in ("rows", "columns") for k, level in enumerate(LEVELS)},
    "row precision at 0.75": (lambda o: o.rows[1][0], lambda o: o.rows[1][2]),
    "row recall at 0.75": (lambda o: o.rows[1][0], lambda o: o.rows[1][1]),
    "row number": (lambda o: o.row_index, lambda o: o.rows[1][1]),
    "column number": (lambda o: o.column_index, lambda o: o.columns[1][1]),
}  # fmt: skip
TABLE = ("recovered at 0.50", "recovered at 0.75", "recovered at 0.90", "correct", "linked")


class Cellwise:
    """Outcomes of every page, with groups and materials."""

    def __init__(self) -> None:
        self.division = Division()
        self.pages: list[dict[str, Outcome]] = load_pickle(RUNS / "scores.pkl")
        d = self.division
        self.printed, self.fold = d.printed, np.asarray(d.fold)
        self.whole = np.array([s.structure_right for s in d.scores["P4"]])
        self.usable = np.array([p[CHECK].true > 0 for p in self.pages])
        self.names, self.group = np.unique(d.group, return_inverse=True)

    def parts(self, name: str, rate: str) -> tuple[np.ndarray, np.ndarray]:
        top, low = RATES[rate]
        return tuple(np.array([f(p[name]) for p in self.pages], float)  # type: ignore[return-value]
                     for f in (top, low))  # fmt: skip

    def interval(self, value: Sequence[np.ndarray], weight: Sequence[np.ndarray]) -> list[float]:
        """Mean of ratios (one per material) with an interval over drawn source groups."""
        times = _times(len(self.names), 0, DRAWS)
        parts, points = [], []
        for v, w in zip(value, weight, strict=True):
            a, b = (np.bincount(self.group, x, len(self.names)) for x in (v, w))
            points.append(a.sum() / max(b.sum(), 1e-12))
            parts.append((times @ a) / np.maximum(times @ b, 1e-12))
        low, high = np.percentile(np.mean(parts, axis=0), [2.5, 97.5])
        return [round(float(v), 4) for v in (np.mean(points), low, high)]

    def _weighted(self, name: str, rate: str, use: np.ndarray, micro: bool) -> tuple:
        top, low = self.parts(name, rate)
        if micro:
            return top * use, low * use
        fine = use & (low > 0)
        return np.where(fine, top / np.maximum(low, 1e-12), 0), fine.astype(float)

    def mean(self, name: str, rate: str, use: np.ndarray, micro: bool = False) -> dict[str, Any]:
        kinds = {"printed": self.printed, "hand-drawn": ~self.printed}
        pairs = {k: self._weighted(name, rate, use & m, micro) for k, m in kinds.items()}
        result = {k: self.interval([v], [w]) for k, (v, w) in pairs.items()}
        result["averaged"] = self.interval(*zip(*pairs.values(), strict=True))
        return result

    def gap(self, a: str, b: str, rate: str, use: np.ndarray, micro: bool = False) -> dict:
        """Paired: the same pages count on both sides."""
        kinds = {"printed": self.printed, "hand-drawn": ~self.printed}
        times = _times(len(self.names), 0, DRAWS)
        drawn, points, result = [], [], {}
        for k, m in kinds.items():
            sides, point = [], []
            for name in (a, b):
                v, w = (np.bincount(self.group, x, len(self.names))
                        for x in self._weighted(name, rate, use & m, micro))  # fmt: skip
                sides.append((times @ v) / np.maximum(times @ w, 1e-12))
                point.append(v.sum() / max(w.sum(), 1e-12))
            drawn.append(sides[0] - sides[1])
            points.append(point[0] - point[1])
            result[k] = _three(points[-1], drawn[-1])
        result["averaged"] = _three(float(np.mean(points)), np.mean(drawn, axis=0))
        return result


def _three(point: float, drawn: np.ndarray) -> list[float]:
    return [round(float(v), 4) for v in (point, *np.percentile(drawn, [2.5, 97.5]))]


def pages(c: Cellwise) -> dict[str, Any]:
    """How many pages reach a share of right cells, and what is right where structure is not."""
    result: dict[str, Any] = {}
    for name in (CHECK, E, MAIN):
        for rate in ("correct", "linked", "recovered at 0.75"):
            top, low = c.parts(name, rate)
            share = top / np.maximum(low, 1)
            entry = {}
            for kind, m in (("printed", c.printed), ("hand-drawn", ~c.printed)):
                at = share[m & c.usable]
                entry[kind] = {**{f"at least {v}%": round(float((at >= v / 100).mean()), 4)
                                  for v in (50, 90, 95, 99)},
                               "under 10%": round(float((at < 0.1).mean()), 4)}  # fmt: skip
            result[f"{name} | {rate}"] = entry
    split: dict[str, Any] = {}
    for label, use in (("whole", c.whole), ("not whole", ~c.whole)):
        rows = use & c.usable
        split[label] = {"pages": [int((rows & c.printed).sum()), int((rows & ~c.printed).sum())]}
        for name in (E, MAIN):
            split[label][name] = {f"{r}{' micro' * m}": c.mean(name, r, rows, m)
                                  for r in ("recovered at 0.75", "correct", "linked",
                                            "wrong variable") for m in (False, True)}  # fmt: skip
    result["by column structure of P4"] = split
    return result


def harms(c: Cellwise) -> dict[str, Any]:
    """Simulated: one error in an otherwise true page. And what single real errors cost."""
    broken = load_pickle(RUNS / "harm.pkl")
    result: dict[str, Any] = {}
    for name in HARMS:
        entry: dict[str, Any] = {}
        for kind, m in (("printed", c.printed), ("hand-drawn", ~c.printed)):
            at = [i for i in np.flatnonzero(m).tolist() if name in broken[i]]
            before, after = [c.pages[i][CHECK] for i in at], [broken[i][name] for i in at]
            size = np.array([o.true for o in before], float)

            def share(get: Rate, a: Any = after, b: Any = before, n: Any = size) -> list[float]:  # noqa: ANN401
                d = np.array([get(x) - get(y) for x, y in zip(a, b, strict=True)])
                return [round(float(d.mean()), 1), round(float((d / n).mean()), 4)]

            entry[kind] = {
                "pages": len(at),
                "correct cells lost": [-v for v in share(lambda o: o.placed[1])],
                "linked cells lost": [-v for v in share(lambda o: o.linked)],
                "place lost, recovered at 0.75": [-v for v in share(lambda o: o.hits[1])],
                "wrong variable": share(lambda o: o.wrong_variable),
                "wrong person": share(lambda o: o.wrong_person),
                "pages with half the cells lost": round(float(np.mean(
                    [x.linked < 0.5 * y.linked for x, y in zip(after, before, strict=True)])), 3),
            }  # fmt: skip
        result[name] = entry
    real: dict[str, Any] = {}
    scores = c.division.scores["P4"]
    kinds = {(1, 0): "one column line missing", (0, 1): "one column line extra",
             (1, 1): "one column line displaced"}  # fmt: skip
    where: dict[str, list[int]] = {}
    for i, v in enumerate(scores):
        name = kinds.get((v.missing, v.additional), "")
        name = name if v.table_count_right else "wrong number of tables"
        for label in {name, "whole structure" if v.structure_right else ""} - {""}:
            if c.usable[i]:
                where.setdefault(label, []).append(i)
    for name, found in sorted(where.items()):
        real[name] = {"pages": len(found)}
        for r in ("linked", "wrong variable"):
            shares = [RATES[r][0](c.pages[i][E]) / c.pages[i][E].true for i in found]
            real[name][r] = round(float(np.mean(shares)), 4)
    return {"simulated": result, "observed, oracle rows": real}


# ---------------------------------------------------------------- trust


def _curve(score: np.ndarray, wrong: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Share of cells accepted and share of those that are wrong, most trusted first."""
    order = np.argsort(-score, kind="stable")
    at = np.unique(np.linspace(1, len(score), 400).astype(int))
    return at / len(score), np.cumsum(wrong[order])[at - 1] / at


def trust(c: Cellwise, stored: str = "quality.pkl") -> dict[str, Any]:
    from sklearn.metrics import average_precision_score, roc_auc_score

    q = load_pickle(RUNS / stored)
    use = q["asked"]
    page, wrong = q["page"][use], ~q["good"][use]
    result: dict[str, Any] = {"cells": int(use.sum())}
    for name, every in q["scores"].items():
        score = every[use]
        entry: dict[str, dict[str, Any]] = {}
        for kind, m in (("printed", c.printed[page]), ("hand-drawn", ~c.printed[page])):
            s, w = score[m], wrong[m]
            order = np.argsort(s, kind="stable")
            limit = [(q["thresholds"][name][k], c.fold[page[m]] == k) for k in range(5)]
            accepted = np.stack([sum((s >= t[k]) & f for t, f in limit) for k in range(len(ASKED))])
            entry[kind] = {
                "cells": len(s),
                "wrong": round(float(w.mean()), 4),
                "ROC AUC": _auc(s, w, c.group[page[m]], len(c.names)),
                "average precision for wrong": round(float(average_precision_score(w, -s)), 4),
                "wrong cells found by reviewing": {
                    f"{b:.0%}": round(float(w[order[: int(b * len(s))]].sum() / w.sum()), 4)
                    for b in BUDGETS},
                "accepted at": {
                    f"{a:.0%}": [round(float(k.mean()), 4),
                                 round(float(1 - w[k > 0].mean()), 4) if k.any() else None]
                    for a, k in zip(ASKED, accepted, strict=True)},
                "calibration error": _calibration(s, ~w),
            }  # fmt: skip
            check = roc_auc_score(w, -s)
            if abs(check - entry[kind]["ROC AUC"][0]) > 0.003:
                raise RuntimeError("the binned curve is not accurate enough")
        result[name] = entry
    # One look at a table can put many cells right: where are the wrong ones?
    score = q["scores"]["boosting"][use]
    pages_ = {}
    for kind, m in (("printed", c.printed[page]), ("hand-drawn", ~c.printed[page])):
        ids, at = np.unique(page[m], return_inverse=True)
        count = np.bincount(at)
        order = np.argsort(np.bincount(at, score[m]) / count)
        bad = np.bincount(at, wrong[m].astype(float))[order]
        pages_[kind] = {f"{b:.0%}": round(float(bad[: int(b * len(ids))].sum() / bad.sum()), 4)
                        for b in BUDGETS}  # fmt: skip
    result["wrong cells on the least trusted pages"] = pages_
    return result


def _auc(score: np.ndarray, wrong: np.ndarray, group: np.ndarray, groups: int) -> list[float]:
    """Area under the ROC curve for finding wrong cells, with an interval over groups."""
    cuts = np.unique(np.quantile(score, np.linspace(0, 1, 401)[1:-1]))
    step = np.searchsorted(cuts, score, "right")
    size = len(cuts) + 1
    bad, good = (np.bincount(group[m] * size + step[m], minlength=groups * size)
                 .reshape(groups, size).astype(float) for m in (wrong, ~wrong))  # fmt: skip

    def area(times: np.ndarray) -> np.ndarray:
        b, g = times @ bad, times @ good
        above = np.cumsum(g[:, ::-1], axis=1)[:, ::-1] - g / 2
        return (b * above).sum(1) / np.maximum(b.sum(1) * g.sum(1), 1e-12)

    return _three(float(area(np.ones((1, groups)))[0]), area(_times(groups, 0, DRAWS)[:2000]))


def _calibration(p: np.ndarray, good: np.ndarray) -> float:
    step = np.clip((p * 10).astype(int), 0, 9)
    gaps = [abs(p[step == k].mean() - good[step == k].mean()) * (step == k).mean()
            for k in range(10) if (step == k).any()]  # fmt: skip
    return round(float(sum(gaps)), 4)


# ---------------------------------------------------------------- after the fact


def _contain(job: tuple[GroundTruth, list[Grid]]) -> np.ndarray:
    """Cells in the right column and row of persons, and whether a wider crop holds them whole."""
    truth, found = job
    _, m, real, ours = outcome(truth, found)
    right = (m.iou >= SAME) & m.column & m.together & m.counted
    result = [int(m.counted.sum()), int(right.sum())]
    size = area_of(real.shape)
    for margin in MARGINS:
        low, high = (f(ours.shape[m.partner[right]], axis=1) for f in (np.min, np.max))
        extra = margin * (high[:, 1:] - low[:, 1:])
        low, high = low - extra, high + extra
        box = np.stack([low, np.stack([high[:, 0], low[:, 1]], 1), high,
                        np.stack([low[:, 0], high[:, 1]], 1)], axis=1)  # fmt: skip
        i, j, shared = overlaps(real.shape[right], box)
        own = np.zeros(int(right.sum()))
        own[i[i == j]] = shared[i == j]
        result.append(int((own >= 0.95 * size[right]).sum()))
    return np.array(result)


def after(c: Cellwise) -> dict[str, Any]:
    """Post-hoc: linked at the looser level, and what a margin around the crop would give."""
    stored = load_pickle(RUNS / "rows.pkl")
    jobs = [(t, stored[i][MAIN]) for i, t in enumerate(annotated())]
    with ProcessPoolExecutor(at_once(8), initializer=quiet_worker) as pool:
        found = np.array(list(pool.map(_contain, jobs, chunksize=8)), float)
    result = {}
    names = ["linked at 0.50", *(f"and 95% inside a crop with margin {m:.0%}" for m in MARGINS)]
    for k, name in enumerate(names, 1):
        entry, pairs = {}, []
        for kind, m in (("printed", c.printed), ("hand-drawn", ~c.printed)):
            use = m & c.usable
            pairs.append((np.where(use, found[:, k] / np.maximum(found[:, 0], 1), 0),
                          use.astype(float)))  # fmt: skip
            entry[kind] = c.interval([pairs[-1][0]], [pairs[-1][1]])
        entry["averaged"] = c.interval(*zip(*pairs, strict=True))
        result[name] = entry
    return result


def results(c: Cellwise) -> dict[str, Any]:
    late = np.isin(c.fold, (3, 4)) & c.usable
    totals = {k: int(sum(p[CHECK].true for p, m in zip(c.pages, at, strict=True) if m))
              for k, at in (("printed", c.printed), ("hand-drawn", ~c.printed))}  # fmt: skip
    pairs = {"E - D": (E, "oracle rows + D: M6b"), "E - C": (E, "oracle rows + C: M3"),
             "E - B": (E, "oracle rows + B: M0+"), "annotated - automatic rows": (E, MAIN),
             "annotated - automatic columns": ("oracle columns + R3", MAIN),
             **{f"R3 - {k}": (MAIN, f"P4 + {k}") for k in RULES}}  # fmt: skip
    return {
        "label": "exploratory; names with oracle used annotated coordinates",
        "scored cells": totals,
        "pages without scored cells": int((~c.usable).sum()),
        "macro": {n: {r: c.mean(n, r, c.usable) for r in RATES} for n in ORDER},
        "micro": {n: {r: c.mean(n, r, c.usable, True) for r in RATES} for n in ORDER},
        "folds 3 and 4": {n: {r: c.mean(n, r, late) for r in TABLE} for n in (E, MAIN)},
        "differences": {k: {f"{r}{' micro' * m}{note}": c.gap(a, b, r, use, m)
                            for r in ("correct", "linked", "recovered at 0.75")
                            for m in (False, True)
                            for note, use in (("", c.usable), (", folds 3 and 4", late))}
                        for k, (a, b) in pairs.items()},
        "pages": pages(c),
        "errors": harms(c),
        "trust": trust(c),
        "post-hoc": after(c),
        "post-hoc trust, target linked at 0.50": trust(c, "quality-loose.pkl"),
        "rows": json.loads((RUNS / "row-selection.json").read_text("utf-8")),
        "without annotations": json.loads((RUNS / "isolated.json").read_text("utf-8")),
    }  # fmt: skip


# ---------------------------------------------------------------- figures


def draw_methods(d: dict[str, Any], path: Path) -> None:
    """Whole pages against right cells, along the methods. Rows are annotated throughout."""
    names = {"M0+": "oracle rows + B: M0+", "M3": "oracle rows + C: M3",
             "M6b": "oracle rows + D: M6b", "M6b-P4": E}  # fmt: skip
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    known = scores()
    for ax, kind in zip(axes, ("printed", "hand-drawn"), strict=True):
        cells = [100 * d["macro"][n]["correct"][kind][0] for n in names.values()]
        whole = [100 * known[n][kind][WHOLE] for n in names]
        for y, colour, label in ((cells, BLUE, "correct cells"), (whole, ORANGE, "whole pages")):
            ax.plot(range(4), y, color=colour, lw=2, marker="o", ms=6, label=label)
            for x, v in enumerate(y):
                ax.annotate(f"{v:.0f}", (x, v), (0, 7), textcoords="offset points", ha="center")
        ax.set_xticks(range(4), list(names))
        ax.set_title(kind)
        ax.set_ylim(0, 105)
        plain(ax)
    axes[0].set_ylabel("%, mean over pages")
    axes[0].legend(frameon=False, loc="upper left")
    finish(figure, path)


def draw_overlap(c: Cellwise, path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.2), sharey=True)
    x = np.arange(20) / 20 + 0.025
    for ax, kind, m in zip(axes, ("printed", "hand-drawn"), (c.printed, ~c.printed), strict=True):
        for name, colour, label in ((E, BLUE, "annotated rows (oracle)"),
                                    (MAIN, ORANGE, "automatic rows")):  # fmt: skip
            h = np.sum([p[name].histogram for p, k in zip(c.pages, m, strict=True) if k], axis=0)
            ax.step(x, 100 * h / h.sum(), where="mid", color=colour, lw=2, label=label)
        for level in LEVELS:
            ax.axvline(level, color=GREY, lw=0.8, ls=":")
        ax.set_title(kind)
        ax.set_xlabel("overlap (IoU) with the annotated cell")
        plain(ax)
    axes[0].set_ylabel("% of annotated cells")
    axes[0].legend(frameon=False, loc="upper left")
    finish(figure, path)


def draw_harm(d: dict[str, Any], path: Path) -> None:
    found = d["errors"]["simulated"]
    names = sorted(HARMS, key=lambda n: found[n]["printed"]["linked cells lost"][1])
    figure, axes = plt.subplots(1, 2, figsize=(9.5, 3.8), sharey=True, sharex=True)
    for ax, kind in zip(axes, ("printed", "hand-drawn"), strict=True):
        for y, name in enumerate(names):
            lost = 100 * found[name][kind]["linked cells lost"][1]
            silent = 100 * min(found[name][kind]["wrong variable"][1]
                               + found[name][kind]["wrong person"][1], lost / 100)  # fmt: skip
            ax.barh(y, silent, color=RED, height=0.6, label="filed in the wrong place" * (y == 0))
            ax.barh(y, lost - silent, left=silent + 0.3, color=GREY, height=0.6,
                    label="crop spoilt or cell gone" * (y == 0))  # fmt: skip
            ax.annotate(f"{lost:.0f}", (lost + 1, y), va="center")
        ax.set_yticks(range(len(names)), names)
        ax.set_title(f"{kind}, simulated")
        ax.set_xlim(0, 80)
        ax.set_xlabel("% of the cells of the page lost")
        plain(ax)
    axes[0].legend(frameon=False, loc="lower right")
    finish(figure, path)


def draw_trust(c: Cellwise, path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    targets = (("quality.pkl", BLUE, "overlap 0.75, the frozen target"),
               ("quality-loose.pkl", ORANGE, "overlap 0.50, after the fact"))  # fmt: skip
    for stored, colour, label in targets:
        q = load_pickle(RUNS / stored)
        use = q["asked"]
        page, wrong = q["page"][use], ~q["good"][use]
        for ax, m in zip(axes, (c.printed, ~c.printed), strict=True):
            at = m[page]
            x, y = _curve(q["scores"]["boosting"][use][at], wrong[at])
            ax.plot(100 * x, 100 * y, color=colour, lw=2, label=label)
            ax.axhline(100 * wrong[at].mean(), color=colour, lw=0.8, ls=":")
    for ax, kind in zip(axes, ("printed", "hand-drawn"), strict=True):
        ax.set_title(kind)
        ax.set_xlabel("% of cells accepted without review, surest first")
        ax.set_ylim(0, 70)
        plain(ax)
    axes[0].set_ylabel("% of accepted cells that are wrong")
    axes[0].legend(frameon=False, loc="lower right", fontsize=9)
    finish(figure, path)


NAMES = ("Anna", "Karin", "Olof", "Brita", "Erik", "Maja")
VALUES = ("1861", "piga", "Nora", "1")
HEADS = ("name", "born", "work", "to", "no.")


@lru_cache(maxsize=1)
def invented() -> tuple[np.ndarray, GroundTruth]:
    """A page with two tables and six persons, none of whom exists."""
    image = np.full((420, 1000, 3), 246, np.uint8)
    tables = []
    y = [90.0 + 46 * r for r in range(7)]
    for left in (40.0, 540.0):
        x = [left + v for v in (0, 130, 215, 310, 375, 420)]
        for v in x:
            cv2.line(image, (int(v), 90), (int(v), int(y[-1])), (110, 110, 110), 1)
        for v in y:
            cv2.line(image, (int(x[0]), int(v)), (int(x[-1]), int(v)), (150, 150, 150), 1)
        for c, head in enumerate(HEADS):
            cv2.putText(image, head, (int(x[c]) + 6, 78), 2, 0.45, (90, 90, 90), 1, cv2.LINE_AA)
        for r in range(6):
            who = NAMES[r] if left < 500 else NAMES[(r + 2) % 6]
            words = (who, str(1850 + 3 * r + int(left > 500)), ("piga", "torpare")[r % 2],
                     ("Nora", "By")[r % 2], str(r + 1))  # fmt: skip
            for c, word in enumerate(words):
                cv2.putText(image, word, (int(x[c]) + 6, int(y[r]) + 32), 6, 0.55, (60, 30, 20), 1,
                            cv2.LINE_AA)  # fmt: skip
        sides = [Boundary((v, y[0]), (v, y[-1])) for v in x]
        a, b = sides[0], sides[-1]
        tables.append(Table((a.top, b.top, b.bottom, a.bottom), tuple(sides[1:-1])))
    return image, GroundTruth("invented", 1000, 420, tuple(tables))


def _with_cells(truth: GroundTruth) -> GroundTruth:
    from htr_tables.page2013 import Cell

    y = [90.0 + 46 * r for r in range(7)]
    full = []
    for t in truth.tables:
        x = [b.top[0] for b in t.boundaries]
        cells = tuple(
            Cell(r, c, [(x[c], y[r]), (x[c], y[r + 1]), (x[c + 1], y[r + 1]), (x[c + 1], y[r])])
            for r in range(6)
            for c in range(5)
        )
        full.append(Table(t.outline, t.internal, cells))
    return GroundTruth(truth.page_id, truth.width, truth.height, tuple(full))


def _less(table: Table, drop: int) -> Table:
    return Table(table.outline, tuple(b for k, b in enumerate(table.internal) if k != drop))


def draw_steps(path: Path) -> None:
    image, truth = invented()
    truth = _with_cells(truth)
    y = [90.0 + 46 * r for r in range(7)]
    lines = tuple(RowLine((30.0, v + 2), (980.0, v + 2)) for v in y)
    good = [Grid(t, lines) for t in truth.tables]
    bad = [good[0], Grid(_less(truth.tables[1], 2), lines)]
    figure, axes = plt.subplots(2, 3, figsize=(13, 4.6))
    titles = ("1  The page", "2  Columns found", "3  Rows found", "4  Cells to cut out",
              "5  All columns found: every cell right",
              "6  One line missed: 42 of 60 cells still right")  # fmt: skip
    for k, (ax, title) in enumerate(zip(axes.flat, titles, strict=True)):
        ax.imshow(image)
        ax.set_title(title, fontsize=10, loc="left")
        ax.axis("off")
        grids = bad if k == 5 else good
        for g in grids:
            if k in (1, 3):
                for b in g.table.boundaries:
                    ax.plot(*zip(b.top, b.bottom, strict=True), color=BLUE, lw=2)
            if k in (2, 3):
                left, right = g.table.outline[0][0], g.table.outline[1][0]
                for v in g.lines:
                    ax.plot([left, right], [v.at(left), v.at(right)], color=ORANGE, lw=2)
        if k in (4, 5):
            _, m, real, _ = outcome(truth, grids)
            fine = (m.iou >= 0.75) & m.column & m.together
            if k == 5 and int(fine.sum()) != 42:
                raise RuntimeError(f"the title is wrong: {int(fine.sum())} cells are right")
            for shape, ok in zip(real.shape, fine, strict=True):
                ax.fill(*shape.T, color=BLUE if ok else RED, alpha=0.35, lw=0)
                if not ok:
                    ax.plot(*shape.mean(0), marker="x", color=RED, ms=5)
    finish(figure, path)


def draw_cascade(path: Path) -> None:
    """What one missing column line does to a record when every word is read correctly."""
    rows = (("name", "Anna", "Anna"), ("born", "1850", "1850  piga"), ("work", "piga", "Nora"),
            ("to", "Nora", "1"), ("no.", "1", "—"))  # fmt: skip
    persons = (("Anna", "1850", "1850"), ("Karin", "1853", "1853"),
               ("Olof", "1856", "1859, Brita's"), ("Brita", "1859", "1862, Erik's"))  # fmt: skip
    figure, axes = plt.subplots(1, 2, figsize=(11, 2.8))
    for ax, title, heads, body in (
        (axes[0], "One column line missed: values change variable",
         ("variable", "in the register", "what is stored"), rows),
        (axes[1], "Two tables read as one, rows not level: values change person",
         ("person", "born, in the register", "what is stored"), persons),
    ):  # fmt: skip
        ax.axis("off")
        ax.set_title(title, loc="left", fontsize=10)
        table = ax.table([list(r) for r in body], colLabels=heads, loc="center", cellLoc="left")
        table.auto_set_font_size(False)
        table.set_fontsize(10)
        table.scale(1, 1.6)
        for (r, k), cell in table.get_celld().items():
            cell.set_edgecolor("#d9d8d4")
            if r and k == 2 and body[r - 1][1] != body[r - 1][2]:
                cell.set_text_props(color=RED, weight="bold")
    figure.text(0.01, 0.01, "Invented persons. Every word is read correctly in both.", fontsize=9)
    finish(figure, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--figures", action="store_true", help="draw from the stored results")
    c, target = Cellwise(), Path("benchmark/results-1.5.5.json")
    if not parser.parse_args().figures:
        text = json.dumps(results(c), indent=1, ensure_ascii=False)
        target.write_text(text + "\n", encoding="utf-8", newline="\n")
    d = json.loads(target.read_text("utf-8"))
    draw_methods(d, FIGURES / "cells_methods.png")
    draw_overlap(c, FIGURES / "cells_overlap.png")
    draw_harm(d, FIGURES / "cells_errors.png")
    draw_trust(c, FIGURES / "cells_trust.png")
    draw_steps(FIGURES / "cells_steps_invented.png")
    draw_cascade(FIGURES / "cells_wrong_place_invented.png")


if __name__ == "__main__":
    main()
