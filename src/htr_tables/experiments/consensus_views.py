"""Pictures of single votes: what each reference proposes, who wins, and what comes out.

`pages` draws real training pages into the ignored folder `runs/`. They are restricted images and
must stay there. `demo` draws invented pages for the documentation; it is not a result.
"""

import argparse
import pickle
from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from htr_tables.baselines import M0PlusParams, m0_plus
from htr_tables.consensus import Ballot, M2Params, agree
from htr_tables.contracts import GroundTruth, Table, read_predictions
from htr_tables.experiments.baseline_study import RUNS as BASE
from htr_tables.experiments.common import image_files
from htr_tables.experiments.consensus_study import RUNS, configurations, own_neighbours, sources
from htr_tables.experiments.page_views import BLUE, GREEN, ORANGE, draw
from htr_tables.experiments.retrieval_study import index_for, prediction, world
from htr_tables.experiments.retrieval_views import _opening
from htr_tables.joint_retrieval import Index, M1Params, Match, retrieve, transfer
from htr_tables.layouts import Layout, as_reference, read_layout
from htr_tables.metrics import score_page
from htr_tables.rulings import WIDTH, find_masks, read_grey, shrink, summarise


def panels(
    image: np.ndarray,
    query: Layout,
    index: Index,
    near: Sequence[Match],
    ballot: Ballot,
    built: Sequence[Table],
    plain: Sequence[Table],
    truth: GroundTruth,
    target: Path,
    title: str,
    dpi: int = 100,
) -> None:
    grey, scale = shrink(image), query.size[0] / WIDTH
    figure, axes = plt.subplots(2, 4, figsize=(20, 8.6), layout="constrained")
    flat = axes.ravel()
    for axis in flat:
        axis.imshow(grey, cmap="gray", vmin=0, vmax=255)
        axis.set_axis_off()

    def f1(tables: Sequence[Table]) -> str:
        score = score_page(truth, prediction(query, tables, (), "view"))
        return f"F1 {score.f1():.2f}, structure {'right' if score.structure_right else 'wrong'}"

    draw(flat[0], truth.tables, scale, GREEN)
    flat[0].set_title("Annotated columns", fontsize=10, loc="left")
    winner = ballot.patterns[ballot.rows.index(ballot.representative[0])]
    by_row = {m.row: m for m in near}
    for k, axis in enumerate(flat[1:6]):
        if k >= len(ballot.rows):
            continue
        m, pattern = by_row[ballot.rows[k]], ballot.patterns[k]
        tables = transfer(m, index.references[m.row], query)
        draw(axis, tables, scale, BLUE if pattern == winner else ORANGE)
        columns = " + ".join(str(n - 1) for n in pattern)
        axis.set_title(f"Vote {k + 1}{' (M1)' if k == 0 else ''}: {columns} columns, "
                       f"score {m.score:.2f}. {f1(tables)}", fontsize=10, loc="left")  # fmt: skip
    draw(flat[6], built, scale, BLUE)
    flat[6].set_title(f"M2, {ballot.share:.0%} of the votes. {f1(built)}", fontsize=10, loc="left")
    draw(flat[7], plain, scale, ORANGE)
    flat[7].set_title(f"M0+. {f1(plain)}", fontsize=10, loc="left")
    figure.suptitle(title, x=0.01, ha="left", fontsize=11)
    figure.savefig(target, dpi=dpi)
    plt.close(figure)


def real_pages(out: Path) -> None:
    """Two or three pages of each kind, drawn at random with a fixed seed. Five equal votes."""
    w, images, near, who = world(), image_files(), own_neighbours(), sources()
    index, params = index_for(M1Params()), configurations()["5 equal"]
    plain = {p.page_id: p for p in read_predictions(BASE / "M0+-oof.jsonl")[0]}
    with (RUNS / "ambiguity.pkl").open("rb") as file:
        kinds_of = pickle.load(file)
    made, first = [], []
    for i, truth in enumerate(w.truths):
        built, ballot = agree(index, w.layouts[i], near[i], who, params)
        made.append((built, ballot, score_page(truth, prediction(w.layouts[i], built, (), "M2"))))
        one, _ = agree(index, w.layouts[i], near[i], who, M2Params(neighbours=1))
        first.append(score_page(truth, prediction(w.layouts[i], one, (), "M1")))
    rows = [i for i in range(len(made)) if made[i][1]]
    printed = [r.material == "printed" for r in w.records]
    kinds = {
        "corrected": [i for i in rows if made[i][2].structure_right
                      and not first[i].structure_right],
        "damaged": [i for i in rows if first[i].structure_right
                    and not made[i][2].structure_right],
        "all_wrong": [i for i in rows if printed[i] and not made[i][2].structure_right
                      and not first[i].structure_right],
    }  # fmt: skip
    for i, kind in kinds_of.items():
        if kind != "commonest pattern":
            kinds.setdefault("variant_" + kind.split(",")[0].replace(" ", "_")[:40], []).append(i)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(14)
    for kind, members in kinds.items():
        usable = [i for i in members if made[i][1]]
        some = rng.choice(usable, min(3, len(usable)), replace=False).tolist()
        for n, i in enumerate(some):
            built, ballot, _ = made[i]
            assert ballot is not None
            target = out / f"{kind}_{n + 1}.png"
            page = w.records[i]
            panels(read_grey(images[page.page_id]), w.layouts[i], index, near[i], ballot, built,
                   plain[page.page_id].tables, w.truths[i], target,
                   f"{kind.replace('_', ' ')} ({len(members)} pages), {page.material}. "
                   "Out of fold", 60)  # fmt: skip
            print(target.as_posix())


def demo(target: Path) -> None:
    def look(name: str, image: np.ndarray) -> tuple[Layout, list[Table]]:
        size, params = (image.shape[1], image.shape[0]), M0PlusParams()
        tables, seen = m0_plus(summarise(find_masks(shrink(image), size, params.image)), params)
        return read_layout(name, size, seen), tables

    form = [[130, 190, 250, 470, 540, 660, 760], [850, 900, 1130, 1230, 1300, 1390, 1480]]
    fewer = [form[0], [x for x in form[1] if x != 1230]]
    whole = [[130, 190, 250, 470, 540, 660, 760, 900, 1130, 1230, 1300, 1390, 1480]]
    index = Index(
        [
            as_reference(look(f"r{k}", _opening(form, 0, k)[0])[0], _opening(annotated, 0, k)[1])
            for k, annotated in enumerate((fewer, form, whole, form, form))
        ],
        M1Params(),
    )
    asked = [[round(800 + 0.93 * (x - 800) + 18) for x in t] for t in form]
    image, tables = _opening(asked, 1, 9, gone=(10,))
    query, plain = look("query", image)
    found = retrieve(index, query, np.ones(5, bool))
    who = [(str(k), str(k)) for k in range(5)]
    built, ballot = agree(index, query, found.matches, who, M2Params())
    assert ballot is not None
    truth = GroundTruth("query", image.shape[1], image.shape[0], tables)
    title = (
        "SYNTHETIC pages, drawn by code. An illustration of M2, not a measured result. Five "
        "references of one form, annotated in three ways. Blue: the winning pattern"
    )
    panels(image, query, index, found.matches, ballot, built, plain, truth, target, title, 75)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=["pages", "demo"])
    if parser.parse_args().command == "pages":
        real_pages(RUNS / "pages")
    else:
        demo(Path("docs/figures/m2_steps_synthetic.png"))


if __name__ == "__main__":
    main()
