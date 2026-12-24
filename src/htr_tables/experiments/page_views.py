"""Pictures of single pages: what each step of M0 and M0+ saw and decided.

`pages` draws real training pages into the ignored folder `runs/`. They are restricted images and
must stay there. `demo` draws a synthetic page for the documentation; it is not a result.
"""

import argparse
from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes

from htr_tables.baselines import (
    ADAPTIVE,
    RIDGE,
    Diagnosis,
    M0Params,
    M0PlusParams,
    m0,
    m0_plus,
)
from htr_tables.benchmark import read_manifest, truths
from htr_tables.contracts import GroundTruth, Table, read_predictions
from htr_tables.dataset import ROOT
from htr_tables.drawn import synthetic
from htr_tables.experiments.baseline_report import failures
from htr_tables.experiments.baseline_study import RUNS
from htr_tables.experiments.common import image_files
from htr_tables.metrics import score_page
from htr_tables.rulings import WIDTH, find_masks, read_grey, shrink, summarise

BLUE, ORANGE, GREEN, RED = "#257de0", "#f47230", "#008a17", "#ec4647"


def draw(axis: Axes, tables: Sequence[Table], scale: float, colour: str, lw: float = 1.4) -> None:
    for table in tables:
        for line in table.boundaries:
            (x0, y0), (x1, y1) = line.top, line.bottom
            axis.plot([x0 / scale, x1 / scale], [y0 / scale, y1 / scale], color=colour, lw=lw)
        xs, ys = zip(*(table.outline + table.outline[:1]), strict=True)
        axis.plot([x / scale for x in xs], [y / scale for y in ys], color=colour, lw=lw)


def draw_lines(axis: Axes, seen: Diagnosis, height: int) -> None:
    """Accepted lines are solid blue. Rejected ones are dashed, with the reason on top."""
    for line in seen.lines:
        ends = [line.position + line.slope * (y - height / 2) for y in (seen.top, seen.bottom)]
        style = "-" if line.accepted else "--"
        colour, width = (BLUE, 1.4) if line.accepted else (ORANGE, 0.8)
        axis.plot(ends, [seen.top, seen.bottom], color=colour, lw=width, ls=style)
        if line.reason not in ("", "weak_support"):
            axis.text(ends[0], seen.top - 6, line.reason, rotation=60, fontsize=5, color=ORANGE)


def panels(
    image: np.ndarray, truth: GroundTruth | None, target: Path, title: str, dpi: int = 110
) -> None:
    size = (image.shape[1], image.shape[0])
    grey = shrink(image)
    scale = size[0] / WIDTH
    simple, ridges = find_masks(grey, size, ADAPTIVE), find_masks(grey, size, RIDGE)
    first = m0(simple, M0Params())
    second, seen = m0_plus(summarise(ridges), M0PlusParams())
    figure, axes = plt.subplots(2, 4, figsize=(20, 9), layout="constrained")
    flat = axes.ravel()
    for axis in flat:
        axis.imshow(grey, cmap="gray", vmin=0, vmax=255)
        axis.set_axis_off()
    masks = np.full((*grey.shape, 3), 255, np.uint8)
    masks[ridges.horizontal > 0] = (244, 114, 48)
    masks[ridges.vertical > 0] = (37, 125, 224)
    flat[1].imshow(255 - simple.ink, cmap="gray")
    flat[2].imshow(masks)
    draw_lines(flat[3], seen, grey.shape[0])
    draw(flat[4], first, scale, ORANGE)
    draw(flat[5], second, scale, BLUE)
    if truth:
        draw(flat[6], truth.tables, scale, GREEN, 2.4)
        draw(flat[6], second, scale, BLUE, 1)
        for table in second:
            xs, ys = zip(*(table.outline + table.outline[:1]), strict=True)
            flat[7].plot([x / scale for x in xs], [y / scale for y in ys], color=BLUE, lw=2)
        for table in truth.tables:
            xs, ys = zip(*(table.outline + table.outline[:1]), strict=True)
            flat[7].plot([x / scale for x in xs], [y / scale for y in ys], color=GREEN, lw=2)
    names = (
        "1. Original",
        "2. Ink after adaptive threshold (M0)",
        "3. Rulings: vertical blue, horizontal orange (M0+)",
        "4. Candidates of M0+: accepted blue, rejected dashed",
        "5. M0",
        "6. M0+",
        "7. M0+ (blue) on the true columns (green)",
        "8. Outlines: automatic blue, true green",
    )
    for axis, name in zip(flat, names, strict=True):
        axis.set_title(name, fontsize=10, loc="left")
    figure.suptitle(title, x=0.01, ha="left", fontsize=11)
    figure.savefig(target, dpi=dpi)
    plt.close(figure)


def real_pages(out: Path) -> None:
    """Two pages near each of four quality levels per material, chosen by rank, not by eye."""
    records = [r for r in read_manifest() if r.split == "train"]
    guesses = {p.page_id: p for p in read_predictions(RUNS / "M0+-oof.jsonl")[0]}
    images = image_files()
    out.mkdir(parents=True, exist_ok=True)
    pages = truths(ROOT, records)
    scores = [score_page(t, guesses[t.page_id]) for t in pages]
    for material in ("printed", "hand-drawn"):
        rows = [i for i, r in enumerate(records) if r.material == material]
        rows.sort(key=lambda i: (scores[i].f1(), records[i].page_id))
        for share in (0.02, 0.1, 0.25, 0.5, 0.75, 0.95):
            i = rows[int(share * (len(rows) - 1))]
            found = ", ".join(sorted(failures(pages[i], guesses[records[i].page_id], []))) or "none"
            title = (
                f"{material}, {share:.0%} quantile, F1 {scores[i].f1():.2f} (out of fold). "
                f"Drawn with the default design. Inferred categories: {found}"
            )
            target = out / f"{material}_{round(100 * share):02d}.png"
            panels(read_grey(images[records[i].page_id]), pages[i], target, title)
            print(target.as_posix())


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=["pages", "demo"])
    args = parser.parse_args()
    if args.command == "pages":
        real_pages(RUNS / "pages")
        return
    image, truth = synthetic()
    title = "SYNTHETIC page, drawn by code. An illustration of the steps, not a measured result."
    panels(image, truth, Path("docs/figures/baseline_steps_synthetic.png"), title, dpi=80)


if __name__ == "__main__":
    main()
