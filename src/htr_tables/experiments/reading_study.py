"""Sprint 1.5.7: how well are handwritten dates read, and what does segmentation cost?

audit      what the annotations hold, and `benchmark/reading-v1.csv`: which cell has which role
links      the cell that each configuration gives for each record
develop    compare recipes on the development fold

Cells are read by experiments of `experiments/cloud.py`; `plan_of` says which. Annotated text never
leaves this computer. Configurations: A annotated rows and columns, B annotated rows and columns of
P4, C rows of R3 and annotated columns, D rows of R3 and columns of P4, C4 and D4 the same with R4
on the one fold that it has seen from outside. All but D and D4 use annotation: they are oracles.
"""

import csv
import hashlib
import itertools
import pickle
import sys
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

from htr_tables import dates
from htr_tables.crops import Recipe
from htr_tables.experiments import cloud_data, reading, worker
from htr_tables.files import file_hash, read, write_bytes_whole, write_whole

RUNS = Path("runs/1.5.7")
MANIFEST = Path("benchmark/reading-v1.csv")
AUDIT = Path("benchmark/reading-audit-v1.json")
ROLES = {4: "development", 2: "evaluation", 3: "evaluation", 0: "reserve", 1: "reserve"}
CONFIGURATIONS = {"A": "annotated rows and columns", "B": "annotated rows, P4 columns",
                  "C": "R3 rows, annotated columns", "D": "R3 rows, P4 columns",
                  "C4": "R4 rows, annotated columns", "D4": "R4 rows, P4 columns"}  # fmt: skip
READERS = ("ctc", "fin", "lion")
INSIDE = 0.5  # share of a record that a further cell must hold to count as a duplicate


@dataclass(frozen=True)
class Target:
    """One annotated record: a transcribed cell."""

    id: str
    page: int  # row in the list of images
    i: int  # row in the list of training pages
    table: int
    row: int
    col: int
    text: str
    polygon: tuple[float, ...]
    fold: int
    group: str
    material: str

    @property
    def role(self) -> str:
        return ROLES[self.fold]


def flat(shape: np.ndarray) -> tuple[float, ...]:
    return tuple(float(v) for v in np.round(shape, 1).ravel())


@lru_cache(1)
def targets() -> tuple[Target, ...]:
    path = RUNS / "targets.pkl"
    if not path.exists():
        from htr_tables.experiments.cell_study import world
        from htr_tables.experiments.text_audit import cells

        where = {PurePosixPath(r["path"]).stem: k
                 for k, r in enumerate(cloud_data.allowlist(reading.IMAGES))}  # fmt: skip
        records = {r.page_id: (i, r) for i, r in enumerate(world().records)}
        made = []
        for c in cells("training")[0]:
            i, r = records[c["page"]]
            assert r.fold is not None, "a training page has a fold"
            # Annotated anticlockwise from top left; wanted clockwise.
            shape = np.array(c["place"], float).reshape(4, 2)[[0, 3, 2, 1]]
            made.append(Target(f"{c['page']}:{c['table']}:{c['row']}:{c['col']}",
                               where[c["page"]], i, c["table"], c["row"], c["col"], c["text"],
                               flat(shape), r.fold, r.group_id, r.material))  # fmt: skip
        write_bytes_whole(path, pickle.dumps(tuple(made)))
    return tuple(pickle.loads(path.read_bytes()))  # own data


def of(role: str) -> list[int]:
    return [k for k, t in enumerate(targets()) if t.role == role]


# --- audit ---------------------------------------------------------------------------------------


def tasks_of(text: str) -> list[str]:
    """What a cell can be asked for. Every cell can be asked for its literal text."""
    form, found = dates.format_of(text), ["text"]
    if dates.digits(text):
        found.append("digits")
    if form in ("dmY", "dmy", "dm", 'dm"'):
        found.append("date")
    if form in ("dmY", "Y"):
        found.append("year of four digits")
    if "?" not in text:
        found.append("fully read")
    return found


def spread(values: Sequence[int]) -> dict[str, float]:
    a = np.array(values)
    q = np.percentile(a, [0, 5, 50, 95, 100])
    return dict(zip(("least", "5%", "median", "95%", "most"), map(float, q), strict=True))


def describe(rows: Sequence[Target]) -> dict[str, Any]:
    texts = [t.text for t in rows]
    form = [dates.format_of(t) for t in texts]
    groups = Counter(t.group for t in rows)
    n = np.array(list(groups.values()))
    strings, whole = Counter(map(dates.numbers, texts)), [dates.date_of(t) for t in texts]
    years = Counter(d.year[:2] for d in whole if d and len(d.year) == 4)
    return {
        "cells": len(rows), "pages": len({t.page for t in rows}), "groups": len(groups),
        "effective groups": round(float(n.sum() ** 2 / (n**2).sum()), 1),
        "largest group": int(n.max()),
        "material": dict(Counter(t.material for t in rows)),
        "formats": {k: form.count(k) for k in dates.FORMATS},
        "tasks": dict(Counter(x for t in texts for x in tasks_of(t))),
        "with an unread digit": sum("?" in t for t in texts),
        "with a letter": sum(any(c.isalpha() for c in t) for t in texts),
        "impossible as day/month": sum(dates.possible(t) is False for t in texts),
        "with a full stop": sum("." in t for t in texts),
        "of several lines": sum("\n" in t.strip() for t in texts),
        "different after spacing and separators": len(strings),
        "seen once": sum(v == 1 for v in strings.values()),
        "same digits, other date": ambiguous(texts),
        "digits": dict(sorted(Counter("".join(map(dates.digits, texts))).items())),
        "characters": dict(Counter("".join(map(dates.plain, texts))).most_common()),
        "length": spread([len(dates.plain(t)) for t in texts]),
        "height px": spread([round(_tall(t)) for t in rows]),
        "century of years of four digits": dict(sorted(years.items())),
    }  # fmt: skip


def _tall(t: Target) -> float:
    from htr_tables.crops import cell_height

    return cell_height(np.array(t.polygon).reshape(4, 2))


def ambiguous(texts: Sequence[str]) -> int:
    """Cells whose digits in a row also spell another date in the material: 1/11 and 11/1."""
    spelled = defaultdict(set)
    for t in texts:
        spelled[dates.digits(t)].add(dates.numbers(t))
    return sum(len(spelled[dates.digits(t)]) > 1 for t in texts)


def audit() -> None:
    rows, checks = targets(), hashlib.sha256()
    MANIFEST.parent.mkdir(exist_ok=True)
    with MANIFEST.open("w", encoding="utf-8", newline="") as out:
        table = csv.writer(out, lineterminator="\n")
        table.writerow(("cell", "fold", "role", "material", "format", "tasks"))
        for t in rows:
            checks.update(f"{t.id}\t{t.text}\t{t.polygon}\n".encode())
            table.writerow((t.id, t.fold, t.role, t.material, dates.format_of(t.text),
                            ";".join(tasks_of(t.text))))  # fmt: skip
    parts = {"all": list(rows)} | {r: [t for t in rows if t.role == r]
                                   for r in ("development", "evaluation", "reserve")}  # fmt: skip
    write_whole(AUDIT, {
        "manifest": file_hash(MANIFEST), "literal texts and places": checks.hexdigest(),
        **{k: describe(v) for k, v in parts.items()}})  # fmt: skip


# --- which cell stands for which record ----------------------------------------------------------


@dataclass(frozen=True)
class Link:
    """The cell that a configuration gives for a record. `polygon` is None if there is none."""

    polygon: tuple[float, ...] | None
    iou: float = 0.0
    cover: float = 0.0  # share of the annotated cell that the found cell holds
    foreign: float = 0.0  # share of the found cell that belongs to other annotated cells
    variable: bool = False  # right table and column number
    person: bool = False  # its row holds mostly cells of the right person
    more: int = 0  # further cells that hold more than half of the record
    index: int = -1  # of the found cell among those of its page

    @property
    def placed(self) -> bool:
        return self.variable and self.person


def _order(shape: np.ndarray) -> list[int]:
    """Annotated corners run anticlockwise, those of a grid clockwise, all from top left."""
    return [0, 1, 2, 3] if shape[1, 0] > shape[3, 0] else [0, 3, 2, 1]


def _links(job: tuple[Any, list[Target], dict[str, Any]]) -> dict[str, dict[str, Link]]:
    from htr_tables.cell_metrics import area, match_cells, overlaps
    from htr_tables.cell_truth import true_cells
    from htr_tables.experiments.cell_study import as_cells

    truth, rows, grids = job
    real = true_cells(truth.tables)
    # By place, since tables without cells are left out of `truth` and numbers may differ.
    where = {flat(np.array(p)[_order(p)]): k for k, p in enumerate(real.shape)}
    made: dict[str, dict[str, Link]] = {}
    for name, found in grids.items():
        ours, _ = as_cells(found, (truth.width, truth.height))
        m = match_cells(real, ours)
        i, j, shared = overlaps(real.shape, ours.shape)
        big = shared > INSIDE * area(real.shape)[i]
        made[name] = {}
        for t in rows:
            k = where[t.polygon]
            p = int(m.partner[k])
            made[name][t.id] = Link(None) if p < 0 else Link(
                flat(ours.shape[p]), float(m.iou[k]), float(m.cover[k]), float(m.foreign[k]),
                bool(m.column[k]), bool(m.together[k]), int((big & (i == k) & (j != p)).sum()), p,
            )  # fmt: skip
    return made


def links() -> None:
    from htr_tables.experiments.cell_study import annotated, columns, with_true_rows
    from htr_tables.experiments.common import at_once, load_pickle

    truths, p4 = annotated(), columns()["P4"]
    old, new = load_pickle(Path("runs/1.5.5/rows.pkl")), load_pickle(Path("runs/1.5.6/rows.pkl"))
    pages: dict[int, list[Target]] = defaultdict(list)
    for t in targets():
        if t.role != "reserve":
            pages[t.i].append(t)
    todo = []
    for i, rows in pages.items():
        grids = {"B": with_true_rows(p4[i], truths[i].tables),
                 "C": old[i]["oracle columns + R3"], "D": old[i]["P4 + R3"]}  # fmt: skip
        if i in new and "P4 + R4" in new[i]:
            grids |= {"C4": new[i]["oracle columns + R4"], "D4": new[i]["P4 + R4"]}
        todo.append((truths[i], rows, grids))
    found: dict[str, dict[str, Link]] = defaultdict(dict)
    with ProcessPoolExecutor(at_once(6)) as pool:
        for part in pool.map(_links, todo, chunksize=4):
            for name, rows_of in part.items():
                found[name] |= rows_of
    found["A"] = {t.id: Link(t.polygon, 1.0, 1.0, 0.0, True, True)
                  for t in targets() if t.role != "reserve"}  # fmt: skip
    write_bytes_whole(RUNS / "links.pkl", pickle.dumps(dict(found)))
    for name in sorted(found):
        got = list(found[name].values())
        print(name, len(got), "found", sum(g.polygon is not None for g in got),
              "IoU .75", sum(g.iou >= 0.75 for g in got), "placed", sum(g.placed for g in got),
              "more", sum(g.more > 0 for g in got))  # fmt: skip


@lru_cache(1)
def linked() -> dict[str, dict[str, Link]]:
    return pickle.loads((RUNS / "links.pkl").read_bytes())  # own data


# --- what to read --------------------------------------------------------------------------------

BOX = Recipe("box", 0.1)
RECIPES = {  # one thing changed at a time from `box 10%`
    "HTRflow": Recipe(),
    "box": Recipe("box"),
    "box 10%": BOX,
    "box 20%": Recipe("box", 0.2),
    "box 30%": Recipe("box", 0.3),
    "adaptive": Recipe("box", adaptive=True),
    "sides 10%": Recipe("box", 0.1, 0.1),
    "polygon 10%": Recipe("mask", 0.1),
    "straight 10%": Recipe("straight", 0.1),
    "half stretched": Recipe("box", 0.1, fit="half"),
    "not stretched": Recipe("box", 0.1, fit="pad"),
    "grey": Recipe("box", 0.1, tone="grey"),
    "contrast": Recipe("box", 0.1, tone="contrast"),
    "paper removed": Recipe("box", 0.1, tone="flat"),
    "48 px": Recipe("box", 0.1, height=48),
}
# Left out for `fin` to stay within the budget: they made neither other reader better.
SKIPPED = {"sides 10%", "straight 10%", "grey", "contrast", "48 px"}
EDGES = tuple(RECIPES)[:6]  # also compared on cells found automatically, where edges matter most
PLAIN = {"ctc": "320", "fin": "", "lion": ""}
VARIANTS = {"ctc": "1536", "fin": "repeats", "lion": "beams"}


def sample(role: str, per_page: int) -> list[int]:
    """The same number from every page, spread evenly over its records."""
    pages = defaultdict(list)
    for k in of(role):
        pages[targets()[k].page].append(k)
    return [v[int(n * len(v) / min(per_page, len(v)))]
            for v in pages.values() for n in range(min(per_page, len(v)))]  # fmt: skip


def places(which: Sequence[int], configuration: str) -> list[reading.Place]:
    rows, table = targets(), linked()[configuration]
    return [(rows[k].page, list(p)) for k in which
            if rows[k].id in table and (p := table[rows[k].id].polygon) is not None]  # fmt: skip


def answers(reader: str, variant: str, recipe: Recipe, which: Sequence[int], configuration: str,
            done: Mapping[str, Any]) -> list[Any]:  # fmt: skip
    """[text, confidence, least] per record; None if there is no cell. Raises if one is unread."""
    rows, table, found = targets(), linked()[configuration], []
    for k in which:
        polygon = table[rows[k].id].polygon
        name = reading.name_of(reader, variant, asdict(recipe), (rows[k].page, list(polygon or ())))
        found.append(None if polygon is None else done[name])
    return found


def develop() -> None:
    """Every recipe on the same records of the development fold. A missing cell is a failure."""
    from htr_tables.bootstrap import compare

    done, which = reading.known(), sample("development", PER_PAGE)
    rows = [targets()[k] for k in which]
    report: dict[str, Any] = {"records": len(rows), "pages": len({t.page for t in rows})}
    for reader in sys.argv[2:] or READERS:
        kept: dict[tuple[str, str], list[bool]] = {}
        for name, configuration, variant, recipe in trials(reader):
            got = answers(reader, variant, recipe, which, configuration, done)
            s = [dates.score(t.text, g[0] if g else "") for t, g in zip(rows, got, strict=True)]
            kept[name, configuration] = right = [v.digits for v in s]
            row: dict[str, Any] = {"digits right": float(np.mean(right)),
                   "date right": float(np.mean([v.date for v in s if v.date is not None])),
                   "digit error rate": dates.rate([v.digit_edits for v in s],
                                                  [v.digit_length for v in s]),
                   "empty": sum(v.empty for v in s), "letters": sum(v.letters for v in s),
                   }  # fmt: skip
            base = kept.get(("box 10%", configuration))
            if base and name != "box 10%":
                c = compare(right, base, [t.group for t in rows])
                row["against box 10%"] = [c.difference, c.low, c.high]
            report[f"{reader}, {configuration}, {name}"] = row
            print(f"{reader:5}{configuration} {name:16}", *(
                f"{v:.3f}" if isinstance(v, float) else v for v in row.values()))  # fmt: skip
    write_whole(Path("benchmark/reading-development-v1.json"), report)


def plan_of(name: str) -> tuple[worker.Job, ...]:

    _, what, reader = name.split("-")
    if what == "speed":
        images = cloud_data.dataset_version(cloud_data.allowlist(reading.IMAGES))
        part = next(reading.split(places(sample("development", 40), "A"), 768))
        return (worker.Job("read-speed", {
            "images": images, "recipe": asdict(BOX), "pages": part, "sizes": [16, 64, 128],
            "readers": [["ctc", ""], ["ctc", "320"], ["lion", ""], ["fin", "repeats"]],
        }),)  # fmt: skip
    if what == "develop":
        return reading.jobs_for(reader, [(v, r, places(sample("development", PER_PAGE), c))
                                         for _, c, v, r in trials(reader)])  # fmt: skip
    if what == "formal":
        return formal(reader)
    raise SystemExit(f"unknown experiment: {name}")


def trials(reader: str) -> list[tuple[str, str, str, Recipe]]:
    """Name, configuration, variant and recipe of everything that is compared for a reader."""
    made = []
    for name, recipe in RECIPES.items():
        if reader == "ctc" and recipe.fit != "stretch":  # it keeps proportions by itself
            continue
        if reader == "fin" and name in SKIPPED:
            continue
        made.append((name, "A", PLAIN[reader], recipe))
    made.append((VARIANTS[reader], "A", VARIANTS[reader], BOX))
    edges = [n for n in EDGES if reader != "fin" or n not in ("box 20%", "box 30%")]
    return made + [(n, "D", PLAIN[reader], RECIPES[n]) for n in edges]


def handover(count: int = 3) -> None:
    """Sampled cells of a few development pages, found automatically, for `htrflow_reading.py`,
    and what `lion` read there on Modal."""
    from dataclasses import replace

    from htr_tables.cells import CellPage, Provenance, build, to_json
    from htr_tables.experiments.cell_study import annotated
    from htr_tables.experiments.common import load_pickle
    from htr_tables.experiments.neural import listed

    old, out, pages = load_pickle(Path("runs/1.5.5/rows.pkl")), RUNS / "handover", defaultdict(list)
    for k in sample("development", PER_PAGE):
        t = targets()[k]
        if (link := linked()["D"][t.id]).polygon is not None:
            pages[t.i, t.page].append((t, link))
    files = listed(reading.IMAGES, "")
    note: dict[str, dict[str, Any]] = {}
    for (i, page), rows in itertools.islice(pages.items(), count):
        truth, name = annotated()[i], PurePosixPath(files[page]["path"]).stem
        cells, _ = build(old[i]["P4 + R3"], (truth.width, truth.height))
        few = tuple(replace(cells[v.index], confidence=None) for _, v in rows)
        whole = CellPage(name, rows[0][0].group, truth.width, truth.height, "predicted",
                         Provenance("M6b-P4 + R3", "1.5.5"), (), few)  # fmt: skip
        write_bytes_whole(out / f"{name}.json", to_json(whole).encode())
        note[name] = {"image": files[page]["path"], "cells": {
            whole.cell_id(c): reading.name_of("lion", "", asdict(Recipe()), (page, v.polygon or ()))
            for c, (_, v) in zip(few, rows, strict=True)}}  # fmt: skip
    done = reading.known()
    for row in note.values():
        row["cells"] = {c: done[n] for c, n in row["cells"].items()}
    write_whole(out / "expected.json", note)


CHOICE = Path("benchmark/reading-choice-v1.json")


def chosen(reader: str) -> tuple[str, Recipe]:
    """Variant and recipe frozen before the formal reading."""
    row = read(CHOICE)[reader]
    return row["variant"], Recipe(**row["recipe"])


def places_wanted(role: str) -> list[int]:
    """All records of the evaluation folds, or the sample that chose the recipes."""
    return of(role) if role == "evaluation" else sample(role, PER_PAGE)


def formal(reader: str) -> tuple[worker.Job, ...]:
    """Every configuration of one reader in one list, so that a page is opened once."""
    variant, recipe = chosen(reader)
    names = [c for c in CONFIGURATIONS if c in "ABCD" or reader == BEST]
    wanted = [p for c in names for p in places(places_wanted("evaluation"), c)]
    wanted += [p for c in ("A", "D") for p in places(places_wanted("development"), c)]
    return reading.jobs_for(reader, [(variant, recipe, wanted)])


BEST = "fin"  # on the development fold; only it reads the cells of R4, to save money
PER_PAGE = 8  # records of each development page when recipes are compared


def main() -> None:
    commands: Mapping[str, Any] = {
        "audit": audit,
        "links": links,
        "develop": develop,
        "handover": handover,
    }
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        raise SystemExit(f"commands: {', '.join(commands)}")
    commands[sys.argv[1]]()


if __name__ == "__main__":  # imported by name, so that what is pickled can be read elsewhere
    from htr_tables.experiments import reading_study

    reading_study.main()
