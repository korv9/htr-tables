"""Sprint 1.5.13, scored: does it matter which cells are annotated?

results    benchmark/annotation-v1.json
figures    docs/figures/annotation.png
"""

import json
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables import dates
from htr_tables.experiments import annotation_study as plan
from htr_tables.experiments import reading_study as study
from htr_tables.experiments import tuning_study
from htr_tables.experiments.date_results import Verdict, interval, judge_finnish
from htr_tables.files import read, write_whole

OUT = Path("benchmark/annotation-v1.json")
RANDOM = ("random", "random 2", "random 3")
COMPLETE = (0.05, 0.1)  # the time that could be booked ended during 25%


@lru_cache(1)
def said() -> tuple[dict[str, list[Verdict]], list[Any]]:
    """Verdicts of every set that was trained, on the Finnish judging cells, and these cells."""
    rows = study.targets()
    held = [rows[k] for k in sorted(tuning_study.held_back(), key=lambda k: rows[k].page)]
    made = {}
    for file in sorted(Path("runs/cloud").glob("learn-*/jobs/*.json")):
        for name, one in read(file)["value"]["sets"].items():
            made[name] = [judge_finnish(r.text, t)
                          for r, t in zip(held, one["said"][0], strict=True)]  # fmt: skip
    return made, held


def results() -> None:
    found, held = said()
    groups = [r.group for r in held]
    right = {n: np.array([bool(v.date) for v in vs], float) for n, vs in found.items()}
    texts = [study.targets()[k].text for k in plan.pool()]
    drawn = np.array([r.material == "hand-drawn" for r in held])
    ditto = np.array([dates.format_of(r.text) == 'dm"' for r in held])
    report: dict[str, Any] = {"pool": len(texts), "judged": len(held), "sets": {}, "ways": {}}
    for n, vs in found.items():
        chosen = plan.sets()[n]
        report["sets"][n] = {
            "cells": len(chosen), "unread digit": float(np.mean(["?" in texts[k] for k in chosen])),
            "source groups": len({study.targets()[plan.pool()[k]].group for k in chosen}),
            "dates": interval(right[n], groups),
            "letter error rate": dates.rate([v.edits for v in vs], [v.length for v in vs]),
            "hand-drawn tables": float(right[n][drawn].mean()),
            "ditto marks": float(right[n][ditto].mean()),
        }  # fmt: skip

    def mean(way: str) -> np.ndarray:
        """Of every judged cell, over the shares at which every way was trained."""
        return np.mean([right[f"{way} {s:.0%}"] for s in COMPLETE], axis=0)

    luck = np.mean([mean(w) for w in RANDOM], axis=0)
    best = max(float(mean(w).mean()) for w in RANDOM)
    for way in plan.WAYS:
        gap, level = interval(mean(way) - luck, groups), float(mean(way).mean())
        report["ways"][way] = {"mean of 5 and 10%": level, "minus random": gap,
                               "better than chance": bool(gap[1] > 0 and level > best)}  # fmt: skip
    whole = right["all 100%"].mean()
    report["within 1 point of all"] = [n for n in right if right[n].mean() >= whole - 0.01]
    write_whole(OUT, report)
    print(json.dumps({k: v for k, v in report.items() if k != "sets"}, indent=1))
    for n, v in report["sets"].items():
        print(n, v["cells"], np.round(100 * np.array(v["dates"]), 1), *(
            f"{k} {100 * v[k]:.1f}" for k in ("unread digit", "letter error rate",
                                              "hand-drawn tables", "ditto marks")))  # fmt: skip


def figures() -> None:
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import FIGURES, GREY
    from htr_tables.experiments.partition_report import finish, plain

    report = read(OUT)
    start = (
        100
        * read(Path("benchmark/tuning-v1.json"))["finnish"]["arms"]["published, plain"]["date"][0]
    )
    colours = {"spread": "#2a78d6", "unsure": "#eb6834", "varied": "#1baf7a", "both": "#4a3aa7"}
    fig, a = plt.subplots(figsize=(8, 4.2), dpi=130)

    def points(way: str) -> list[tuple[int, float]]:
        names = [n for n in report["sets"] if n.rsplit(" ", 1)[0] == way]
        return [(report["sets"][n]["cells"], 100 * report["sets"][n]["dates"][0]) for n in names]

    for way in RANDOM:
        a.plot(*zip(*points(way), strict=True), "-o", color=GREY, lw=1.2, ms=4,
               label="random, three draws" if way == "random" else None)  # fmt: skip
    for way, colour in colours.items():
        x, y = zip(*points(way), strict=True)
        a.plot(x, y, "-o", color=colour, lw=2, ms=6, label=way)
    ((n, v),) = points("all")
    a.plot(n, v, "D", color="black", ms=7)
    a.text(n, v + 0.8, f"all cells: {v:.0f}", ha="right", fontsize=9)
    a.axhline(start, color="#c9c9c4", ls="--", lw=1)
    a.text(200, start + 0.4, f"no training: {start:.0f}", fontsize=9)
    a.set_xscale("log")
    a.set_xticks([203, 406, 1016, 2032, 4063], ["203", "406", "1,016", "2,032", "4,063"])
    a.minorticks_off()
    a.set_ylim(55, 76)
    a.set_xlabel("Cells annotated (log scale). 300 steps of training for every point")
    a.set_title("1,073 Finnish cells of new source groups: dates right, plain, %", loc="left",
                fontsize=10)  # fmt: skip
    plain(a)
    a.grid(axis="y", color="#e6e6e3")
    a.legend(frameon=False, fontsize=9, loc="lower right")
    finish(fig, FIGURES / "annotation.png")


if __name__ == "__main__":
    {"results": results, "figures": figures}[sys.argv[1]]()
