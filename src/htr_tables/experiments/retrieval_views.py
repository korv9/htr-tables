"""Pictures of single retrievals: query, reference, alignment and competing hypotheses.

`pages` draws real training pages into the ignored folder `runs/`. They are restricted images and
must stay there. `demo` draws invented pages for the documentation; it is not a result.
"""

import argparse
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes

from htr_tables.baselines import M0PlusParams, m0_plus
from htr_tables.contracts import GroundTruth, Prediction, Table, read_predictions
from htr_tables.experiments.baseline_study import RUNS as BEFORE
from htr_tables.experiments.common import image_files
from htr_tables.experiments.page_views import BLUE, GREEN, ORANGE, draw
from htr_tables.experiments.retrieval_study import RUNS, forms, prediction, world
from htr_tables.joint_retrieval import Index, M1Params, Match, Retrieval, retrieve, transfer
from htr_tables.layouts import Layout, ReferenceLayout, as_reference, read_layout
from htr_tables.metrics import score_page
from htr_tables.rulings import WIDTH, find_masks, read_grey, shrink, summarise


def _rulings(axis: Axes, layout: Layout, height: int) -> None:
    """Candidate rulings, darker when they cover more of the ruled height."""
    top, bottom = layout.top * height, layout.bottom * height
    middle = (top + bottom) / 2
    for x, support in zip(layout.x.tolist(), layout.support.tolist(), strict=True):
        ends = [x * WIDTH + layout.slope(x) * (y - middle) for y in (top, bottom)]
        axis.plot(ends, [top, bottom], color=ORANGE, lw=1.3, alpha=max(0.15, min(1, support)))


def _correspondence(axis: Axes, query: Layout, reference: ReferenceLayout, match: Match) -> None:
    """Reference boundaries above, query rulings below, joined where they were matched."""
    lines = reference.lines
    pairs = dict(match.pairs)
    for i, x in enumerate(lines.tolist()):
        axis.plot([x, x], [0.72, 1], color=GREEN, lw=2)
        if i in pairs:
            axis.plot([x, query.x[pairs[i]]], [0.72, 0.28], color="#8a94a0", lw=0.8)
    matched = set(pairs.values())
    for j, (x, support) in enumerate(zip(query.x.tolist(), query.support.tolist(), strict=True)):
        colour = BLUE if j in matched else ORANGE
        axis.plot([x, x], [0, 0.28], color=colour, lw=2, alpha=max(0.15, min(1, support)))
    axis.set_xlim(0, 1)
    axis.set_yticks([0.14, 0.86], ["query", "reference"])
    axis.set_xticks([])
    for side in axis.spines.values():
        side.set_visible(False)


def panels(
    images: tuple[np.ndarray, np.ndarray],
    query: Layout,
    reference: ReferenceLayout,
    found: Retrieval,
    others: Sequence[ReferenceLayout],
    plain: Sequence[Table],
    truth: GroundTruth | None,
    target: Path,
    title: str,
    dpi: int = 100,
) -> None:
    """`others` holds the reference of the best match for one and for two tables."""
    best = found.best
    assert best is not None
    grey, seen = (shrink(i) for i in images)
    scale, other_scale = query.size[0] / WIDTH, reference.layout.size[0] / WIDTH
    figure, axes = plt.subplots(2, 4, figsize=(20, 8.6), layout="constrained")
    flat = axes.ravel()
    for k, axis in enumerate(flat):
        if k == 2:
            continue
        axis.imshow(seen if k == 1 else grey, cmap="gray", vmin=0, vmax=255)
        axis.set_axis_off()
    _rulings(flat[0], query, grey.shape[0])
    own = replace(best, places=((1.0, 0.5),) * best.tables)
    draw(flat[1], transfer(own, reference, reference.layout), other_scale, GREEN)
    _correspondence(flat[2], query, reference, best)
    draw(flat[3], transfer(own, reference, query), scale, ORANGE)
    draw(flat[4], transfer(best, reference, query), scale, BLUE)
    names = [
        "1. Query and its candidate rulings",
        "2. Retrieved reference with its columns",
        f"3. {len(best.pairs)} of {best.boundaries} boundaries matched",
        "4. Reference columns before alignment",
        f"5. After alignment: scale {best.scale:.2f}, score {best.score:.2f}",
    ]
    for axis, count, source in zip(flat[5:7], (1, 2), others, strict=True):
        match = found.hypothesis(count)
        if match:
            draw(axis, transfer(match, source, query), scale, BLUE if match is best else ORANGE)
        names.append(f"{4 + count + 1}. Best with {count} table(s): "
                     + (f"score {match.score:.2f}" if match else "none"))  # fmt: skip
    draw(flat[7], plain, scale, ORANGE)
    if truth:
        draw(flat[7], truth.tables, scale, GREEN, 1)
    names.append("8. M0+ (orange)" + (" on the true columns (green)" if truth else ""))
    for axis, name in zip(flat, names, strict=True):
        axis.set_title(name, fontsize=10, loc="left")
    figure.suptitle(title, x=0.01, ha="left", fontsize=11)
    figure.savefig(target, dpi=dpi)
    plt.close(figure)


def real_pages(out: Path) -> None:
    """Three pages of each kind, drawn at random with a fixed seed."""
    from htr_tables.experiments.retrieval_report import stored

    w, images, form = world(), image_files(), forms()
    found: list[Retrieval] = stored("M1-oof")
    plain = {p.page_id: p for p in read_predictions(BEFORE / "M0+-oof.jsonl")[0]}
    guesses = {p.page_id: p for p in read_predictions(RUNS / "M1-oof.jsonl")[0]}
    new = [score_page(t, guesses[t.page_id]) for t in w.truths]
    old = [score_page(t, plain[t.page_id]) for t in w.truths]
    material = [r.material for r in w.records]
    same = [bool(f.best and form[i] and form[f.best.row] == form[i]) for i, f in enumerate(found)]
    printed = [m == "printed" for m in material]
    rows = range(len(found))
    kinds = {
        "rescued": [i for i in rows if new[i].structure_right and not old[i].structure_right],
        "partial": [i for i in rows if (b := found[i].best) and new[i].f1() > 0.9
                    and len(b.pairs) < 0.75 * b.boundaries],
        "count_fixed": [i for i in rows if new[i].table_count_right
                        and not old[i].table_count_right],
        "count_wrong": [i for i in rows if not new[i].table_count_right and found[i].best],
        "wrong_form": [i for i in rows if form[i] and not same[i] and new[i].f1() < 0.7],
        "right_form_wrong_columns": [i for i in rows if same[i] and not new[i].columns_right],
        "hand_drawn_failed": [i for i in rows if not printed[i] and new[i].f1() < 0.5],
        "baseline_better": [i for i in rows if printed[i] and old[i].f1() > new[i].f1() + 0.15],
    }  # fmt: skip
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(13)
    for kind, members in kinds.items():
        usable = [i for i in members if found[i].best]
        for n, i in enumerate(rng.choice(usable, min(3, len(usable)), replace=False).tolist()):
            best = found[i].best
            assert best is not None
            sources = [
                w.references[m.row] if (m := found[i].hypothesis(c)) else w.references[best.row]
                for c in (1, 2)
            ]
            title = (
                f"{kind.replace('_', ' ')} ({len(members)} pages), {material[i]}. "
                f"M1: F1 {new[i].f1():.2f}, tables {new[i].tables_found} of {new[i].tables_true}. "
                f"M0+: F1 {old[i].f1():.2f}, tables {old[i].tables_found}. Out of fold"
            )
            pictures = [read_grey(images[w.records[j].page_id]) for j in (i, best.row)]
            target = out / f"{kind}_{n + 1}.png"
            panels(
                (pictures[0], pictures[1]),
                w.layouts[i],
                w.references[best.row],
                found[i],
                sources,
                plain[w.records[i].page_id].tables,
                w.truths[i],
                target,
                title,
            )
            print(target.as_posix())


def _opening(
    groups: Sequence[Sequence[int]], dirt: int, seed: int, gone: Sequence[int] = ()
) -> tuple[np.ndarray, tuple[Table, ...]]:
    """An invented opening. `gone` lists boundaries that are in the truth but not drawn."""
    from htr_tables.contracts import Boundary

    rng = np.random.default_rng(seed)
    image = np.full((1100, 1600), 212, np.uint8)
    image[:, :26] = 40
    image[:, -30:] = 40
    top, bottom, tables, k = 170, 1010, [], 0
    for lines in groups:
        for x in lines:
            if k not in gone:
                cv2.line(image, (x, top), (x, bottom), 105, 2)
            k += 1
        for y in range(top, bottom + 1, 42):
            cv2.line(image, (lines[0], y), (lines[-1], y), 165, 1)
            for x in range(lines[1] + 10, lines[-1] - 30, 17):
                if rng.random() < 0.45:
                    end = (x + 8, y - int(rng.integers(12, 30)))
                    cv2.line(image, (x, y - 5), end, 80, 2, cv2.LINE_AA)
        a, b = float(lines[0]), float(lines[-1])
        inner = tuple(Boundary((float(x), top), (float(x), bottom)) for x in lines[1:-1])
        tables.append(Table(((a, top), (b, top), (b, bottom), (a, bottom)), inner))
    for _ in range(dirt):
        x, y = int(rng.integers(100, 1500)), int(rng.integers(200, 500))
        cv2.line(image, (x, y), (x + 3, y + 380), 95, 3)
    noisy = image + rng.normal(0, 4, image.shape)
    return np.clip(noisy, 0, 255).astype(np.uint8), tuple(tables)


def demo(target: Path) -> None:
    def look(name: str, image: np.ndarray) -> tuple[Layout, list[Table]]:
        size, params = (image.shape[1], image.shape[0]), M0PlusParams()
        evidence = summarise(find_masks(shrink(image), size, params.image))
        tables, seen = m0_plus(evidence, params)
        return read_layout(name, size, seen), tables

    form = [[130, 190, 250, 470, 540, 660, 760], [850, 900, 1130, 1230, 1300, 1390, 1480]]
    spanning = [[130, 260, 420, 660, 740, 930, 1010, 1240, 1310, 1480]]
    pages = [_opening(form, 0, 1), _opening(spanning, 0, 2)]
    references = [
        as_reference(look(n, image)[0], tables)
        for n, (image, tables) in zip(("two tables", "one table"), pages, strict=True)
    ]
    asked = [[round(800 + 0.92 * (x - 800) + 25) for x in t] for t in form]
    image, tables = _opening(asked, 3, 5, gone=(0, 4, 13))
    query, plain = look("query", image)
    found = retrieve(Index(references, M1Params()), query, np.ones(2, bool))
    assert found.best is not None
    truth = GroundTruth("query", image.shape[1], image.shape[0], tables)
    guess: Prediction = prediction(
        query, transfer(found.best, references[found.best.row], query), (), "M1"
    )
    title = (
        "SYNTHETIC pages, drawn by code. An illustration of M1, not a measured result. "
        f"Three rulings are missing and three are false. F1 of M1 here: "
        f"{score_page(truth, guess).f1():.2f}"
    )
    panels(
        (image, pages[found.best.row][0]),
        query,
        references[found.best.row],
        found,
        (references[1], references[0]),
        plain,
        truth,
        target,
        title,
        dpi=75,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=["pages", "demo"])
    if parser.parse_args().command == "pages":
        real_pages(RUNS / "pages")
    else:
        demo(Path("docs/figures/m1_steps_synthetic.png"))


if __name__ == "__main__":
    main()
