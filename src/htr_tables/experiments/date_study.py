"""Sprint 1.5.10: how well are Swedish and Finnish dates read, before any training?

Running it unpacks the cells that may be read, and writes their list and the role of every volume.
Cells are read by experiments of `experiments/cloud.py`; `plan_of` says which. Labels never leave
this computer with the pictures. Finnish cells are not read again: the answers of Sprint 1.5.7 on
folds 2 and 3 are used, and folds 0 and 1 stay unread.
"""

import csv
import hashlib
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.crops import Recipe
from htr_tables.date_norm import label_of
from htr_tables.dates import Date
from htr_tables.experiments import cloud_data, reading, worker
from htr_tables.files import read, write_bytes_whole, write_whole
from htr_tables.outside import Item, dare, dare_labels

RUNS = Path("runs/1.5.10")
CELLS = "dare-cells"
VOLUMES = Path("benchmark/dates-volumes-v1.json")
CHOICE = Path("benchmark/dates-choice-v1.json")
EYE = Path("benchmark/dates-by-eye-v1.json")
LABELS = Path("data/dare-sample/DARE-sample.zip")
READERS = ("fin", "lion", "ctc")
VARIANT = {"fin": "", "lion": "", "ctc": "320"}  # as frozen in Sprint 1.5.7
LAYOUT = {"birth": "year day month", "death": "month day"}  # the printed columns
KEPT = 4  # one in so many of the volumes that were hit is kept back as well
PER_VOLUME = 20  # development cells of a volume at most
SHARE = {"birth": 0.51, "death": 0.62}  # where the printed rule between the two columns stands
TOP = 0.25  # of the cell: often holds writing from the row above


@dataclass(frozen=True)
class Cell:
    id: str  # folder and file, as in the archive
    volume: str
    kind: str  # birth or death
    label: str
    role: str

    @property
    def layout(self) -> str:
        return LAYOUT[self.kind]

    @property
    def truth(self) -> Date:
        return label_of(self.label)

    @property
    def form(self) -> str:
        """What is written, as far as the label says."""
        if self.kind == "birth":
            return "year | day/month"
        return "ditto mark | day" if self.label.endswith('"') else "month word | day"


def order(name: str) -> str:
    """A fixed order that no picture and no answer has any part in."""
    return hashlib.sha256(name.encode()).hexdigest()


def dated(folder: str) -> list[Item]:
    return [i for i in dare(Path("data") / folder, LABELS) if any(c.isdigit() for c in i.text)]


def roles() -> dict[str, str]:
    """Development: volumes looked at before this sprint. Of the others, evaluation only if a piece
    was fetched, and then three in four. All that is left is kept for judging a trained reader."""
    old = {i.source for i in dare(Path("data/dare-swedish"), LABELS)}
    hit = {i.source for i in dated("dare-spread")} - old
    every = {page.split("_")[0] for (_, page), (_, part) in dare_labels(LABELS).items()
             if part == "train"}  # fmt: skip
    chosen = {v for v in hit if int(order(v), 16) % KEPT}
    return {v: "development" if v in old else "evaluation" if v in chosen else "reserve"
            for v in sorted(every)}  # fmt: skip


def prepare() -> None:
    role = roles()
    write_whole(VOLUMES, role)
    rows, seen = [], Counter[str]()
    for folder, wanted in (("dare-swedish", "development"), ("dare-spread", "evaluation")):
        for item in dated(folder):
            if role[item.source] != wanted:
                continue
            sha = hashlib.sha256(item.picture).hexdigest()
            seen[sha] += 1
            write_bytes_whole(cloud_data.SOURCE[CELLS] / item.id, item.picture)
            rows.append((item.id, len(item.picture), sha))
    target = cloud_data.ALLOWED[CELLS]
    with target.open("w", encoding="utf-8", newline="") as out:
        table = csv.writer(out, lineterminator="\n")
        table.writerow(("path", "bytes", "sha256"))
        table.writerows(sorted(rows))
    print(Counter(role.values()), len(rows), "cells; pictures that occur twice:",
          sum(n > 1 for n in seen.values()))  # fmt: skip
    for r in ("development", "evaluation"):
        got = [c for c in cells() if c.role == r]
        n = np.array(list(Counter(c.volume for c in got).values()))
        print(r, len(got), "cells", len(n), "volumes, weighing as",
              round(float(n.sum() ** 2 / (n**2).sum()), 1),
              Counter(c.form for c in got))  # fmt: skip


@lru_cache(1)
def cells() -> tuple[Cell, ...]:
    """In the order of the list, so the number of a cell is its row in the cloud."""
    known, role = dare_labels(LABELS), read(VOLUMES)
    made = []
    for row in cloud_data.allowlist(CELLS):
        kind, page = row["path"].split("/")
        volume = page.split("_")[0]
        made.append(Cell(row["path"], volume, "birth" if "birth" in kind else "death",
                         known[kind, page][0], role[volume]))  # fmt: skip
    return tuple(made)


def of(role: str, most: int | None = None) -> list[int]:
    by = defaultdict(list)
    for k, c in enumerate(cells()):
        if c.role == role:
            by[c.volume].append(k)
    return [k for v in by.values() for k in sorted(v, key=lambda k: order(cells()[k].id))[:most]]


def opened(path: Path) -> np.ndarray:
    """RGB."""
    made = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    if made is None:
        raise ValueError("not a readable picture")
    return cv2.cvtColor(made, cv2.COLOR_BGR2RGB)


def picture(k: int) -> np.ndarray:
    return opened(cloud_data.SOURCE[CELLS] / cells()[k].id)


# --- ways of cutting -----------------------------------------------------------------------------

STRETCH, PAD = Recipe("box"), Recipe("box", fit="pad")
CUTS: dict[str, tuple[str, Recipe]] = {  # which part, and how it is fitted to the reader
    "whole": ("whole", STRETCH),
    "whole, not stretched": ("whole", PAD),
    "lower": ("lower", STRETCH),
    "lower, not stretched": ("lower", PAD),
    "two columns": ("columns", STRETCH),
    "two columns, not stretched": ("columns", PAD),
}


@lru_cache(4096)
def size_of(k: int) -> tuple[int, int]:
    height, width = picture(k).shape[:2]
    return height, width


def boxes(k: int, part: str) -> list[tuple[float, ...]]:
    """One box, or one for each printed column from left to right."""
    height, width = size_of(k)
    top = 0.0 if part == "whole" else round(TOP * height)
    middle = round(SHARE[cells()[k].kind] * width)
    sides = [(0, middle), (middle, width)] if part == "columns" else [(0, width)]
    return [tuple(map(float, (a, top, b, top, b, height, a, height))) for a, b in sides]


def names(reader: str) -> list[str]:
    """`ctc` keeps proportions by itself."""
    return [n for n in CUTS if reader != "ctc" or "not" not in n]


def wanted(reader: str, cut: str, which: Sequence[int]) -> tuple[str, Recipe, list[Any]]:
    part, recipe = CUTS[cut]
    return VARIANT[reader], recipe, [(k, list(b)) for k in which for b in boxes(k, part)]


def answers(reader: str, cut: str, which: Sequence[int], done: Mapping[str, Any]) -> list[Any]:
    """[text, confidence, least sure]. Two columns are joined, and are as sure as the worse one."""
    part, recipe = CUTS[cut]
    found = []
    for k in which:
        got = [done[reading.name_of(reader, VARIANT[reader], asdict(recipe), (k, list(b)))]
               for b in boxes(k, part)]  # fmt: skip
        found.append([" ".join(g[0] for g in got), min(g[1] for g in got), min(g[2] for g in got)])
    return found


def plan_of(name: str) -> tuple[worker.Job, ...]:
    what = name.split("-")[1]
    if what == "smoke":
        texts = ["39 16/9", "1866 14/4", "jan 22", "28.8.74"]
        return (worker.Job("read-drawn", {"texts": texts, "readers": list(VARIANT.items())}),)
    made: list[worker.Job] = []
    for reader in READERS:
        if what == "develop":
            sample = of("development", PER_VOLUME)
            asked = [wanted(reader, cut, sample) for cut in names(reader)]
        else:
            asked = [wanted(reader, read(CHOICE)[reader], of("evaluation"))]
        made += reading.jobs_for(reader, asked, most=10**6, dataset=CELLS)
    return tuple(made)


if __name__ == "__main__":
    prepare()
