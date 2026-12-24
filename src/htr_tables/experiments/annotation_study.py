"""Sprint 1.5.13: which cells to annotate, when not all can be. Labels are hidden from the choice.

results    benchmark/annotation-v1.json
"""

import json
from collections import defaultdict
from dataclasses import asdict
from functools import lru_cache
from typing import Any

import numpy as np

from htr_tables.experiments import (
    cloud_data,
    date_clusters,
    date_layout,
    date_study,
    reading,
    tuning_study,
    worker,
)
from htr_tables.experiments import reading_study as study

SHARES, SEED, STEPS = (0.05, 0.1, 0.25, 0.5), 20261224, 300
WAYS = ("random", "random 2", "random 3", "spread", "unsure", "varied", "both")
FEW = ("random", "unsure", "varied", "both")
FIRST = 0  # `<s>`, which `fin` writes first; seen in the runs of 1.5.11


@lru_cache(1)
def pool() -> tuple[int, ...]:
    """Finnish cells of folds 2 and 3, grouped by page as the machine cuts them."""
    rows, by = study.targets(), defaultdict(list)
    for k in study.of("evaluation"):
        by[rows[k].page].append(k)
    return tuple(k for p in sorted(by) for k in by[p])


@lru_cache(1)
def _known() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Encoder's output, confidence and source group of each cell. No label."""
    rows = study.targets()
    table = date_clusters.embeddings(reading.IMAGES)["fin"]
    places = [json.dumps([rows[k].page, list(rows[k].polygon)]) for k in pool()]
    said = date_layout.finnish_answers("fin", "", False, list(pool()), reading.known())
    return (np.array([table[p] for p in places]), np.array([a[1] for a in said]),
            [rows[k].group for k in pool()])  # fmt: skip


def choose(way: str, share: float) -> list[int]:
    """Numbers within the pool."""
    from sklearn.cluster import KMeans

    seen, sure, groups = _known()
    n = round(share * len(sure))
    seed = SEED + int(way[-1]) if way[-1].isdigit() else SEED
    luck = np.random.default_rng(seed).permutation(len(sure))
    if way.startswith("random"):
        return sorted(luck[:n].tolist())
    if way == "unsure":
        return sorted(np.argsort(sure, kind="stable")[:n].tolist())
    if way == "spread":
        turns: dict[str, int] = defaultdict(int)
        order: list[tuple[int, int, int]] = []
        for k in luck.tolist():  # first of each group, then second of each group
            order.append((turns[groups[k]], len(order), k))
            turns[groups[k]] += 1
        return sorted(k for _, _, k in sorted(order)[:n])
    x = (seen - seen.mean(0)) / (seen.std(0) + 1e-9)
    made = KMeans(n, n_init=1, max_iter=30, random_state=SEED).fit(x)
    away = ((x - made.cluster_centers_[made.labels_]) ** 2).sum(1)
    worth = away if way == "varied" else sure
    return sorted(min(np.flatnonzero(made.labels_ == c), key=lambda k: worth[k]).item()
                  for c in range(n) if (made.labels_ == c).any())  # fmt: skip


@lru_cache(1)
def sets() -> dict[str, list[int]]:
    made = {f"{w} {s:.0%}": choose(w, s) for s in SHARES for w in WAYS}
    return {**made, "all 100%": list(range(len(pool())))}


def plan_of(name: str) -> tuple[worker.Job, ...]:
    rows = study.targets()
    images = cloud_data.dataset_version(cloud_data.allowlist(reading.IMAGES))
    dare = cloud_data.dataset_version(cloud_data.allowlist(date_study.CELLS))
    recipe = asdict(study.chosen("fin")[1])

    def pages(which: list[int]) -> list[Any]:
        return next(reading.split([(rows[k].page, rows[k].polygon) for k in which], 10**6))

    texts = [rows[k].text for k in pool()]
    # The most telling first, since the time is short: small shares, and at 25% one random draw.
    order = [f"{w} {s:.0%}" for s in SHARES for w in WAYS if s < 0.25 or w in FEW]
    names = ["all 100%"] if name == "learn-bench" else order
    teach = {n: [k for k in sets()[n] if "?" not in texts[k]] for n in names}
    args: dict[str, Any] = {
        "reader": "fin", "first sign": FIRST, "texts": texts, "sets": teach,
        "steps": STEPS, "last start": 505,
        **tuning_study.COMMON, "rate": tuning_study.ARMS["decoder"]["rate"],
        "pool": {"dataset": reading.IMAGES, "images": images, "recipe": recipe,
                 "pages": pages(list(pool()))},
        "judged": [
            {"dataset": reading.IMAGES, "images": images, "recipe": recipe,
             "pages": pages(tuning_study.held_back())}],
    }  # fmt: skip
    if name == "learn-bench":
        ((_, cut, swedish),) = date_layout.wanted("fin", "lower", date_study.of("evaluation"))
        args["judged"].append({"dataset": date_study.CELLS, "images": dare, "recipe": asdict(cut),
                               "pages": next(reading.split(swedish, 10**6))})  # fmt: skip
    return (worker.Job("learn", args),)
