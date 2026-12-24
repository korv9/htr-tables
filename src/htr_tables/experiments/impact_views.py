"""Review queue, figures and pages of the impact study.

figures    docs/figures/impact_*.png, from the stored results and open cells of DARE
demo       docs/research/impact-review/demo.html: which cells to check first (DARE, CC BY 4.0)
private    runs/impact-review/private: the same page and a gallery of Finnish cells. RESTRICTED
queue      runs/impact-review/queue-*.jsonl, in the format of integration.md beside the demo
"""

import base64
import json
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from htr_tables import impact
from htr_tables.experiments import impact_data
from htr_tables.experiments import impact_study as study
from htr_tables.experiments.baseline_report import AQUA
from htr_tables.experiments.cell_report import BLUE, GREY, ORANGE, RED
from htr_tables.experiments.impact_data import HERE
from htr_tables.experiments.impact_study import Record, part
from htr_tables.experiments.partition_report import finish, plain
from htr_tables.files import write_bytes_whole
from htr_tables.impact import OTHER, UNREADABLE

FIGURES = HERE / "docs" / "figures"
PAGES = HERE / "docs" / "research" / "impact-review"
PRIVATE = HERE / "runs" / "impact-review" / "private"
CREDIT = "Cells: DARE, death registers 1918 to 1920, CC BY 4.0"
CONTRACT = "htr-tables/review-priority/1"
SHOWN = 36  # cells on a page
LINE = {"B1": ORANGE, "B1+": "#8a6d00", "B4": GREY, "B5": AQUA, "B6": BLUE, "B7": "#8250df",
        "B8": "#1f2328"}  # fmt: skip


# --- the queue -----------------------------------------------------------------------------------


def reasons(name: str, r: Record, placed: float) -> list[str]:
    """Why a cell is worth a look, in words, from the signals alone."""
    if not r.cell:
        return ["no cell was found for this field"]
    made, said = [], part(r.said, r.kind)
    if said == UNREADABLE:
        made.append(f"no usable {study.wanted(r.kind)} was read")
    other = {str(v) for n in study.POOL[name][1:]
             if (v := part(r.value(n), r.kind)) not in (said, UNREADABLE)}  # fmt: skip
    if said != UNREADABLE and other:
        made.append(f"readers disagree: {said} or {' or '.join(sorted(other))}")
    if placed < 0.5:
        made.append("its place in the table is doubtful")
    if r.reads["fin"][1] < 0.8:
        made.append("low confidence")
    return made or ["nothing speaks against this value"]


def queue(name: str, old: Sequence[Record], new: Sequence[Record]) -> list[dict[str, Any]]:
    """Cells in the order in which to check them. Holds nothing from the annotation of `new`."""
    faith, risk = study.beliefs(name, old, new), study.risks(name, old, new)
    main = "B6" if name == "register" else "B5"
    made = []
    for rank, k in enumerate(study.order(name, new, risk[main]).tolist(), 1):
        r = new[k]
        p = impact.grouped(study.pool(name, r, k, faith), study.meanings(r))
        said = part(r.said, r.kind)
        odd = r.odd and faith.placed[k] < 0.5
        made.append({
            "contract": CONTRACT, "rank": rank, "cell": r.id, "page": r.page,
            "field": {"kind": r.kind, "part": study.wanted(r.kind)},
            "reading": {"text": r.reads["fin"][0], "reader": "fin",
                        "confidence": round(r.reads["fin"][1], 4)},
            "value": None if said == UNREADABLE else said,
            "alternatives": [{"value": v, "chance": round(c, 4)}
                             for v, c in sorted(p.items(), key=lambda i: -i[1])
                             if v not in (OTHER, UNREADABLE)],
            "chance": {"value": round(p.get(said, 0.0), 4),
                       "place": round(float(faith.placed[k]), 4),
                       "unknown": round(p.get(OTHER, 0.0) + p.get(UNREADABLE, 0.0), 4)},
            "risk": round(float(risk[main][k]), 4), "reasons": reasons(name, r, faith.placed[k]),
            "action": "check the columns of the page" if odd else "check the cell",
            "verified": False})  # fmt: skip
    return made


def write_queues() -> None:
    for name, of in study.SETS.items():
        rows = queue(name, of("development"), of("evaluation"))
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        write_bytes_whole(HERE / "runs" / "impact-review" / f"queue-{name}.jsonl", text.encode())


# --- figures -------------------------------------------------------------------------------------


def _results() -> dict[str, Any]:
    return dict(json.loads(study.OUT.read_bytes()))


def draw_budget(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 3, figsize=(13, 4.3), sharey=True)
    titles = {"register": "Finnish registers, all errors", "register, silent":
              "Finnish registers, silent errors only", "swedish": "Swedish date cells"}  # fmt: skip
    for ax, (name, title) in zip(axes, titles.items(), strict=True):
        v = d[name]
        x = [100 * q for q in study.BUDGETS]
        ax.plot([0, 100], [0, 100], color="#d0d7de", lw=1.5)
        ax.text(40, 33, "random", color=GREY, fontsize=8.5)
        for s in ("B8", "B1", "B1+", "B4", "B5", "B6"):
            if s not in v["strategies"] or (s == "B1+" and name == "register, silent"):
                continue
            by = v["strategies"][s]["budgets"]
            found = [by[str(q)]["share found"] for q in study.BUDGETS]
            y = [100 * (c[0] if isinstance(c, list) else c) for c in found]
            ax.plot(x, y, "--" if s in ("B8", "B1+") else "-", color=LINE[s], lw=1.8,
                    marker="o", ms=3.5, label=f"{s} {study.NAMES[s]}")  # fmt: skip
        ax.set_title(f"{title}\n{v['consequential']:,} of {v['records']:,} records", loc="left",
                     fontsize=10)  # fmt: skip
        ax.set_xlabel("records checked, %")
        ax.set_xlim(0, 52)
        ax.set_ylim(0, 103)
        plain(ax)
    axes[0].set_ylabel("consequential errors found, %")
    figure.legend(*axes[0].get_legend_handles_labels(), frameon=False, fontsize=9, ncols=6,
                  loc="lower center")  # fmt: skip
    figure.tight_layout(rect=(0, 0.07, 1, 1))
    figure.savefig(path, dpi=130)
    plt.close(figure)


def _kept_risk(name: str, use: np.ndarray | None) -> dict[str, np.ndarray]:
    old, rows = study.SETS[name]("development"), study.SETS[name]("evaluation")
    risk = study.risks(name, old, rows)
    use = np.ones(len(rows), bool) if use is None else use
    some = [r for r, u in zip(rows, use, strict=True) if u]
    wrong = study.consequential(some)
    return {s: wrong[study.order(name, some, v[use])[::-1]].cumsum() / np.arange(1, len(some) + 1)
            for s, v in risk.items()}  # fmt: skip


def draw_coverage(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 3, figsize=(13, 3.6))
    rows = study.register("evaluation")
    sets = (("register", None, "register", "Finnish, all"),
            ("register", study.silent(rows), "register, silent", "Finnish, value given"),
            ("swedish", None, "swedish", "Swedish"))  # fmt: skip
    for ax, (name, use, key, title) in zip(axes, sets, strict=True):
        for s, y in _kept_risk(name, use).items():
            if s not in ("B1", "B4", "B5", "B6"):
                continue
            x = 100 * np.arange(1, len(y) + 1) / len(y)
            start = max(20, len(y) // 50)
            area = d[key]["strategies"][s]["risk area"]
            ax.plot(x[start:], 100 * y[start:], color=LINE[s], lw=1.6,
                    label=f"{s} {study.NAMES[s]} ({area:.3f})")  # fmt: skip
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_xlabel("records kept without checking, %")
        ax.set_ylim(0, None)
        ax.legend(frameon=False, fontsize=8, title="area under the curve", title_fontsize=8)
        plain(ax)
    axes[0].set_ylabel("consequential errors among them, %")
    finish(figure, path)


def draw_confidence(path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.6))
    edges = [0, 0.5, 0.8, 0.9, 0.95, 0.99, 1.0001]
    names = ["<0.5", "0.5–0.8", "0.8–0.9", "0.9–0.95", "0.95–0.99", "≥0.99"]
    for ax, name in zip(axes, study.SETS, strict=True):
        rows = [r for r in study.SETS[name]("evaluation") if r.cell]
        at = np.digitize([r.reads["fin"][1] for r in rows], edges[1:-1])
        nothing = np.array([part(r.said, r.kind) == UNREADABLE for r in rows])
        read, place = np.array([study.misread(r) for r in rows]), np.array(
            [r.misplaced for r in rows])  # fmt: skip
        below = np.zeros(6)
        for what, colour, label in ((nothing, GREY, "no usable value"),
                                    (read & ~nothing, ORANGE, "wrong value"),
                                    (place & ~read, BLUE, "right value, wrong place")):  # fmt: skip
            share = np.array([100 * what[at == k].mean() if (at == k).any() else 0
                              for k in range(6)])  # fmt: skip
            ax.bar(range(6), share, 0.72, below, color=colour, edgecolor="white", label=label)
            below += share
        ax.set_xticks(range(6), [f"{n}\nn = {(at == k).sum():,}" for k, n in enumerate(names)],
                      fontsize=8.5)  # fmt: skip
        title = {"register": "Finnish registers, automatic chain",
                 "swedish": "Swedish date cells, ready-cut"}[name]  # fmt: skip
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_xlabel("confidence of the reader")
        ax.set_ylim(0, 100)
        plain(ax)
    axes[0].set_ylabel("records, %")
    axes[0].legend(frameon=False, fontsize=9)
    finish(figure, path)


def draw_meaning(path: Path) -> None:
    """Letters against meaning, and the two entropies of one reader."""
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.9))
    for k, name in enumerate(study.SETS):
        cells = [r for r in study.SETS[name]("evaluation") if r.cell]
        wrong = np.array([study.edits(r)[0] for r in cells])
        read, day = np.array([study.misread(r) for r in cells]), np.array(
            [study.date_wrong(r) for r in cells])  # fmt: skip
        some = [min(w, 4) for w in wrong]
        colour = (BLUE, ORANGE)[k]
        for what, style, label in ((day, "--", "any part of the date"),
                                   (read, "-", "the part research asks for")):  # fmt: skip
            share = [100 * what[np.array(some) == n].mean() for n in range(5)]
            axes[0].plot(range(5), share, style, marker="o", color=colour, lw=1.8,
                         label=f"{('Finnish', 'Swedish')[k]}: {label}")  # fmt: skip
    axes[0].set_xticks(range(5), ["0", "1", "2", "3", "4+"])
    axes[0].set_xlabel("letters wrong in the cell")
    axes[0].set_title("Cells with a wrong meaning, %", loc="left", fontsize=10)
    axes[0].legend(frameon=False, fontsize=8.5)
    top = impact_data.beside()
    rows = [r for r in study.swedish("evaluation") if r.id in top]
    text = [impact.entropy(impact.grouped([(t, p) for t, p in top[r.id]["texts"]], impact.literal))
            for r in rows]  # fmt: skip
    same = [impact.entropy(impact.grouped([(t, p) for t, p in top[r.id]["texts"]],
                                          study.meanings(r))) for r in rows]  # fmt: skip
    bad = np.array([study.meanings(r)(top[r.id]["texts"][0][0]) != part(r.truth, r.kind)
                    for r in rows])  # fmt: skip
    x, y = np.array(text), np.array(same)
    axes[1].plot([0, x.max()], [0, x.max()], color="#d0d7de", lw=1)
    axes[1].scatter(x[~bad], y[~bad], s=9, color=AQUA, alpha=0.6, lw=0, label="right value")
    axes[1].scatter(x[bad], y[bad], s=14, color=RED, alpha=0.7, lw=0, label="wrong value")
    axes[1].set_xlabel("entropy over texts")
    axes[1].set_ylabel("entropy over years or months")
    axes[1].set_title("Swedish cells, 20 likeliest texts of one reader (ctc)", loc="left",
                      fontsize=10)  # fmt: skip
    axes[1].legend(frameon=False, fontsize=8.5)
    for ax in axes:
        plain(ax)
    finish(figure, path)


def draw_statistics(d: dict[str, Any], path: Path) -> None:
    q = d["questions"]
    names = [n for n in study.QUESTIONS if n in q]
    figure, axes = plt.subplots(2, 5, figsize=(15, 5.6))
    for ax, n in zip(axes.ravel(), names, strict=True):
        r, first = q[n], q[n]["off without review"][0]
        some = [("B0", "#d0d7de", "random"), ("B1", ORANGE, "confidence"),
                ("B6", BLUE, "semantic, geometric")]  # fmt: skip
        if study.QUESTIONS[n].counted:
            some.append((f"aimed at {n}", RED, "aimed at the question"))
        unit = 1 if "mean" in r["question"] else 100
        for s, colour, label in some:
            y = [first, *(r["budgets"][b][s]["off"][0] for b in ("0.05", "0.1", "0.2", "0.3"))]
            ax.plot([0, 5, 10, 20, 30], unit * np.array(y), marker="o", ms=3.5, color=colour,
                    label=label)  # fmt: skip
        what = "years" if unit == 1 else "% of records" if study.QUESTIONS[n].counted else \
            "% of mass moved"  # fmt: skip
        ax.set_title(f"{n}: {r['question']}\noff by, {what}", loc="left", fontsize=9)
        ax.set_ylim(0, None)
        plain(ax)
    for ax in axes[1]:
        ax.set_xlabel("records checked, %", fontsize=9)
    axes[0, 0].legend(frameon=False, fontsize=8)
    finish(figure, path)


def draw_causes(d: dict[str, Any], path: Path) -> None:
    c = d["causes"]
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.6))
    rank = {"oracle": ("#1f2328", "oracle"), "alike and trust": (BLUE, "unlike its volume"),
            "trust": (AQUA, "low trust")}  # fmt: skip
    pages = [5, 10, 20, 30, 40]
    for n, (colour, label) in rank.items():
        y = [c["by rank"][n][str(m)]["fixed"] - c["by rank"][n][str(m)]["broken"] for m in pages]
        axes[0].plot([0, *pages], [0, *y], marker="o", ms=4, color=colour, label=label)
    axes[0].plot([0, *pages], [0, *c["by rank"]["random"].values()], color="#a0a7ae",
                 label="random pages")  # fmt: skip
    axes[0].set_xlabel(f"pages whose columns were put right, of {c['pages']}")
    axes[0].set_title("Records won, broken ones taken off", loc="left", fontsize=10)
    axes[0].legend(frameon=False, fontsize=9)
    plans = c["errors repaired by plans of 10%"]
    for m, colour in ((0, GREY), (5, AQUA), (10, BLUE), (20, ORANGE)):
        at = [(cost, plans[key]) for cost in study.COSTS
              if (key := f"{m} pages at {cost}, then cells") in plans]  # fmt: skip
        axes[1].plot([a for a, _ in at], [b for _, b in at], marker="o", ms=4, color=colour,
                     label=f"{m} pages first" if m else "cells only")  # fmt: skip
    axes[1].set_xlabel("assumed cost of a page, in cells (never measured)")
    axes[1].set_title("Records won by a plan of 10%", loc="left", fontsize=10)
    axes[1].set_ylim(0, None)
    axes[1].legend(frameon=False, fontsize=9)
    for ax in axes:
        plain(ax)
    finish(figure, path)


def chosen_examples() -> dict[str, list[int]]:
    """By rule, not by eye: the four most telling of each kind, by the signals named."""
    rows, risk = study.swedish("evaluation"), study.risks(
        "swedish", study.swedish("development"), study.swedish("evaluation"))  # fmt: skip
    wrong = study.consequential(rows)
    sure = np.array([r.reads["fin"][1] for r in rows])
    letters = np.array([study.edits(r)[0] for r in rows])
    first = np.zeros(len(rows), bool)
    first[study.order("swedish", rows, risk["B5"])[: impact.budget(0.1, len(rows))]] = True

    def top(use: np.ndarray, key: np.ndarray) -> list[int]:
        return [int(k) for k in np.argsort(key, kind="stable") if use[k]][:4]

    return {"sure but wrong": top(wrong, -sure),
            "unsure, value right": top(~wrong, sure),
            "letters wrong, value right": top(~wrong & (letters > 0), -letters),
            "wrong, and found by meaning": top(wrong & first, -sure),
            "wrong, and missed": top(wrong & ~first, sure)}  # fmt: skip


def draw_examples(path: Path) -> None:
    from htr_tables.experiments import date_study
    from htr_tables.experiments.date_views import picture

    at = {date_study.cells()[k].id: k for k in date_study.of("evaluation")}
    rows, found = study.swedish("evaluation"), chosen_examples()
    figure, axes = plt.subplots(len(found), 8, figsize=(15.5, 2 * len(found)),
                                width_ratios=(1, 1.35) * 4)  # fmt: skip
    for ax in axes.ravel():
        ax.axis("off")
    for line, (title, some) in zip(axes, found.items(), strict=True):
        for n, k in enumerate(some):
            r = rows[k]
            line[2 * n].imshow(picture(at[r.id]))
            said = [f"label {r.text}", *(f"{s:<5}{r.reads[s][0] or '-'}  {r.reads[s][1]:.2f}"
                                         for s in study.POOL["swedish"])]  # fmt: skip
            line[2 * n + 1].text(0, 1, "\n".join(said), va="top", fontsize=8.5,
                                 family="DejaVu Sans Mono")  # fmt: skip
        line[0].set_title(f"{title}\n", loc="left", fontsize=10)
    figure.supxlabel(f"{CREDIT}. Numbers: confidence.", fontsize=9, color=GREY)
    finish(figure, path)


def figures() -> None:
    d = _results()
    draw_budget(d, FIGURES / "impact_budget.png")
    draw_coverage(d, FIGURES / "impact_coverage.png")
    draw_confidence(FIGURES / "impact_confidence.png")
    draw_meaning(FIGURES / "impact_meaning.png")
    draw_statistics(d, FIGURES / "impact_statistics.png")
    draw_causes(d, FIGURES / "impact_causes.png")
    draw_examples(FIGURES / "impact_examples.png")


# --- pages ---------------------------------------------------------------------------------------

ASKED = {"swedish": ("Q7", "Q9"), "register": ("Q1", "Q2", "Q5")}
OFFERED = {"swedish": ("B1", "B1+", "B5", "B7"), "register": ("B1", "B1+", "B4", "B5", "B6", "B7")}


def with_cell(name: str) -> list[Record]:
    """Only these can be shown."""
    return [r for r in study.SETS[name]("evaluation") if r.cell]


def page_data(name: str, shown: int) -> tuple[dict[str, Any], list[int]]:
    """All that the page needs, and the records whose picture it shows."""
    old, rows = study.SETS[name]("development"), with_cell(name)
    risk, places = study.risks(name, old, rows), {r.id: k for k, r in enumerate(rows)}
    orders = {s: study.order(name, rows, risk[s]).tolist() for s in OFFERED[name]}
    pictures = sorted({k for o in orders.values() for k in o[:shown]})
    cards = {}
    for item in queue(name, old, rows):
        k = places[item["cell"]]
        if k in pictures:
            r = rows[k]
            cards[k] = {**{n: item[n] for n in ("value", "alternatives", "chance", "risk",
                                                "reasons", "action")},
                        "texts": [[n, r.reads[n][0], round(r.reads[n][1], 3)]
                                  for n in study.POOL[name]],
                        "from": r.id, "part": item["field"]["part"], "label": r.text,
                        "true": part(r.truth, r.kind)}  # fmt: skip
    asked = {}
    for n in ASKED[name]:
        q = study.QUESTIONS[n]
        assert q.counted is not None
        use = [r.kind == q.kind for r in rows]
        asked[q.text] = [[int(q.counted(study.held(r))) if u else 0,
                          int(q.counted(part(r.truth, r.kind))) if u else 0]
                         for r, u in zip(rows, use, strict=True)]  # fmt: skip
    return {"wrong": study.consequential(rows).astype(int).tolist(),
            "orders": {f"{s} {study.NAMES[s]}": o for s, o in orders.items()},
            "asked": asked, "cards": cards, "shown": shown}, pictures  # fmt: skip


def sheet(images: Sequence[np.ndarray], wide: int, tall: int, across: int = 8) -> np.ndarray:
    """Pictures in RGB on one sheet, each fitted into a box."""
    down = -(-len(images) // across)
    made = np.full((down * tall, across * wide, 3), 255, np.uint8)
    for k, image in enumerate(images):
        by = min(wide / image.shape[1], tall / image.shape[0])
        size = (max(1, int(image.shape[1] * by)), max(1, int(image.shape[0] * by)))
        small = cv2.resize(image, size, interpolation=cv2.INTER_AREA)
        y, x = k // across * tall, k % across * wide
        made[y : y + size[1], x : x + size[0]] = small
    return made


def build(name: str, target: Path, sprite: Path, picture: Callable[[Record], np.ndarray],
          title: str, note: str) -> None:  # fmt: skip
    data, some = page_data(name, SHOWN)
    rows = with_cell(name)
    wide, tall = 240, 130
    image = cv2.cvtColor(sheet([picture(rows[k]) for k in some], wide, tall), cv2.COLOR_RGB2BGR)
    write_bytes_whole(sprite, cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 72])[1]
                      .tobytes())  # fmt: skip
    data |= {"at": {k: n for n, k in enumerate(some)}, "size": [wide, tall, 8, image.shape[0]]}
    template = (Path(__file__).parent / "impact_page.html").read_text("utf-8")
    link = Path(os.path.relpath(sprite, target.parent)).as_posix()
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    for mark, value in (("__TITLE__", title), ("__NOTE__", note), ("__SPRITE__", link),
                        ("__DATA__", text)):  # fmt: skip
        template = template.replace(mark, value)
    write_bytes_whole(target, template.encode())


def demo() -> None:
    from htr_tables.experiments import date_study
    from htr_tables.experiments.date_views import picture

    at = {date_study.cells()[k].id: k for k in date_study.of("evaluation")}
    build("swedish", PAGES / "demo.html", FIGURES / "impact_demo_cells.jpg",
          lambda r: np.asarray(picture(at[r.id])), "Which dates to check first",
          f"{CREDIT}. 743 cells from 41 volumes, read by the automatic readers of this project. "
          "A checked cell is taken to be right afterwards. Exploratory results.")  # fmt: skip


def _finnish_picture(r: Record) -> np.ndarray:
    """The cell in its surroundings, from the page."""
    from htr_tables.crops import Recipe
    from htr_tables.experiments import reading

    stored = impact_data.stored()["finnish"][r.id]
    ring = np.array(stored["at"]["D"]["polygon"], float).reshape(-1, 2)
    (x0, y0), (x1, y1) = ring.min(0), ring.max(0)
    dx, dy = 0.35 * (x1 - x0), 0.35 * (y1 - y0)
    box = [x0 - dx, y0 - dy, x1 + dx, y0 - dy, x1 + dx, y1 + dy, x0 - dx, y1 + dy]
    if np.array(stored["at"]["D"]["polygon"]).ndim == 2:
        box = [[box[k], box[k + 1]] for k in range(0, 8, 2)]
    cell = reading._pictures(impact_data._images(reading.IMAGES), Recipe("box"),
                             (stored["image"], [box]), reading.IMAGES)[0]  # fmt: skip
    return np.full((60, 200, 3), 230, np.uint8) if cell is None else np.asarray(cell)


def private() -> None:
    PRIVATE.mkdir(parents=True, exist_ok=True)
    build("register", PRIVATE / "index.html", PRIVATE / "cells.jpg", _finnish_picture,
          "RESTRICTED: which Finnish dates to check first",
          "Local only. Finnish images may not be redistributed.")  # fmt: skip
    rows = study.register("evaluation")
    risk = study.risks("register", study.register("development"), rows)["B6"]
    wrong, sure = study.consequential(rows), np.array([r.reads["fin"][1] for r in rows])
    some, quiet = np.array([r.cell for r in rows]), study.silent(rows)
    read = np.array([study.misread(r) for r in rows])
    kinds = {
        "Sure, value wrong": (quiet & read, -sure),
        "Sure, value right, wrong place": (some & ~read & wrong, -sure),
        "Unsure, value right": (some & ~wrong, sure),
        "Silent errors put first": (quiet & wrong, -risk),
        "Silent errors put last": (quiet & wrong, risk),
        "Right values put first": (~wrong, -risk),
    }  # fmt: skip
    parts = ["<!doctype html><meta charset=utf-8><title>RESTRICTED</title><style>body{font:14px "
             "system-ui;margin:24px}div{display:inline-block;width:250px;margin:6px;vertical-align:"
             "top}img{max-width:240px;max-height:130px}</style><h1>RESTRICTED. Finnish cells, "
             "local only</h1><p>By rule: the 16 most extreme of each kind.</p>"]  # fmt: skip
    for title, (use, key) in kinds.items():
        parts.append(f"<h2>{title}</h2>")
        for k in [int(k) for k in np.argsort(key, kind="stable") if use[k]][:16]:
            r = rows[k]
            image = cv2.cvtColor(_finnish_picture(r), cv2.COLOR_RGB2BGR)
            data = base64.b64encode(cv2.imencode(".jpg", image)[1].tobytes()).decode()
            said = "<br>".join(f"{n}: {r.reads[n][0] or '-'} ({r.reads[n][1]:.2f})"
                               for n in study.POOL["register"])  # fmt: skip
            place = "right place" if not r.misplaced else "wrong place"
            parts.append(f'<div><img src="data:image/jpeg;base64,{data}"><br>truth: {r.text}'
                         f"<br>{said}<br>{place}, risk {risk[k]:.2f}</div>")  # fmt: skip
    write_bytes_whole(PRIVATE / "gallery.html", "".join(parts).encode())


if __name__ == "__main__":
    os.chdir(impact_data.source())
    {"figures": figures, "demo": demo, "private": private, "queue": write_queues}[sys.argv[1]]()
