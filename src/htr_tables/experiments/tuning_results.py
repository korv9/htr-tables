"""Sprint 1.5.11, scored: the trained arms against the untouched reader, with and without guide.

results    benchmark/tuning-v2.json (v1: before the arm `whole` was trained again)
figures    docs/figures/tuning*.png, cells of DARE only (CC BY 4.0)
"""

import json
import sys
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables import dates
from htr_tables.experiments import reading, tuning_study
from htr_tables.experiments import reading_study as study
from htr_tables.experiments.date_layout import pair
from htr_tables.experiments.date_results import Verdict, interval, judge, judge_finnish
from htr_tables.experiments.date_study import CELLS, cells, of
from htr_tables.experiments.reading_results import auroc
from htr_tables.files import read, write_whole

OUT = Path("benchmark/tuning-v2.json")
WAYS = ("plain", "guided")
Answers = dict[str, tuple[list[Any], list[Verdict]]]  # arm and way, then answers and verdicts


def runs() -> dict[str, dict[str, Any]]:
    return {arm: read(file) for arm, file in tuning_study.sources().items()}


def _answers(arm: str, dataset: str, way: str) -> dict[tuple[Any, ...], Any]:
    """Row of the picture and polygon, then text and confidence."""
    if arm == "published" and dataset == CELLS:  # read in Sprints 1.5.10 and 1.5.10.2
        from htr_tables.experiments import date_layout

        name = "lower, guided" if way == "guided" else "lower"
        got = date_layout.answers("fin", name, of("evaluation"), reading.known(dataset=CELLS))
        return {(k,): g for k, g in zip(of("evaluation"), got, strict=True)}
    found: dict[tuple[Any, ...], Any] = {}
    for one in runs()[arm]["value"]["reads"]:
        if one["dataset"] == dataset and one["variant"].startswith("guided") == (way == "guided"):
            places = [(k, p) for k, polygons in one["pages"] for p in polygons]
            for (k, p), a in zip(places, one["cells"], strict=True):
                found[(k,) if dataset == CELLS else (k, *p)] = a or ["", 0.0, 0.0]
    return found


@lru_cache(1)
def outcomes() -> dict[str, Answers]:
    rows, which, held = study.targets(), of("evaluation"), tuning_study.held_back()
    made: dict[str, Answers] = {"finnish": {}, "swedish": {}}
    for arm in (
        *(a for a in tuning_study.ARMS if a in runs()),
        *(a for a in runs() if "half" in a),
    ):
        for way in WAYS:
            name = f"{arm}, {way}"
            table = _answers(arm, reading.IMAGES, way)
            got = [table[(rows[k].page, *rows[k].polygon)] for k in held]
            said = [judge_finnish(rows[k].text, g[0]) for k, g in zip(held, got, strict=True)]
            made["finnish"][name] = (got, said)
            table = _answers(arm, CELLS, way)
            got = [table[(k,)] for k in which]
            said = [judge(cells()[k], g[0]) for k, g in zip(which, got, strict=True)]
            made["swedish"][name] = (got, said)
    return made


def groups() -> dict[str, list[str]]:
    return {"finnish": [study.targets()[k].group for k in tuning_study.held_back()],
            "swedish": [cells()[k].volume for k in of("evaluation")]}  # fmt: skip


def parts() -> dict[str, dict[str, np.ndarray]]:
    """Kinds of judging cells. `new date`: no learning cell has this text."""
    rows, held = study.targets(), tuning_study.held_back()
    learned = [
        dates.date_of(rows[k].text) for k in study.of("evaluation") if "?" not in rows[k].text
    ]
    days = {(d.day, d.month) for d in learned if d}
    years = {d.year[-2:] for d in learned if d and d.year.isdigit()}
    whole = [dates.date_of(rows[k].text) for k in held]
    form = np.array([dates.FORMATS[dates.format_of(rows[k].text)] for k in held])
    found = {f: form == f for f in sorted(set(form))}
    found["day and month seen in learning"] = np.array(
        [d is not None and (d.day, d.month) in days for d in whole])  # fmt: skip
    found["day and month never seen"] = ~found["day and month seen in learning"]
    dated = np.array([d is not None and d.year.isdigit() for d in whole])
    found["year never seen"] = dated & np.array(
        [d is None or d.year[-2:] not in years for d in whole]
    )
    found["year seen"] = dated & ~found["year never seen"]
    for m in sorted({rows[k].material for k in held}):
        found[f"{m} table"] = np.array([rows[k].material == m for k in held])
    truth = [cells()[k].truth for k in of("evaluation")]
    kind = np.array([cells()[k].kind for k in of("evaluation")])
    return {"finnish": found, "swedish": {
        "date of birth": kind == "birth", "date of death (month word)": kind == "death",
        "year of birth never seen": np.array([bool(t.year) and t.year.zfill(2) not in years
                                              for t in truth])}}  # fmt: skip


def results() -> None:
    names, report = groups(), dict[str, Any]()
    for part, table in outcomes().items():
        right = {n: np.array([v.date for v in vs]) for n, (_, vs) in table.items()}
        rows = {}
        for n, (got, vs) in table.items():
            sure = np.array([g[1] for g in got])

            def flag(p: str, vs: list[Verdict] = vs) -> np.ndarray:
                return np.array([np.nan if (x := getattr(v, p)) is None else x for v in vs], float)

            rows[n] = {**{p: interval(flag(p), names[part]) for p in ("date", "exact", "day",
                                                                    "month", "year")},
                       "character error rate": dates.rate([v.edits for v in vs],
                                                          [v.length for v in vs]),
                       "digit error rate": dates.rate([v.digit_edits for v in vs],
                                                      [v.digit_length for v in vs]),
                       "AUROC of confidence": auroc(sure, right[n]),
                       "mean confidence": float(sure.mean()),
                       "by part": {k: [int(u.sum()), float(right[n][u].mean())]
                                   for k, u in parts()[part].items() if u.any()}}  # fmt: skip
        pairs = {f"{a}, {w} minus published, {w}": pair(
                     right[f"{a}, {w}"], right[f"published, {w}"], names[part])
                 for a in runs() if a != "published" for w in WAYS}  # fmt: skip
        report[part] = {"cells": len(names[part]), "groups": len(set(names[part])),
                        "arms": rows, "pairs": pairs}  # fmt: skip
    report["training"] = {
        a: {k: v for k, v in r["value"].items() if k != "reads"} | {"seconds": r["seconds"]}
        for a, r in runs().items()}  # fmt: skip
    write_whole(OUT, report)
    print(json.dumps({p: {"pairs": report[p]["pairs"],
                          "date": {n: v["date"] for n, v in report[p]["arms"].items()}}
                      for p in ("finnish", "swedish")}, indent=1))  # fmt: skip


def figures() -> None:
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY
    from htr_tables.experiments.date_study import order
    from htr_tables.experiments.date_views import CREDIT, given
    from htr_tables.experiments.partition_report import finish, plain

    report, arms = read(OUT), {"published": "Published", "decoder, half": "Half-way weights",
                               "decoder": "Trained on Finnish dates"}  # fmt: skip
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.4), dpi=130, width_ratios=(1, 1, 0.9))
    for a, part in zip(axes, ("finnish", "swedish"), strict=False):
        for y, arm in enumerate(reversed(arms)):
            for way, colour, up in (("plain", GREY, -0.14), ("guided", BLUE, 0.14)):
                v, low, high = (100 * x for x in report[part]["arms"][f"{arm}, {way}"]["date"])
                a.plot((low, high), (y + up,) * 2, color=colour, lw=2)
                a.plot(v, y + up, "o", color=colour, ms=7, label=way if y == 0 else None)
                a.text(high + 1.5, y + up, f"{v:.0f}", va="center", fontsize=9)
        a.set_yticks(range(3), list(arms.values())[::-1] if part == "finnish" else [""] * 3)
        a.set_xlim(0, 100)
        a.set_ylim(-0.5, 2.5)
        cells_ = report[part]["cells"]
        kind = "Finnish cells" if part == "finnish" else "Swedish cells (DARE)"
        a.set_title(f"{kind}, {cells_}: dates right, % (95%)", loc="left", fontsize=10)
        plain(a)
    axes[0].legend(frameon=False, fontsize=9, loc="lower left")
    curve = np.array([[r[0], 100 * r[2]] for r in report["training"]["decoder"]["curve"]])
    axes[2].plot(*curve.T, "-o", color=GREY, lw=2, ms=5)
    axes[2].text(5, curve[-1, 1] - 1.6, f"{curve[-1, 1]:.0f}", ha="center", va="top", fontsize=9)
    axes[2].text(0, curve[0, 1] + 1.2, f"{curve[0, 1]:.0f}", ha="center", fontsize=9)
    axes[2].set(xlabel="Epochs of 3,927 cells", ylim=(50, 80), xlim=(-0.4, 5.4))
    axes[2].set_title("457 check cells, plain: dates right, %", loc="left", fontsize=10)
    plain(axes[2])
    finish(fig, FIGURES / "tuning.png")

    which, found = of("evaluation"), outcomes()["swedish"]
    readers = [found[f"{arm}, guided"] for arm in arms]
    good = np.array([[bool(v.date) for v in said] for _, said in readers])
    kinds = {"Forgotten, and\nback half-way": good[0] & good[1] & ~good[2],
             "Mended by\nhalf-way weights": ~good[0] & good[1],
             "Broken by\nhalf-way weights": good[0] & ~good[1]}  # fmt: skip
    fig, grid = plt.subplots(3, 6, figsize=(12, 7), dpi=110)
    for line, (kind, use) in zip(grid, kinds.items(), strict=True):
        some = sorted(np.flatnonzero(use), key=lambda i: order(cells()[which[i]].id))[:6]
        for at, a in enumerate(line):
            a.set_axis_off()
            if at < len(some):
                i = some[at]
                a.imshow(given(which[i]), aspect="auto")
                said = [f"{n}: {got[i][0] or '(nothing)'} ({got[i][1]:.2f})"
                        for n, (got, _) in zip(("published", "half", "trained"), readers,
                                               strict=True)]  # fmt: skip
                a.set_title("\n".join([f"label {cells()[which[i]].label}", *said]), fontsize=8,
                            loc="left")  # fmt: skip
        line[0].text(-0.1, 0.5, f"{kind}\n{use.sum()} of {len(which)}", ha="right", va="center",
                     transform=line[0].transAxes)  # fmt: skip
    fig.text(0.5, 0.01, "First by hash, as the reader sees them; all three guided. In brackets: "
             "confidence. " + CREDIT, ha="center", fontsize=8, color=GREY)  # fmt: skip
    fig.subplots_adjust(left=0.13, right=0.99, top=0.91, bottom=0.05, hspace=0.62, wspace=0.12)
    fig.savefig(FIGURES / "tuning_examples.png")


COMMANDS: dict[str, Callable[[], None]] = {"results": results, "figures": figures}

if __name__ == "__main__":
    COMMANDS[sys.argv[1]]()
