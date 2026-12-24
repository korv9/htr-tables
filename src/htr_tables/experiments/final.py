"""Sprint 1.6: the whole final evaluation as one command, rehearsed on the development split.

system     fits what is left to fit, on training pages, and writes benchmark/v2/system.json
run dev    every method on the development pages: predictions, their hash, then the scores
report dev scores the stored answers again; pictures (local) and figures show them
run test   refuses, until the owner has written benchmark/v2/approval.json by hand

Protocol: docs/experiments/protocol-v2.md. Predictions are made from images only and hashed before
any annotation of the split is read.
"""

import csv
import json
import sys
import time
from collections.abc import Sequence
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.benchmark import OUT as MANIFEST
from htr_tables.benchmark import read_manifest, truths
from htr_tables.bootstrap import compare
from htr_tables.contracts import GroundTruth, Prediction
from htr_tables.dataset import annotation_files
from htr_tables.experiments import baseline_study as m0
from htr_tables.experiments import consensus_study as m2
from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments import routing_study as m3
from htr_tables.experiments.common import ROOT, image_files, load_pickle, save_pickle
from htr_tables.experiments.common import write_predictions as write
from htr_tables.experiments.partition_study import (
    FEW,
    FOLDS_RUN,
    Seen,  # noqa: F401  its stored maps need it here
    _inputs,
    advice_of,
    cuts,
)
from htr_tables.experiments.partition_study import RUNS as M6RUNS
from htr_tables.experiments.validation_study import PILOT, networks
from htr_tables.files import file_hash, read, write_whole
from htr_tables.fusion import middle_of
from htr_tables.joint_retrieval import retrieve, transfer
from htr_tables.page2013 import read_page
from htr_tables.partition import NOBODY, Advice, PartitionParams, choose, place, reach
from htr_tables.separators import LINE, heat_graph, page_array
from htr_tables.splits import PageRecord
from htr_tables.truth import ground_truth

RUNS, OUT = Path("runs/1.6"), Path("benchmark/v2")
PROTOCOL = Path("docs/experiments/protocol-v2.md")
LINES = (0.3, 4.0)  # price and sides of a line: what most of the five folds chose
P2 = PartitionParams("P2", *LINES, 4.0, 0.5)  # the same
P4 = PartitionParams("P4", *LINES, sliver=0.5)
MAIN = "M6b-P4, mean of five"
BATCH = 16


class Sealed(SystemExit):
    """The test split may not be touched."""


def approved() -> None:
    """Only the owner writes the approval, and it names the protocol as it was approved."""
    file = OUT / "approval.json"
    if not file.exists():
        raise Sealed("the test split is sealed: no approval by the owner")
    if read(file).get("protocol sha256") != file_hash(PROTOCOL):
        raise Sealed("the test split is sealed: the approval is for another protocol")


def weights() -> dict[int, tuple[dict[str, Any], Path]]:
    return {held: (params, file.with_name("best.pt"))
            for held, (_, params, file) in sorted(networks(PILOT, FOLDS_RUN).items())}  # fmt: skip


def system() -> None:
    """P4 decides between one and two tables; its weights come from the five inner folds."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    w, near = m1.world(), load_pickle(m3.RUNS / "near.pkl")["rows"]
    x, two = [], []
    for held in range(5):
        stored: Any = load_pickle(M6RUNS / f"seen-{held}.pkl")
        for i, seen in stored["pages"].items():
            if w.records[i].fold != stored["inner"]:
                continue
            row = _inputs(seen, LINES, advice_of(i, held, near[i][held]))
            if row is not None:
                x.append(row)
                two.append(len(w.truths[i].tables) > 1)
    model = make_pipeline(StandardScaler(), LogisticRegression(C=0.3)).fit(x, two)
    RUNS.mkdir(parents=True, exist_ok=True)
    save_pickle(RUNS / "division.pkl", model)
    write_whole(OUT / "system.json", {
        "main method": MAIN, "lines": LINES, "pages fitted for P4": len(x),
        "regression": {"mean": model[0].mean_.tolist(), "scale": model[0].scale_.tolist(),
                       "weights": model[-1].coef_[0].tolist(),
                       "constant": float(model[-1].intercept_[0])},
        "networks sha256": {str(h): file_hash(f) for h, (_, f) in weights().items()},
        "earlier choices sha256": {str(p.as_posix()): file_hash(p) for p in (
            m0.RUNS / "selection.json", m1.RUNS / "selection.json", m2.RUNS / "selection.json",
            m3.RUNS / "selection.json")},
    })  # fmt: skip
    print(len(x), "pages,", model[-1].coef_[0].round(3).tolist())


@lru_cache(1)
def _nets() -> list[Any]:
    import torch

    from htr_tables.segmenter import M6Params, network

    made = []
    for params, file in weights().values():
        net = network(M6Params(**params))
        net.load_state_dict(torch.load(file, "cpu", weights_only=True))
        made.append(net)
    return made


def maps(greys: Sequence[np.ndarray]) -> np.ndarray:
    """Mean of the maps of the five networks. None of them saw a page of this split."""
    import torch

    from htr_tables.segmenter import Pages, heats

    pages = Pages(torch.from_numpy(np.stack([page_array(g) for g in greys])), [], [])
    return np.mean([heats(net, pages).astype(np.float32) for net in _nets()], axis=0) / 255


def neural(records: Sequence[PageRecord]) -> list[dict[str, Prediction]]:
    from htr_tables.rulings import read_grey

    w, images, model = m1.world(), image_files(), load_pickle(RUNS / "division.pkl")
    name = m1._selection(m1.RUNS)["None"]
    index, made = m1.index_for(m1.configurations()[name]), []
    for k in range(0, len(records), BATCH):
        some = records[k : k + BATCH]
        greys = [read_grey(images[r.page_id]) for r in some]
        for r, heat in zip(some, maps(greys), strict=True):
            layout = m1.layout_of(images[r.page_id], r.page_id)
            graph = heat_graph(heat, layout)
            ends = reach(heat[LINE], graph, layout)
            allowed = np.array([t.group_id != r.group_id for t in w.records])
            found = retrieve(index, layout, allowed, m3.KEEP)
            best = found.matches[:FEW] if found.best else ()
            placed = [transfer(m, index.references[m.row], layout) for m in best]
            at = [c for t in placed for c in cuts(t, middle_of(layout), layout.size[0])]
            advice = Advice(
                tuple(m.tables for m in best), tuple(at), best[0].score if best else 0.0
            )
            row = _features(graph, advice)
            chance = None if row is None else float(model.predict_proba([row])[0, 1])
            answers = {}
            for name, params, known, learned in (
                ("M6b-P2, mean of five", P2, NOBODY, None), (MAIN, P4, advice, chance)
            ):  # fmt: skip
                path = choose(graph, params, known, learned)
                answers[name] = Prediction(r.page_id, *layout.size, "M6b-P", "R",
                                           tuple(place(path, graph, ends, layout)))  # fmt: skip
            made.append(answers)
        print("networks", min(k + BATCH, len(records)), "of", len(records), flush=True)
    return made


def _features(graph: Any, advice: Advice) -> list[float] | None:  # noqa: ANN401
    from htr_tables.partition import decoder, features, paths

    found = paths(graph, decoder(*LINES), P4.sliver)
    return features(found, graph, advice) if len(found) > 1 else None


def _page(job: tuple[int, PageRecord, Path, int]) -> dict[str, Prediction]:
    """The methods and controls of protocol v1, with what all five folds chose."""
    k, r, path, common = job
    w, name = m1.world(), m1._selection(m1.RUNS)["None"]
    made: dict[str, Prediction] = {}
    chosen_ = read(m0.RUNS / "selection.json")
    for method in ("M0", "M0+"):
        params = m0.configurations(method)[chosen_[method]["None"]]
        made[method] = m0.predict(path, r.page_id, params)[0]
    made["M1"] = m1._develop_page((path, r.page_id, r.group_id, name))[0]
    votes = m2._develop_page((path, r.page_id, r.group_id))
    made["M2"], made["M2-5"] = votes["M2-dev"][0], votes["M2a-dev"][0]
    plus, _, router = _m3()
    index, allowed = m1.index_for(m1.configurations()[name]), np.array(
        [t.group_id != r.group_id for t in w.records])  # fmt: skip
    made["M3"] = replace(
        m3.one_page(path, plus, index, allowed, m2.sources(), router)[0], page_id=r.page_id
    )
    layout, pool = m1.layout_of(path, r.page_id), np.flatnonzero(allowed & (index.counts > 0))
    rows = {"most frequent template": common}
    rows |= {f"random reference {s}": int(np.random.default_rng([s, k]).choice(pool))
             for s in range(m1.SEEDS)}  # fmt: skip
    for label, row in rows.items():
        only = np.zeros(len(w.records), bool)
        only[row] = True
        made[label] = m1.answer(layout, retrieve(index, layout, only), index, label)
    return made


@lru_cache(1)
def _m3() -> tuple:
    return m3._system(None, m3.RUNS)


def predict(records: Sequence[PageRecord], out: Path) -> dict[str, str]:
    """Writes the answers of every method and returns the hash of each file."""
    images, w = image_files(), m1.world()
    common = m1.most_frequent(w.references, np.ones(len(w.records), bool))
    m1.WORKERS = 4
    jobs = [(k, r, images[r.page_id], common) for k, r in enumerate(records)]
    old = m1.pooled(_page, jobs, 4)
    made = [a | b for a, b in zip(old, neural(records), strict=True)]
    out.mkdir(parents=True, exist_ok=True)
    for name in made[0]:
        write([m[name] for m in made], out, name)
    return {name: file_hash(out / f"{name}.jsonl") for name in made[0]}


def page_size(record: PageRecord) -> tuple[int, int]:
    from PIL import Image

    with Image.open(image_files()[record.page_id]) as image:  # reads the header only
        return image.size


def _truths(records: Sequence[PageRecord], split: str) -> list[GroundTruth]:
    if split == "test":
        approved()
        files = annotation_files(ROOT, "test")
        return [ground_truth(r.page_id, read_page(files[r.page_id]), page_size(r)) for r in records]
    return truths(ROOT, records)


@lru_cache(2)
def _fresh(split: str) -> frozenset[str]:
    """Pages of volumes without training pages. For test pages the frozen cohort of protocol v1,
    which also knows volumes photographed twice; development pages have no such list."""
    with (MANIFEST / "pages.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    learned = {r["document_id"] for r in rows if r["split"] == "train"}
    return frozenset(
        r["page_id"] for r in rows if r["split"] == split and
        ("no_training_volume" in r["cohorts"].split() if split == "test"
         else r["document_id"] not in learned)
    )  # fmt: skip


def compared(records: Sequence[PageRecord], split: str, out: Path) -> dict[str, Any]:
    from htr_tables.experiments.baseline_report import MATERIALS, VALUES, Report

    study = Report(records, _truths(records, split))
    names = [p.stem for p in sorted(out.glob("*.jsonl"))]
    for name in names:
        study.load(name, out)
    fresh = [i for i, r in enumerate(records) if r.page_id in _fresh(split)]
    rows = {**{m: study.rows(m) for m in MATERIALS}, "all": list(range(len(records))),
            "volumes without training pages": fresh}  # fmt: skip
    measures = {k: VALUES[k] for k in ("boundary F1 @2%", "structure right")}
    pairs = [("M3", "M0+"), (MAIN, "M3"), (MAIN, "M0+"), (MAIN, "M6b-P2, mean of five"),
             ("M3", "most frequent template")]  # fmt: skip
    seeds = [n for n in names if n.startswith("random reference")]

    def luck(value: Any, at: Sequence[int]) -> list[float]:  # noqa: ANN401
        """M3 less the mean over the seeds, as protocol v1 defines this control."""
        many = [np.mean([value(study.scores[s][i]) for s in seeds]) for i in at]
        gaps = [value(study.scores["M3"][i]) - float(m) for i, m in zip(at, many, strict=True)]
        c = compare(gaps, [0.0] * len(gaps), [records[i].group_id for i in at])
        return [round(v, 4) for v in (c.difference, c.low, c.high)]

    return {
        "methods": {n: study.table(n) for n in names},
        "whole pages, volumes without training pages": {
            n: [float(np.mean([study.scores[n][i].structure_right for i in fresh])), len(fresh)]
            for n in names
        },
        "differences": {f"{a} minus {b}": {m: {k: study.difference(a, b, v, at)
                                               for k, v in measures.items()}
                                           for m, at in rows.items()} for a, b in pairs},
        "M3 minus random reference, mean of seeds": {
            m: {k: luck(v, at) for k, v in measures.items()} for m, at in rows.items()
        },
    }  # fmt: skip


def pictures() -> None:
    """Development pages, right and wrong, first by hash. Restricted: only in `runs/`."""
    import hashlib

    import cv2

    from htr_tables.contracts import read_predictions
    from htr_tables.metrics import score_page

    records = [r for r in read_manifest() if r.split == "dev"]
    records.sort(key=lambda r: hashlib.sha256(r.page_id.encode()).digest())
    said = {n: {p.page_id: p for p in read_predictions(RUNS / f"dev/{n}.jsonl")[0]}
            for n in ("M3", MAIN)}  # fmt: skip
    images, truth = image_files(), {t.page_id: t for t in truths(ROOT, records)}
    kept: dict[tuple[str, bool], list[PageRecord]] = {}
    for r in records:
        right = score_page(truth[r.page_id], said[MAIN][r.page_id]).structure_right
        kept.setdefault((r.material, right), []).append(r)
    lines = []
    for (_, _), some in sorted(kept.items()):
        for r in some[:2]:
            image, row = np.asarray(cv2.imread(str(images[r.page_id]))), []
            scale = 620 / image.shape[1]
            for tables in ((), truth[r.page_id].tables, said["M3"][r.page_id].tables,
                           said[MAIN][r.page_id].tables):  # fmt: skip
                small = cv2.resize(image, (620, 460), interpolation=cv2.INTER_AREA)
                size = np.array([scale, 460 / image.shape[0]])
                for t in tables:
                    for b in t.boundaries:
                        a, z = ((np.array(p) * size).round().astype(int).tolist()
                                for p in (b.top, b.bottom))  # fmt: skip
                        cv2.line(small, a, z, (40, 40, 220), 2)
                row.append(small)
            lines.append(np.hstack(row))
    cv2.imwrite(str(RUNS / "pictures.jpg"), np.vstack(lines))


def figures() -> None:
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY
    from htr_tables.experiments.partition_report import finish, plain

    found, names = read(OUT / "results-dev.json")["methods"], ["M0+", "M2-5", "M3", MAIN]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.1), dpi=130, sharey=True)
    for a, material, n in zip(axes, ("printed", "hand-drawn"), (93, 95), strict=True):
        for k, name in enumerate(names):
            v = 100 * found[name][material]["structure right"]
            a.bar(k, v, 0.6, color=BLUE if name == MAIN else GREY)
            a.text(k, v + 1.5, f"{v:.0f}", ha="center", fontsize=9)
        a.set_xticks(range(4), ["M0+", "M2-5", "M3", "M6b-P4,\nmean of five"], fontsize=9)
        a.set_title(f"{n} {material} pages: whole pages right, %", loc="left", fontsize=10)
        a.set_ylim(0, 80)
        plain(a)
        a.grid(axis="x", visible=False)
    finish(fig, FIGURES / "final_rehearsal.png")


def run(split: str) -> None:
    if split not in ("dev", "test"):
        raise SystemExit("run dev or run test")
    if split == "test":
        approved()
    known = read(OUT / "system.json")
    if known["networks sha256"] != {str(h): file_hash(f) for h, (_, f) in weights().items()}:
        raise SystemExit("the weights are not those that were frozen")
    out = RUNS / split
    if (OUT / f"results-{split}.json").exists():
        raise SystemExit(f"the {split} split is run once per frozen system")
    begun = time.time()
    records = [r for r in read_manifest() if r.split == split]
    if (out / "hashes.json").exists():  # scoring stopped before any score was written
        hashes = read(out / "hashes.json")
        if hashes != {n: file_hash(out / f"{n}.jsonl") for n in hashes}:
            raise SystemExit("the stored predictions are not those that were hashed")
    else:
        hashes = predict(records, out)
        write_whole(out / "hashes.json", hashes)
    report = {"split": split, "pages": len(records), "protocol sha256": file_hash(PROTOCOL),
              "predictions sha256": hashes, **compared(records, split, out),
              "minutes": round((time.time() - begun) / 60, 1)}  # fmt: skip
    write_whole(OUT / f"results-{split}.json", report)
    print(json.dumps(report["methods"], indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "system":
        system()
    elif sys.argv[1] in ("pictures", "figures"):
        {"pictures": pictures, "figures": figures}[sys.argv[1]]()
    elif sys.argv[1:] == ["report", "dev"]:  # scores again from stored answers, no new prediction
        records_ = [r for r in read_manifest() if r.split == "dev"]
        old = read(OUT / "results-dev.json")
        write_whole(OUT / "results-dev.json", old | compared(records_, "dev", RUNS / "dev"))
    elif sys.argv[1] == "run":
        run(sys.argv[2])
    else:
        raise SystemExit(__doc__)
