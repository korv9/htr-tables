"""Sprint 1.5.14: dates of ledger 07393 by a guided reader. This computer only.

The scan is CC BY; readings are shown as unverified. Nothing here uses the register.

sheets     strips drawn by hash, numbered, to read by eye before any reader has seen them
cells      columns and rows by M6b, P2 and R3 as trained on Finnish pages, against ledger-v3
prepare    strips as one cell each, for `scripts/htrflow_ledger.py`; into runs/1.5.14/htrflow/
results    benchmark/ledger-chain-v1.json, when HTRflow has run
figures    docs/figures/ledger_zero_shot.jpg
examples   docs/figures/ledger_records.jpg
"""

import hashlib
import json
import sys
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables import date_norm, ledger
from htr_tables.cell_metrics import area, overlaps
from htr_tables.cells import CellPage, ExtractedCell, Flag, to_json
from htr_tables.dates import Date
from htr_tables.files import read, write_bytes_whole, write_whole
from htr_tables.registry import root

RUNS = Path("runs/1.5.14")
BIRTH = (3, 5)  # first and last column, from 0, of year, month and day
SEEN = 60  # strips read by eye
EYE = Path("benchmark/ledger-by-eye-v1.json")
OUT = Path("benchmark/ledger-chain-v1.json")
NOTHING = Date("?", "?", "?")


@dataclass(frozen=True)
class Strip:
    """Neighbouring cells of one row that hold one date."""

    folio: int
    row: int  # printed number
    flags: tuple[str, ...]
    picture: np.ndarray  # RGB
    box: tuple[int, int, int, int]  # left, top, right, bottom on the scan

    @property
    def id(self) -> str:
        return f"07393-f{self.folio:03d}-r{self.row:02d}"


@lru_cache(1)
def folios() -> tuple[tuple[np.ndarray, CellPage], ...]:
    data = ledger.embedded_images(root("rotemansarkivet") / "rotemansarkivet-78-79.pdf")[1:]
    made = []
    for k, d in enumerate(data, 1):
        image = ledger.decode(d)
        page = ledger.read_page(image, f"07393-f{k:03d}", "SE_SSA_0032-H07393")
        made.append((cv2.cvtColor(image, cv2.COLOR_BGR2RGB), page))
    return tuple(made)


def _box(first: ExtractedCell, last: ExtractedCell) -> tuple[float, float, float, float]:
    """Clerks wrote on the lower ruling, so the strip begins and ends lower than the cells."""
    points = np.array([*first.polygon, *last.polygon])
    (x0, y0), (x1, y1) = points.min(0), points.max(0)
    return max(x0 - 3, 0.0), float(y0 + 0.2 * (y1 - y0)), float(x1 + 3), float(y1 + 12)


@lru_cache(1)
def strips() -> tuple[Strip, ...]:
    made = []
    for folio, (image, page) in enumerate(folios(), 1):
        by = {(c.row, c.col): c for c in page.cells}
        for row in sorted({c.row for c in page.cells}):
            some = [by[row, c] for c in range(BIRTH[0], BIRTH[1] + 1) if (row, c) in by]
            if len(some) == BIRTH[1] - BIRTH[0] + 1:
                flags = tuple(sorted({f for c in some for f in c.flags}))
                x0, y0, x1, y1 = (round(v) for v in _box(some[0], some[-1]))
                made.append(Strip(folio, row + 1, flags, image[y0:y1, x0:x1], (x0, y0, x1, y1)))
    return tuple(made)


def drawn(most: int = SEEN) -> list[int]:
    """By a hash of the place, so nobody picks."""
    names = [s.id for s in strips()]
    return sorted(range(len(names)), key=lambda k: hashlib.sha256(names[k].encode()).digest())[
        :most
    ]


def sheets() -> None:
    RUNS.mkdir(parents=True, exist_ok=True)
    tiles = []
    for n, k in enumerate(drawn(), 1):
        tile = np.full((186, 470, 3), 255, np.uint8)
        tile[2:182, 48:468] = cv2.resize(
            strips()[k].picture, (420, 180), interpolation=cv2.INTER_CUBIC
        )
        cv2.putText(tile, str(n), (4, 100), 0, 0.8, (200, 0, 0), 2)
        tiles.append(tile)
    for part in range(0, SEEN, 20):
        rows = [np.hstack(tiles[k : k + 4]) for k in range(part, part + 20, 4)]
        cv2.imwrite(str(RUNS / f"sheet{part // 20 + 1}.png"), np.vstack(rows)[:, :, ::-1])
    print(len(strips()), "strips")


def cells() -> None:
    """Zero-shot. Weights, settings and code of the Finnish folds; the form is not told."""
    import torch

    from htr_tables.experiments.cell_study import _automatic, as_cells
    from htr_tables.experiments.common import load_pickle
    from htr_tables.experiments.jobs import _look
    from htr_tables.experiments.partition_study import FOLDS_RUN
    from htr_tables.experiments.validation_study import PILOT, networks
    from htr_tables.partition import PartitionParams, choose, place, reach
    from htr_tables.rows import read_rows
    from htr_tables.segmenter import M6Params, Pages, heats, network
    from htr_tables.separators import LINE, heat_graph, page_array

    chosen = read(Path("benchmark/results-1.5.4.json"))["chosen"]
    greys = [cv2.cvtColor(image, cv2.COLOR_RGB2GRAY) for image, _ in folios()]
    layouts = [_look(g, f"folio {k}")[1] for k, g in enumerate(greys, 1)]
    pages = Pages(torch.from_numpy(np.stack([page_array(g) for g in greys])), [], [])
    kept: dict[str, Any] = {}
    for held, (_, params, file) in sorted(networks(PILOT, FOLDS_RUN).items()):
        net = network(M6Params(**params))
        net.load_state_dict(torch.load(file.with_name("best.pt"), "cpu", weights_only=True))
        maps = heats(net, pages).astype(np.float32) / 255
        words = chosen[str(held)]["picked"]["P2"].split()
        price, sides = chosen[str(held)]["line"]
        how = PartitionParams("P2", price, sides, float(words[1]), float(words[3]))
        rows, model = load_pickle(Path(f"runs/1.5.5/row-model-{held}.pkl"))
        for k, (grey, layout) in enumerate(zip(greys, layouts, strict=True)):
            graph = heat_graph(maps[k], layout)
            tables = place(choose(graph, how), graph, reach(maps[k][LINE], graph, layout), layout)
            grids = _automatic(tables, [read_rows(grey, t) for t in tables], rows, model)
            made = as_cells(grids, (grey.shape[1], grey.shape[0]))[0]
            kept[f"{held}/{k + 1}"] = {
                "tables": [[list(p) for p in t.outline] for t in tables],
                "columns": [g.columns for g in grids], "rows": [g.rows for g in grids],
                "cells": made.shape.round(1).tolist(), "place": made.place.tolist(),
            }  # fmt: skip
        print("network", held, [kept[f"{held}/{k + 1}"]["columns"] for k in range(15)], flush=True)
    write_whole(RUNS / "cells.json", kept)


def _met(page: CellPage, one: dict[str, Any], moved: bool) -> tuple[list[bool], list[bool]]:
    """Which cells of ledger-v3 meet one found, and which of these have the right numbers.

    `moved`: down to where the clerks wrote, on the printed line, as the strips are cut.
    """
    ours = np.array([c.polygon for c in page.cells], float)
    if moved:
        tall = ours[:, 2:, 1].mean(1) - ours[:, :2, 1].mean(1)
        ours[:, :2, 1] += 0.2 * tall[:, None]
        ours[:, 2:, 1] += 12
    theirs, place = np.array(one["cells"], float).reshape(-1, 4, 2), one["place"]
    i, j, shared = overlaps(ours, theirs)
    share = shared / (area(ours)[i] + area(theirs)[j] - shared)
    met, right = [False] * len(ours), [False] * len(ours)
    for a, b in zip(i[share >= 0.5], j[share >= 0.5], strict=True):  # at most one can be so near
        met[a] = True
        right[a] = place[b] == [0, page.cells[a].row, page.cells[a].col]
    return met, right


def agreement() -> dict[str, Any]:
    """Zero-shot cells beside those of ledger-v3, columns 1 to 7. Agreement, not accuracy."""
    made: dict[str, Any] = {}
    for name, one in read(RUNS / "cells.json").items():
        page = folios()[int(name.split("/")[1]) - 1][1]
        made[name] = {"tables": len(one["tables"]), "columns": sum(one["columns"]),
                      "rows": one["rows"][0] if one["rows"] else 0}  # fmt: skip
        found = {round(p[0]) for c in one["cells"] for p in c[:2]}
        lines = page.grids[0].table
        true = [lines.outline[0], *(b.top for b in lines.boundaries[1:-1]), lines.outline[1]]
        made[name]["lines within 8 pixels"] = [
            min((abs(x - v[0]) for x in found), default=999) < 8 for v in true]  # fmt: skip
        for how, moved in (("printed rows", False), ("written rows, post hoc", True)):
            met, right = _met(page, one, moved)
            made[name][how] = {
                "met": float(np.mean(met)), "right number": float(np.mean(right)),
                "by column": [float(np.mean([m for m, c in zip(met, page.cells, strict=True)
                                             if c.col == k])) for k in range(7)]}  # fmt: skip
    return made


def prepare() -> None:
    """The three printed columns of a date of birth as one cell, where the clerks wrote it."""
    folder = RUNS / "htrflow"
    folder.mkdir(parents=True, exist_ok=True)
    for image, page in folios():
        by, made = {(c.row, c.col): c for c in page.cells}, []
        for row in sorted({c.row for c in page.cells}):
            some = [by[row, c] for c in range(BIRTH[0], BIRTH[1] + 1) if (row, c) in by]
            if len(some) < BIRTH[1] - BIRTH[0] + 1:
                continue
            x0, y0, x1, y1 = _box(some[0], some[-1])
            flags: set[Flag] = {f for c in some for f in c.flags if f != "little_ink"}
            if all("little_ink" in c.flags for c in some):
                flags.add("little_ink")
            made.append(replace(some[0], col_span=len(some), flags=tuple(sorted(flags)),
                                polygon=((x0, y0), (x1, y0), (x1, y1), (x0, y1)),
                                confidence=min(c.confidence or 0.0 for c in some)))  # fmt: skip
        whole = replace(page, cells=tuple(made))
        write_bytes_whole(folder / f"{page.page_id}.json", to_json(whole).encode())
        cv2.imwrite(str(folder / f"{page.page_id}.png"), cv2.cvtColor(image, cv2.COLOR_RGB2BGR))


def handed_over() -> dict[str, Any]:
    """The records that came out of HTRflow: counts, and beside the strips read by eye."""
    rows = [json.loads(line) for file in sorted((RUNS / "htrflow").glob("*.records.jsonl"))
            for line in file.read_text("utf-8").splitlines()]  # fmt: skip
    by = {f"{r['page_id']}-r{r['row']:02d}": r for r in rows}
    seen = {k: v[0] for k, v in read(EYE)["cells"].items() if k in by}
    dated = {k: v for k, v in seen.items() if v}

    def date(text: str) -> Any:  # noqa: ANN401
        return date_norm.understood(text, "year month day")

    same = {k: date(by[k]["raw_text"]) == date(v) and date(v) is not None for k, v in dated.items()}
    parts = {n: sum(getattr(date(by[k]["raw_text"]) or NOTHING, n) == getattr(date(v) or NOTHING, n)
                    for k, v in dated.items()) for n in ("day", "month", "year")}  # fmt: skip
    read_ = [r for r in rows if r["raw_text"]]
    return {
        "folios": len({r["page_id"] for r in rows}), "records": len(rows), "read": len(read_),
        "not read, blank by the rule": sum("little_ink" in r["flags"] for r in rows),
        "read as empty": sum("little_ink" not in r["flags"] and not r["raw_text"] for r in rows),
        "struck through": sum("struck_through" in r["flags"] for r in rows),
        "whole dates": sum(bool(r["normalized_date"]) for r in rows),
        "confidence at least 0.9": sum(r["confidence"] >= 0.9 for r in read_),
        "by eye": {"dates": len(dated), "same date": sum(same.values()), "same part": parts,
                   "differ": sorted(k for k, v in same.items() if not v),
                   "blank": len(seen) - len(dated),
                   "blank but read": sum(bool(by[k]["raw_text"]) for k in seen.keys() - dated)},
    }  # fmt: skip


def results() -> None:
    each = agreement()
    how = ("printed rows", "written rows, post hoc")
    nets = sorted({n.split("/")[0] for n in each})
    folds = {n: [v for k, v in each.items() if k.startswith(n + "/")] for n in nets}
    report = {
        "zero-shot against ledger-v3": {
            "tables per page": [min(v["tables"] for v in each.values()),
                                max(v["tables"] for v in each.values())],
            "columns per page": [min(v["columns"] for v in each.values()),
                                 max(v["columns"] for v in each.values())],
            **{h: {n: {m: float(np.mean([v[h][m] for v in vs])) for m in ("met", "right number")}
                   | {"by column": np.mean([v[h]["by column"] for v in vs], 0).tolist()}
                   for n, vs in folds.items()} for h in how},
            "lines within 8 pixels": {n: np.mean([v["lines within 8 pixels"] for v in vs], 0)
                                      .tolist() for n, vs in folds.items()},
        },
        "handed over by HTRflow": handed_over(),
    }  # fmt: skip
    write_whole(OUT, report)
    print(json.dumps(report, indent=1))


def figures() -> None:
    """Cells of the Finnish networks on a folio, and nearer: their rows against ledger-v3's."""
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import FIGURES
    from htr_tables.experiments.ledger_figures import credit, save

    image, page = folios()[6]
    one, top, wide = read(RUNS / "cells.json")["4/7"], 190, 1180
    shown = image.copy()
    for c in one["cells"]:
        cv2.polylines(shown, [np.array(c, int)], True, (42, 120, 214), 2)
    part = shown[top:620, :wide].copy()
    for line in page.grids[0].lines:
        ends = [(x, round(line.at(x)) - top) for x in (20, wide - 20)]
        cv2.line(part, ends[0], ends[1], (235, 104, 52), 2)
    for t in one["tables"]:
        cv2.polylines(shown, [np.array(t, int)], True, (200, 30, 30), 5)
    figure, axes = plt.subplots(2, 1, figsize=(13, 10.6))
    names = ("Folio 7: three tables (red) and their cells (blue), by networks trained on Finnish "
             "records only", "Nearer: their rows (blue) follow the writing, the rules of ledger-v3 "
             "(orange) the printed lines")  # fmt: skip
    for ax, picture, name in zip(axes, (shown, part), names, strict=True):
        ax.imshow(picture)
        ax.set_title(name, loc="left", fontsize=10)
        ax.set_axis_off()
    figure.subplots_adjust(0.01, 0.03, 0.99, 0.97, hspace=0.06)
    credit(figure, "Folio 7, scaled down and cut out; lines are ours. Not checked by anyone.")
    save(figure, FIGURES / "ledger_zero_shot.jpg", 90)


def examples() -> None:
    """Every strip where the record and the reading by eye part, and others first by hash."""
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import FIGURES
    from htr_tables.experiments.ledger_figures import credit, save

    rows = {f"{r['page_id']}-r{r['row']:02d}": r
            for file in sorted((RUNS / "htrflow").glob("*.records.jsonl"))
            for r in map(json.loads, file.read_text("utf-8").splitlines())}  # fmt: skip
    eye = {k: v[0] for k, v in read(EYE)["cells"].items()}

    def parts(k: str) -> bool:
        a, b = (date_norm.understood(x, "year month day") for x in (rows[k]["raw_text"], eye[k]))
        return a != b

    order = [strips()[k] for k in drawn()]
    apart = [s for s in order if parts(s.id)]
    shown = [*[s for s in order if not parts(s.id)][: 12 - len(apart)], *apart]
    figure, axes = plt.subplots(3, 4, figsize=(13, 5.4))
    for ax, s in zip(axes.flat, shown, strict=True):
        r = rows[s.id]
        ax.imshow(s.picture)
        ax.set_axis_off()
        sure = "" if r["confidence"] is None else f" ({r['confidence']:.2f})"
        what = r["normalized_date"] or "no date"
        ax.set_title(f"record: {what}{sure}\nby eye: {eye[s.id] or 'blank'}", loc="left",
                     fontsize=9, color="#b3261e" if parts(s.id) else "#1d1d1b")  # fmt: skip
    figure.subplots_adjust(0.01, 0.05, 0.99, 0.9, hspace=0.55, wspace=0.08)
    credit(figure, "Cut out. Eight strips drawn by hash that agree, and in red all of 60 that do "
           "not. One reader by eye, no expert. Unverified.")  # fmt: skip
    save(figure, FIGURES / "ledger_records.jpg", 90)


if __name__ == "__main__":
    {
        "sheets": sheets,
        "cells": cells,
        "prepare": prepare,
        "results": results,
        "figures": figures,
        "examples": examples,
    }[sys.argv[1]]()
