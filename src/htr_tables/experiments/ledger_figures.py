"""Public figures of Sprint 1.5.8: the open Swedish ledger, and results recovered from ARDIS.

    python -m htr_tables.experiments.ledger_figures

Scans of ledger 07393 are CC BY and may be shown with their credit and a note of changes, which are
printed below each picture. No register value and no ARDIS picture is shown.
"""

import json
from pathlib import Path
from typing import Any

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from htr_tables import ledger
from htr_tables.experiments.baseline_report import AQUA
from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY, ORANGE
from htr_tables.experiments.gallery import around
from htr_tables.experiments.partition_report import plain
from htr_tables.profiles import MIGRATION, WARD_LEDGER
from htr_tables.registry import load, root

FOLIO = 5
RECOVERED = Path("benchmark/recovered-1.5.8.json")
# Seen by eye on folio 5: folds at the first and last, the join of two photographs in the middle.
EDGES = (45, 1190, 1770, 2290, 3440)


def credit(figure: plt.Figure, changes: str) -> None:
    text = f"{load()['rotemansarkivet']['citation']} {changes}"
    figure.text(0.01, 0.005, text, fontsize=7.5, color="#4a525a", va="bottom")


def save(figure: plt.Figure, path: Path, dpi: int) -> None:
    figure.savefig(path, dpi=dpi, facecolor="white")
    plt.close(figure)


def draw_anatomy(image: np.ndarray, path: Path) -> None:
    figure, ax = plt.subplots(figsize=(14, 7))
    ax.imshow(image[:, :, ::-1])
    names = ("Person and birth", "Marital status, health, school", "Church and tax", "Moves, death")
    for k, (a, b) in enumerate(WARD_LEDGER.panels):
        x0, x1 = EDGES[k], EDGES[k + 1]
        colour = BLUE if k % 2 == 0 else ORANGE
        ax.plot([x0 + 8, x1 - 8], [-30, -30], color=colour, lw=3, clip_on=False)
        ax.text((x0 + x1) / 2, -48, f"Columns {a} to {b}\n{names[k]}", ha="center", va="bottom",
                fontsize=10)  # fmt: skip
    for x, name in ((1190, "fold"), (1770, "join of two\nphotographs"), (2290, "fold")):
        ax.plot([x, x], [image.shape[0] + 5, image.shape[0] + 40], color="#1f2328", lw=1,
                clip_on=False)  # fmt: skip
        ax.text(x, image.shape[0] + 50, name, ha="center", va="top", fontsize=9)
    ax.set_axis_off()
    figure.subplots_adjust(0.01, 0.09, 0.99, 0.88)
    credit(figure, f"Folio {FOLIO}, scaled down; labels are ours, from looking at the picture.")
    save(figure, path, 95)


def draw_cells(image: np.ndarray, path: Path) -> None:
    page = ledger.read_page(image, "f", "d")
    top, low, wide = 560, 1080, 1150
    shown = image[top:low, 30:wide].copy()
    for cell in page.cells:
        ring = (np.array(cell.polygon) - [30, top]).round().astype(np.int32)
        cv2.polylines(shown, [ring], True, (214, 120, 42), 1, cv2.LINE_AA)
    figure = plt.figure(figsize=(12, 9))
    grid = figure.add_gridspec(3, 5, height_ratios=(3, 3, 1.1), hspace=0.16, wspace=0.12)
    for k, (part, title) in enumerate(
        ((image[top:low, 30:wide], "Original"), (shown, "Cells of columns 1 to 7, found by rules"))
    ):
        ax = figure.add_subplot(grid[k, :])
        ax.imshow(part[:, :, ::-1])
        ax.set_title(title, loc="left", fontsize=10)
        ax.set_axis_off()
    for k, row in enumerate((17, 18, 19, 20, 21)):
        cell = next(c for c in page.cells if (c.row + 1, c.col) == (row, 3))
        ax = figure.add_subplot(grid[2, k])
        ax.imshow(around(image, np.array(cell.polygon), 0.3)[:, :, ::-1])
        ax.set_title(f"Row {row}, birth year", loc="left", fontsize=9)
        ax.set_axis_off()
    figure.subplots_adjust(0.01, 0.045, 0.99, 0.97)
    credit(figure, f"Folio {FOLIO}, cut out; outlines are ours. Nothing has been read or checked.")
    save(figure, path, 90)


def draw_versions(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(10, 2.9))
    versions = ("v1", "v2", "v3")
    colours = {"development": GREY, "evaluation": BLUE}
    names = {
        "development": "Folios 10 and 13, used to make v3",
        "evaluation": "Folios 11, 12 and 14, annotated later",
    }
    for ax, key, title in ((axes[0], "mean", "Mean error of row lines, pixels"),
                           (axes[1], "over4", "Lines more than 4 pixels off, %")):  # fmt: skip
        for j, part in enumerate(names):
            for k, v in enumerate(versions):
                got = d[v][part]
                value = got[key] if key == "mean" else 100 * got[key] / got["n"]
                y = k + 0.2 * (2 * j - 1)
                ax.barh(y, value, 0.34, color=colours[part], label=names[part] if not k else None)
                text = f"{value:.1f}" if key == "mean" else f"{got[key]} of {got['n']}"
                ax.text(value, y, f" {text}", va="center", fontsize=9)
        ax.set_yticks(range(3), versions)
        ax.invert_yaxis()
        ax.set_title(title, loc="left", fontsize=10)
        ax.margins(x=0.18)
        plain(ax)
    axes[0].legend(frameon=False, fontsize=8.5, loc="lower right")
    figure.text(0.01, 0.01, "References by an agent, unchecked by people. All folios had been seen "
                "when v2 and v3 were made: no result here is held out.", fontsize=8,
                color="#4a525a")  # fmt: skip
    figure.tight_layout(rect=(0, 0.07, 1, 1))
    save(figure, path, 130)


def draw_ardis(d: dict[str, Any], path: Path) -> None:
    figure, ax = plt.subplots(figsize=(10, 3.2))
    names = {"m0": "Four classifiers, one per digit", "m1": "One shared digit classifier",
             "m2": "Recurrent network with CTC"}  # fmt: skip
    colours = {"m0": BLUE, "m1": ORANGE, "m2": AQUA}
    tests = ("Other parishes,\nsame years", "Years never seen,\nknown digits",
             "A decade whose digit\nwas never seen there")  # fmt: skip
    for j, m in enumerate(names):
        fold = d["folds"][m]
        never = max(v for f in ("decade-1890s", "decade-1930s") for v in fold[f].values())
        values = (d["grouped"][m]["mean"], fold["pooled"]["exact"], never)
        for k, value in enumerate(values):
            x = k + 0.27 * (j - 1)
            ax.bar(x, value, 0.25, color=colours[m], label=names[m] if not k else None)
            ax.text(x, value + 2, f"{value:.0f}", ha="center", fontsize=9)
    ax.set_xticks(range(3), tests)
    ax.set_ylim(0, 108)
    ax.set_title("Whole years read right, % (ARDIS)", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    plain(ax)
    ax.grid(visible=False, axis="x")
    ax.grid(axis="y", color="#e6e8eb", lw=0.8)
    figure.text(0.01, 0.01, f"Data: {d['citation']}. First group: mean of three trainings; others: "
                "one.", fontsize=8, color="#4a525a")  # fmt: skip
    figure.tight_layout(rect=(0, 0.06, 1, 1))
    save(figure, path, 130)


def draw_years(path: Path) -> None:
    spans = (("Finnish records: volumes", *MIGRATION.period, BLUE),
             ("Ledger 07393: entries", *WARD_LEDGER.period, ORANGE),
             ("Ledger 07393: births read by eye on two folios", 1796, 1883, ORANGE),
             ("ARDIS: years", 1891, 1978, AQUA))  # fmt: skip
    figure, ax = plt.subplots(figsize=(10, 2.5))
    for k, (_, a, b, colour) in enumerate(spans):
        ax.barh(k, b - a + 1, 0.45, left=a, color=colour)
        ax.text(b + 3, k, f"{a} to {b}", va="center", fontsize=9)
    ax.set_yticks(range(len(spans)), [s[0] for s in spans])
    ax.invert_yaxis()
    ax.set_xlim(1730, 2010)
    ax.set_title("Years written in the material", loc="left", fontsize=10)
    plain(ax)
    figure.tight_layout()
    save(figure, path, 130)


def main() -> None:
    found = json.loads(RECOVERED.read_text(encoding="utf-8"))
    pdf = root("rotemansarkivet") / "rotemansarkivet-78-79.pdf"
    image = ledger.decode(ledger.embedded_images(pdf)[FOLIO])
    draw_anatomy(image, FIGURES / "ledger_anatomy.jpg")
    draw_cells(image, FIGURES / "ledger_cells.jpg")
    draw_versions(found["ledger 07393"], FIGURES / "ledger_versions.png")
    draw_ardis(found["ardis"], FIGURES / "ardis_years.png")
    draw_years(FIGURES / "datasets_years.png")


if __name__ == "__main__":
    main()
