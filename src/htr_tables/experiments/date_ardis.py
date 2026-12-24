"""Years of ARDIS, read on this computer only. Totals may be published, nothing about a picture.

The published `fin` is not on this computer, and ARDIS may not go to Modal, so only `lion` and `ctc`
are compared here. The makers of `ctc` trained with DIDA, digits by the same researchers from
Swedish church books like these: its result here is no evidence of reading unseen material.
"""

import csv
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables import dates
from htr_tables.files import read, write_whole
from htr_tables.registry import root

OUT = Path("benchmark/dates-ardis-v1.json")
LOCAL = Path("runs/1.5.10/ardis.json")  # answers; ignored
PER_DECADE = 50


def sample() -> list[dict[str, str]]:
    """As many from each decade, by a fixed order of the names, at most two of a volume."""
    from htr_tables.experiments.date_study import order

    with (root("ardis") / "manifest.csv").open(encoding="utf-8", newline="") as file:
        rows = sorted(csv.DictReader(file), key=lambda r: order(r["image_id"]))
    chosen: dict[str, list[dict[str, str]]] = defaultdict(list)
    volumes = Counter[tuple[str, str]]()
    for r in rows:
        decade = r["year"][:3]
        if len(chosen[decade]) < PER_DECADE and volumes[decade, r["volume"]] < 2:
            volumes[decade, r["volume"]] += 1
            chosen[decade].append(r)
    return [r for d in sorted(chosen) for r in chosen[d]]


def ardis() -> None:
    from htr_tables import readers
    from htr_tables.experiments.date_results import interval
    from htr_tables.experiments.date_study import VARIANT, opened

    rows = sample()
    pictures = [opened(root("ardis") / r["path"]) for r in rows]
    kept: dict[str, Any] = read(LOCAL) if LOCAL.exists() else {}
    report: dict[str, Any] = {"pictures": len(rows), "volumes": len({r["volume"] for r in rows})}
    for name in ("ctc", "lion"):
        if name not in kept:
            model, start, texts = readers.load(name, VARIANT[name]), time.perf_counter(), []
            for k in range(0, len(rows), 8):
                texts += [g.text for g in model.read(pictures[k : k + 8])]
            seconds = (time.perf_counter() - start) / len(rows)
            kept[name] = {"texts": texts, "s per picture": round(seconds, 3)}
            write_whole(LOCAL, kept)
        texts = kept[name]["texts"]
        right = np.array([dates.digits(t) == r["year"] for t, r in zip(texts, rows, strict=True)])
        d = [dates.edits(r["year"], dates.digits(t)) for t, r in zip(texts, rows, strict=True)]
        volumes, decade = [r["volume"] for r in rows], np.array([r["year"][:3] for r in rows])
        report[name] = {
            "year right": interval(right.astype(float), volumes),
            "digit error rate": dates.rate(d, [4] * len(d)),
            "s per picture, processor": kept[name]["s per picture"],
            "by decade": {f"{x}0s": [int((decade == x).sum()), float(right[decade == x].mean())]
                          for x in sorted(set(decade.tolist()))},
        }  # fmt: skip
        print(name, report[name])
    write_whole(OUT, report)


if __name__ == "__main__":
    ardis()
