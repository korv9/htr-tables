"""Figures of Sprint 1.5.7, from the `benchmark/reading-*.json` files. No real image is shown."""

import json
from pathlib import Path
from typing import Any

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from htr_tables.crops import Recipe, cut
from htr_tables.dates import FORMATS, PLACES
from htr_tables.experiments.baseline_report import AQUA
from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY, ORANGE, RED
from htr_tables.experiments.partition_report import finish, plain

COLOUR = {"fin": BLUE, "lion": ORANGE, "ctc": AQUA}
NAME = {"fin": "fin, National Archives of Finland", "lion": "lion, Swedish Lion",
        "ctc": "ctc, PP-OCRv6 medium"}  # fmt: skip


def draw_readers(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.4), width_ratios=(1, 1.5))
    for k, r in enumerate(NAME):
        v, low, high = (100 * x for x in d["recognition"][r]["digits, interval"])
        axes[0].plot([low, high], [k, k], color=COLOUR[r], lw=2)
        axes[0].plot(v, k, "o", color=COLOUR[r], ms=9)
        axes[0].text(v, k - 0.22, f"{v:.0f}", ha="center", fontsize=9)
    axes[0].set_yticks(range(3), list(NAME.values()))
    axes[0].set_ylim(2.5, -0.6)
    axes[0].set_xlim(0, 100)
    axes[0].set_title("All digits right, annotated cells, % (95%)", loc="left", fontsize=10)
    forms = ["dm", "dmy", "dmY", 'dm"']
    for k, r in enumerate(NAME):
        found = d["recognition"][r]["formats"]
        axes[1].bar(np.arange(4) + 0.27 * (k - 1), [100 * found[f]["digits"] for f in forms], 0.25,
                    color=COLOUR[r], label=r)  # fmt: skip
    count = [d["recognition"]["fin"]["formats"][f]["records"] for f in forms]
    names = [FORMATS[f].replace(", year", ",\nyear").replace(" and ditto", "\nand ditto")
             for f in forms]  # fmt: skip
    axes[1].set_xticks(range(4), [f"{a}\n(n = {n:,})" for a, n in zip(names, count, strict=True)],
                       fontsize=8.5)  # fmt: skip
    axes[1].set_ylim(0, 100)
    axes[1].set_title("By what is written, %", loc="left", fontsize=10)
    axes[1].legend(frameon=False, ncols=3, fontsize=9)
    for ax in axes:
        plain(ax)
    finish(figure, path)


def draw_formats(a: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 3, figsize=(12, 2.8), sharey=True)
    for ax, role in zip(axes, ("development", "evaluation", "reserve"), strict=True):
        n = [a[role]["formats"][f] for f in FORMATS]
        ax.barh(range(len(n)), n, 0.6, color=BLUE)
        for k, v in enumerate(n):
            ax.text(v + 0.02 * max(n), k, f"{v:,}", va="center", fontsize=9)
        ax.set_yticks(range(len(n)), list(FORMATS.values()))
        ax.set_ylim(len(n) - 0.5, -0.5)
        ax.set_xlim(0, 1.2 * max(n))
        ax.set_title(f"{role.capitalize()}: {a[role]['cells']:,} cells, "
                     f"{a[role]['groups']} source groups", loc="left", fontsize=10)  # fmt: skip
        plain(ax)
        ax.grid(visible=False)
        ax.set_xticks([])
    finish(figure, path)


def draw_confusion(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 3, figsize=(12, 4.2), sharey=True)
    names = [*"0123456789", "none"]
    for ax, r in zip(axes, NAME, strict=True):
        n = np.array(d["recognition"][r]["table"], float)
        share = 100 * n / np.maximum(n.sum(1, keepdims=True), 1)
        share[10] = 0  # nothing was written there, so there is no share to show
        ax.imshow(share, cmap="Blues", vmin=0, vmax=30)
        for i in range(10):
            for j in range(11):
                if share[i, j] >= 1:
                    ax.text(j, i, f"{share[i, j]:.0f}", ha="center", va="center", fontsize=7.5,
                            color="white" if share[i, j] > 18 else "#191919")  # fmt: skip
        ax.set_xticks(range(11), names, fontsize=8)
        ax.set_yticks(range(10), names[:10], fontsize=8)
        ax.set_ylim(9.5, -0.5)
        ax.set_title(NAME[r], loc="left", fontsize=10)
        ax.set_xlabel("read, % of the digit written")
        for side in ax.spines.values():
            side.set_visible(False)
    axes[0].set_ylabel("written")
    finish(figure, path)


def invented_cells() -> tuple[np.ndarray, np.ndarray]:
    """Three invented dates below each other, and the annotated corners of the middle one."""
    image = np.full((330, 330, 3), 236, np.uint8)
    for k, (day, month, year) in enumerate(
        (("14", "3", "71"), ("28", "8", "74"), ("5", "11", "69"))
    ):
        y = 25 + 95 * k
        cv2.putText(
            image, day, (75, y + 32), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.15, (45, 45, 60), 2
        )
        cv2.line(image, (72, y + 50), (125, y + 40), (45, 45, 60), 2)
        cv2.putText(
            image, month, (85, y + 84), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.15, (45, 45, 60), 2
        )
        cv2.putText(
            image, year, (140, y + 68), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.6, (45, 45, 60), 2
        )
    for x in (60, 225):
        cv2.line(image, (x, 0), (x, 330), (120, 120, 120), 2)
    for y in (20, 115, 210, 305):
        cv2.line(image, (0, y + 3), (330, y - 3), (175, 175, 175), 1)
    return image, np.array([[60, 116], [225, 113], [225, 208], [60, 211]], float)


def draw_crops(path: Path) -> None:
    image, right = invented_cells()
    low = right + np.array([0, 26])
    beside, wide = right + np.array([140, 0]), Recipe("box", 0.3)
    shown = (("Annotated cell", right, Recipe()), ("Found 26 px too low", low, Recipe()),
             ("Annotated cell, 30% margin", right, wide),
             ("One column off", beside, Recipe()))  # fmt: skip
    figure, axes = plt.subplots(1, 5, figsize=(12, 3.2), width_ratios=(1.1, 1, 1, 1, 1))
    axes[0].imshow(image)
    for corners, colour in ((right, BLUE), (low, ORANGE)):
        axes[0].plot(*np.vstack([corners, corners[:1]]).T, color=colour, lw=2)
    axes[0].set_title("Invented column", loc="left", fontsize=9.5)
    for ax, (title, corners, recipe) in zip(axes[1:], shown, strict=True):
        made = cut(image, corners, recipe)
        assert made is not None, "drawn inside the image"
        ax.imshow(made)
        ax.set_title(title, loc="left", fontsize=9.5)
    for ax in axes:
        ax.set_xticks([])
        ax.set_yticks([])
    finish(figure, path)


def draw_degradation(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.2), sharey=True)
    steps = {"A": "Annotated rows and columns", "C": "Rows by R3, annotated columns",
             "B": "Annotated rows, columns by P4", "D": "All automatic"}  # fmt: skip
    for ax, what, title in (
        (axes[0], "digits, of all", "All digits right, %"),
        (axes[1], "delivered, of all", "And for the right person and variable, %"),
    ):
        for k, c in enumerate(steps):
            for n, r in enumerate(NAME):
                v, low, high = (100 * x for x in d["segmentation"][r][c][what])
                y = k + 0.22 * (n - 1)
                ax.plot([low, high], [y, y], color=COLOUR[r], lw=2)
                ax.plot(v, y, "o", color=COLOUR[r], ms=8, mec="white", label=r if not k else None)
        ax.set_yticks(range(4), list(steps.values()))
        ax.set_ylim(3.5, -0.5)
        ax.set_xlim(0, 100)
        ax.set_title(title, loc="left", fontsize=10)
        plain(ax)
    axes[1].legend(frameon=False, fontsize=9, loc="lower right")
    finish(figure, path)


PARTS = {
    "Reader wrong, also on the annotated cell": (
        "reader: fewer digits", "reader: wrong digits", "reader: empty",
        "reader: more digits than written"),
    "Right text, wrong variable": ("right text, wrong variable",),
    "Right text, wrong person": ("right text, wrong person",),
    "Crop cuts writing or holds other cells": (
        "crop cuts writing", "crop holds other cells", "crop differs otherwise",
        "date of the neighbour"),
    "No cell": ("missing cell",),
    "Annotation doubtful": ("annotation doubtful",),
}  # fmt: skip


def draw_kinds(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 3, figsize=(12, 2.8), sharey=True)
    for ax, r in zip(axes, NAME, strict=True):
        n = [100 * sum(d["kinds"][r].get(k, 0) for k in p) / d["records"] for p in PARTS.values()]
        colours = [ORANGE, *[BLUE] * 4, GREY]
        ax.barh(range(len(n)), n, 0.6, color=colours)
        for k, v in enumerate(n):
            ax.text(v + 1, k, f"{v:.1f}", va="center", fontsize=9)
        ax.set_yticks(range(len(n)), list(PARTS))
        ax.set_ylim(len(n) - 0.5, -0.5)
        ax.set_xlim(0, 75)
        ax.set_title(f"{r}: {100 - sum(n):.0f}% delivered, {sum(n):.0f}% lost", loc="left",
                     fontsize=10)  # fmt: skip
        ax.set_xlabel("% of all records")
        plain(ax)
    finish(figure, path)


def draw_confidence(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    axes[0].plot([0, 1], [0, 1], color=GREY, lw=1, ls="--")
    axes[0].text(0.3, 0.36, "as sure as right", color="#666666", fontsize=8.5, rotation=31)
    for r in NAME:
        rows = [v for v in d["review"][r]["calibration"] if v[1] >= 30]
        axes[0].plot([v[2] for v in rows], [v[3] for v in rows], "o-", color=COLOUR[r], lw=2, ms=6,
                     label=r)  # fmt: skip
    axes[0].set(xlim=(0, 1), ylim=(0, 1), xlabel="confidence of the reader",
                ylabel="share with all digits right")  # fmt: skip
    axes[0].set_title("All three are far too sure", loc="left", fontsize=10)
    axes[0].legend(frameon=False, fontsize=9)
    shown = (("combined", BLUE, "all signals together"), ("reader", ORANGE, "the reader's own"),
             ("geometry", GREY, "geometry"))  # fmt: skip
    for name, colour, label in shown:
        curve = np.array(d["review"]["fin"]["delivered"][name]["curve"])
        axes[1].plot(100 * curve[:, 0], 100 * curve[:, 1], color=colour, lw=2, label=label)
    axes[1].axhline(95, color=RED, lw=1, ls=":")
    axes[1].text(99, 96, "95%", color=RED, fontsize=8.5, ha="right")
    axes[1].set(xlim=(0, 100), ylim=(40, 100), xlabel="% of records accepted, surest first",
                ylabel="% of them delivered right")  # fmt: skip
    axes[1].set_title("fin, all automatic", loc="left", fontsize=10)
    axes[1].legend(frameon=False, fontsize=9, loc="lower left")
    for ax in axes:
        plain(ax)
        ax.grid(visible=True, axis="both", color="#e8e8e4", lw=0.7)
    finish(figure, path)


def draw_cost(d: dict[str, Any], c: dict[str, Any], path: Path) -> None:
    figure, ax = plt.subplots(figsize=(7, 3.4))
    for r in NAME:
        x = 1000 * c["formal"][r]["$ per 1,000 cells, everything"]
        y = 100 * d["recognition"][r]["digits"]
        ax.plot(x, y, "o", color=COLOUR[r], ms=11)
        ax.annotate(f"{r}\n{c['formal'][r]['cells per s']:.0f} cells per second", (x, y),
                    xytext=(9, -4), textcoords="offset points", fontsize=9)  # fmt: skip
    ax.set(xlim=(0, 14), ylim=(0, 100), ylabel="all digits right, %",
           xlabel="dollars per million cells, L4, start of the machine included")  # fmt: skip
    plain(ax)
    finish(figure, path)


def draw_overlap(d: dict[str, Any], path: Path) -> None:
    figure, ax = plt.subplots(figsize=(8.5, 3.8))
    for r in NAME:
        rows = [v for v in d["geometry"][r]["bins"] if v["records"] >= 30]
        x = [(v["from"] + v["to"]) / 2 for v in rows]
        ax.plot(x, [100 * v["digits"] for v in rows], "o-", color=COLOUR[r], lw=2, ms=6, label=r)
        ax.plot(x, [100 * v["digits with annotated cell"] for v in rows], ls="--", lw=1.3,
                color=COLOUR[r])  # fmt: skip
    for v in rows:
        ax.text((v["from"] + v["to"]) / 2, 3, f"{v['records']}", ha="center", fontsize=8,
                color="#666666")  # fmt: skip
    ax.axvline(0.75, color=RED, lw=1, ls=":")
    ax.text(0.755, 93, "limit of a correct cell so far", color=RED, fontsize=8.5)
    ax.set(xlim=(0.3, 1), ylim=(0, 100), xlabel="overlap with the annotated cell (IoU)",
           ylabel="all digits right, %")  # fmt: skip
    ax.set_title("Solid: automatic cell. Dashed: annotated cell of the same records. "
                 "Grey: number of records", loc="left", fontsize=9)  # fmt: skip
    ax.legend(frameon=False, fontsize=9, loc="upper left", ncols=3)
    plain(ax)
    finish(figure, path)


def draw_whole(d: dict[str, Any], path: Path) -> None:
    """From page to record, with what is known about each step."""
    done, s = d["segmentation"]["fin"], d["records"]
    steps = (
        ("Page", "", GREY), ("Columns\nM6b-P4", "", BLUE), ("Rows\nR3", "", BLUE),
        ("Cells", f"{100 * done['D']['cells found'] / s:.0f}% of the records\nhave a cell", BLUE),
        ("Read text\nfin", f"{100 * done['D']['digits, of all'][0]:.0f}%\nall digits right", BLUE),
        ("Person and\nvariable", f"{100 * done['D']['delivered, of all'][0]:.0f}%\nand right place",
         BLUE),
        ("Review", "3% safe at the\n95% level", ORANGE),
        ("Record\nin HTRflow", "tried on\n23 cells", ORANGE),
    )  # fmt: skip
    figure, ax = plt.subplots(figsize=(12.5, 2.3))
    for k, (text, note, colour) in enumerate(steps):
        ax.add_patch(plt.Rectangle((1.65 * k, 0), 1.3, 1, fc="white", ec=colour, lw=2))
        ax.text(1.65 * k + 0.65, 0.5, text, ha="center", va="center", fontsize=9.5)
        ax.text(1.65 * k + 0.65, -0.12, note, ha="center", va="top", fontsize=8.5, color="#444")
        if k:
            ax.annotate("", (1.65 * k - 0.03, 0.5), (1.65 * k - 0.32, 0.5),
                        arrowprops={"arrowstyle": "-|>", "color": "#555"})  # fmt: skip
    ax.text(0, 1.18, "Blue: measured on the evaluation folds.  Orange: tried, not ready for use.",
            fontsize=9.5)  # fmt: skip
    ax.set_xlim(-0.1, 1.65 * len(steps))
    ax.set_ylim(-0.7, 1.45)
    ax.axis("off")
    finish(figure, path)


def digit_places(d: dict[str, Any], path: Path) -> None:
    figure, ax = plt.subplots(figsize=(9, 3.2))
    for r in NAME:
        v = [100 * d["recognition"][r]["places"][p][2] for p in PLACES]
        ax.plot(range(8), v, "o-", color=COLOUR[r], lw=2, ms=6, label=r)
    ax.set_xticks(range(8), [p.replace(" ", "\n") for p in PLACES], fontsize=9)
    ax.set_ylim(40, 100)
    ax.set_title("Digits read right by what they stand for, %", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    plain(ax)
    ax.grid(visible=True, axis="y", color="#e8e8e4", lw=0.7)
    finish(figure, path)


def main() -> None:
    d, a, c = (json.loads(Path(f"benchmark/reading-{n}.json").read_text("utf-8"))
               for n in ("1.5.7", "audit-v1", "cost-1.5.7"))  # fmt: skip
    draw_readers(d, FIGURES / "read_models.png")
    draw_formats(a, FIGURES / "read_formats.png")
    draw_confusion(d, FIGURES / "read_confusion.png")
    draw_crops(FIGURES / "read_crops_invented.png")
    draw_degradation(d, FIGURES / "read_degradation.png")
    draw_kinds(d, FIGURES / "read_kinds.png")
    draw_confidence(d, FIGURES / "read_confidence.png")
    draw_cost(d, c, FIGURES / "read_cost.png")
    draw_overlap(d, FIGURES / "read_overlap.png")
    draw_whole(d, FIGURES / "read_whole.png")
    digit_places(d, FIGURES / "read_places.png")


if __name__ == "__main__":
    main()
