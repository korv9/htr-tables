"""Sprint 1.5.21: finding the same word again, by picture, by reading and by string.

`plan_of` gives the cloud run `text-embed`.
results    benchmark/spotting-v1.json
"""

import base64
import hashlib
import json
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.experiments import cloud_data, reading, text_study, worker
from htr_tables.experiments import reading_study as study
from htr_tables.experiments.text_study import bare
from htr_tables.files import read, write_whole

OUT = Path("benchmark/spotting-v1.json")
KINDS = ("occupation", "village", "parish", "name")
ENCODERS, SURE = ("fin", "lion"), 0.95


def places() -> list[tuple[int, tuple[float, ...]]]:
    return [(t.page, t.polygon) for t in text_study.targets() if t.dataset == text_study.EXTRA]


def plan_of(name: str) -> tuple[worker.Job, ...]:
    label = cloud_data.dataset_version(cloud_data.allowlist(text_study.EXTRA))
    return tuple(worker.Job("embed-cells", {
        "reader": r, "recipe": asdict(study.chosen(r)[1]), "dataset": text_study.EXTRA,
        "images": label, "pages": next(reading.split(places(), 10**6))})
        for r in ENCODERS)  # fmt: skip


@lru_cache(1)
def vectors() -> dict[str, dict[Any, np.ndarray]]:
    found: dict[str, dict[Any, np.ndarray]] = {}
    for file in sorted(Path("runs/cloud").glob("text-embed-*/jobs/*.json")):
        row = read(file)
        args, value = row["job"]["args"], row["value"]
        table = np.frombuffer(base64.b64decode(value["float16"]), np.float16)
        keys = [(k, *p) for k, ps in args["pages"] for p in ps]
        found[args["reader"]] = dict(zip(keys, table.reshape(value["shape"]).astype(float),
                                         strict=True))  # fmt: skip
    return found


# --- distances -----------------------------------------------------------------------------------


def edits_to(text: str, others: Sequence[str]) -> np.ndarray:
    """Letter edits from one text to each of many, divided by the longer length."""
    longer = np.array([max(len(o), len(text), 1) for o in others])
    return text_study.edits_to(text, others) / longer


def between(texts: Sequence[str], others: Sequence[str]) -> np.ndarray:
    different = {t: k for k, t in enumerate(dict.fromkeys(texts))}
    table = np.array([edits_to(t, others) for t in different])
    return table[[different[t] for t in texts]]


def ranks(far: np.ndarray) -> np.ndarray:
    """Place of each cell in the order of its row, from 0; equal distances share their mean."""
    made = np.empty_like(far, float)
    for k, row in enumerate(far):
        _, which, count = np.unique(row, return_inverse=True, return_counts=True)
        ends = np.cumsum(count)
        made[k] = (ends - (count + 1) / 2)[which]
    return made


def average_precision(far: np.ndarray, right: np.ndarray) -> float:
    """Of one query. Cells at the same distance are taken in the mean order."""
    values, which = np.unique(far, return_inverse=True)
    good = np.bincount(which, right, len(values))
    seen = np.cumsum(np.bincount(which, minlength=len(values)))
    before = np.cumsum(good) - good
    start = seen - np.bincount(which, minlength=len(values))
    total = 0.0
    for k in np.flatnonzero(good):  # mean over the places the right ones may take
        n = seen[k] - start[k]
        at = np.arange(1, n + 1)
        share = (good[k] - 1) / (n - 1) if n > 1 else 0.0
        total += good[k] * float(np.mean((before[k] + 1 + (at - 1) * share) / (start[k] + at)))
    return total / float(right.sum())


# --- study ---------------------------------------------------------------------------------------


def _mean(values: np.ndarray, groups: np.ndarray) -> list[float]:
    names, at = np.unique(groups, return_inverse=True)
    sums = np.stack([np.bincount(at, values), np.bincount(at)], 1)
    picks = np.random.default_rng(0).integers(0, len(names), (10_000, len(names)))
    many = sums[picks].sum(1)
    return [100 * float(v) for v in (
        values.mean(), *np.quantile(many[:, 0] / many[:, 1], [0.025, 0.975]))]  # fmt: skip


def spread(far: np.ndarray, truth: Sequence[str], judged: np.ndarray,
           said: Sequence[str]) -> dict[str, Any]:  # fmt: skip
    """One cell of each word is read by a person; its text goes to the cells near it."""
    first: dict[str, int] = {}
    for k in sorted(range(len(truth)),
                    key=lambda k: hashlib.sha256(f"{k}".encode()).digest()):  # fmt: skip
        first.setdefault(truth[k], k)
    asked = np.array(sorted(first.values()))
    rest = np.setdiff1d(np.arange(len(truth)), asked)
    near = far[np.ix_(rest, asked)]
    best, away = asked[near.argmin(1)], near.min(1)
    right = np.array([truth[a] == truth[b] for a, b in zip(rest, best, strict=True)])
    tune, test = ~judged[rest], judged[rest]
    order = np.argsort(away[tune], kind="stable")
    share = np.cumsum(right[tune][order]) / np.arange(1, tune.sum() + 1)
    good = np.flatnonzero(share >= SURE)
    limit = float(away[tune][order][good[-1]]) if len(good) else -1.0
    given = test & (away <= limit)
    alone = np.array([truth[k] == said[k] for k in rest])
    return {"read by a person": len(asked), "judged cells": int(test.sum()),
            "get a text": int(given.sum()), "of them right": int(right[given].sum()),
            "right by the reader alone": int(alone[test].sum()),
            "right by the reader where a text is given": int(alone[given].sum())}  # fmt: skip


def results() -> None:
    known, answers = text_study.targets(), text_study.answers()
    general = read(text_study.OUT)["best general reader"]
    count = Counter((t.kind, bare(t.text)) for t in known)
    report: dict[str, Any] = {"reader": general, "kinds": {}}
    for kind in KINDS:
        cells = [k for k, t in enumerate(known)
                 if t.kind == kind and count[kind, bare(t.text)] > 1]  # fmt: skip
        others = [t for t in known if t.dataset == text_study.EXTRA and t.kind != kind]
        truth = [bare(known[k].text) for k in cells]
        said = [bare(answers[general][k][0]) for k in cells]
        pages = np.array([known[k].page for k in cells])
        volumes = np.array([known[k].volume for k in cells])
        same = np.array([[a == b for b in truth] for a in truth])
        table = {"T": between(said, said), "S": between(truth, said)}
        for r in ENCODERS:
            space = np.array([vectors()[r][(t.page, *t.polygon)] for t in others])
            middle, size = space.mean(0), space.std(0) + 1e-9
            x = np.array([vectors()[r][(known[k].page, *known[k].polygon)] for k in cells])
            _, d, turn = np.linalg.svd((space - middle) / size, full_matrices=False)
            x = ((x - middle) / size) @ turn[:64].T / d[:64]
            x /= np.linalg.norm(x, axis=1, keepdims=True)
            table[f"E {r}"] = 1 - x @ x.T
        mixed = (ranks(table[f"E {general}"]) + ranks(table["T"])) / 2
        table["E+T"] = mixed
        rows: dict[str, Any] = {"cells": len(cells), "words": len(set(truth)),
                                "read right": float(np.mean([a == b for a, b in
                                                             zip(truth, said, strict=True)])),
        }  # fmt: skip
        scores: dict[str, np.ndarray] = {}
        for name, far in table.items():
            for where, seen in (("", ~np.eye(len(cells), dtype=bool)),
                                (", other volume", volumes[:, None] != volumes)):  # fmt: skip
                use = (same & seen).any(1)
                if use.sum() < 30:
                    continue
                v = np.array([average_precision(far[k][seen[k]], same[k][seen[k]].astype(float))
                              for k in np.flatnonzero(use)])  # fmt: skip
                scores[name + where] = v
                rows[f"mAP {name}{where}"] = [int(use.sum()), *_mean(v, pages[use])]
        rows["E+T minus T"] = _mean(scores["E+T"] - scores["T"], pages)
        rows["T minus E"] = _mean(scores["T"] - scores[f"E {general}"], pages)
        judged = np.array([hashlib.sha256(f"page {p}".encode()).digest()[0] % 2 == 0
                           for p in pages])  # fmt: skip
        rows["one reading for many"] = {
            n: spread(table[n], truth, judged, said)
            for n in (f"E {general}", "T", "E+T")}  # fmt: skip
        report["kinds"][kind] = rows
        print(kind, json.dumps(rows, indent=1), flush=True)
    write_whole(OUT, report)


if __name__ == "__main__":
    {"results": results}[sys.argv[1]]()
