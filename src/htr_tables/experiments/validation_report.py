"""Numbers and figures of Sprint 1.5.3 from the stored runs. Contains no page images.

Annotations and forms are used here to judge, never to choose.
"""

import argparse
import json
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from htr_tables.bootstrap import DRAWS, _times, compare
from htr_tables.experiments import worker
from htr_tables.experiments.baseline_report import AQUA, BLUE, FIGURES, MATERIALS, ORANGE, rounded
from htr_tables.experiments.common import load_pickle
from htr_tables.experiments.consensus_report import F1, FIVE, M0, MEASURES, STRUCTURE, _save
from htr_tables.experiments.fusion_report import M4C, PLACES, Fusion
from htr_tables.experiments.fusion_study import RUNS as M4RUNS
from htr_tables.experiments.learned_study import RUNS as M5RUNS
from htr_tables.experiments.neural_report import costs
from htr_tables.experiments.quality import MUTED, style
from htr_tables.experiments.retrieval_study import own_pool
from htr_tables.experiments.routing_report import M3
from htr_tables.experiments.validation_study import RUNS, networks
from htr_tables.files import read
from htr_tables.metrics import PRIMARY

OUT = Path("benchmark/results-1.5.3.json")
PRINTED, DRAWN = MATERIALS
M6, FIXED = "M6b", "M6b, setting of the pilot"
NAMES = {M0: "M0+", FIVE: "M2-5", M3: "M3", M4C: "M4c", "M5": "M5", M6: "M6b"}
RIVALS = (M0, FIVE, M3, M4C, "M5")
PILOT = "price 0.3, sides 2"
FOLDS = {"fold 3, pilot": (3,), "four new folds": (0, 1, 2, 4), "all five folds": (0, 1, 2, 3, 4)}


class Validation(Fusion):
    """Every method on every page, from networks and settings that never saw it."""

    def __init__(self) -> None:
        super().__init__()
        grid: Any = load_pickle(M5RUNS / "grid.pkl")
        picked = json.loads((M5RUNS / "m5-selection.json").read_text("utf-8"))
        self.scores["M5"] = [
            p[int(f)]["scores"][picked[str(int(f))]["f1"]["M5"]]
            for p, f in zip(grid, self.fold, strict=True)
        ]
        self.chosen = json.loads((RUNS / "selection.json").read_text("utf-8"))
        ours, fixed = {}, {}
        for held, entry in self.chosen.items():
            for i, page in load_pickle(RUNS / f"fold-{held}.pkl")["pages"].items():
                if self.fold[i] == int(held):
                    ours[i], fixed[i] = page[entry["setting"]][1], page[PILOT][1]
        everyone = range(len(self.records))
        self.scores[M6] = [ours[i] for i in everyone]
        self.scores[FIXED] = [fixed[i] for i in everyone]
        self.group = np.array([r.group_id for r in self.records])
        self.printed = np.array([r.material == PRINTED for r in self.records])

    def at(self, folds: Sequence[int], place: str = "all") -> np.ndarray:
        at = np.asarray(self.where[place])
        return at[np.isin(self.fold[at], folds)]

    def got(self, name: str, value: str) -> np.ndarray:
        return self.values(name, MEASURES[value]).astype(float)

    def balanced(self, a: str, b: str, value: str, folds: Sequence[int]) -> dict:
        """Mean of the printed and the hand-drawn difference; both means anew in every draw."""
        rows = self.at(folds)
        d = (self.got(a, value) - self.got(b, value))[rows]
        names, at = np.unique(self.group[rows], return_inverse=True)
        times, parts, means = _times(len(names), 0, DRAWS), [], []
        for kind in (self.printed[rows], ~self.printed[rows]):
            top = np.bincount(at, weights=d * kind, minlength=len(names))
            count = np.bincount(at, weights=kind.astype(float), minlength=len(names))
            parts.append((times @ top) / np.maximum(1, times @ count))
            means.append(d[kind].mean())
        low, high = np.percentile(np.mean(parts, axis=0), [2.5, 97.5])
        return rounded({"difference": float(np.mean(means)), "low": float(low),
                        "high": float(high), "groups": len(names)})  # fmt: skip

    def gap(self, a: str, b: str, value: str, rows: np.ndarray) -> dict | None:
        if len(set(self.group[rows])) < 2:
            return None
        x, y = (self.got(n, value)[rows].tolist() for n in (a, b))
        c = compare(x, y, self.group[rows].tolist())
        return rounded({"difference": c.difference, "low": c.low, "high": c.high,
                        "groups": c.groups})  # fmt: skip


def means(v: Validation) -> dict:
    names = {**NAMES, FIXED: FIXED}
    return {
        part: {
            m: {"pages": len(v.at(f, m)),
                **{names[n]: rounded({k: float(v.got(n, k)[v.at(f, m)].mean())
                                      for k in MEASURES}) for n in names}}
            for m in PLACES
        }
        for part, f in FOLDS.items()
    }  # fmt: skip


def differences(v: Validation) -> dict:
    result: dict[str, Any] = {}
    for part, f in FOLDS.items():
        result[part] = {}
        for n in RIVALS:
            entry: dict[str, Any] = {
                "averaged": {k: v.balanced(M6, n, k, f) for k in (F1, STRUCTURE)}
            }
            for m in PLACES:
                entry[m] = {k: v.gap(M6, n, k, v.at(f, m)) for k in MEASURES}
            result[part][f"M6b minus {NAMES[n]}"] = entry
    result["averaged F1 minus M3, by fold"] = {
        str(k): v.balanced(M6, M3, F1, (k,)) for k in range(5)
    }
    result["averaged structure minus M3, by fold"] = {
        str(k): v.balanced(M6, M3, STRUCTURE, (k,)) for k in range(5)
    }
    return result


def verdict(d: dict) -> dict:
    """The conditions of extension 1.5.3, on the four folds that the pilot left out."""
    four = d["four new folds"]
    first, ruled = four["M6b minus M3"]["averaged"][F1], four["M6b minus M3"]
    result = {
        "1: F1 at least 0.02 over M3, interval above 0": first["difference"] >= 0.02
        and first["low"] > 0,
        "2: structure not lower on either material, interval above 0": all(
            ruled[m][STRUCTURE]["difference"] >= 0 for m in MATERIALS
        )
        and ruled["averaged"][STRUCTURE]["low"] > 0,
        "3: better in each of the four folds": all(
            d["averaged F1 minus M3, by fold"][k]["difference"] > 0 for k in "0124"
        ),
        "4: absent printed forms at most 0.01 lower": ruled["printed, absent"][F1]["difference"]
        >= -0.01,
        "5: better than M4c and M5, intervals above 0": all(
            four[f"M6b minus {n}"]["averaged"][F1]["low"] > 0 for n in ("M4c", "M5")
        ),
    }
    again = json.loads((RUNS / "repeat.json").read_text("utf-8"))
    result["6: the image alone gives the same answer"] = len(again) == 5 and all(
        e["pages"] == e["same number of tables and lines"] and not e["pages with another F1"]
        and not e["attempts to open an annotation"] for e in again.values()
    )  # fmt: skip
    return result | {"all": all(result.values())}


def changes(v: Validation, other: str, folds: Sequence[int]) -> dict:
    result = {}
    for m in PLACES:
        rows = v.at(folds, m)
        new, old = (v.got(n, STRUCTURE)[rows] > 0 for n in (M6, other))
        errors = [np.array([v.scores[n][i].missing + v.scores[n][i].additional for i in rows])
                  for n in (M6, other)]  # fmt: skip
        change = errors[0] - errors[1]
        result[m] = {
            "pages": len(rows), "corrected": int((new & ~old).sum()),
            "broken": int((old & ~new).sum()),
            "line errors before": int(errors[1].sum()), "after": int(errors[0].sum()),
            "removed": int(-change[change < 0].sum()), "introduced": int(change[change > 0].sum()),
        }  # fmt: skip
    return result


def by_group(v: Validation, folds: Sequence[int]) -> dict:
    """Source groups with at least five pages; no names."""
    rows = v.at(folds)
    result: dict[str, Any] = {}
    gain = v.got(M6, F1) - v.got(M3, F1)
    many = [
        rows[v.group[rows] == g]
        for g in np.unique(v.group[rows])
        if (v.group[rows] == g).sum() >= 5
    ]
    means_ = np.array([gain[r].mean() for r in many])
    ours = np.array([v.got(M6, F1)[r].mean() for r in many])
    result["groups with five pages or more"] = len(many)
    result["M6b better than M3"] = int((means_ > 0).sum())
    result["worse by more than 0.01"] = int((means_ < -0.01).sum())
    result["gain: 5%, median, 95%"] = np.percentile(means_, [5, 50, 95]).round(4).tolist()
    result["F1 of M6b: lowest, 5%, median"] = [
        round(float(x), 4) for x in (ours.min(), *np.percentile(ours, [5, 50]))
    ]
    same = compare(v.got(M6, F1)[rows].tolist(), v.got(M3, F1)[rows].tolist(),
                   v.group[rows].tolist(), equal_groups=True)  # fmt: skip
    result["mean per page"] = v.gap(M6, M3, F1, rows)
    result["mean per group"] = rounded(
        {"difference": same.difference, "low": same.low, "high": same.high}
    )
    return result


def by_frequency(v: Validation, folds: Sequence[int]) -> list[dict]:
    """Printed pages by the number of reference pages with the same form."""
    rows, names = v.at(folds, PRINTED), np.array([f or "" for f in v.form])
    rows = rows[names[rows] != ""]
    count = np.zeros(len(names), int)
    for i in rows:
        count[i] = (own_pool(i) & (names == names[i])).sum()
    result = []
    for low, high in ((0, 0), (1, 20), (21, 60), (61, 150), (151, 10_000)):
        use = rows[(count[rows] >= low) & (count[rows] <= high)]
        if not len(use):
            continue
        result.append({
            "references with the form": f"{low} to {high}" if high < 10_000 else f"over {low - 1}",
            "pages": len(use), "groups": len(set(v.group[use])),
            **{NAMES[n]: rounded({"F1": float(v.got(n, F1)[use].mean()),
                                  "structure": float(v.got(n, STRUCTURE)[use].mean())})
               for n in (M3, M4C, "M5", M6)},
        })  # fmt: skip
    return result


def displacement(v: Validation, folds: Sequence[int]) -> dict:
    """How far matched lines lie from the annotation, as a share of the table width."""
    return {
        m: {NAMES[n]: dict(zip(("median", "75%", "90%", "95%"), np.percentile(np.concatenate(
            [v.scores[n][i].displacements for i in v.at(folds, m)]), [50, 75, 90, 95]
        ).round(4).tolist(), strict=True)) for n in (M0, FIVE, M3, M4C, "M5", M6)}
        for m in MATERIALS
    }  # fmt: skip


# --- where errors come from ----------------------------------------------------------------------


def origin(line: dict) -> str:
    """The first step at which a true line was lost."""
    if line["read"]:
        return "read from the map, not chosen"
    if line["map"] >= 0.2:
        return "in the map, read too far away or not at all"
    return "not in the map"


def grouping(v: Validation, folds: Sequence[int]) -> dict:
    """Lines that are right but divided wrongly into tables, and what M2-5 says about it."""
    stored: Any = load_pickle(RUNS / "errors.pkl")
    result: dict[str, Any] = {}
    for m in MATERIALS:
        rows = v.at(folds, m)
        ours, five = ([v.scores[n][i] for i in rows] for n in (M6, FIVE))
        odd = np.array([s.tables_true != s.tables_found for s in ours])
        wrong = np.array([s.missing + s.additional for s in ours])
        right = np.array([s.structure_right for s in ours])
        count = np.array([s.table_count_right for s in five])
        lines = np.array([
            not stored[i]["wrong"]
            and all(np.abs(x["away"]).max() <= PRIMARY for x in stored[i]["lines"])
            for i in rows
        ])  # fmt: skip
        result[m] = {
            "pages": len(rows), "wrong number of tables": int(odd.sum()),
            "true and found": {f"{a} read as {b}": n for (a, b), n in Counter(
                (s.tables_true, s.tables_found) for s in ours).items() if a != b},
            "line errors": int(wrong.sum()), "of these on such pages": int(wrong[odd].sum()),
            "all lines right, wrong tables": int((lines & ~right).sum()),
            "structure with right tables (oracle)": round(float((lines | right).mean()), 4),
            "number right with M2-5, wrong with M6b": int((count & odd).sum()),
            "number right with M6b, wrong with M2-5": int((~count & ~odd).sum()),
            "structure, better of M6b and M2-5 (oracle)": round(float(
                (right | np.array([s.structure_right for s in five])).mean()), 4),
        }  # fmt: skip
    return result


def errors(v: Validation, folds: Sequence[int]) -> dict:
    stored: Any = load_pickle(RUNS / "errors.pkl")
    oracle: Any = load_pickle(M4RUNS / "oracle.pkl")
    result: dict[str, Any] = {}
    for m in MATERIALS:
        rows = v.at(folds, m)
        pages = [stored[i] for i in rows]
        lines = [x for p in pages for x in p["lines"]]
        worst = np.array([np.abs(x["away"]).max() for x in lines])
        lost = [x for x, a in zip(lines, worst, strict=True) if a > PRIMARY]
        near = [x for x in lost if np.abs(x["away"]).max() <= 2 * PRIMARY]
        kinds = Counter[str]()
        for x in lost:
            place = "side of a table" if x["side"] else "inner line"
            far = "2 to 4% away" if np.abs(x["away"]).max() <= 2 * PRIMARY else "no line near"
            kinds[f"{place}, {far}"] += 1
        both = [x for x in near if np.isfinite(x["drawn at"][0])]
        net = np.array([x["away"].mean() for x in both])
        ruled = np.array([x["drawn at"][0] for x in both])
        extra = [x for p in pages for x in p["wrong"]]
        hit = worst <= PRIMARY
        width = float(np.median([x["table, map pixels"] for x in lines]))
        pagewise = Counter[str]()
        for i in rows:
            s = v.scores[M6][i]
            wrong = s.missing + s.additional
            pagewise["right" if s.structure_right else "number of tables"
                     if s.tables_true != s.tables_found else "a line out of place"
                     if s.columns_right else "one or two line errors" if wrong <= 2
                     else "more line errors"] += 1  # fmt: skip
        whole = np.array([p["all lines were read"] for p in pages])
        right = v.got(M6, STRUCTURE)[rows] > 0
        clean = [p["perfect map"] for p in pages]
        result[m] = {
            "pages": dict(pagewise),
            "true lines": len(lines), "missing": len(lost), "wrong lines": len(extra),
            "missing, by kind": dict(kinds.most_common()),
            "missing, by step": dict(Counter(origin(x) for x in lost).most_common()),
            "2 to 4% away": {
                "lines": len(near), "with a visible ruling near": len(both),
                "median distance, answer to ruling": round(float(np.median(abs(net - ruled))), 4),
                "median distance, annotation to ruling": round(float(np.median(abs(ruled))), 4),
                "answer closer to the ruling than the annotation is": int(
                    (abs(net - ruled) < abs(ruled)).sum()
                ),
                "moved sideways, same way at both ends": sum(
                    bool(np.prod(x["away"]) > 0) for x in near
                ),
            },
            "wrong lines, strong in the map": sum(x["map"] > 0.5 for x in extra),
            "wrong lines, on a visible ruling": sum(x["ruling"] > 0.4 for x in extra),
            "wrong lines, 2 to 4% from a true line": sum(
                bool(np.abs(x["away"]).max() <= 2 * PRIMARY) for x in extra
            ),
            "table width in map pixels, median": round(width),
            "2% of it in map pixels": round(0.02 * width, 1),
            "ridge in the map: width at half height, median": float(np.nanmedian(
                [x["thick"] for x in lines])),
            "ridge centre to annotation, map pixels: 5%, median, 95%": np.nanpercentile(
                [x["centre"] for x in lines], [5, 50, 95]).round(2).tolist(),
            "mean signed distance of found lines": round(float(np.mean(
                [x["away"].mean() for x, h in zip(lines, hit, strict=True) if h])), 5),
            "map without error": rounded({
                "F1": float(np.mean([s.f1() for s in clean])),
                "structure": float(np.mean([s.structure_right for s in clean])),
                "displacement, median": float(np.median(np.concatenate(
                    [s.displacements for s in clean]))),
                "displacement, 99%": float(np.percentile(np.concatenate(
                    [s.displacements for s in clean]), 99))}),
            "structure": {
                "M6b": round(float(right.mean()), 4),
                "best choice among lines read (oracle)": round(float((whole | right).mean()), 4),
                "best choice among all candidates of M4 (oracle)": round(float(np.mean(
                    [oracle[i]["ceiling, all candidates"] for i in rows])), 4),
            },
            "missing lines that another method has": {
                n: sum(x["others"][n] for x in lost) for n in ("M0+", "M1", "M2-5", "M3", "M4c")
            } | {"any": sum(any(x["others"].values()) for x in lost)},
            "missing sides of tables that M2-5 has": sum(
                x["side"] and x["others"]["M2-5"] for x in lost),
            "wrong pages that are right with": {
                NAMES[n]: int(((v.got(n, STRUCTURE)[rows] > 0) & ~right).sum())
                for n in (M0, FIVE, M3, M4C)},
        }  # fmt: skip
    return result


# --- the trainings -------------------------------------------------------------------------------


def curves(experiments: Sequence[str]) -> dict[str, list[dict]]:
    return {str(held): read(worker.HERE / file.parents[2].name / "jobs"
                                 / f"{file.parent.name}.json")["value"]["curve"]
            for held, (_, _, file) in sorted(networks(*experiments).items())}  # fmt: skip


# --- figures -------------------------------------------------------------------------------------


def draw_difference(d: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained", sharey=True)
    parts = list(FOLDS)
    kinds = ((F1, "Boundary F1 at 2%", 1), (STRUCTURE, "Whole structure right, points", 100))
    for ax, (value, title, scale) in zip(axes, kinds, strict=True):
        for k, part in enumerate(parts):
            for shift, m, colour in ((-0.25, "averaged", MUTED), (0, PRINTED, BLUE),
                                     (0.25, DRAWN, ORANGE)):  # fmt: skip
                e = d[part]["M6b minus M3"][m][value]
                low, mid, high = (scale * e[x] for x in ("low", "difference", "high"))
                ax.plot([low, high], [k + shift] * 2, color=colour, lw=2)
                ax.plot(mid, k + shift, "o", color=colour, ms=7, label=m if not k else None)
                text = f"+{mid:.3f}" if scale == 1 else f"+{mid:.1f}"
                ax.text(high, k + shift, f"  {text}", va="center", fontsize=8, color=MUTED)
        ax.axvline(0, color=MUTED, lw=1)
        style(ax, f"M6b minus M3: {title}", "difference with 95% interval over source groups")
    axes[0].set_yticks(range(len(parts)), parts)
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=3,
               frameon=False)  # fmt: skip
    _save(fig, "m6_five_folds.png", FIGURES)


def draw_methods(m: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), layout="constrained", sharey=True)
    four, names = m["four new folds"], list(NAMES.values())
    for ax, (value, title) in zip(
        axes, ((F1, "Boundary F1 at 2%"), (STRUCTURE, "Whole structure right")), strict=True
    ):
        for kind, colour, shift in ((PRINTED, BLUE, -0.19), (DRAWN, ORANGE, 0.19)):
            y = np.arange(len(names)) + shift
            v = [100 * four[kind][n][value] for n in names]
            ax.barh(y, v, 0.34, color=colour, label=kind)
            for a, b in zip(y, v, strict=True):
                ax.text(b + 1, a, f"{b:.1f}", va="center", fontsize=8, color=MUTED)
        ax.set_xlim(0, 110)
        style(ax, title, "percent, mean per page, the four new folds")
    axes[0].set_yticks(range(len(names)), names)
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2,
               frameon=False)  # fmt: skip
    _save(fig, "m6_five_folds_methods.png", FIGURES)


def draw_curves(found: dict[str, list[dict]]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    for k, c in found.items():
        colour, label = (ORANGE, "fold 3, pilot") if k == "3" else (BLUE, "folds 0, 1, 2 and 4")
        label = label if k in ("0", "3") else None  # type: ignore[assignment]
        axes[0].plot([r["epoch"] for r in c], [r["loss"] for r in c], color=colour, lw=1.6,
                     label=label)  # fmt: skip
        at = [r for r in c if "line F1" in r]
        axes[1].plot([r["epoch"] for r in at], [r["line F1"] for r in at], color=colour, lw=1.6,
                     marker="o", ms=4)  # fmt: skip
    style(axes[0], "Training loss", "epoch")
    style(axes[1], "Line F1 on the inner fold, 1% of the page width", "epoch")
    axes[0].set_ylim(bottom=0)
    axes[0].legend(frameon=False)
    for ax in axes:
        ax.set_xticks(range(0, 21, 4))
    _save(fig, "m6_five_folds_curves.png", FIGURES)


def draw_errors(e: dict, g: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), layout="constrained")
    order = ["not in the map", "in the map, read too far away or not at all",
             "read from the map, not chosen"]  # fmt: skip
    for shift, m, colour in ((-0.19, PRINTED, BLUE), (0.19, DRAWN, ORANGE)):
        v = [e[m]["missing, by step"].get(k, 0) for k in order]
        y = np.arange(3) + shift
        axes[0].barh(y, v, 0.34, color=colour, label=m)
        for a, b in zip(y, v, strict=True):
            axes[0].text(b, a, f" {b}", va="center", fontsize=8, color=MUTED)
        s = [100 * x for x in (
            e[m]["structure"]["M6b"], g[m]["structure with right tables (oracle)"],
            e[m]["structure"]["best choice among lines read (oracle)"],
            e[m]["map without error"]["structure"])]  # fmt: skip
        y = np.arange(4) + shift
        axes[1].barh(y, s, 0.34, color=colour)
        for a, b in zip(y, s, strict=True):
            axes[1].text(b + 1, a, f"{b:.1f}", va="center", fontsize=8, color=MUTED)
    axes[0].set_yticks(range(3), ["not in the map", "in the map,\nread out of place",
                                  "read, not chosen"])  # fmt: skip
    axes[1].set_yticks(range(4), ["M6b", "its lines, divided rightly\ninto tables (oracle)",
                                  "best choice among\nall lines read (oracle)",
                                  "map without error\n(oracle)"])  # fmt: skip
    axes[1].set_xlim(0, 112)
    for ax in axes:
        ax.invert_yaxis()
    style(axes[0], "Where missing lines were lost", "lines, all five folds")
    style(axes[1], "Whole structure right, and what is possible",
          "percent of pages, all five folds")  # fmt: skip
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncols=2,
               frameon=False)  # fmt: skip
    _save(fig, "m6_error_origin.png", FIGURES)


def draw_near(v: Validation) -> None:
    """Lines 2 to 4% from the annotation: is the answer or the annotation on the ruling?"""
    stored: Any = load_pickle(RUNS / "errors.pkl")
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.4), layout="constrained", sharey=True)
    for ax, m, colour in zip(axes, MATERIALS, (BLUE, ORANGE), strict=True):
        lines = [x for i in v.at(range(5), m) for x in stored[i]["lines"]]
        use = [x for x in lines if PRIMARY < np.abs(x["away"]).max() <= 2 * PRIMARY
               and np.isfinite(x["drawn at"][0])]  # fmt: skip
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.plot([-4, 4], [-4, 4], color=AQUA, lw=1.4)
        ax.scatter([100 * x["away"].mean() for x in use], [100 * x["drawn at"][0] for x in use],
                   s=16, color=colour, alpha=0.6, lw=0)  # fmt: skip
        ax.set_xlim(-4.2, 4.2)
        ax.set_ylim(-4.2, 4.2)
        style(ax, f"{m}, {len(use)} lines", "answer minus annotation, % of table width")
        ax.text(1.0, 3.3, "answer on the ruling", color=MUTED, fontsize=8, ha="right")
        ax.text(-4, 0.15, "annotation on the ruling", color=MUTED, fontsize=8)
    axes[0].set_ylabel("nearest visible ruling minus annotation, %")
    _save(fig, "m6_near_misses.png", FIGURES)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("experiments", nargs="+", help="folders in runs/cloud with the folds")
    parser.add_argument("--also", nargs="*", default=[], help="further experiments, for cost")
    args = parser.parse_args()
    v = Validation()
    d = differences(v)
    five, four = FOLDS["all five folds"], FOLDS["four new folds"]
    data = {
        "chosen": {k: {a: b for a, b in e.items() if a != "all"} for k, e in v.chosen.items()},
        "conditions, four new folds": verdict(d), "means": means(v), "differences": d,
        "changes": {f"M6b against {NAMES[n]}, {p}": changes(v, n, f)
                    for n in (M3, M4C) for p, f in FOLDS.items()},
        "source groups": {"four new folds": by_group(v, four), "all five folds": by_group(v, five)},
        "printed, by references with the form": by_frequency(v, five),
        "displacement of matched lines": displacement(v, five),
        "errors (oracle)": {p: errors(v, f) for p, f in FOLDS.items()},
        "division into tables (oracle)": {p: grouping(v, f) for p, f in FOLDS.items()},
        "again from the image alone": json.loads((RUNS / "repeat.json").read_text("utf-8")),
        "cloud": costs([*args.experiments, *args.also]),
    }  # fmt: skip
    mild = RUNS / "mild.json"
    if mild.exists():
        data["weaker augmentation, inner fold 4"] = json.loads(mild.read_text("utf-8"))
    OUT.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    draw_difference(d)
    draw_methods(data["means"])
    draw_curves(curves(args.experiments))
    draw_errors(data["errors (oracle)"]["all five folds"],
                data["division into tables (oracle)"]["all five folds"])  # fmt: skip
    draw_near(v)
    print(json.dumps(data["conditions, four new folds"], indent=1))


if __name__ == "__main__":
    main()
