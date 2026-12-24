"""Numbers and figures of Sprint 1.5.2 from the stored runs. Contains no page images.

Annotations and forms are used here to judge, never to choose.
"""

import json
from collections import Counter
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from htr_tables.bootstrap import compare
from htr_tables.contracts import GroundTruth, Table
from htr_tables.experiments import cloud_cost, jobs, worker
from htr_tables.experiments.baseline_report import (
    AQUA,
    BLUE,
    FIGURES,
    MATERIALS,
    ORANGE,
    auroc,
    rounded,
)
from htr_tables.experiments.common import load_pickle
from htr_tables.experiments.consensus_report import F1, FIVE, M0, MEASURES, ONE, STRUCTURE, _save
from htr_tables.experiments.fusion_report import M4C, PLACES, Fusion
from htr_tables.experiments.fusion_study import RUNS as M4RUNS
from htr_tables.experiments.learned_study import RUNS
from htr_tables.experiments.learned_study import configurations as m5_settings
from htr_tables.experiments.neural import HELD
from htr_tables.experiments.neural_study import NETWORKS, list_rows, read_heats
from htr_tables.experiments.quality import MUTED, style
from htr_tables.experiments.retrieval_study import world
from htr_tables.experiments.routing_report import GREY, M3
from htr_tables.experiments.routing_study import voted
from htr_tables.files import read
from htr_tables.fusion import support_at
from htr_tables.geometry import from_quad
from htr_tables.metrics import PRIMARY, positions
from htr_tables.separators import LINE, bands_of

OUT = Path("benchmark/results-1.5.2.json")
PRINTED, DRAWN = MATERIALS
OLD = {M0: "M0+", ONE: "M1", FIVE: "M2-5", M3: "M3", M4C: "M4c", "M5": "M5"}
NEW = ("M6a", "M6b", "M6a+R", "M6b+R")
CLEAR = 0.4  # support that makes a ruling a candidate in M0+ and M4


def disputed(rows: Sequence[int], fold: Sequence[int], learned: Any, picks: dict) -> dict:  # noqa: ANN401
    """Candidates that exactly one of M0+ and M2-5 has. Who is right about them?"""
    oracle: Any = load_pickle(M4RUNS / "oracle.pkl")
    own, label, model, group = [], [], [], []
    m3: list[np.ndarray] = []
    graphs: Any = load_pickle(RUNS / "graphs.pkl")
    records = world().records
    for i in rows:
        d, f = oracle[i], int(fold[i])
        use = (d["own"] != d["five"]) & d["inside"]
        graph = graphs[i][f]["graph"]
        kept = np.isin(np.arange(len(use)), [k for t in graph.answers["M3"] for k in t])
        own.append(d["own"][use])
        label.append(d["label"][use])
        model.append(learned[i][f, picks[f]][use])
        m3.append(kept[use])
        group += [records[i].group_id] * int(use.sum())
    a, y, v, k = (np.concatenate(z) for z in (own, label, model, m3))
    result: dict[str, Any] = {"candidates": len(y), "true": round(float(y.mean()), 4)}
    ways = {"M0+ is right": a, "M2-5 is right": ~a, "M3": k, "M5": v >= 0.5}
    for name, says in ways.items():
        result[f"correct, {name}"] = round(float((says == y).mean()), 4)
    result["AUROC, M5"] = round(auroc(v, y), 3)
    for other in ("M3", "M0+ is right", "M2-5 is right"):
        c = compare((ways["M5"] == y).astype(float).tolist(),
                    (ways[other] == y).astype(float).tolist(), group)  # fmt: skip
        result[f"M5 minus {other}"] = rounded(
            {"difference": c.difference, "low": c.low, "high": c.high}
        )
    return result


def found_by(truth: GroundTruth, tables: Sequence[Table]) -> np.ndarray:
    """For each true line: is any line of the answer within 2% of the width of its table?"""
    result = []
    for table in truth.tables:
        frame = from_quad(table.outline, uses_reference=True)
        there = positions([b for t in tables for b in t.boundaries], frame)
        result += [
            any(max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= PRIMARY for b in there)
            for a in positions(table.boundaries, frame)
        ]
    return np.array(result, bool)


class Pilot:
    """The outer fold of the pilot, with every method on the same pages."""

    def __init__(self, experiment: str) -> None:
        self.r = Fusion()
        r = self.r
        self.folder = worker.HERE / experiment
        self.selection = json.loads((RUNS / "m5-selection.json").read_text(encoding="utf-8"))
        grid: Any = load_pickle(RUNS / "grid.pkl")
        kinds = {"M5": ("f1", "M5"), "M5 logistic": ("f1", "logistic"),
                 "M5 boosting": ("f1", "boosting"), "M5 by structure": ("right", "M5")}  # fmt: skip
        for name, (measure, kind) in kinds.items():
            r.scores[name] = [
                p[int(f)]["scores"][self.selection[str(int(f))][measure][kind]]
                for p, f in zip(grid, r.fold, strict=True)
            ]
        stored: Any = load_pickle(RUNS / "pilot.pkl")
        self.pages: dict[int, Any] = {p["page"]: p for p in stored}
        self.chosen = json.loads((RUNS / "pilot-selection.json").read_text(encoding="utf-8"))
        self.rows = [i for i, r_ in enumerate(r.records) if r_.fold == HELD]
        self.where = {p: np.array([i for i in r.where[p] if r.fold[i] == HELD]) for p in PLACES}

    def answer(self, name: str, i: int) -> Any:  # noqa: ANN401
        setting = self.chosen["chosen"][name]["setting"]
        return self.pages[i][name[:3]]["predictions"][setting]

    def score(self, name: str, i: int) -> Any:  # noqa: ANN401
        if name not in NEW:
            return self.r.scores[name][i]
        return self.pages[i][name[:3]]["scores"][self.chosen["chosen"][name]["setting"]]

    def values(self, name: str, value: str, rows: np.ndarray) -> np.ndarray:
        return np.array([MEASURES[value](self.score(name, i)) for i in rows], float)

    def against(self, a: str, b: str, rows: np.ndarray, value: str) -> dict:
        groups = [self.r.records[i].group_id for i in rows]
        x, y = (self.values(n, value, rows).tolist() for n in (a, b))
        c = compare(x, y, groups)
        return rounded({"difference": c.difference, "low": c.low, "high": c.high,
                        "groups": c.groups})  # fmt: skip

    def balanced(self, a: str, b: str, value: str = F1) -> dict:
        """Mean of the printed and the hand-drawn difference, as used for the decision."""
        rows = np.concatenate([self.where[m] for m in MATERIALS])
        weight = np.concatenate(
            [np.full(len(self.where[m]), len(rows) / 2 / len(self.where[m])) for m in MATERIALS]
        )
        groups = [self.r.records[i].group_id for i in rows]
        x, y = (self.values(n, value, rows) * weight for n in (a, b))
        c = compare(x.tolist(), y.tolist(), groups)
        return rounded({"difference": c.difference, "low": c.low, "high": c.high,
                        "groups": c.groups})  # fmt: skip


def changes(p: Pilot, new: str, old: str) -> dict:
    result = {}
    for m in PLACES:
        rows = p.where[m]
        a, b = (p.values(n, STRUCTURE, rows) > 0 for n in (new, old))
        lines = {n: np.array([p.score(n, i).missing + p.score(n, i).additional for i in rows])
                 for n in (new, old)}  # fmt: skip
        change = lines[new] - lines[old]
        result[m] = {
            "pages": len(rows), "corrected": int((a & ~b).sum()), "broken": int((b & ~a).sum()),
            "line errors before": int(lines[old].sum()), "after": int(lines[new].sum()),
            "removed": int(-change[change < 0].sum()), "introduced": int(change[change > 0].sum()),
        }  # fmt: skip
    return result


def recovery(p: Pilot) -> dict:
    """True lines that neither M0+ nor M2-5 has, and what M6 does with them."""
    from htr_tables.experiments.consensus_study import sources
    from htr_tables.experiments.retrieval_study import index_for
    from htr_tables.experiments.routing_study import RUNS as M3RUNS
    from htr_tables.experiments.routing_study import settings
    from htr_tables.joint_retrieval import M1Params

    w, index, who = world(), index_for(M1Params()), sources()
    plus: Any = load_pickle(M3RUNS / "plus.pkl")["rows"]
    near: Any = load_pickle(M3RUNS / "near.pkl")["rows"]
    name = settings(w.records)["M0+"][HELD, HELD]
    oracle: Any = load_pickle(M4RUNS / "oracle.pkl")
    m4: Any = load_pickle(M4RUNS / "grid.pkl")["rows"]
    m4_setting = p.r.selection[str(HELD)]["f1"]["M4c"]
    by_page: dict[int, dict[str, np.ndarray]] = {}
    for i in p.rows:
        truth, plain = w.truths[i], plus[i][name][0]
        guess, _ = voted(w.layouts[i], near[i][HELD], index, who)
        lost = ~(found_by(truth, plain.tables) | found_by(truth, guess.tables))
        # `missed` lists the lost lines in order; None stands for no candidate at all.
        blind = np.zeros(len(lost), bool)
        notes = oracle[i]["missed"]
        if len(notes) == lost.sum():
            blind[np.flatnonzero(lost)] = [n is None for n in notes]
        fused = m4[i][HELD]["predictions"][m4_setting].tables
        by_page[i] = {"lost": lost, "blind": blind, "M4c": found_by(truth, fused),
                      **{n: found_by(truth, p.answer(n, i).tables) for n in NEW}}  # fmt: skip
    result = {}
    for m in PLACES:
        use = [by_page[i] for i in p.where[m]]
        lost, blind = (np.concatenate([u[k] for u in use]) for k in ("lost", "blind"))
        entry: dict[str, Any] = {"true lines": len(lost), "missed by M0+ and M2-5": int(lost.sum()),
                                 "of these without any candidate": int(blind.sum())}  # fmt: skip
        for n in ("M4c", *NEW):
            hit = np.concatenate([u[n] for u in use])
            entry[n] = {
                "recovered": int((hit & lost).sum()),
                "share": round(float(hit[lost].mean()), 4) if lost.any() else None,
                "recovered without candidate": int((hit & blind).sum()),
                "lost, though M0+ or M2-5 had it": int((~hit & ~lost).sum()),
                "wrong lines per page": round(
                    float(p.values(n if n != "M4c" else M4C, "additional boundaries",
                                   p.where[m]).mean()), 3),
            }  # fmt: skip
        entry["M3"] = {"wrong lines per page": round(
            float(p.values(M3, "additional boundaries", p.where[m]).mean()), 3)}  # fmt: skip
        result[m] = entry
    return result


def sight(p: Pilot) -> dict:
    """Does the map tell true lines from false ones better than the ruling under them does?"""
    w, rows = world(), list_rows()
    heats = read_heats(p.folder)
    graphs: Any = load_pickle(RUNS / "graphs.pkl")
    oracle: Any = load_pickle(M4RUNS / "oracle.pkl")
    result: dict[str, Any] = {}
    for m in (PRINTED, DRAWN):
        kept: dict[str, list[np.ndarray]] = {}
        for i in p.where[m]:
            g, d, layout = graphs[i][HELD]["graph"], oracle[i], w.layouts[i]
            if len(g.x) != len(d["label"]):
                raise ValueError("the stored graphs differ")
            use = d["inside"] & d["seen"]
            fight = d["inside"] & (d["own"] != d["five"])
            values = {"ruling": g.ruled}
            for n, h in heats.items():
                band = bands_of(h[rows[w.records[i].page_id]][LINE] / 255)
                values[n] = np.array(
                    [support_at(band, layout, x, s)[0] for x, s in zip(g.x, g.slope, strict=True)]
                )
            for k, v in (("label", d["label"]), *values.items()):
                kept.setdefault(k, []).append(v[use])
                kept.setdefault(f"{k}, disputed", []).append(v[fight])
        z = {k: np.concatenate(v) for k, v in kept.items()}
        fought = z["label, disputed"]
        result[m] = {
            "candidates with a ruling": len(z["label"]),
            "disputed": len(z["label, disputed"]),
            "disputed, true": round(float(z["label, disputed"].mean()), 4),
            **{f"AUROC, {k}": {"with a ruling": round(auroc(z[k], z["label"]), 3),
                               "disputed": round(auroc(z[f"{k}, disputed"], fought), 3)}
               for k in ("ruling", *heats)},
            **{f"disputed judged rightly by {k}": round(float(
                ((z[f"{k}, disputed"] >= 0.5) == z["label, disputed"]).mean()), 4) for k in heats},
        }  # fmt: skip
    return result


def _alone(lines: np.ndarray, others: np.ndarray, reach: float) -> np.ndarray:
    """Which lines have no partner within reach? Rows are places at the top and the bottom."""
    if not len(lines) or not len(others):
        return np.ones(len(lines), bool)
    return np.abs(lines[:, None] - others[None]).max(2).min(1) > reach


def remaining(p: Pilot, name: str) -> dict:
    """What is still wrong: kinds of pages, of missing lines and of wrong ones."""
    w, rows, twin = world(), list_rows(), "M6a" if name != "M6a" else "M6b"
    heats = read_heats(p.folder)[name[:3]]
    seen = np.load(M4RUNS / "rulings.npz")["vertical"]
    result: dict[str, Any] = {}
    for m in (PRINTED, DRAWN):
        pages, lines = Counter[str](), Counter[str]()
        for i in p.where[m]:
            s, truth, layout = p.score(name, i), w.truths[i], w.layouts[i]
            errors = s.missing + s.additional
            if s.structure_right:
                pages["right"] += 1
            elif s.tables_true != s.tables_found:
                pages["wrong number of tables"] += 1
            elif s.columns_right:
                pages["right number of columns, a line out of place"] += 1
            else:
                pages[f"wrong columns, {'one or two' if errors <= 2 else 'more'} line errors"] += 1
            band, ink = bands_of(heats[rows[w.records[i].page_id]][LINE] / 255), seen[i] / 255
            for table in truth.tables:
                frame = from_quad(table.outline, uses_reference=True)
                real = np.array(positions(table.boundaries, frame))

                def on(tables: Sequence[Table], frame: Any = frame) -> np.ndarray:  # noqa: ANN401
                    found = positions([b for t in tables for b in t.boundaries], frame)
                    return np.array(found, float).reshape(-1, 2)

                ours, other = on(p.answer(name, i).tables), on(p.answer(twin, i).tables)
                lost = _alone(real, ours, PRIMARY)
                also = _alone(real, other, PRIMARY)
                for k in np.flatnonzero(lost):
                    b = table.boundaries[k]
                    slope = (b.bottom[0] - b.top[0]) / max(1.0, b.bottom[1] - b.top[1])
                    middle = (layout.top + layout.bottom) / 2 * layout.size[1]
                    x = (b.top[0] + slope * (middle - b.top[1])) / layout.size[0]
                    mark, _ = support_at(band, layout, x, slope)
                    ruled, _ = support_at(ink, layout, x, slope)
                    lines["missing"] += 1
                    lines["missing, side of a table"] += k in (0, len(real) - 1)
                    lines["missing, map has a trace (a fifth of the height)"] += mark >= 0.2
                    lines["missing, no trace and no ruling"] += mark < 0.2 and ruled < CLEAR
                    lines[f"missing in {twin} too"] += bool(also[k])
                within = ours[(ours.mean(1) > -0.02) & (ours.mean(1) < 1.02)]
                extra = _alone(within, real, PRIMARY)
                lines["wrong"] += int(extra.sum())
                lines["wrong, 2 to 4% from a true line"] += int(
                    (extra & ~_alone(within, real, 2 * PRIMARY)).sum()
                )
                lines[f"wrong, drawn by {twin} too"] += int(
                    (extra & ~_alone(within, other, PRIMARY)).sum()
                )
        result[m] = {"pages": dict(sorted(pages.items())), "lines": dict(lines)}
    return result


def ceilings(p: Pilot) -> dict:
    """Whole pages, against the ceilings of 0015 on the same pages."""
    oracle: Any = load_pickle(M4RUNS / "oracle.pkl")
    best = p.chosen["judged"]
    result = {}
    for m in PLACES:
        rows = p.where[m]
        entry = {k: round(float(np.mean([oracle[i][k] for i in rows])), 4)
                 for k in ("ceiling", "ceiling, drawn", "ceiling, all candidates")}  # fmt: skip
        beyond = [
            i for i in rows
            if p.score(best, i).structure_right and not oracle[i]["ceiling, all candidates"]
        ]  # fmt: skip
        entry |= {best: round(float(p.values(best, STRUCTURE, rows).mean()), 4),
                  "right though beyond every ceiling": len(beyond)}  # fmt: skip
        result[m] = entry
    return result


def costs(names: Sequence[str]) -> dict:
    result = {}
    for name in names:
        folder = worker.HERE / name
        plan = jobs.load_plan(folder, to_run=False)
        hour, entry = cloud_cost.hourly(plan, cloud_cost.RATES), {}
        for f in sorted((folder / "jobs").glob("*.json")):
            job = read(f)
            v = job["value"]
            if "curve" not in v:
                continue
            c, params = v["curve"], v["params"]
            seen = v["steps per epoch"] * params["batch"]
            plain = [b["seconds"] - a["seconds"] for a, b in pairwise(c)
                     if "line F1" not in b and b["epoch"] > 1]  # fmt: skip
            second = float(np.median(plain))
            label = f"{params['encoder']}, {params['target']}" + (
                "" if params["augment"] else ", plain"
            )
            entry[label] = {
                "GPU": v["device"], "weights": v["weights"], "epochs": len(c),
                "best epoch": v["best epoch"], "best line F1, inner": round(v["best"], 4),
                "ended": v["ended"], "seconds per epoch": round(second, 1),
                "pages per second": round(seen / second, 1),
                "dollars per 1000 pages": round(hour * second / seen / 3.6, 4),
                "peak GPU memory MB": v["peak GPU memory MB"], "job s": round(job["seconds"]),
                "training s": round(v["seconds"]), "load s": v["load s"],
                "predict pages per s": round(
                    len(job["job"]["args"]["predict"]) / v["predict s"], 1
                ) if "predict s" in v else None,
            }  # fmt: skip
        measured = cloud_cost.measure(folder)
        result[name] = {"runs": entry} | {
            k: measured[k] for k in ("calculated cost $", "upper cost $", "container seconds")
        }
    return result


def curves(folder: Path) -> dict[str, list[dict]]:
    found = {}
    for f in sorted((folder / "jobs").glob("*.json")):
        v = read(f)["value"]
        q = v["params"]
        found[(q["encoder"], q["target"], q["augment"])] = v["curve"]
    return {str(k): v for k, v in found.items()} | {  # short names for the two of the pilot
        NETWORKS[k[0]]: v for k, v in found.items() if k[1] == "soft" and k[2]
    }


# --- figures -------------------------------------------------------------------------------------


def draw_results(data: dict) -> None:
    names = ["M0+", "M2-5", "M3", "M4c", "M5", *NEW]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.2), layout="constrained", sharey=True)
    for ax, (value, title) in zip(
        axes, ((F1, "Boundary F1 at 2%"), (STRUCTURE, "Whole structure right")), strict=True
    ):
        for m, colour, shift in ((PRINTED, BLUE, -0.19), (DRAWN, ORANGE, 0.19)):
            y = np.arange(len(names)) + shift
            v = [100 * data["means on fold 3"][n][m][value] for n in names]
            ax.barh(y, v, 0.34, color=colour, label=m)
            for a, b in zip(y, v, strict=True):
                ax.text(b + 1, a, f"{b:.1f}", va="center", fontsize=8, color=MUTED)
        ax.set_xlim(0, 110)
        style(ax, title, "percent, mean per page, outer fold 3")
    axes[0].set_yticks(range(len(names)), names)
    axes[0].invert_yaxis()
    fig.legend(
        *axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2, frameon=False
    )
    _save(fig, "m6_results.png", FIGURES)


def draw_curves(found: dict[str, list[dict]]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    for name, colour in (("M6a", BLUE), ("M6b", ORANGE)):
        c = found[name]
        label = {"M6a": "M6a, from scratch", "M6b": "M6b, pretrained"}[name]
        loss = [(r["epoch"], r["loss"]) for r in c]
        axes[0].plot(*zip(*loss, strict=True), color=colour, lw=2, label=label)
        check = [(r["epoch"], r["line F1"]) for r in c if "line F1" in r]
        axes[1].plot(*zip(*check, strict=True), color=colour, lw=2, marker="o", ms=5, label=label)
    style(axes[0], "Training loss", "epoch")
    style(axes[1], "Line F1 on inner validation, 1% of the page width", "epoch")
    axes[0].legend(frameon=False)
    axes[0].set_ylim(bottom=0)
    for ax in axes:
        ax.set_xticks(range(0, 21, 4))
    _save(fig, "m6_curves.png", FIGURES)


def draw_recovery(data: dict, best: str) -> None:
    """What becomes of the lines that no earlier method had."""
    fig, ax = plt.subplots(figsize=(9, 3.2), layout="constrained")
    rows = [("printed", PRINTED), ("hand-drawn", DRAWN)]
    for k, (_, m) in enumerate(rows):
        d = data["recovery"][m]
        total, got = d["missed by M0+ and M2-5"], d[best]["recovered"]
        four = d["M4c"]["recovered"]
        for shift, value, colour, name in ((-0.2, got, BLUE, best), (0.2, four, AQUA, "M4c")):
            ax.barh(k + shift, total, 0.34, color="#e6e6e6")
            ax.barh(k + shift, value, 0.34, color=colour, label=name if not k else None)
            ax.text(total + 2, k + shift, f"{name}: {value} of {total}", va="center",
                    fontsize=9, color=MUTED)  # fmt: skip
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0, 1.25 * max(data["recovery"][m]["missed by M0+ and M2-5"] for _, m in rows))
    style(ax, "True lines missed by both M0+ and M2-5, and found again", "lines, outer fold 3")
    _save(fig, "m6_recovery.png", FIGURES)


def _boxes(ax: Any, boxes: dict, arrows: Sequence[tuple[str, str]]) -> None:  # noqa: ANN401
    for x, y, w, h, text, colour in boxes.values():
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=colour, edgecolor=GREY, lw=1))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9)
    for a, b in arrows:
        p, q = boxes[a], boxes[b]
        if q[0] >= p[0] + p[2]:
            start, end = (p[0] + p[2], p[1] + p[3] / 2), (q[0], q[1] + q[3] / 2)
        else:
            down = q[1] < p[1]
            start = (p[0] + p[2] / 2, p[1] + (0 if down else p[3]))
            end = (q[0] + q[2] / 2, q[1] + (q[3] if down else 0))
        ax.annotate("", end, start, arrowprops={"arrowstyle": "->", "color": GREY, "lw": 1.4})
    ax.axis("off")


PALE, BLUISH, WARM = "#f4f4f2", "#dbe8f6", "#fbe6d6"


def draw_architecture() -> None:
    fig, ax = plt.subplots(figsize=(11, 4.4), layout="constrained")
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 4.4)
    _boxes(ax, {
        "page": (0.1, 2.6, 1.7, 1.2, "Page, 1024 x 640\nmean, darkest,\npaper removed", PALE),
        "net": (2.3, 2.6, 2.3, 1.2, "U-Net\nM6a: scratch, 2.8 M\nM6b: ResNet-18, 14.4 M", BLUISH),
        "maps": (5.1, 2.6, 1.7, 1.2, "Three maps\nany line\nleft side, right side", BLUISH),
        "lines": (7.3, 2.6, 1.6, 1.2, "Lines\nposition, slope,\nshare of height", PALE),
        "path": (9.3, 2.6, 1.6, 1.2, "Best path (M4c)\nM6a, M6b", PALE),
        "refs": (5.1, 0.6, 1.7, 1.0, "References (M1)\nvote for lines", WARM),
        "joined": (7.3, 0.6, 1.6, 1.0, "Value of a line:\nmap + votes", WARM),
        "path2": (9.3, 0.6, 1.6, 1.0, "Best path\nM6a+R, M6b+R", WARM),
    }, [("page", "net"), ("net", "maps"), ("maps", "lines"), ("lines", "path"), ("refs", "joined"),
        ("lines", "joined"), ("joined", "path2")])  # fmt: skip
    _save(fig, "m6_architecture.png", FIGURES)


def draw_m7() -> None:
    fig, ax = plt.subplots(figsize=(11, 4.8), layout="constrained")
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 4.8)
    _boxes(ax, {
        "page": (0.1, 3.3, 1.8, 1.0, "Page\n3 channels", PALE),
        "first": (2.5, 1.7, 1.9, 1.0, "M6 as it is:\nfirst maps", BLUISH),
        "refs": (0.1, 0.2, 1.8, 1.0, "Search (M1) without\nthe page's own source", WARM),
        "place": (2.5, 0.2, 1.9, 1.0, "References laid on\nthe page: lines\nand sides", WARM),
        "gate": (4.9, 0.2, 2.0, 1.0, "Gate 0 to 1\nagreement of template\nand first maps", WARM),
        "join": (4.9, 3.3, 2.0, 1.0, "Input: page +\ngate x template maps", BLUISH),
        "net": (7.4, 3.3, 1.6, 1.0, "U-Net of M6,\nextra channels\nbegin at zero", BLUISH),
        "path": (9.4, 3.3, 1.5, 1.0, "Lines and\nbest path", PALE),
    }, [("page", "join"), ("page", "first"), ("refs", "place"), ("place", "gate"),
        ("first", "gate"), ("gate", "join"), ("join", "net"), ("net", "path")])  # fmt: skip
    ax.text(7.4, 1.5, "In training the template is\n– right\n– removed\n– wrong on purpose",
            fontsize=9, va="center")  # fmt: skip
    ax.set_title("Proposed, not built", loc="left", fontsize=11, color=MUTED)
    _save(fig, "m7_design.png", FIGURES)


def draw_invented(folder: Path) -> None:
    """The trained network on a page drawn by code, with faded and broken rulings."""
    import torch

    from htr_tables.experiments.jobs import FORM, drawn_opening
    from htr_tables.segmenter import M6Params, network
    from htr_tables.separators import page_array, upright_lines

    file, params = next(
        (f, read(folder / "jobs" / f"{f.parent.name}.json")["job"]["args"]["params"])
        for f in (folder / "files").glob("*/best.pt")
        if "resnet18" in (folder / "jobs" / f"{f.parent.name}.json").read_text("utf-8")
    )
    net = network(M6Params(**params))
    net.load_state_dict(torch.load(file, "cpu", weights_only=True))
    image, _ = drawn_opening(np.random.default_rng(4), FORM)
    rng, page = np.random.default_rng(0), image.astype(float)
    for x in range(0, page.shape[1], 40):  # fade some places, as wear does
        for y in range(0, page.shape[0], 200):
            if rng.random() < 0.35:
                part = page[y : y + 200, x : x + 40]
                part += 0.8 * (215 - part)
    page = page.clip(0, 255).astype(np.uint8)
    seen = page_array(page)
    with torch.no_grad():
        heat = net.eval()(torch.from_numpy(seen)[None].float() / 255).sigmoid().numpy()[0]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.3), layout="constrained")
    axes[0].imshow(page, cmap="gray", aspect="auto")
    axes[1].imshow(heat[LINE], cmap="Blues", aspect="auto", vmin=0, vmax=1)
    axes[2].imshow(page, cmap="gray", aspect="auto", alpha=0.35)
    height, scale = page.shape[0], page.shape[1] / 1200
    for x, slope, support in upright_lines(heat[LINE], (page.shape[1], page.shape[0])):
        if support >= 0.3:
            end = slope * height / 2
            axes[2].plot([x * scale - end, x * scale + end], [0, height], color=ORANGE, lw=1.6)
    for ax, title in zip(axes, ("Drawn page, rulings faded", "Map: any column line",
                                "Lines read from the map"), strict=True):  # fmt: skip
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
    axes[2].set_xlim(0, page.shape[1])
    axes[2].set_ylim(height, 0)
    fig.suptitle("Synthetic page, not from the archive", fontsize=9, color=MUTED)
    _save(fig, "m6_invented_page.png", FIGURES)


def numbers(p: Pilot, spent: Sequence[str]) -> dict:
    r, best = p.r, p.chosen["judged"]
    folds = r.fold.tolist()
    learned: Any = load_pickle(RUNS / "values.pkl")
    picks = {f: m5_settings()[p.selection[str(f)]["f1"]["M5"]][0] for f in range(5)}
    values = (F1, "boundary F1 @1%", "boundary F1 @3%", STRUCTURE, "column counts right",
              "missing boundaries", "additional boundaries")  # fmt: skip
    pairs = [(best, M3), (best, M4C), (best, FIVE), (best, M0), (best, "M5"), ("M6b", "M6a"),
             ("M6b+R", "M6b"), ("M6a+R", "M6a"), ("M6a", M3), ("M6b", M3)]  # fmt: skip
    late = {
        n: {m: rounded({k: float(p.values(n, k, p.where[m]).mean()) for k in MEASURES})
            for m in PLACES}
        for n in (*OLD, *NEW)
    }  # fmt: skip
    return {
        "judged": best,
        "M5, all folds": {
            "chosen": {f: {k: p.selection[f][k]["M5"] for k in ("f1", "right")}
                       for f in p.selection},
            "means": {n: {m: r.means(n, r.where[m].tolist()) for m in PLACES}
                      for n in ("M5", "M5 logistic", "M5 boosting", "M5 by structure")},
            "differences": {
                f"M5 minus {OLD[o]}": {m: {v: r.against("M5", o, r.where[m], v) for v in values}
                                       for m in PLACES}
                for o in (M3, M4C, FIVE)
            },
            "boosting minus logistic": {
                m: {v: r.against("M5 boosting", "M5 logistic", r.where[m], v)
                    for v in (F1, STRUCTURE)} for m in (PRINTED, DRAWN)},
            "disputed candidates": {m: disputed(r.where[m].tolist(), folds, learned, picks)
                                    for m in (PRINTED, DRAWN)},
        },
        "pages on fold 3": {m: len(p.where[m]) for m in PLACES},
        "means on fold 3": {OLD.get(n, n): v for n, v in late.items()},
        "chosen": {n: p.chosen["chosen"][n]["setting"] for n in NEW},
        "decision, printed and hand-drawn averaged": {
            f"{best} minus {OLD[o]}": {v: p.balanced(best, o, v) for v in (F1, STRUCTURE)}
            for o in (M3, M4C, "M5")
        },
        "differences on fold 3": {
            f"{OLD.get(a, a)} minus {OLD.get(b, b)}": {
                m: {v: p.against(a, b, p.where[m], v) for v in values} for m in PLACES}
            for a, b in dict.fromkeys(pairs)
        },
        f"{best} against M3": changes(p, best, M3),
        f"{best} against M4c": changes(p, best, M4C),
        "recovery": recovery(p),
        "sight": sight(p),
        "ceilings": ceilings(p),
        "remaining errors": remaining(p, best),
        **{
            title: json.loads((RUNS / file).read_text(encoding="utf-8"))
            for title, file in (("again from the image alone", "pilot-isolation.json"),
                                ("control, maps of another page", "pilot-swap.json"),
                                ("targets, inner fold", "targets.json"))
            if (RUNS / file).exists()
        },
        "cloud": costs(spent),
    }  # fmt: skip


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("pilot", help="folder in runs/cloud")
    parser.add_argument("others", nargs="*", help="further experiments, for their cost")
    args = parser.parse_args()
    p = Pilot(args.pilot)
    data = numbers(p, [args.pilot, *args.others])
    OUT.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    draw_results(data)
    draw_curves(curves(p.folder))
    draw_recovery(data, p.chosen["judged"])
    draw_architecture()
    draw_m7()
    draw_invented(p.folder)


if __name__ == "__main__":
    main()
