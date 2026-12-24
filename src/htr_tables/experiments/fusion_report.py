"""Numbers and aggregate figures of Sprint 1.5.1 from the stored runs. Contains no page images.

Annotations and forms are used here to judge, never to choose.
"""

import json
from itertools import pairwise
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from htr_tables.baselines import Diagnosis, Line
from htr_tables.benchmark import read_manifest, truths
from htr_tables.contracts import Boundary, Table, read_predictions
from htr_tables.dataset import ROOT
from htr_tables.experiments.baseline_report import AQUA, BLUE, FIGURES, MATERIALS, ORANGE, rounded
from htr_tables.experiments.common import load_pickle
from htr_tables.experiments.consensus_report import F1, FIVE, M0, MEASURES, ONE, STRUCTURE, _save
from htr_tables.experiments.fusion_study import FAMILIES, RUNS, ablations, configurations
from htr_tables.experiments.quality import MUTED, style
from htr_tables.experiments.routing_report import GREY, M3, Routing
from htr_tables.experiments.routing_study import RUNS as M3RUNS
from htr_tables.fusion import build, fuse, worth
from htr_tables.layouts import Layout
from htr_tables.metrics import score_page
from htr_tables.rulings import BANDS, WIDTH
from htr_tables.splits import FOLDS

OUT = Path("benchmark/results-1.5.1.json")
M4C, SECOND = "M4c", "M4c by structure"
LABELS = {M0: "M0+", ONE: "M1", FIVE: "M2-5", M3: "M3", "M4a": "M4a", "M4b": "M4b", M4C: "M4c"}
PRINTED, DRAWN = MATERIALS
PLACES = ("all", PRINTED, DRAWN, "printed, known", "printed, rare", "printed, absent")


class Fusion(Routing):
    def __init__(self) -> None:
        super().__init__()
        grid = load_pickle(RUNS / "grid.pkl")["rows"]
        self.fused = [grid[i][int(f)] for i, f in enumerate(self.fold)]
        self.selection = json.loads((RUNS / "selection.json").read_text(encoding="utf-8"))
        for name in (*configurations(), *ablations()):
            self.scores[name] = [p["scores"][name] for p in self.fused]
        for measure, end in (("f1", ""), ("right", " by structure")):
            for f in (*FAMILIES, "M4"):
                self.scores[f + end] = [
                    p["scores"][self.selection[str(int(k))][measure][f]]
                    for p, k in zip(self.fused, self.fold, strict=True)
                ]


def judgement(r: Fusion) -> dict:
    late = {m: r.where[m][r.fold[r.where[m]] >= 3] for m in PLACES}
    pairs = {
        "M4c minus M2-5": (M4C, FIVE), "M4c minus M3": (M4C, M3), "M4c minus M0+": (M4C, M0),
        "M4c minus M1": (M4C, ONE), "M4c minus M4b": (M4C, "M4b"), "M4b minus M3": ("M4b", M3),
        "M4b minus M2-5": ("M4b", FIVE), "M4b minus M4a": ("M4b", "M4a"),
        "M4a minus M3": ("M4a", M3),
        "by structure: M4c minus M2-5": (SECOND, FIVE), "by structure: M4c minus M3": (SECOND, M3),
        "by structure: M4c minus M4b": (SECOND, "M4b by structure"),
    }  # fmt: skip
    values = (F1, "boundary F1 @1%", "boundary F1 @3%", STRUCTURE, "column counts right",
              "missing boundaries", "additional boundaries")  # fmt: skip
    result: dict[str, Any] = {
        k: {m: {v: r.against(a, b, r.where[m], v) for v in values} for m in PLACES}
        for k, (a, b) in pairs.items()
    }
    for by in result.values():
        for m in PLACES:
            for v in ("missing boundaries", "additional boundaries"):
                del by[m][v]["verdict"]  # its words are for measures where more is better
    result["folds 3 and 4"] = {
        k: {m: {v: r.against(*pairs[k], late[m], v) for v in (F1, STRUCTURE)}
            for m in (PRINTED, DRAWN)}
        for k in ("M4c minus M2-5", "M4c minus M3", "by structure: M4c minus M2-5")
    }  # fmt: skip
    result["M4c minus M2-5, printed structure by fold"] = [
        round(float((r.values(M4C, MEASURES[STRUCTURE]) - r.values(FIVE, MEASURES[STRUCTURE]))
                    [r.where[PRINTED][r.fold[r.where[PRINTED]] == f]].mean()), 4)
        for f in range(FOLDS)
    ]  # fmt: skip
    return result


def changes(r: Fusion, new: str, old: str) -> dict:
    """Pages corrected and broken, and single line errors removed and added."""
    a, b = (r.values(n, MEASURES[STRUCTURE]) > 0 for n in (new, old))
    result = {}
    for m in PLACES:
        rows = r.where[m]
        errors = {
            n: np.array([r.scores[n][i].missing + r.scores[n][i].additional for i in rows])
            for n in (new, old)
        }
        change = errors[new] - errors[old]
        result[m] = {
            "pages": len(rows),
            "corrected": int((a & ~b)[rows].sum()),
            "broken": int((b & ~a)[rows].sum()),
            "line errors before": int(errors[old].sum()),
            "line errors after": int(errors[new].sum()),
            "removed, on pages that improve": int(-change[change < 0].sum()),
            "introduced, on pages that worsen": int(change[change > 0].sum()),
            "pages that improve": int((change < 0).sum()),
            "pages that worsen": int((change > 0).sum()),
        }
    return result


def development(r: Fusion) -> dict:
    records = [x for x in read_manifest() if x.split == "dev"]
    real = truths(ROOT, records)
    found = {
        "M3": read_predictions(M3RUNS / "M3-dev.jsonl"),
        "M4c": read_predictions(RUNS / "M4c-dev.jsonl"),
    }
    result: dict[str, Any] = {}
    for name, answers in found.items():
        by = {p.page_id: p for p in answers[0]}
        scores = [score_page(t, by.get(t.page_id)) for t in real]
        result[name] = {
            m: rounded({k: float(np.mean([v(s) for s, x in zip(scores, records, strict=True)
                                         if m in ("all", x.material)]))
                        for k, v in MEASURES.items()})
            for m in ("all", *MATERIALS)
        }  # fmt: skip
    return result


def numbers(r: Fusion) -> dict:
    names = [*LABELS, "M4", *(f"{f} by structure" for f in (*FAMILIES, "M4"))]
    return {
        "selected": {
            h: {m: {k: v for k, v in e[m].items() if k != "inner"} for m in e}
            for h, e in r.selection.items()
        },
        "means": {
            LABELS.get(n, n): {m: r.means(n, r.where[m].tolist()) for m in PLACES} for n in names
        },
        "pages": {m: len(r.where[m]) for m in PLACES},
        "differences": judgement(r),
        "M4c against M3": changes(r, M4C, M3),
        "M4c against M2-5": changes(r, M4C, FIVE),
        "M4b against M3": changes(r, "M4b", M3),
        "ablations": {
            n: {m: {k: r.means(n, r.where[m].tolist())[k] for k in (F1, STRUCTURE)}
                | ({} if n == "fixed setting" else
                   {f"minus fixed, {k}": r.against(n, "fixed setting", r.where[m], k)
                    for k in (F1, STRUCTURE)})
                for m in (PRINTED, DRAWN)}
            for n in ablations()
        },
        "every listed setting": {
            n: {m: {k: r.means(n, r.where[m].tolist())[k] for k in (F1, STRUCTURE)}
                for m in (PRINTED, DRAWN)}
            for n in configurations()
        },
    }  # fmt: skip


def draw_results(data: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained", sharey=True)
    names = list(LABELS.values())
    for ax, (value, title) in zip(
        axes, ((F1, "Boundary F1 at 2%"), (STRUCTURE, "Whole structure right")), strict=True
    ):
        for m, colour, shift in ((PRINTED, BLUE, -0.19), (DRAWN, ORANGE, 0.19)):
            y = np.arange(len(names)) + shift
            v = [100 * data["means"][n][m][value] for n in names]
            ax.barh(y, v, 0.34, color=colour, label=m)
            for a, b in zip(y, v, strict=True):
                ax.text(b + 1, a, f"{b:.1f}", va="center", fontsize=8, color=MUTED)
        ax.set_xlim(0, 108)
        style(ax, title, "percent, mean per page")
    axes[0].set_yticks(range(len(names)), names)
    axes[0].invert_yaxis()
    fig.legend(
        *axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2, frameon=False
    )
    _save(fig, "m4_results.png", FIGURES)


def draw_pages(data: dict) -> None:
    """Pages corrected and broken, by group."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), layout="constrained", sharey=True)
    for ax, old in zip(axes, ("M3", "M2-5"), strict=True):
        rows = data[f"M4c against {old}"]
        for y, m in enumerate(PLACES[1:]):
            good, bad = (100 * rows[m][k] / rows[m]["pages"] for k in ("corrected", "broken"))
            ax.barh(y, good, 0.55, color=AQUA, label="corrected" if y == 0 else None)
            ax.barh(y, -bad, 0.55, color=GREY, label="broken" if y == 0 else None)
            ax.text(good + 0.4, y, str(rows[m]["corrected"]), va="center", fontsize=8, color=MUTED)
            ax.text(-bad - 0.4, y, str(rows[m]["broken"]), va="center", ha="right", fontsize=8,
                    color=MUTED)  # fmt: skip
        ax.axvline(0, color=MUTED, lw=0.8)
        ax.margins(x=0.15)
        style(ax, f"M4c compared with {old}", "percent of pages; numbers are pages")
    axes[0].set_yticks(range(len(PLACES) - 1), PLACES[1:])
    axes[0].invert_yaxis()
    fig.legend(
        *axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2, frameon=False
    )
    _save(fig, "m4_pages.png", FIGURES)


def draw_ceiling(data: dict) -> None:
    """What M4c reaches, and what choosing the true candidates would reach. ORACLE."""
    fig, axis = plt.subplots(figsize=(9, 4), layout="constrained")
    for y, m in enumerate(PLACES[1:]):
        found = data["oracle"][m]["5 ceiling"]
        now = 100 * data["means"]["M4c"][m][STRUCTURE]
        marks = (now, 100 * found["ceiling, drawn"][0], 100 * found["ceiling, all candidates"][0])
        axis.plot([min(marks), max(marks)], [y, y], color="#cccccc", lw=2, zorder=1)
        for v, colour, name, up in zip(
            marks, (BLUE, ORANGE, AQUA),
            ("M4c", "oracle: true lines of M0+ and M2-5", "oracle: true lines of all candidates"),
            (-0.3, 0.42, -0.3), strict=True,
        ):  # fmt: skip
            axis.scatter(v, y, s=70, color=colour, zorder=2, label=name if y == 0 else None,
                         edgecolor="white", lw=1.5)  # fmt: skip
            axis.text(v, y + up, f"{v:.0f}", ha="center", fontsize=8, color=MUTED)
    style(axis, "Whole structure right: reached, and possible with perfect choices",
          "percent of pages")  # fmt: skip
    axis.set_yticks(range(len(PLACES) - 1), PLACES[1:])
    axis.set_xlim(0, 100)
    axis.set_ylim(len(PLACES) - 1.4, -0.6)
    handles, names = axis.get_legend_handles_labels()
    fig.legend(handles, names, loc="outside lower center", ncols=3, frameon=False)
    _save(fig, "m4_ceiling.png", FIGURES)


def draw_steps() -> None:
    """An invented page through the real code: evidence, columns and the chosen path."""
    top, bottom = 80.0, 720.0

    def table(*x: float) -> Table:
        a, *inner, b = (v * 1200 for v in x)
        return Table(((a, top), (b, top), (b, bottom), (a, bottom)),
                     tuple(Boundary((v, top), (v, bottom)) for v in inner))  # fmt: skip

    ruled = {0.08: 1.0, 0.2: 0.9, 0.36: 0.25, 0.52: 1.0, 0.61: 0.55, 0.74: 0.9, 0.92: 1.0}
    image = np.zeros((BANDS, WIDTH))
    for v, share in ruled.items():
        image[: round(BANDS * (0.1 + 0.8 * share)), round(v * WIDTH)] = 1
    lines = [Line(v * WIDTH, 0.0, s, 0.0, 0.0, True, "") for v, s in ruled.items() if s >= 0.4]
    layout = Layout("invented", (1200, 800), np.array([]), np.array([]), 0.1, 0.9, (0.0, 0.0))
    plain = [table(0.08, 0.2, 0.52, 0.61, 0.74, 0.92)]
    placed = [[table(*(v + d for v in (0.08, 0.2, 0.36, 0.52, 0.74, 0.92)))]
              for d in (0.002, -0.003, 0.001, 0.004)]  # fmt: skip
    placed.append([table(0.08, 0.2, 0.45, 0.61, 0.92)])
    graph = build(layout, Diagnosis(lines=lines), plain, placed, 0.8, image, {"M3": plain}, 0.006)
    params = ablations()["fixed setting"]
    path, _ = fuse(graph, params)
    if not path:
        raise ValueError("the invented page needs an answer")
    value, column, _ = worth(graph, params)
    fig, axes = plt.subplots(4, 1, figsize=(9, 5.6), layout="constrained", sharex=True)
    rows: list[tuple[str, list[tuple[float, float, str]]]] = [
        ("Ruling seen\n(height covered)", [(v, s, GREY) for v, s in ruled.items()]),
        ("Five references\n(share with a line)",
         [(x, v, ORANGE) for x, v in zip(graph.x, graph.roles[1:].sum(2).mean(0), strict=True)]),
        ("Worth of each line", [(x, v, BLUE if v > 0 else GREY)
                                for x, v in zip(graph.x, value[:, 1], strict=True)]),
        ("Chosen path", [(graph.x[i], 1.0, BLUE) for i in path[0]]),
    ]  # fmt: skip
    for axis, (name, bars) in zip(axes, rows, strict=True):
        axis.vlines(
            [b[0] for b in bars], 0, [b[1] for b in bars], colors=[b[2] for b in bars], lw=4
        )
        axis.axhline(0, color="#cccccc", lw=1)
        axis.set_ylabel(name, rotation=0, ha="right", va="center", color=MUTED)
        axis.set_yticks([])
        style(axis, "", "")
    for a, b in pairwise(path[0]):
        axes[3].annotate(f"{column[a, b]:.1f}", ((graph.x[a] + graph.x[b]) / 2, 0.45), ha="center",
                         color=MUTED, fontsize=9)  # fmt: skip
    axes[0].set_title("Simulated example, not a real page", loc="left", fontsize=11)
    axes[3].set_xlabel("position across the page; numbers: worth of the column", color=MUTED)
    axes[3].set_xlim(0, 1)
    _save(fig, "m4_steps_synthetic.png", FIGURES)


def main() -> None:
    r = Fusion()
    data = numbers(r)
    if (RUNS / "M4c-dev.jsonl").exists():
        data["development, scored once"] = development(r)
    for name in ("timing", "oracle"):
        if (RUNS / f"{name}.json").exists():
            data[name] = json.loads((RUNS / f"{name}.json").read_text(encoding="utf-8"))
    OUT.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    FIGURES.mkdir(parents=True, exist_ok=True)
    draw_results(data)
    draw_pages(data)
    draw_ceiling(data)
    draw_steps()


if __name__ == "__main__":
    main()
