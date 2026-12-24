"""Sprint 1.5.10.3: what do groups of alike cells catch, and are they of any use?

Groups are made without labels on development cells and carried to volumes that were not used.
What they caught is then compared with what is known about the cells.

study      benchmark/dates-clusters-v1.json
figures    docs/figures/dates_clusters*.png, cells of DARE only (CC BY 4.0)
"""

import base64
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from sklearn.cluster import HDBSCAN, KMeans
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_mutual_info_score, adjusted_rand_score
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from htr_tables import dates
from htr_tables.cell_layout import WIDE, dark, writing
from htr_tables.crops import Recipe
from htr_tables.experiments import cloud_data, reading, worker
from htr_tables.experiments import reading_study as finnish_cells
from htr_tables.experiments.cell_report import BLUE, FIGURES
from htr_tables.experiments.date_quality import FLAGS, flagged, looks
from htr_tables.experiments.date_results import finnish, judge, judge_finnish, swedish
from htr_tables.experiments.date_study import (
    CELLS,
    CHOICE,
    PER_VOLUME,
    answers,
    boxes,
    cells,
    of,
    picture,
)
from htr_tables.experiments.date_views import CREDIT
from htr_tables.experiments.partition_report import finish, plain
from htr_tables.experiments.reading_results import auroc
from htr_tables.files import read, write_whole

OUT = Path("benchmark/dates-clusters-v1.json")
ENCODERS = ("fin", "lion")
GROUPS, SEEDS = 12, 5
FEATURES = ("look", "profile", "fin", "lion")


def plan_of(name: str) -> tuple[worker.Job, ...]:
    """Embeddings of cells that may be in the cloud. No reserve cell of either dataset."""

    def job(
        task: str, dataset: str, places: Sequence[Any], reader: str, recipe: Recipe
    ) -> list[worker.Job]:
        images = cloud_data.dataset_version(cloud_data.allowlist(dataset))
        return [worker.Job(task, {"dataset": dataset, "images": images, "reader": reader,
                                  "recipe": asdict(recipe), "pages": part})
                for part in reading.split(places, 1500)]  # fmt: skip

    swedish_ = [(k, list(b)) for r in ("development", "evaluation") for k in of(r)
                for b in boxes(k, "lower")]  # fmt: skip
    old = [k for r in ("development", "evaluation") for k in finnish_cells.of(r)]
    made: list[worker.Job] = []
    for r in ENCODERS:
        made += job("embed-open-cells", CELLS, swedish_, r, Recipe("box"))
        recipe = finnish_cells.chosen(r)[1]
        made += job("embed-cells", reading.IMAGES, finnish_cells.places(old, "A"), r, recipe)
    return tuple(made)


@lru_cache(2)
def embeddings(dataset: str) -> Mapping[str, dict[str, np.ndarray]]:
    """Reader, then page and polygon as text."""
    found: dict[str, dict[str, np.ndarray]] = {r: {} for r in ENCODERS}
    for file in Path("runs/cloud").glob("dates-embed-*/jobs/*.json"):
        row = read(file)
        args = row["job"]["args"]
        if args["dataset"] != dataset:
            continue
        value = row["value"]
        table = np.frombuffer(base64.b64decode(value["float16"]), np.float16)
        places = [(k, p) for k, polygons in args["pages"] for p in polygons]
        for place, v in zip(places, table.reshape(value["shape"]), strict=True):
            found[args["reader"]][json.dumps([place[0], list(place[1])])] = v.astype(float)
    return found


def profile(k: int) -> np.ndarray:
    """Ink by column and by row, 26 and 24 steps."""
    text = writing(dark(picture(k))).astype(float)
    return np.concatenate([text.sum(0).reshape(26, WIDE // 26).sum(1),
                           text.reshape(24, -1).sum(1)]) ** 0.5  # fmt: skip


@lru_cache(8)
def features(name: str) -> np.ndarray:
    """One row for every cell of DARE."""
    if name == "look":
        return np.array([[len(x.rules), max(x.rules, default=0), x.writing, x.above, x.crossed,
                          x.at_edge, x.contrast, x.sharpness, *picture(k).shape[:2]]
                         for k, x in enumerate(looks())], float)  # fmt: skip
    if name == "profile":
        return np.array([profile(k) for k in range(len(cells()))])
    known = embeddings(CELLS)[name]
    return np.array([known[json.dumps([k, list(boxes(k, "lower")[0])])]
                     for k in range(len(cells()))])  # fmt: skip


def space(x: np.ndarray, train: Sequence[int]) -> np.ndarray:
    """Standardised on `train`, and 20 main directions at most."""
    made = make_pipeline(StandardScaler(), PCA(min(20, x.shape[1]), random_state=0))
    return made.fit(x[list(train)]).transform(x)


@dataclass(frozen=True)
class Material:
    """One dataset. Facts are what groups are held against, and are used after grouping only."""

    features: dict[str, np.ndarray]
    dev: list[int]
    new: list[int]
    facts: dict[str, np.ndarray]
    rules: np.ndarray  # groups by simple rules about the picture
    groups: np.ndarray  # volume or source group
    small: list[int]  # development cells that `fin` has read
    small_sure: np.ndarray
    small_wrong: np.ndarray
    sure: np.ndarray  # of `new`
    wrong: np.ndarray


def swedish_cells() -> Material:
    rows, dev, r = cells(), of("development"), swedish("fin")
    flag = {f: np.array([f in flagged(k) for k in range(len(rows))]) for f in FLAGS}
    small = of("development", PER_VOLUME)
    got = answers("fin", read(CHOICE)["fin"], small, reading.known(dataset=CELLS))
    # The rule between the printed columns stands further to the right for dates of death.
    middle = [min(x.rules, key=lambda r: abs(r - 0.565), default=0.0) for x in looks()]
    rules = np.array([f"{m > 0.565}{x.above > 0.08}{x.crossed > 0.65}{x.writing < 0.01}"
                      for m, x in zip(middle, looks(), strict=True)])  # fmt: skip
    return Material(
        {n: features(n) for n in FEATURES}, dev, of("evaluation"),
        {"form": np.array([c.kind for c in rows]), "volume": np.array([c.volume for c in rows]),
         "month": np.array([c.truth.month for c in rows]), **flag},
        rules, np.array([c.volume for c in rows]), small, np.array([g[1] for g in got]),
        np.array([not judge(cells()[k], g[0]).date for k, g in zip(small, got, strict=True)]),
        r.confidence, r.flag("date") == 0)  # fmt: skip


def finnish_cells_() -> Material:
    """Cells with a whole date. Only what the encoders see; the simple measures know DARE."""
    old = finnish_cells
    rows, table, seen = old.targets(), old.linked()["A"], embeddings(reading.IMAGES)
    dev = [k for k in old.of("development") if dates.date_of(rows[k].text)]
    new = [k for k in old.of("evaluation") if dates.date_of(rows[k].text)]
    every = dev + new
    at = {k: i for i, k in enumerate(every)}
    keys = [json.dumps([rows[k].page, list(table[rows[k].id].polygon or ())]) for k in every]
    small = [k for k in old.sample("development", old.PER_PAGE) if k in at]
    got = old.answers("fin", *old.chosen("fin"), small, "A", reading.known())
    r = finnish("fin")
    way = np.array([dates.format_of(rows[k].text) for k in every])
    return Material(
        {n: np.array([seen[n][key] for key in keys]) for n in ENCODERS},
        [at[k] for k in dev], [at[k] for k in new],
        {"form": way, "source group": np.array([rows[k].group for k in every]),
         "page": np.array([str(rows[k].page) for k in every]),
         "printed or drawn": np.array([rows[k].material for k in every])},
        np.array([rows[k].material for k in every]), np.array([rows[k].group for k in every]),
        [at[k] for k in small], np.array([g[1] for g in got]),
        np.array([not judge_finnish(rows[k].text, g[0]).date
                  for k, g in zip(small, got, strict=True)]),
        r.confidence, r.flag("date") == 0)  # fmt: skip


def grouped(x: np.ndarray, train: Sequence[int] | np.ndarray, seed: int) -> np.ndarray:
    return np.asarray(KMeans(GROUPS, n_init=5, random_state=seed).fit(x[list(train)]).predict(x))


def alone(x: np.ndarray, train: Sequence[int], which: Sequence[int]) -> np.ndarray:
    """Mean distance to the ten nearest development cells."""
    near = NearestNeighbors(n_neighbors=10).fit(x[list(train)])
    return np.asarray(near.kneighbors(x[list(which)])[0].mean(1))


def gain(a: np.ndarray, b: np.ndarray, wrong: np.ndarray, volumes: Sequence[str]) -> list[float]:
    """AUROC of `a` less that of `b`, 95% over whole volumes."""
    rng, names = np.random.default_rng(0), sorted(set(volumes))
    rows = {v: np.flatnonzero(np.array(volumes) == v) for v in names}
    drawn = []
    for _ in range(2000):
        use = np.concatenate([rows[names[i]] for i in rng.integers(len(names), size=len(names))])
        if 0 < wrong[use].sum() < len(use):
            drawn.append(auroc(a[use], wrong[use]) - auroc(b[use], wrong[use]))
    low, high = np.percentile(drawn, (2.5, 97.5))
    return [auroc(a, wrong) - auroc(b, wrong), float(low), float(high)]


def measured(m: Material) -> dict[str, Any]:
    dev, new, rng = m.dev, m.new, np.random.default_rng(0)
    volumes = m.groups[new].tolist()
    report: dict[str, Any] = {
        "development": len(dev), "evaluation": len(new), "wrong": int(m.wrong.sum()),
        "AUROC of confidence": auroc(-m.sure, m.wrong)}  # fmt: skip
    for name in ("rules", "random", *m.features):
        x = None
        if name == "rules":
            labels = [np.unique(m.rules, return_inverse=True)[1]]
        elif name == "random":
            labels = [rng.integers(GROUPS, size=len(m.groups)) for _ in range(SEEDS)]
        else:
            x = space(m.features[name], dev)
            labels = [grouped(x, dev, s) for s in range(SEEDS)]
        row: dict[str, Any] = {"agreement with": {
            f: float(np.mean([adjusted_mutual_info_score(v[new], g[new]) for g in labels]))
            for f, v in m.facts.items()}}  # fmt: skip
        if x is not None:
            row["stable over seeds"] = float(np.mean(
                [adjusted_rand_score(a[new], b[new])
                 for i, a in enumerate(labels) for b in labels[:i]]))  # fmt: skip
            half = [rng.permutation(dev)[: len(dev) // 2] for _ in range(2)]
            a, b = (grouped(x, h, 0)[new] for h in half)
            row["stable over halves"] = float(adjusted_rand_score(a, b))
            near = NearestNeighbors(n_neighbors=1).fit(x[dev]).kneighbors(x[new])[1][:, 0]
            row["nearest development cell alike"] = {
                f: [float(np.mean(v[np.array(dev)[near]] == v[new])),
                    float(np.mean(rng.permutation(v[dev])[near] == v[new]))]
                for f, v in m.facts.items() if f not in ("volume", "source group", "page")
            }  # fmt: skip
            density = HDBSCAN(min_cluster_size=20, copy=True).fit(x[dev]).labels_
            row["HDBSCAN"] = [int(density.max() + 1), float((density < 0).mean())]
            far = alone(x, dev, new)
            alike = np.zeros(len(far))  # says nothing: an AUROC of 0.5
            row["standing alone, AUROC for wrong"] = [
                0.5 + v for v in gain(far, alike, m.wrong, volumes)]  # fmt: skip
            odd = np.argsort(-far, kind="stable")[: len(new) // 20]
            row["oddest 5%"] = {
                "cells": len(odd), "wrong": int(m.wrong[odd].sum()),
                **{f: [int(v[new][odd].sum()), int(v[new].sum())]
                   for f, v in m.facts.items() if v.dtype == bool}}  # fmt: skip
        one = np.eye(int(max(g.max() for g in labels)) + 1)[labels[0]]
        model = LogisticRegression(C=0.5, max_iter=2000)
        model.fit(np.c_[m.small_sure, one[m.small]], m.small_wrong)
        both = model.predict_proba(np.c_[m.sure, one[new]])[:, 1]
        row["gain over confidence"] = gain(both, -m.sure, m.wrong, volumes)
        report[name] = row
    return report


def study() -> None:
    report = {"groups": GROUPS, "swedish": measured(swedish_cells()),
              "finnish": measured(finnish_cells_())}  # fmt: skip
    write_whole(OUT, report)
    print(json.dumps(report, indent=1))


def montage(name: str, target: Path, each: int = 7) -> None:
    """For each group: the cells nearest its middle, and the one furthest away. New volumes."""
    dev, new = of("development"), np.array(of("evaluation"))
    x = space(features(name), dev)
    model = KMeans(GROUPS, n_init=5, random_state=0).fit(x[dev])
    group, far = model.predict(x[new]), model.transform(x[new]).min(1)
    rows = []
    for g in range(GROUPS):
        some = np.flatnonzero(group == g)
        if len(some) < each:
            continue
        ranked = some[np.argsort(far[some], kind="stable")]
        tiles = [cv2.resize(picture(int(new[i])), (130, 104), interpolation=cv2.INTER_AREA)
                 for i in (*ranked[: each - 1], ranked[-1])]  # fmt: skip
        head = np.full((104, 90, 3), 255, np.uint8)
        cv2.putText(head, f"{g + 1}: {len(some)}", (6, 58), 0, 0.6, (40, 40, 40), 1, cv2.LINE_AA)
        rows.append(np.hstack([head, *(cv2.copyMakeBorder(t, 2, 2, 2, 2, 0, value=(255,) * 3)
                                       [2:-2] for t in tiles)]))  # fmt: skip
    foot = np.full((26, rows[0].shape[1], 3), 255, np.uint8)
    text = "Group: cells. Six nearest its middle, then the furthest. " + CREDIT.split(";")[0]
    cv2.putText(foot, text, (6, 18), 0, 0.42, (90, 90, 90), 1, cv2.LINE_AA)
    cv2.imwrite(str(target), cv2.cvtColor(np.vstack([*rows, foot]), cv2.COLOR_RGB2GRAY))


def figures() -> None:
    import matplotlib.pyplot as plt

    montage("fin", FIGURES / "dates_clusters.png")
    report, m = read(OUT), swedish_cells()
    x, new = space(m.features["fin"], m.dev), np.array(m.new)
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.2), dpi=130)
    form, odd = m.facts["form"][new], m.facts["shifted"][new] | m.facts["blank"][new]
    for name, colour, use in (
        ("Date of birth", BLUE, (form == "birth") & ~odd),
        ("Date of death", "#eb6834", (form == "death") & ~odd),
        ("Blank or shifted picture", "#0b0b0b", odd),
    ):
        left.scatter(*x[new][use][:, :2].T, s=12, color=colour, label=f"{name} (n = {use.sum()})",
                     linewidths=0.4, edgecolors="white")  # fmt: skip
    left.set_title("744 new cells, encoder of fin, first two directions", loc="left", fontsize=10)
    left.set_xlabel("First main direction")
    left.set_ylabel("Second main direction")
    left.legend(fontsize=8, frameon=False)
    least = np.argsort(m.sure, kind="stable")[: len(new) // 20]
    rows = [("All cells", 100 * m.wrong.mean()),
            *((f"Oddest 5%, {n}", 100 * report["swedish"][n]["oddest 5%"]["wrong"] / len(least))
              for n in FEATURES),
            ("Least sure 5%", 100 * m.wrong[least].mean())]  # fmt: skip
    for y, (_, v) in enumerate(rows[::-1]):
        right.barh(y, v, height=0.6, color=BLUE)
        right.text(v + 1, y, f"{v:.0f}", va="center", fontsize=9)
    right.set_yticks(range(len(rows)), [n for n, _ in rows[::-1]], fontsize=9)
    right.set_xlim(0, 100)
    right.set_title("Wrong answers of fin among them, %", loc="left", fontsize=10)
    for a in (left, right):
        plain(a)
    finish(fig, FIGURES / "dates_clusters_use.png")
    print(rows)


if __name__ == "__main__":
    {"study": study, "figures": figures}[sys.argv[1]]()
