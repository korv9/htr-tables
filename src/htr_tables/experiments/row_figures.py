"""Figures of Sprint 1.5.6, from `benchmark/results-1.5.6.json` and `benchmark/text-1.5.6.json`.

`rows_maps_invented.png` runs the chosen R4 network on an invented page. Its persons do not exist.
"""

import json
from pathlib import Path
from typing import Any

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from htr_tables.contracts import Boundary, Table
from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY, ORANGE, RED
from htr_tables.experiments.partition_report import finish, plain
from htr_tables.experiments.row_study import RUNS, _params, weights_of
from htr_tables.experiments.text_audit import CLASSES
from htr_tables.row_maps import map_grid, read_map, rows_of, table_array

KINDS = ("printed", "hand-drawn")
SHOWN = {
    "A: oracle rows + oracle columns": "Annotated rows and columns",
    "oracle rows + E: P4": "Annotated rows, automatic columns",
    "oracle columns + R4": "Rows by R4, annotated columns",
    "P4 + R4": "Rows by R4, automatic columns",
    "P4 + R3": "Rows by R3, automatic columns",
}


def draw_results(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 3, figsize=(13, 3.2), sharey=True)
    for ax, rate, title in zip(
        axes, ("recovered at 0.75", "linked", "correct"),
        ("Cell found (overlap 0.75), %", "Right person and variable, %",
         "Right row and column number, %"), strict=True):  # fmt: skip
        for k, name in enumerate(SHOWN):
            for shift, kind, colour in ((-0.14, "printed", BLUE), (0.14, "hand-drawn", ORANGE)):
                v, low, high = (100 * x for x in d["configurations"][name][rate][kind])
                ax.plot([low, high], [k + shift] * 2, color=colour, lw=2)
                ax.plot(v, k + shift, "o", color=colour, ms=8, mec="white",
                        label=kind if k == 0 else None)  # fmt: skip
        ax.set_yticks(range(len(SHOWN)), list(SHOWN.values()))
        ax.set_ylim(len(SHOWN) - 0.5, -0.5)
        ax.set_xlim(0, 102)
        ax.set_title(title, loc="left", fontsize=10)
        plain(ax)
    axes[2].legend(frameon=False, fontsize=9, loc="lower right")
    finish(figure, path)


def draw_lost(d: dict[str, Any], path: Path) -> None:
    """What the cells of R4 would gain if one kind of error were taken away. Oracle, post-hoc."""
    plain_ = d["rows"]["configurations"]
    ideal = d["after"]["if places or counts were right (oracle)"]
    steps = {
        "As it is": plain_["P4 + R4"],
        "Row lines in the right place": ideal["P4 + R4, place right"],
        "Right number of row lines": ideal["P4 + R4, count right"],
        "Both: annotated rows": plain_["oracle rows + E: P4"],
        "Annotated columns instead": plain_["oracle columns + R4"],
    }
    figure, axes = plt.subplots(1, 2, figsize=(11, 2.8), sharey=True)
    titles = ("Right person and variable, %", "Right row and column number, %")
    for ax, rate, title in zip(axes, ("linked", "correct"), titles, strict=True):
        v = [100 * s[rate]["averaged"][0] for s in steps.values()]
        ax.barh(range(len(v)), v, 0.55, color=[GREY, *[BLUE] * 3, ORANGE])
        for k, x in enumerate(v):
            ax.text(x + 1.5, k, f"{x:.0f}", va="center", fontsize=9)
        ax.set_yticks(range(len(v)), list(steps))
        ax.set_ylim(len(v) - 0.5, -0.5)
        ax.set_xlim(0, 100)
        ax.set_title(title, loc="left", fontsize=10)
        plain(ax)
    finish(figure, path)


def draw_text(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 3, figsize=(12, 2.9), sharey=True)
    parts = {"training": "Training", "development": "Development", "Pielavesi": "Pielavesi, extra"}
    for ax, (part, name) in zip(axes, parts.items(), strict=True):
        n = [d[part]["content"][k] for k in CLASSES]
        ax.barh(range(len(n)), n, 0.6, color=BLUE)
        for k, v in enumerate(n):
            ax.text(v + 0.02 * max(n), k, f"{v:,}", va="center", fontsize=9, color="#33332f")
        ax.set_yticks(range(len(n)), CLASSES)
        ax.set_ylim(len(n) - 0.5, -0.5)
        ax.set_xlim(0, 1.2 * max(n))
        cells, books = d[part]["cells with text"], d[part]["volumes with text"]
        ax.set_title(f"{name}: {cells:,} cells, {books} volumes", loc="left", fontsize=10)
        plain(ax)
        ax.grid(visible=False)
        ax.set_xticks([])
    finish(figure, path)


def invented_page() -> tuple[np.ndarray, Table, np.ndarray]:
    """One table of 18 persons with a ruling under each line of writing, faint in the lower half."""
    rng = np.random.default_rng(0)
    names = ("Anna Lind", "Karin Ek", "Olof Berg", "Brita Holm", "Erik Dahl", "Maja Lund")
    work, place = ("piga", "torpare", "smed"), ("Nora", "By", "Vik")
    page = np.full((1300, 1000), 240, np.uint8)
    x, tops = [60, 150, 470, 600, 780, 930], [110 + 62 * r for r in range(19)]
    for v in x:
        cv2.line(page, (v, tops[0]), (v, tops[-1]), 90, 2)
    for r, v in enumerate(tops):
        cv2.line(page, (x[0], v), (x[-1], v), 120 if r < 10 else 222, 2)
    for r in range(18):
        words = (str(r + 1), names[int(rng.integers(6))], str(1840 + int(rng.integers(40))),
                 work[int(rng.integers(3))], place[int(rng.integers(3))])  # fmt: skip
        for c, word in enumerate(words):
            cv2.putText(page, word, (x[c] + 10, tops[r + 1] - 8 + int(rng.integers(-3, 9))),
                        cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.1, 50, 2, cv2.LINE_AA)  # fmt: skip
    sides = [Boundary((v, tops[0]), (v, tops[-1])) for v in x]
    a, b = sides[0], sides[-1]
    return page, Table((a.top, b.top, b.bottom, a.bottom), tuple(sides[1:-1])), np.array(tops)


def draw_maps(path: Path) -> None:
    import torch

    from htr_tables.segmenter import M6Params, Pages, heats, network

    page, table, tops = invented_page()
    best = json.loads((RUNS / "row-selection.json").read_text("utf-8"))["chosen"]
    net = network(M6Params(encoder="resnet18"))
    net.load_state_dict(torch.load(weights_of(best["start"]), map_location="cpu",
                                   weights_only=True))  # fmt: skip
    array = table_array(page, table.outline)
    heat = heats(net, Pages(torch.from_numpy(array[None]), [], []))[0]
    m = read_map(heat)
    grid = map_grid(table, m, rows_of(m, _params(best)))
    figure, axes = plt.subplots(1, 3, figsize=(12, 5.6))
    axes[0].imshow(page, cmap="gray", vmin=0, vmax=255)
    axes[0].set_title("An invented page, rulings faint below", loc="left", fontsize=10)
    axes[1].imshow(heat[0].T, cmap="Blues", vmin=0, vmax=255, aspect="auto")
    axes[1].set_title("R4: where a row should end", loc="left", fontsize=10)
    axes[2].imshow(page, cmap="gray", vmin=0, vmax=255)
    left, right = table.outline[0][0], table.outline[1][0]
    for v in grid.lines:
        axes[2].plot([left, right], [v.at(left), v.at(right)], color=ORANGE, lw=2)
    axes[2].set_title(f"{grid.rows} rows found, {len(tops) - 1} written", loc="left", fontsize=10)
    for ax in axes:
        ax.axis("off")
    finish(figure, path)


def draw_chain(path: Path) -> None:
    """What is done, and what comes next. No measured result."""
    steps = (("Page", GREY), ("Columns\nM6b-P4", BLUE), ("Rows\nR3 or R4", BLUE),
             ("Cells with\nperson and\nvariable", BLUE), ("Check:\nsure enough?", ORANGE),
             ("Read text\nin HTRflow", ORANGE), ("Record,\nsource and\ndoubt", ORANGE))  # fmt: skip
    figure, ax = plt.subplots(figsize=(12, 2.4))
    for k, (text, colour) in enumerate(steps):
        ax.add_patch(plt.Rectangle((1.7 * k, 0), 1.35, 1, fc="white", ec=colour, lw=2))
        ax.text(1.7 * k + 0.675, 0.5, text, ha="center", va="center", fontsize=9.5)
        if k:
            ax.annotate("", (1.7 * k - 0.03, 0.5), (1.7 * k - 0.32, 0.5),
                        arrowprops={"arrowstyle": "-|>", "color": "#555"})  # fmt: skip
    ax.annotate("", (1.7 * 6 + 0.675, -0.05), (1.7 * 4 + 0.675, -0.05), arrowprops={
        "arrowstyle": "-|>", "color": RED, "connectionstyle": "arc3,rad=0.25"})  # fmt: skip
    ax.text(1.7 * 5 + 0.675, -0.62, "no: to a person", ha="center", fontsize=9)
    ax.text(0, 1.18, "Blue: built and measured.  Orange: designed, not built.", fontsize=9.5)
    ax.set_xlim(-0.1, 11.7)
    ax.set_ylim(-0.8, 1.4)
    ax.axis("off")
    finish(figure, path)


def main() -> None:
    results = json.loads(Path("benchmark/results-1.5.6.json").read_text("utf-8"))
    draw_results(results["rows"], FIGURES / "rows_results.png")
    draw_lost(results, FIGURES / "rows_lost.png")
    text = json.loads(Path("benchmark/text-1.5.6.json").read_text("utf-8"))
    draw_text(text, FIGURES / "text_contents.png")
    draw_maps(FIGURES / "rows_maps_invented.png")
    draw_chain(FIGURES / "chain_planned.png")


if __name__ == "__main__":
    main()
