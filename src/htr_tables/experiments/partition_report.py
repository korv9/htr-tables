"""Numbers and figures of Sprint 1.5.4 from the stored runs. Contains no page images.

Annotations and forms are used here to judge, never to choose.
"""

import argparse
import json
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from htr_tables import bands as bd
from htr_tables.experiments.baseline_report import AQUA, BLUE, FIGURES, MATERIALS, ORANGE, rounded
from htr_tables.experiments.cloud_cost import METERED, RATES
from htr_tables.experiments.common import load_pickle, peak_memory
from htr_tables.experiments.consensus_report import F1, MEASURES, STRUCTURE
from htr_tables.experiments.partition_study import RUNS, Seen, configurations
from htr_tables.experiments.quality import MUTED
from htr_tables.experiments.retrieval_study import world
from htr_tables.experiments.validation_report import M6, PLACES, Validation
from htr_tables.fusion import middle_of
from htr_tables.layouts import _at as place_at
from htr_tables.metrics import PageScore
from htr_tables.partition import PartitionParams, choose, place

OUT = Path("benchmark/results-1.5.4.json")
COUNT, HALF = "table count right", "boundary F1 @0.5%"
NEW = ("P1", "P2", "P4", "P3")  # the order in which the extension lets them win
RANDOM = "random references"
EVERY = (0, 1, 2, 3, 4)
LATE = (3, 4)  # folds that the exploration of variants did not use


def f1_at(score: PageScore, tolerance: float) -> float:
    """F1 below the frozen tolerances, from the distances of pairs matched at the widest one."""
    hits = sum(d <= tolerance for d in score.displacements)
    total = score.lines_true + score.lines_found
    return 2 * hits / total if total else 1.0


def seen_pages(held: int) -> Any:  # noqa: ANN401
    """Lines stored by `partition_study cache`. That ran as a program, so its pickles name the
    class after `__main__`."""
    sys.modules["__main__"].Seen = Seen  # type: ignore[attr-defined]
    return load_pickle(RUNS / f"seen-{held}.pkl")


def mean_of(v: Validation, name: str, value: str, place: str) -> float:
    return round(float(v.got(name, value)[v.at(EVERY, place)].mean()), 4)


class Pages(Validation):
    """`Validation` with the places of the lines, as shares of the image width."""

    def __init__(self) -> None:
        super().__init__()
        self.answers: Any = load_pickle(RUNS / "outer.pkl")

    def _places(self, i: int, tables: Sequence[Any]) -> list[list[float]]:
        layout = world().layouts[i]
        return [[place_at(b, middle_of(layout)) / layout.size[0] for b in t.boundaries]
                for t in tables]  # fmt: skip

    def true_places(self, i: int) -> list[list[float]]:
        return self._places(i, world().truths[i].tables)

    def found_places(self, i: int, name: str = "P0") -> list[list[float]]:
        return self._places(i, self.answers[i]["answers"][name][0].tables)


class Division(Pages):
    def __init__(self) -> None:
        super().__init__()
        everyone = range(len(self.records))
        for name in self.answers[0]["answers"]:
            self.scores[name] = [self.answers[i]["answers"][name][1] for i in everyone]
        self.chance = [f"{RANDOM} {k}" for k in range(len(self.answers[0][RANDOM]))]
        for k, name in enumerate(self.chance):
            self.scores[name] = [self.answers[i][RANDOM][k] for i in everyone]

    def got(self, name: str, value: str) -> np.ndarray:
        if name == RANDOM:
            return np.mean([self.got(n, value) for n in self.chance], axis=0)
        if value == HALF:
            return np.array([f1_at(s, 0.005) for s in self.scores[name]])
        if value == "merged":
            return np.array([float(s.tables_found < s.tables_true) for s in self.scores[name]])
        if value == "split":
            return np.array([float(s.tables_found > s.tables_true) for s in self.scores[name]])
        return super().got(name, value)


KEPT = (HALF, *MEASURES, "merged", "split")


def means(v: Division) -> dict[str, Any]:
    names = [n for n in v.answers[0]["answers"]] + [RANDOM, "M3"]
    result = {}
    for place_ in PLACES:
        rows = v.at(EVERY, place_)
        part: dict[str, Any] = {"pages": len(rows)}
        for n in names:
            part[n] = rounded({k: float(v.got(n, k)[rows].mean()) for k in KEPT})
        result[place_] = part
    for m in MATERIALS:  # distance of matched lines, share of the table width
        rows = v.at(EVERY, m)
        for n in names[:-2]:
            far = np.concatenate([np.array(v.scores[n][i].displacements) for i in rows])
            result[m][n]["displacement: median, 95%"] = (
                np.percentile(far, (50, 95)).round(5).tolist()
            )
    return result


# Every method that was scored on the same pages, by its name in the stored runs.
METHODS = {"M0+": "M0+-oof", "M1": "M1-oof", "M2": "M2-oof", "M2-5": "5 equal", "M3": "M3",
           "M4a": "M4a", "M4b": "M4b", "M4c": "M4c", "M5": "M5", "M6b": "M6b", "M6b-P1": "P1",
           "M6b-P2": "P2", "M6b-P3": "P3", "M6b-P4": "P4", "M6b-bands": "P0 + bands"}  # fmt: skip


def every_method(v: Division) -> dict[str, Any]:
    return {n: {m: rounded({k: float(v.got(own, k)[v.at(EVERY, m)].mean()) for k in KEPT})
                for m in MATERIALS} for n, own in METHODS.items()}  # fmt: skip


def differences(v: Division) -> dict[str, Any]:
    pairs = [(n, "P0") for n in v.answers[0]["answers"] if n != "P0"]
    pairs += [("P3", "P2"), ("P3", "usual count"), ("P3", RANDOM), ("P4", "P2"), ("P3", "P4"),
              ("P4", "usual count"), ("P4 + bands", "P4"), ("P4", M6)]  # fmt: skip
    result: dict[str, Any] = {}
    for a, b in pairs:
        both = {
            k: v.balanced(a, b, k, EVERY) for k in (HALF, "boundary F1 @1%", F1, STRUCTURE, COUNT)
        }
        entry: dict[str, Any] = {"averaged": both}
        entry["averaged, folds 3 and 4"] = {k: v.balanced(a, b, k, LATE) for k in (F1, STRUCTURE)}
        for m in MATERIALS:
            rows = v.at(EVERY, m)
            entry[m] = {k: v.gap(a, b, k, rows) for k in (F1, STRUCTURE, COUNT)}
        result[f"{a} minus {b}"] = entry
    return result


def changed(v: Division, name: str) -> dict[str, Any]:
    result = {}
    for m in MATERIALS:
        rows = v.at(EVERY, m)
        old, new = (v.got(n, STRUCTURE)[rows] for n in ("P0", name))
        c0, c1 = (v.got(n, COUNT)[rows] for n in ("P0", name))
        f0, f1 = (v.got(n, F1)[rows] for n in ("P0", name))
        result[m] = {
            "whole pages corrected / broken": [int((new > old).sum()), int((new < old).sum())],
            "number of tables corrected / broken": [int((c1 > c0).sum()), int((c1 < c0).sum())],
            "F1 better / worse": [int((f1 > f0 + 1e-9).sum()), int((f1 < f0 - 1e-9).sum())],
            "true and found": {f"{a} read as {b}": n for (a, b), n in sorted(Counter(
                (v.scores[name][i].tables_true, v.scores[name][i].tables_found)
                for i in rows).items()) if a != b},
        }  # fmt: skip
    return result


def verdict(d: dict[str, Any]) -> dict[str, Any]:
    """The conditions of extension 1.5.4, as frozen."""
    result: dict[str, Any] = {}
    for name in NEW:
        e = d[f"{name} minus P0"]
        both = e["averaged"]
        rules = {
            "1: structure at least 0.01 more, interval above 0":
                both[STRUCTURE]["difference"] >= 0.01 and both[STRUCTURE]["low"] > 0,
            "2: F1 interval above -0.005": both[F1]["low"] > -0.005,
            "3: neither material loses structure or F1":
                all(e[m][k]["difference"] >= 0 for m in MATERIALS for k in (F1, STRUCTURE)),
            "4: right number of tables more often, interval above 0": both[COUNT]["low"] > 0,
            "5: structure not lower on folds 3 and 4":
                e["averaged, folds 3 and 4"][STRUCTURE]["difference"] >= 0,
        }  # fmt: skip
        result[name] = {**rules, "all": all(rules.values())}
    winner = None
    for name in (n for n in NEW if result[n]["all"]):
        if winner is None:
            winner = name
            continue
        step = d[f"{name} minus {winner}"]["averaged"][STRUCTURE]
        if step["difference"] >= 0.005 and step["low"] > 0:
            winner = name
    result["replaces the division of M6b"] = winner
    geometry = d["P3 minus P2"]["averaged"]
    result["retrieval helps the global structure"] = any(
        geometry[k]["low"] > 0
        and d["P3 minus usual count"]["averaged"][k]["difference"] > 0
        and d[f"P3 minus {RANDOM}"]["averaged"][k]["difference"] > 0
        for k in (COUNT, F1)
    )
    result["bands help"] = {
        n: any(d[f"{n} minus P0"]["averaged"][k]["difference"] >= 0.01
               and d[f"{n} minus P0"]["averaged"][k]["low"] > 0
               for k in (HALF, "boundary F1 @1%"))
        and d[f"{n} minus P0"]["averaged"][STRUCTURE]["difference"] >= 0
        for n in ("P0 + bands", *(f"P0 + {b}" for b in _bands()))
    }  # fmt: skip
    return result


def _bands() -> list[str]:
    return [f"{way} {n}" for way in ("path", "centre") for n in bd.COUNTS]


def numerics() -> dict[str, Any]:
    result: dict[str, Any] = {}
    done: Any = load_pickle(RUNS / "tremble.pkl")
    pages = sorted(done)
    for name in done[pages[0]]:
        runs = [[done[i][name][k] for i in pages] for k in range(len(done[pages[0]][name]))]
        base = runs[0]
        other = [[sum(a[0] != b[0] for a, b in zip(base, r, strict=True)),
                  sum(abs(a[1].f1() - b[1].f1()) > 1e-9 for a, b in zip(base, r, strict=True)),
                  sum(a[1].structure_right != b[1].structure_right
                      for a, b in zip(base, r, strict=True))] for r in runs[1:]]  # fmt: skip
        result[name] = {
            "pages": len(pages),
            "F1, structure without noise": [
                round(float(np.mean([s.f1() for _, s in base])), 4),
                round(float(np.mean([s.structure_right for _, s in base])), 4)],
            "pages with other tables, other F1, other structure, per draw": other,
        }  # fmt: skip
    result["precision, by page"] = json.loads((RUNS / "precision.json").read_text("utf-8"))
    return result


def timing(pages: int = 60) -> dict[str, Any]:
    """Seconds per page on one core, and the peak of a fresh process. No network, no search."""
    from htr_tables.experiments.partition_study import _inputs, advice_of, line_settings
    from htr_tables.experiments.partition_study import world as pages_of
    from htr_tables.experiments.routing_study import RUNS as M3RUNS

    stored = seen_pages(3)["pages"]
    near = load_pickle(M3RUNS / "near.pkl")["rows"]
    use = [i for i in stored if pages_of().records[i].fold == 3][:: max(1, 250 // pages)]
    line, spent = line_settings(3), {}
    settings = {"P0": {"kind": "P0"}, "P2": configurations()["P2"]["alike 4 sliver 0.5"],
                "P3": configurations()["P3"]["alike 4 sliver 0.5 votes 2 places 0 trust 0.6"],
                "P4": {"kind": "P4", "sliver": 0.5}}  # fmt: skip
    for name, values in settings.items():
        start = time.perf_counter()
        for i in use:
            seen, layout = stored[i], pages_of().layouts[i]
            learned = None
            if name in ("P3", "P4"):
                advice = advice_of(i, 3, near[i][3])
                if name == "P4":
                    _inputs(seen, line, advice)
                    learned = 0.6
                path = choose(seen.graph, PartitionParams(price=line[0], sides=line[1], **values),
                              advice, learned)  # fmt: skip
            else:
                path = choose(seen.graph, PartitionParams(price=line[0], sides=line[1], **values))
            place(path, seen.graph, seen.ends, layout)
        spent[name] = (time.perf_counter() - start) / len(use)
    heat = np.random.default_rng(0).random((640, 1024), np.float32)
    for name, params in ((f"path {n}", bd.BandParams(n)) for n in bd.COUNTS):
        start = time.perf_counter()
        for i in use:
            bd.refine_all(heat, stored[i].graph, stored[i].ends, pages_of().layouts[i], params)
        spent[f"bands, {name}"] = (time.perf_counter() - start) / len(use)
    hour = RATES["cpu_hour_cost"] + RATES["mem_gib_hour_cost"]
    return {
        "seconds per page, one core": rounded(spent),
        "dollars per 1,000 pages on Modal, one core and 1 GiB, estimated": {
            k: round(METERED * s * 1000 * hour / 3600, 5) for k, s in spent.items()},
        "peak memory MB, with all annotations and references loaded": round(peak_memory() / 1e6),
    }  # fmt: skip


def plain(ax: plt.Axes) -> None:
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(length=0, labelsize=9)
    ax.grid(axis="x", color="#e6e8eb", lw=0.8)
    ax.set_axisbelow(True)


def finish(figure: plt.Figure, path: Path) -> None:
    figure.tight_layout()
    figure.savefig(path, dpi=130)
    plt.close(figure)


def draw_variants(d: dict[str, Any], path: Path) -> None:
    names = ("P1", "P2", "P3 references only", "usual count", "P3", "P4", "P0 + bands")
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.4), sharey=True)
    kinds = ((STRUCTURE, "Whole pages right, points"), (F1, "Boundary F1 times 100"),
             (COUNT, "Number of tables right, points"))  # fmt: skip
    labels = {"P1": "P1 rule", "P2": "P2 geometry", "P3": "P3 geometry + references",
              "P4": "P4 regression", "P3 references only": "References only",
              "usual count": "Control: votes for two", "P0 + bands": "Bands only"}  # fmt: skip
    for ax, (value, title) in zip(axes, kinds, strict=True):
        for y, n in enumerate(names[::-1]):
            e = d[f"{n} minus P0"]["averaged"][value]
            x, low, high = (100 * e[k] for k in ("difference", "low", "high"))
            ax.plot((low, high), (y, y), color=BLUE, lw=2, solid_capstyle="round")
            ax.plot(x, y, "o", color=BLUE, ms=8, mec="white", mew=1.5)
        ax.axvline(0, color=MUTED, lw=1)
        ax.set_yticks(range(len(names)), [labels[n] for n in names[::-1]])
        ax.set_title(title, fontsize=10, loc="left")
        plain(ax)
    fig.suptitle("Difference from M6b as reported, mean of printed and hand-drawn, "
                 "95% intervals over source groups", fontsize=9, x=0.01, ha="left")  # fmt: skip
    finish(fig, path)


def draw_counts(v: Division, name: str, path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(8, 2.8), sharey=True)
    pair = (("P0", "M6b", MUTED), (name, f"With {name}", BLUE))
    for ax, m in zip(axes, MATERIALS, strict=True):
        rows = v.at(EVERY, m)
        for k, (n, label, colour) in enumerate(pair):
            values = [int(v.got(n, w)[rows].sum()) for w in ("merged", "split")]
            at = np.arange(2) + (0.19 if k == 0 else -0.19)
            ax.barh(at, values, 0.34, color=colour, label=label)
            for y, x in zip(at, values, strict=True):
                ax.text(x + 0.6, y, str(x), va="center", fontsize=9)
        ax.set_yticks((0, 1), ("Tables merged", "Tables split"))
        ax.set_title(f"{m.capitalize()}, {len(rows)} pages", fontsize=10, loc="left")
        plain(ax)
    axes[1].legend(frameon=False, fontsize=9, loc="upper right")
    axes[0].set_xlabel("Pages"), axes[1].set_xlabel("Pages")
    finish(fig, path)


def draw_bands(d: dict[str, Any], path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(8, 3), sharey=True)
    for ax, value in zip(axes, (HALF, "boundary F1 @1%"), strict=True):
        ax.axhspan(1.0, 1.4, color=MUTED, alpha=0.15, lw=0)
        ax.set_ylim(-1.6, 1.5)
        ax.text(0, 1.2, "needed", va="center", fontsize=9)
        for way, colour, label, off in (("path", BLUE, "Bending path", -0.08),
                                        ("centre", AQUA, "Weighted centre", 0.08)):  # fmt: skip
            e = [d[f"P0 + {way} {n} minus P0"]["averaged"][value] for n in bd.COUNTS]
            x = np.arange(4) + off
            for a, r in zip(x, e, strict=True):
                ax.plot((a, a), (100 * r["low"], 100 * r["high"]), color=colour, lw=2)
            ax.plot(x, [100 * r["difference"] for r in e], "o", color=colour, ms=8, mec="white",
                    label=label)  # fmt: skip
        ax.axhline(0, color=MUTED, lw=1)
        ax.set_xticks(range(4), [str(n) for n in bd.COUNTS])
        ax.set_xlabel("Horizontal bands")
        ax.set_title(f"F1 at {value.split('@')[1]}, difference times 100", fontsize=10, loc="left")
        plain(ax)
    axes[1].legend(frameon=False, fontsize=9, loc="lower left", ncols=2)
    finish(fig, path)


def draw_numerics(n: dict[str, Any], path: Path) -> None:
    """The two pages of experiment 0018, read from maps made with five kinds of arithmetic."""
    pages = {"87": "Hand-drawn page, fold 1", "1146": "Printed page, fold 0"}
    ways = {"gpu, 8 bits": "GPU, half precision, 8 bits (reported)",
            "cpu half, 8 bits": "CPU imitating half precision, 8 bits",
            "cpu half, no rounding": "CPU imitating half precision, not rounded",
            "cpu, 8 bits": "CPU, full precision, 8 bits",
            "cpu, no rounding": "CPU, full precision, not rounded"}  # fmt: skip
    fig, ax = plt.subplots(figsize=(8, 2.7))
    for x, page in enumerate(pages):
        lines = n["precision, by page"][page]["lines per table"]
        for y, way in enumerate(list(ways)[::-1]):
            same = lines[way] == lines["gpu, 8 bits"]
            ax.plot(x, y, "o" if same else "D", color=BLUE if same else ORANGE, ms=9)
            words = " and ".join(map(str, lines[way]))
            ax.text(x + 0.06, y, f"{words} lines" + ("" if same else ", differs"),
                    va="center", fontsize=9)  # fmt: skip
    ax.set_yticks(range(len(ways)), list(ways.values())[::-1])
    ax.set_xticks((0, 1), list(pages.values()))
    ax.xaxis.tick_top()
    ax.set_xlim(-0.15, 1.6)
    ax.set_ylim(-0.6, len(ways) - 0.4)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, labelsize=9)
    finish(fig, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--timing", action="store_true", help="only measure time and memory")
    if parser.parse_args().timing:
        print(json.dumps(timing()))
        return
    v = Division()
    d = differences(v)
    decided = verdict(d)
    winner = decided["replaces the division of M6b"]
    fresh = subprocess.run([sys.executable, "-m", "htr_tables.experiments.partition_report",
                            "--timing"],
                           capture_output=True, text=True, check=True)  # fmt: skip
    result = {
        "label": "exploratory; settings chosen on inner folds; ideas came from outer folds",
        "means, printed and hand-drawn apart": means(v),
        "every method, all five folds": every_method(v),
        "differences": d,
        "conditions of extension 1.5.4": decided,
        "pages changed": {n: changed(v, n) for n in (*NEW, "P0 + bands")},
        "chosen": json.loads((RUNS / "selection.json").read_text("utf-8")),
        "anatomy": json.loads((RUNS / "anatomy.json").read_text("utf-8")),
        "numerics": numerics(),
        "cost": json.loads(fresh.stdout.splitlines()[-1]),
    }
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    draw_variants(d, FIGURES / "m6_division.png")
    draw_counts(v, winner or "P2", FIGURES / "m6_division_counts.png")
    draw_bands(d, FIGURES / "m6_bands.png")
    draw_numerics(result["numerics"], FIGURES / "m6_numerics.png")
    print(json.dumps(decided, indent=1))


if __name__ == "__main__":
    main()
