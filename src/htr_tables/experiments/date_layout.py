"""Sprint 1.5.10.2: can knowledge of the form read dates better, without any training?

A date cell is cut, cleaned, divided into fields, read, and turned into day, month and year. Every
step can be changed alone. `guided` readers may write only what the calendar and the order of the
printed columns allow. Labels are used for scoring only.

develop    compare the ways on development cells
results    benchmark/dates-layout-v1.json, evaluation cells read once
figures    docs/figures/dates_layout*.png, cells of DARE only (CC BY 4.0)
"""

import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.cell_layout import WIDE, around_writing, dark, verticals
from htr_tables.crops import Recipe
from htr_tables.experiments import reading, worker
from htr_tables.experiments import reading_study as finnish_cells
from htr_tables.experiments.date_study import (
    CELLS,
    PER_VOLUME,
    SHARE,
    TOP,
    cells,
    of,
    picture,
    size_of,
)

FINNISH = "day month year"
READERS = ("fin", "lion", "tab")  # `ctc` cannot be guided in this way, and is the weakest
BOX, CLEAN = Recipe("box"), Recipe("box", tone=reading.CLEAN)
WAYS: dict[str, tuple[str, Recipe, str]] = {  # part of the cell, cut, how it is written down
    "lower": ("lower", BOX, ""),
    "lower, no rules": ("lower", CLEAN, ""),
    "tight": ("tight", BOX, ""),
    "tight, no rules": ("tight", CLEAN, ""),
    "fields": ("fields", CLEAN, ""),
    "lower, guided": ("lower", BOX, "form"),
    "lower, no rules, guided": ("lower", CLEAN, "form"),
    "tight, no rules, guided": ("tight", CLEAN, "form"),
    "lower, free": ("lower", BOX, "free"),
    "lower, any order": ("lower", BOX, "any"),
}


def corners(a: float, top: float, b: float, low: float) -> tuple[float, ...]:
    return tuple(map(float, (a, top, b, top, b, low, a, low)))


@lru_cache(8192)
def places(k: int, part: str) -> tuple[tuple[float, ...], ...]:
    """Boxes from left to right, found in the picture. A blank cell gives its lower part."""
    high, wide = size_of(k)
    lower = corners(0, round(TOP * high), wide, high)
    if part == "lower":
        return (lower,)
    shown = picture(k)
    if part == "tight":
        box = around_writing(shown, TOP)
        return (corners(*box),) if box else (lower,)
    usual = SHARE[cells()[k].kind]
    rules = [(a + b) / 2 / WIDE for a, b in verticals(dark(shown))]
    near = [r for r in rules if abs(r - usual) < 0.12]
    middle = round((min(near, key=lambda r: abs(r - usual)) if near else usual) * wide)
    made = []
    for a, b in ((0, middle), (middle, wide)):
        box = around_writing(shown[:, a:b], TOP)
        made.append(corners(a + box[0], box[1], a + box[2], box[3]) if box
                    else corners(a, round(TOP * high), b, high))  # fmt: skip
    return tuple(made)


def variant(layout: str, how: str) -> str:
    """`form`: guided by the order on the form. `any`: guided, order not known. `free`: neither,
    but searched as widely as the guided ones."""
    return {"form": f"guided {layout}", "any": "guided any", "free": "free", "": ""}[how]


def ways(reader: str) -> list[str]:
    """Two controls are paid for with the best reader only."""
    return [w for w, (_, _, how) in WAYS.items() if reader == "fin" or how in ("", "form")]


def wanted(reader: str, way: str, which: Sequence[int]) -> list[tuple[str, Recipe, list[Any]]]:
    part, recipe, how = WAYS[way]
    asked: dict[str, list[Any]] = {}
    for k in which:
        asked.setdefault(variant(cells()[k].layout, how), []).extend(
            (k, list(b)) for b in places(k, part)
        )
    return [(v, recipe, p) for v, p in asked.items()]


def answers(reader: str, way: str, which: Sequence[int], done: Mapping[str, Any]) -> list[Any]:
    """[text, confidence, least sure]; fields are joined and as sure as the worse one."""
    part, recipe, how = WAYS[way]
    found = []
    for k in which:
        v = variant(cells()[k].layout, how)
        got = [done[reading.name_of(reader, v, asdict(recipe), (k, list(b)))] or ["", 0.0, 0.0]
               for b in places(k, part)]  # fmt: skip
        found.append([" ".join(g[0] for g in got).strip(), min(g[1] for g in got),
                      min(g[2] for g in got)])  # fmt: skip
    return found


# --- Finnish cells -------------------------------------------------------------------------------


def dated(role: str, per_page: int | None = None) -> list[int]:
    """Cells with a whole date. `per_page` gives the sample of Sprint 1.5.7."""
    from htr_tables import dates

    rows = finnish_cells.of(role) if per_page is None else finnish_cells.sample(role, per_page)
    return [k for k in rows if dates.date_of(finnish_cells.targets()[k].text)]


def finnish_way(reader: str, how: str, clean: bool) -> tuple[str, Recipe]:
    """The cut of Sprint 1.5.7. `tab` was not in it, and takes that of `fin`."""
    plain, recipe = finnish_cells.chosen("fin" if reader == "tab" else reader)
    if clean:
        recipe = Recipe(**{**asdict(recipe), "tone": reading.CLEAN})
    return (variant(FINNISH, how) or plain), recipe


def finnish_wanted(
    reader: str, how: str, clean: bool, which: Sequence[int]
) -> list[tuple[str, Recipe, list[Any]]]:
    v, recipe = finnish_way(reader, how, clean)
    return [(v, recipe, finnish_cells.places(which, "A"))]


def finnish_answers(
    reader: str, how: str, clean: bool, which: Sequence[int], done: Mapping[str, Any]
) -> list[Any]:
    v, recipe = finnish_way(reader, how, clean)
    return finnish_cells.answers(reader, v, recipe, which, "A", done)


def finnish_sample() -> list[int]:
    """Evenly over the records of every page of the evaluation folds."""
    return dated("evaluation", finnish_cells.PER_PAGE)


# --- jobs ----------------------------------------------------------------------------------------

FINNISH_WAYS = (("", False), ("", True), ("form", False), ("form", True), ("free", False),
                ("any", False))  # fmt: skip


FROZEN = {"fin": ("lower, guided", "lower, any order", "lower, free"),
          "lion": ("lower, guided",), "tab": ("lower, guided",)}  # fmt: skip


def plan_of(name: str) -> tuple[worker.Job, ...]:
    what = name.split("-")[1]
    if what == "guide":  # drawn dates: do the weights and the guide work on the machine?
        texts = ["39 16/9", "1866 14/4", "17 30/8"]
        which = [[r, v] for r in ("tab", "fin") for v in ("", "guided year day month")]
        return (worker.Job("read-drawn", {"texts": texts, "readers": which}),)
    if what == "ways":
        some, old = of("development", PER_VOLUME), dated("development", finnish_cells.PER_PAGE)
        made: list[worker.Job] = []
        for r in READERS:
            asked = [w for way in ways(r) for w in wanted(r, way, some)]
            made += reading.jobs_for(r, asked, most=10**6, dataset=CELLS)
        for r in ("fin", "lion", "tab"):
            more = [
                w
                for g, c in FINNISH_WAYS
                if r == "fin" or g in ("", "form")
                for w in finnish_wanted(r, g, c, old)
            ]
            made += reading.jobs_for(r, more, most=10**6)
        return tuple(made)
    if what in ("layout", "layoutfinnish"):  # frozen in extension 1.5.10.2
        made = []
        for r in READERS:
            if what == "layout":
                asked = [w for way in FROZEN[r] for w in wanted(r, way, of("evaluation"))]
                made += reading.jobs_for(r, asked, most=400, dataset=CELLS)
            elif r == "fin":  # the others would go past the limit for these runs
                asked = finnish_wanted(r, "form", False, finnish_sample())
                made += reading.jobs_for(r, asked, most=400)
        return tuple(made)
    raise SystemExit(f"nothing called {name}")


def develop() -> None:
    from htr_tables.experiments.date_results import judge, judge_finnish

    some, done = of("development", PER_VOLUME), reading.known(dataset=CELLS)
    for r in READERS:
        for way in ways(r):
            got = answers(r, way, some, done)
            v = [judge(cells()[k], g[0]) for k, g in zip(some, got, strict=True)]
            birth = np.array([cells()[k].kind == "birth" for k in some])
            right, loose = (np.array([getattr(x, n) for x in v]) for n in ("date", "loose"))
            print(f"{r:5s} {way:26s} {100 * right.mean():5.1f} loose {100 * loose.mean():5.1f} "
                  f"birth {100 * right[birth].mean():5.1f} "
                  f"death {100 * right[~birth].mean():5.1f}")  # fmt: skip
    old, seen = dated("development", finnish_cells.PER_PAGE), reading.known()
    for r in ("fin", "lion", "tab"):
        for g, c in FINNISH_WAYS:
            if r != "fin" and g not in ("", "form"):
                continue
            got = finnish_answers(r, g, c, old, seen)
            right = np.array([judge_finnish(finnish_cells.targets()[k].text, a[0]).date
                              for k, a in zip(old, got, strict=True)])  # fmt: skip
            print(f"{r:5s} Finnish {g or 'plain':5s} clean {c} {100 * right.mean():5.1f}")


def pair(a: np.ndarray, b: np.ndarray, groups: Sequence[str]) -> dict[str, Any]:
    """`a` against `b`, both right or wrong cell by cell. In points."""
    from htr_tables.bootstrap import compare

    c = compare(a.astype(float).tolist(), b.astype(float).tolist(), list(groups))
    return {"points": [100 * v for v in (c.difference, c.low, c.high)],
            "mended": int((a & ~b).sum()), "broken": int((~a & b).sum()),
            "both right": int((a & b).sum()), "both wrong": int((~a & ~b).sum())}  # fmt: skip


def voted(many: Sequence[Sequence[Any]]) -> list[Any]:
    """What most readers wrote; without agreement the surest one."""
    made = []
    for row in zip(*many, strict=True):
        texts = [r[0] for r in row]
        made.append(max(row, key=lambda r: (texts.count(r[0]), r[1])))
    return made


def outcomes() -> dict[str, dict[str, Any]]:
    """Set, then way: answers and verdicts on evaluation cells."""
    from htr_tables.experiments.date_results import judge, judge_finnish

    which, done = of("evaluation"), reading.known(dataset=CELLS)
    old, seen = finnish_sample(), reading.known()
    ways_ = {f"{r}, {w}": answers(r, w, which, done) for r in READERS for w in FROZEN[r]}
    for r in ("fin", "lion"):
        ways_[f"{r}, plain"] = answers(r, "lower", which, done)
    ways_["vote of three, guided"] = voted([ways_[f"{r}, lower, guided"] for r in READERS])
    made = {"swedish": {n: (g, [judge(cells()[k], a[0]) for k, a in zip(which, g, strict=True)])
                        for n, g in ways_.items()}}  # fmt: skip
    ways_ = {f"{r}, plain": finnish_answers(r, "", False, old, seen) for r in ("fin", "lion")}
    for r in READERS:
        try:
            ways_[f"{r}, lower, guided"] = finnish_answers(r, "form", False, old, seen)
        except KeyError:
            print(f"{r} has not read the Finnish cells guided")
    texts = [finnish_cells.targets()[k].text for k in old]
    made["finnish"] = {n: (g, [judge_finnish(t, a[0]) for t, a in zip(texts, g, strict=True)])
                       for n, g in ways_.items()}  # fmt: skip
    return made


def results() -> None:
    from htr_tables.date_norm import guess_layout, record, understood
    from htr_tables.experiments.date_quality import flagged
    from htr_tables.experiments.date_results import interval
    from htr_tables.experiments.reading_results import auroc
    from htr_tables.files import write_whole

    which, old, report = of("evaluation"), finnish_sample(), dict[str, Any]()
    groups = {"swedish": [cells()[k].volume for k in which],
              "finnish": [finnish_cells.targets()[k].group for k in old]}  # fmt: skip
    layouts = {"swedish": [cells()[k].layout for k in which], "finnish": [FINNISH] * len(old)}
    for name, ways_ in outcomes().items():
        right = {n: np.array([v.date for v in vs]) for n, (_, vs) in ways_.items()}
        rows: dict[str, Any] = {}
        for n, (got, vs) in ways_.items():
            sure, bad = np.array([g[1] for g in got]), ~right[n]
            whole = [bool(record(g[0], lay).normalized_date)
                     for g, lay in zip(got, layouts[name], strict=True)]  # fmt: skip
            rows[n] = {"date": interval(right[n].astype(float), groups[name]),
                       **{p: interval(np.array([np.nan if (x := getattr(v, p)) is None else x
                                                for v in vs], float), groups[name])
                          for p in ("day", "month", "year")},
                       "AUROC of confidence": auroc(sure, right[n]),
                       "nothing written": sum(not g[0] for g in got),
                       "wrong": int(bad.sum()),
                       "wrong but looks like a date": int(np.array(whole)[bad].sum()),
                       }  # fmt: skip
        pairs = [("fin, lower, guided", "fin, plain"), ("lion, lower, guided", "lion, plain"),
                 ("fin, lower, guided", "fin, lower, free"),
                 ("fin, lower, any order", "fin, lower, guided"),
                 ("vote of three, guided", "fin, lower, guided")]  # fmt: skip
        report[name] = {"cells": len(groups[name]), "groups": len(set(groups[name])), "ways": rows,
                        "pairs": {f"{a} minus {b}": pair(right[a], right[b], groups[name])
                                  for a, b in pairs if a in right and b in right}}  # fmt: skip
    ways_ = outcomes()["swedish"]
    texts = [g[0] for g in ways_["fin, lower, any order"][0]]
    guess = [guess_layout(t) for t in texts]
    report["order told from the text alone"] = [
        sum(g == lay for g, lay in zip(guess, layouts["swedish"], strict=True)),
        len(guess),
    ]
    plain = [g[0] for g in ways_["fin, plain"][0]]
    old_right = np.array([v.date for v in ways_["fin, plain"][1]])
    parser = np.array([understood(t, cells()[k].layout) == cells()[k].truth
                       for t, k in zip(plain, which, strict=True)])  # fmt: skip
    report["better parser alone"] = pair(parser | old_right, old_right, groups["swedish"])
    good = np.array([v.date for v in ways_["fin, lower, guided"][1]])
    flags = [flagged(k) for k in which]
    report["guided by flag"] = {
        f: [int(good[[i for i, x in enumerate(flags) if f in x]].sum()), sum(f in x for x in flags)]
        for f in ("blank", "shifted", "writing above", "crossed")}  # fmt: skip
    lost = [i for i, x in enumerate(flags) if {"blank", "shifted"} & set(x)]
    got = ways_["fin, lower, guided"][0]
    report["blank or shifted: a date all the same"] = [
        sum(bool(record(got[i][0], layouts["swedish"][i]).normalized_date) for i in lost),
        len(lost),
    ]
    write_whole(Path("benchmark/dates-layout-v1.json"), report)
    import json

    print(json.dumps(report, indent=1))


def figures() -> None:
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY
    from htr_tables.experiments.date_study import order
    from htr_tables.experiments.date_views import CREDIT, given
    from htr_tables.experiments.partition_report import finish, plain
    from htr_tables.files import read

    report = read(Path("benchmark/dates-layout-v1.json"))
    names = {"fin, plain": "fin, as published", "fin, lower, free": "fin, wider search only",
             "fin, lower, any order": "fin, guided, form not known",
             "fin, lower, guided": "fin, guided", "lion, plain": "lion, as published",
             "lion, lower, guided": "lion, guided", "tab, lower, guided": "tab, guided",
             "vote of three, guided": "Vote of the three guided"}  # fmt: skip
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), dpi=130, sharey=True)
    for a, part in zip(axes, ("swedish", "finnish"), strict=True):
        rows = report[part]["ways"]
        for y, n in enumerate(reversed(names)):
            if n not in rows:
                a.text(1, y, "not read", va="center", fontsize=8, color=GREY)
                continue
            v, low, high = (100 * x for x in rows[n]["date"])
            colour = BLUE if "guided" in names[n] else GREY
            a.plot((low, high), (y, y), color=colour, lw=2)
            a.plot(v, y, "o", color=colour, ms=7)
            a.text(v, y + 0.2, f"{v:.0f}", ha="center", fontsize=9)
        a.set_yticks(range(len(names)), list(names.values())[::-1], fontsize=9)
        a.set_ylim(-0.5, len(names) - 0.3)
        a.set_xlim(0, 100)
        kind = "Swedish, DARE" if part == "swedish" else "Finnish, folds 2 and 3"
        a.set_title(f"{kind}, {report[part]['cells']} cells: dates right, % (95%)", loc="left",
                    fontsize=10)  # fmt: skip
        plain(a)
    finish(fig, FIGURES / "dates_layout.png")

    which, found = of("evaluation"), outcomes()["swedish"]
    (old, a), (new, b) = found["fin, plain"], found["fin, lower, guided"]
    kinds: dict[str, list[int]] = {"Mended": [], "Wrong before\nand after": [],
                                   "Nothing before,\na date now": []}  # fmt: skip
    for i in sorted(range(len(which)), key=lambda i: order(cells()[which[i]].id)):
        k = ("Mended" if b[i].date and not a[i].date
             else "Nothing before,\na date now" if not old[i][0] and new[i][0]
             else "Wrong before\nand after" if not b[i].date else "")  # fmt: skip
        if k and len(kinds[k]) < 6:
            kinds[k].append(i)
    fig, grid = plt.subplots(3, 6, figsize=(11, 6.2), dpi=110)
    for line, (kind, some) in zip(grid, kinds.items(), strict=True):
        for at, a_ in enumerate(line):
            a_.set_axis_off()
            if at < len(some):
                i = some[at]
                a_.imshow(given(which[i]), aspect="auto")
                a_.set_title(f"label {cells()[which[i]].label}\nplain: {old[i][0] or '(nothing)'}"
                             f"\nguided: {new[i][0]} ({new[i][1]:.2f})", fontsize=8,
                             loc="left")  # fmt: skip
        line[0].text(-0.12, 0.5, kind, transform=line[0].transAxes, ha="right", va="center")
    fig.text(0.5, 0.01, "First by hash, as the reader fin sees them. In brackets: confidence. "
             + CREDIT, ha="center", fontsize=8, color=GREY)  # fmt: skip
    fig.subplots_adjust(left=0.13, right=0.99, top=0.91, bottom=0.05, hspace=0.6, wspace=0.12)
    fig.savefig(FIGURES / "dates_layout_examples.png")


if __name__ == "__main__":
    {"develop": develop, "results": results, "figures": figures}[sys.argv[1]]()
