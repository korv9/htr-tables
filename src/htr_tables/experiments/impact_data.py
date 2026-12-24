"""Records for the study of impact-aware review, put together from readings of earlier sprints.

topk PART PARTS   the 20 likeliest texts of `ctc` for a sample of cells, read here
bench             every record with its readings, geometry and annotation in one file

Earlier runs and data are opened for reading in the main working copy, found through Git, or in
`HTR_SOURCE`. Everything made here goes to `runs/impact-review/` of this working copy. Sealed pages,
the reserve volumes of DARE, SwedPop and ARDIS are never opened.
"""

import json
import os
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Any

from htr_tables import impact, readers
from htr_tables.crops import Recipe
from htr_tables.files import write_whole

HERE = Path(__file__).resolve().parents[3]
OUT = HERE / "runs" / "impact-review"
READERS = ("fin", "lion", "ctc")
MOST = 20  # texts kept for a cell
FINNISH = "day month year"


def source() -> Path:
    """The main working copy, where data and earlier runs lie."""
    if "HTR_SOURCE" in os.environ:
        return Path(os.environ["HTR_SOURCE"])
    shared = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                            cwd=HERE, capture_output=True, text=True, check=True)  # fmt: skip
    return Path(shared.stdout.strip()).parent


# --- top 20 of the CTC reader --------------------------------------------------------------------


def _sampled() -> list[tuple[str, str, int, tuple[float, ...]]]:
    """(dataset, id, row of the picture, polygon): the samples of Sprints 1.5.7 and 1.5.10."""
    from htr_tables.experiments import date_study, reading
    from htr_tables.experiments import reading_study as study

    made: list[tuple[str, str, int, tuple[float, ...]]] = []
    for role in ("development", "evaluation"):
        for k in study.sample(role, study.PER_PAGE):
            t = study.targets()[k]
            link = study.linked()["D"].get(t.id)
            if link is not None and link.polygon is not None:
                made.append((reading.IMAGES, t.id, t.page, link.polygon))
    for k in [*date_study.of("development", date_study.PER_VOLUME), *date_study.of("evaluation")]:
        made.append((date_study.CELLS, date_study.cells()[k].id, k,
                     date_study.boxes(k, "lower")[0]))  # fmt: skip
    return made


def topk(part: int, parts: int) -> None:
    from htr_tables.experiments import common, reading
    from htr_tables.experiments.reading_study import chosen

    common.quiet_worker()
    target = OUT / f"topk-{part}-{parts}.jsonl"
    target.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if target.exists():
        done = {json.loads(line)["id"] for line in target.read_text("utf-8").splitlines()}
    todo = [c for c in _sampled()[part::parts] if c[1] not in done]
    model = readers.CTC(320, 2)
    recipe = {reading.IMAGES: chosen("ctc")[1]}
    images = {name: _images(name) for name in {c[0] for c in todo}}
    with target.open("a", encoding="utf-8", newline="\n") as out:
        for n, (dataset, name, row, polygon) in enumerate(todo):
            cell = reading._pictures(images[dataset], recipe.get(dataset, Recipe("box")),
                                     (row, [list(polygon)]), dataset)[0]  # fmt: skip
            if cell is None:
                continue
            chance = model.session.run(None, {model.input: model.prepared([cell])})[0][0]
            texts = impact.beams(chance, model.letters, MOST)
            said = readers.collapse(chance.argmax(1), chance.max(1), model.letters)
            out.write(json.dumps({"id": name, "greedy": asdict(said),
                                  "texts": [[t, round(p, 6)] for t, p in texts]},
                                 ensure_ascii=False) + "\n")  # fmt: skip
            if n % 25 == 0:
                out.flush()
                print(n, "of", len(todo), flush=True)
    print("done", flush=True)


def beside() -> dict[str, dict[str, Any]]:
    """Answers of `topk`, by cell."""
    rows = (json.loads(line) for file in sorted(OUT.glob("topk-*.jsonl"))
            for line in file.read_text("utf-8").splitlines())  # fmt: skip
    return {r["id"]: r for r in rows}


# --- records -------------------------------------------------------------------------------------


def _finnish() -> dict[str, Any]:
    from htr_tables.experiments import reading_results as results

    made: dict[str, Any] = {}
    for role, names in (("development", "AD"), ("evaluation", "ABCD")):
        trust = results.signals("fin", role)["geometry"]
        for name in names:
            each = {r: results.reads(r, name, role) for r in READERS}
            for k, (t, v) in enumerate(zip(each["fin"].rows, each["fin"].links, strict=True)):
                row = made.setdefault(t.id, {
                    "role": role, "group": t.group, "page": t.id.split(":")[0], "i": t.i,
                    "column": f"{t.i}:{t.table}:{t.col}", "table": t.table, "row": t.row,
                    "text": t.text, "polygon": t.polygon, "image": t.page,
                    "material": t.material, "at": {}})  # fmt: skip
                row["at"][name] = {
                    "polygon": v.polygon, "variable": v.variable, "person": v.person,
                    "iou": round(v.iou, 4),
                    "reads": {r: [each[r].text[k], float(each[r].confidence[k]),
                                  float(each[r].least[k])] for r in READERS}}  # fmt: skip
                if name == "D":
                    row["trust"] = float(trust[k])
    return made


def _pages(which: Sequence[int]) -> dict[str, Any]:
    """Columns found and annotated on each page, and how many annotated cells of any kind stand
    under the right column before (`D`) and after (`C`) the annotated columns are put in."""
    from htr_tables.cell_metrics import match_cells
    from htr_tables.cell_truth import true_cells
    from htr_tables.experiments.cell_study import annotated, as_cells, columns, world
    from htr_tables.experiments.common import load_pickle

    truths, found = annotated(), columns()["P4"]
    rows = load_pickle(Path("runs/1.5.5/rows.pkl"))
    records, made = world().records, {}
    usual: dict[str, list[tuple[int, ...]]] = {}
    for i, r in enumerate(records):
        usual.setdefault(r.document_id, []).append(_counts(found[i]))
    for i in which:
        truth, r = truths[i], records[i]
        real, size = true_cells(truth.tables), (truth.width, truth.height)
        right = {}
        for name, grid in (("D", "P4 + R3"), ("C", "oracle columns + R3")):
            m = match_cells(real, as_cells(rows[i][grid], size)[0])
            right[name] = m.column[~real.ignored]
        others = list(usual[r.document_id])
        others.remove(_counts(found[i]))
        made[str(i)] = {
            "page": r.page_id, "found": _counts(found[i]), "true": _counts(truth.tables),
            "others": others, "cells": len(right["D"]), "right before": int(right["D"].sum()),
            "right after": int(right["C"].sum()),
            "broken": int((right["D"] & ~right["C"]).sum()),
            "edits": _edits(found[i], truth.tables, truth.width)}  # fmt: skip
    return made


def _counts(tables: Sequence[Any]) -> tuple[int, ...]:
    return tuple(len(t.internal) + 1 for t in tables)


def _edits(found: Sequence[Any], truth: Sequence[Any], width: int, near: float = 0.01) -> int:
    """Lines to add or take away, by place at half height; sides of tables count as lines."""

    def places(tables: Sequence[Any]) -> list[float]:
        made = []
        for t in tables:
            a, b, c, d = t.outline
            made += [(a[0] + d[0]) / 2, (b[0] + c[0]) / 2]
            made += [(line.top[0] + line.bottom[0]) / 2 for line in t.internal]
        return sorted(float(x) / width for x in made)

    ours, real, same = places(found), places(truth), 0
    left = list(ours)
    for x in real:
        close = [y for y in left if abs(x - y) <= near]
        if close:
            left.remove(min(close, key=lambda y: abs(x - y)))
            same += 1
    return len(ours) + len(real) - 2 * same


def _dare() -> dict[str, Any]:
    from htr_tables.experiments import date_layout, date_study, reading

    done, made = reading.known(dataset=date_study.CELLS), {}
    for role, most in (("development", date_study.PER_VOLUME), ("evaluation", None)):
        which = date_study.of(role, most)
        ways = {"fin": ("fin", "lower, guided"), "lion": ("lion", "lower, guided"),
                "tab": ("tab", "lower, guided"), "fin, free": ("fin", "lower")}  # fmt: skip
        said = {n: date_layout.answers(r, w, which, done) for n, (r, w) in ways.items()}
        for k, number in enumerate(which):
            c = date_study.cells()[number]
            made[c.id] = {"role": role, "group": c.volume, "kind": c.kind, "text": c.label,
                          "layout": c.layout, "cell": number,
                          "reads": {n: said[n][k] for n in ways}}  # fmt: skip
    return made


def bench() -> None:
    finnish = _finnish()
    pages = _pages(sorted({r["i"] for r in finnish.values()}))
    write_whole(OUT / "bench.json", {"finnish": finnish, "pages": pages, "dare": _dare()})
    print(len(finnish), "Finnish records", len(pages), "pages")


@lru_cache(1)
def stored() -> dict[str, Any]:
    return dict(json.loads((OUT / "bench.json").read_text("utf-8")))


def _images(dataset: str) -> str:
    from htr_tables.experiments import cloud_data

    return cloud_data.dataset_version(cloud_data.allowlist(dataset))


if __name__ == "__main__":
    os.chdir(source())
    {"topk": lambda: topk(int(sys.argv[2]), int(sys.argv[3])), "bench": bench}[sys.argv[1]]()
