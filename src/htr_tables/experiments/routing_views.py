"""Pictures of single choices: the annotation, both answers, and which one M3 took.

`pages` draws real training pages into the ignored folder `runs/`. They are restricted images and
must stay there. `demo` draws invented pages for the documentation; it is not a result.
"""

import argparse
from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.axes import Axes

from htr_tables.baselines import M0PlusParams, m0_plus
from htr_tables.consensus import M2Params, agree
from htr_tables.contracts import GroundTruth, Table
from htr_tables.experiments.common import image_files, load_pickle
from htr_tables.experiments.consensus_study import sources
from htr_tables.experiments.page_views import BLUE, GREEN, ORANGE, draw
from htr_tables.experiments.retrieval_study import index_for, prediction, world
from htr_tables.experiments.retrieval_views import _opening
from htr_tables.experiments.routing_study import RUNS, load_rows, settings, voted
from htr_tables.joint_retrieval import Index, M1Params, retrieve
from htr_tables.layouts import as_reference, read_layout
from htr_tables.metrics import score_page
from htr_tables.routing import AGREEMENT, SCORE, columns, describe
from htr_tables.rulings import WIDTH, find_masks, read_grey, shrink, summarise


def row_of(
    axes: Sequence[Axes],
    image: np.ndarray,
    truth: GroundTruth,
    plain: Sequence[Table],
    built: Sequence[Table],
    second: bool,
    title: str,
) -> None:
    grey, scale = shrink(image), truth.width / WIDTH
    layout = read_layout("view", (truth.width, truth.height), m0_plus(
        summarise(find_masks(grey, (truth.width, truth.height), M0PlusParams().image)),
        M0PlusParams())[1])  # fmt: skip
    for axis, tables, colour, name, taken in (
        (axes[0], truth.tables, GREEN, title, False),
        (axes[1], plain, ORANGE, "M0+", not second),
        (axes[2], built, BLUE, "M2-5", second),
    ):
        axis.imshow(grey, cmap="gray", vmin=0, vmax=255)
        axis.set_axis_off()
        draw(axis, tables, scale, colour)
        axis.set_xlim(0, grey.shape[1])  # a wrong answer may reach outside the image
        axis.set_ylim(grey.shape[0], 0)
        if axis is not axes[0]:
            s = score_page(truth, prediction(layout, tables, (), "view"))
            right = "structure right" if s.structure_right else "structure wrong"
            name = f"{'CHOSEN: ' if taken else ''}{name}. F1 {s.f1():.2f}, {right}"
        axis.set_title(name, fontsize=10, loc="left", weight="bold" if taken else "normal")


def real_pages(out: Path, each: int = 3) -> None:
    """The worst wrong choices of each kind, and a random draw of other large differences."""
    w, images, who, index = world(), image_files(), sources(), index_for(M1Params())
    plus, near = load_pickle(RUNS / "plus.pkl")["rows"], load_pickle(RUNS / "near.pkl")["rows"]
    chosen, kept, table = (
        settings(w.records)["M0+"],
        load_pickle(RUNS / "select.pkl"),
        load_rows(None),
    )
    gain = np.array([kept["gains"][kept["selected"][int(f)]][i] for i, f in enumerate(table.fold)])
    pick, lost = gain > 0, table.f1.max(axis=1)
    lost = lost - table.f1[np.arange(len(pick)), pick.astype(int)]
    out.mkdir(parents=True, exist_ok=True)
    x = table.x[:, columns([SCORE, AGREEMENT])]
    for kind, taken in (("wrong_M2-5", True), ("wrong_M0+", False)):
        worst = np.flatnonzero((pick == taken) & (lost > 0.2))
        some = np.random.default_rng(15).permutation(worst)[: 2 * each].tolist()
        for start in range(0, len(some), each):
            here = some[start : start + each]
            figure, axes = plt.subplots(
                len(here), 3, figsize=(18, 4.6 * len(here)), layout="constrained", squeeze=False
            )
            for line, i in zip(axes, here, strict=True):
                own = int(table.fold[i])
                built, _ = voted(w.layouts[i], near[i][own], index, who)
                row_of(
                    line, read_grey(images[w.records[i].page_id]), w.truths[i],
                    plus[i][chosen[own, own]][0].tables, built.tables, bool(pick[i]),
                    f"{w.records[i].material}, mean score {x[i, 0]:.2f}, agreement {x[i, 1]:.2f}",
                )  # fmt: skip
            target = out / f"{kind}_{start // each + 1}.png"
            figure.savefig(target, dpi=60)
            plt.close(figure)
            print(target.as_posix(), len(worst))


def demo(target: Path, limit: float = 0.65) -> None:
    form = [[130, 190, 250, 470, 540, 660, 760], [850, 900, 1130, 1230, 1300, 1390, 1480]]
    other = [[130, 330, 400, 620, 690, 760], [850, 1010, 1090, 1190, 1410, 1480]]
    params = M0PlusParams()

    def look(image: np.ndarray) -> tuple:
        size = image.shape[1], image.shape[0]
        tables, seen = m0_plus(summarise(find_masks(shrink(image), size, params.image)), params)
        return read_layout("synthetic", size, seen), tables, seen

    index = Index(
        [as_reference(look(_opening(form, 0, k)[0])[0], _opening(form, 0, k)[1]) for k in range(5)],
        M1Params(),
    )
    who = [(str(k), str(k)) for k in range(5)]
    figure, axes = plt.subplots(2, 3, figsize=(16, 8), layout="constrained")
    for line, asked, gone, name in (
        (axes[0], [[round(800 + 0.93 * (x - 800) + 18) for x in t] for t in form], (3, 10),
         "Known form, two faint lines"),
        (axes[1], other, (), "Form without a reference"),
    ):  # fmt: skip
        image, tables = _opening(asked, 1, 9, gone=gone)
        query, plain, seen = look(image)
        near = retrieve(index, query, np.ones(5, bool)).matches
        built, ballot = agree(index, query, near, who, M2Params())
        a, b = (prediction(query, t, (), "view") for t in (plain, built))
        x = describe(query, seen, a, near, ballot, b)
        truth = GroundTruth("synthetic", image.shape[1], image.shape[0], tables)
        row_of(line, image, truth, plain, built, x[SCORE] >= limit,
               f"{name}. Mean score {x[SCORE]:.2f}, agreement {x[AGREEMENT]:.2f}")  # fmt: skip
    figure.suptitle(
        "SYNTHETIC pages, drawn by code. M3 illustrated, not a measured result. Here M2-5 is "
        f"taken when the mean score is at least {limit}, a limit set by hand for this picture",
        x=0.01, ha="left", fontsize=11,
    )  # fmt: skip
    figure.savefig(target, dpi=75)
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=["pages", "demo"])
    if parser.parse_args().command == "pages":
        real_pages(RUNS / "pages")
    else:
        demo(Path("docs/figures/m3_steps_synthetic.png"))


if __name__ == "__main__":
    main()
