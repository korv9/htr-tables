"""Sprint 1.5.17: weights between a published reader and the same reader trained on dates.

pins       places in the archive of the reserve volumes of DARE, from names and sizes alone
prepare    unpacks and lists the cells of those volumes, after checks of overlap
develop    chooses the share on cells and lines used before
confirm    the reserve volumes, read once
figures    docs/figures/blending*.png

`plan_of` gives the two cloud runs, `tune-sweep` and `tune-confirm`.
"""

import bisect
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from dataclasses import asdict
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables import acquire, date_norm, dates
from htr_tables.experiments import (
    cloud_data,
    date_layout,
    date_study,
    reading,
    tuning_results,
    tuning_study,
    worker,
)
from htr_tables.experiments import reading_study as study
from htr_tables.experiments.date_layout import pair
from htr_tables.experiments.date_results import Verdict, interval, judge, judge_finnish
from htr_tables.experiments.date_study import CELLS, LABELS, Cell
from htr_tables.files import read, write_bytes_whole, write_whole
from htr_tables.outside import dare, dare_labels, pieces

SHARES = (0.0, 0.25, 0.5, 0.75, 1.0)
RESERVE, KEY, PIECE = "dare-reserve", "dare-reserve", 250_000
OUT = Path("benchmark/blending-v1.json")
FOLDERS = {"birth": "TypeA_birth-dates-1", "death": "TypeA_death-dates-1"}


def _volumes(role: str) -> set[str]:
    return {v for v, r in read(date_study.VOLUMES).items() if r == role}


def pins() -> None:
    """The archive is sorted by name, so a file's place follows from places known already."""
    known = json.loads(acquire.PINS.read_text("utf-8"))
    names: dict[str, list[str]] = defaultdict(list)
    for kind, page in sorted(dare_labels(LABELS)):
        names[kind].append(page)
    marks: dict[str, list[tuple[int, int]]] = defaultdict(list)
    for key in ("dare-swedish", "dare-spread"):
        for name, file in known[key]["files"].items():
            data = (Path("data") / key / name).read_bytes()
            for inside, _ in pieces(data):
                kind, page = inside.split("/")[-2:]
                at = file["span"][0] + data.find(inside.encode())
                marks[kind].append((bisect.bisect_left(names[kind], page), at))
    files = {}
    for volume in sorted(_volumes("reserve")):
        for short, kind in FOLDERS.items():
            rows = [k for k, p in enumerate(names[kind]) if p.startswith(volume)]
            for n, share in enumerate((1 / 3, 2 / 3)):
                where = np.array(sorted(marks[kind]), float)
                at = int(np.interp(rows[int(share * len(rows))], where[:, 0], where[:, 1]))
                files[f"{volume}-{short}-{n}.zippart"] = {
                    "of": "DARE.zip", "span": [at, at + PIECE], "bytes": PIECE}  # fmt: skip
    entry = known["dare-spread"] | {
        "title": "DARE, four pieces of each of 31 volumes kept unread: first person of a page",
        "use": "One confirmation of a reader of Swedish dates, by volume",
        "files": files}  # fmt: skip
    known[KEY] = entry
    folder = Path("data") / KEY
    acquire.fetch(KEY, entry, folder)
    for name, file in files.items():
        file["sha256"] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    text = json.dumps(known, indent=1, ensure_ascii=False) + "\n"
    acquire.PINS.write_text(text, "utf-8", newline="\n")
    print(len(files), "pieces")


def prepare() -> None:
    """Lists the cells. Stops at any overlap with cells or volumes that a model has read."""
    reserve = _volumes("reserve")
    old = {row["sha256"] for row in cloud_data.allowlist(CELLS)}
    seen = {row["path"].split("/")[1].split("_")[0] for row in cloud_data.allowlist(CELLS)}
    if seen & reserve:
        raise ValueError("a reserve volume has been read")
    rows, strays = {}, 0
    for item in dare(Path("data") / KEY, LABELS):
        if item.source not in reserve:
            strays += 1  # a piece may reach into the next volume
            continue
        if not any(c.isdigit() for c in item.text):
            continue
        sha = hashlib.sha256(item.picture).hexdigest()
        if sha in old:
            raise ValueError(f"{item.id} is a picture that has been read")
        write_bytes_whole(cloud_data.SOURCE[RESERVE] / item.id, item.picture)
        rows[item.id] = (len(item.picture), sha)
    with cloud_data.ALLOWED[RESERVE].open("w", encoding="utf-8", newline="") as out:
        table = csv.writer(out, lineterminator="\n")
        table.writerow(("path", "bytes", "sha256"))
        table.writerows((n, *rows[n]) for n in sorted(rows))
    count = Counter(n.split("/")[1].split("_")[0] for n in rows)
    print(len(rows), "cells of", len(count), "volumes, from", min(count.values()), "to",
          max(count.values()), "| of other volumes, left out:", strays,
          "| the same picture twice:", len(rows) - len({s for _, s in rows.values()}))  # fmt: skip


@lru_cache(1)
def reserve_cells() -> tuple[Cell, ...]:
    known, made = dare_labels(LABELS), []
    for row in cloud_data.allowlist(RESERVE):
        kind, page = row["path"].split("/")
        made.append(Cell(row["path"], page.split("_")[0], "birth" if "birth" in kind else "death",
                         known[kind, page][0], "reserve"))  # fmt: skip
    return tuple(made)


def _reserve_reads() -> list[dict[str, Any]]:
    """The cut and the guide of Sprint 1.5.10.2, for cells with a list of their own."""
    images = cloud_data.dataset_version(cloud_data.allowlist(RESERVE))
    asked: dict[str, list[Any]] = defaultdict(list)
    for k, c in enumerate(reserve_cells()):
        shown = date_study.opened(cloud_data.SOURCE[RESERVE] / c.id)
        high, wide = shown.shape[:2]
        box = date_layout.corners(0, round(date_study.TOP * high), wide, high)
        for how in ("", "form"):
            asked[date_layout.variant(c.layout, how)].append([k, [list(box)]])
    return [{"dataset": RESERVE, "images": images, "variant": v,
             "recipe": asdict(date_layout.BOX), "pages": p} for v, p in asked.items()]  # fmt: skip


def plan_of(name: str) -> tuple[worker.Job, ...]:
    """The plan of the half-way run, with other shares or other cells."""
    old = tuning_study.plan_of("tune-half")[0].args
    if name == "tune-sweep":  # the other shares were read in Sprints 1.5.11 and 1.5.12
        shares, reads = [0.25, 0.75], old["reads"]
    else:
        shares, reads = list(SHARES), _reserve_reads()
    blend = {"file": old["blend"]["file"], "shares": shares}
    return (worker.Job("tune", {**old, "arm": name, "blend": blend, "reads": reads}),)


# --- choosing the share --------------------------------------------------------------------------


def _result(name: str) -> dict[str, Any]:
    found = sorted(Path("runs/cloud").glob(f"{name}-modal-gpu-*/jobs/*.json"),
                   key=lambda f: f.stat().st_mtime)  # fmt: skip
    if not found:
        raise SystemExit(f"{name} has no result here")
    result: dict[str, Any] = read(found[-1])
    return result


def _table(run: dict[str, Any], dataset: str, share: float, guided: bool) -> dict[Any, list[Any]]:
    found = {}
    for one in run["value"]["reads"]:
        if (one["dataset"], one["share"]) == (dataset, share) and (
            one["variant"].startswith("guided") == guided):  # fmt: skip
            places = [(k, tuple(p)) for k, polygons in one["pages"] for p in polygons]
            for (k, p), a in zip(places, one["cells"], strict=True):
                found[(k, *p) if dataset == reading.IMAGES else (k,)] = a or ["", 0.0, 0.0]
    return found


def _developed(share: float, way: str) -> dict[str, list[Verdict]]:
    """Verdicts on cells used before, in the order of `tuning_results.groups`."""
    arm = {0.0: "published", 0.5: "decoder, half", 1.0: "decoder"}.get(share)
    if arm:
        done = tuning_results.outcomes()
        return {part: done[part][f"{arm}, {way}"][1] for part in done}
    run, rows = _result("tune-sweep"), study.targets()
    finnish = _table(run, reading.IMAGES, share, way == "guided")
    swedish = _table(run, CELLS, share, way == "guided")
    return {
        "finnish": [judge_finnish(rows[k].text, finnish[(rows[k].page, *rows[k].polygon)][0])
                    for k in tuning_study.held_back()],
        "swedish": [judge(date_study.cells()[k], swedish[(k,)][0])
                    for k in date_study.of("evaluation")]}  # fmt: skip


def _right(verdicts: list[Verdict]) -> np.ndarray:
    return np.array([bool(v.date) for v in verdicts])


def _text() -> dict[float, dict[str, Any]]:
    """Errors in running text, and their rise with an interval over volumes and courts."""
    from htr_tables.experiments import forgetting

    shown = [i for i in forgetting.lines() if i.dataset != "ra-alvsborgs-losen"]
    files = {0.0: "published", 0.5: "decoder-half", 1.0: "decoder"}
    counts = {}
    for s in SHARES:
        said = read(forgetting.RUNS / f"{files.get(s, f'decoder-{s}')}.json")
        counts[s] = np.array([forgetting._counts(i.text, said[i.id][0]) for i in shown])
    groups = np.array([f"{i.dataset} {i.source}" for i in shown])
    names = sorted(set(groups))
    drawn = np.random.default_rng(0).integers(0, len(names), (10_000, len(names)))
    sums = {s: np.stack([c[groups == g].sum(0) for g in names]) for s, c in counts.items()}
    made = {}
    for s, c in sums.items():
        now, before = c[drawn].sum(1), sums[0.0][drawn].sum(1)
        gap = 100 * (now[:, 0] / now[:, 1] - before[:, 0] / before[:, 1])
        cer, wer = 100 * c[:, 0].sum() / c[:, 1].sum(), 100 * c[:, 2].sum() / c[:, 3].sum()
        base = 100 * sums[0.0][:, 0].sum() / sums[0.0][:, 1].sum()
        made[s] = {"letter error rate": cer, "word error rate": wer,
                   "rise": [cer - base, *map(float, np.quantile(gap, [0.025, 0.975]))]}  # fmt: skip
    return made


def chosen(rows: dict[str, dict[str, Any]]) -> float:
    """The rule of step 1."""
    fit = {float(s): (r["swedish, guided"][0] + r["finnish, guided"][0]) * 50
           for s, r in rows.items() if r["text"]["rise"][0] < 1}  # fmt: skip
    return min(s for s, v in fit.items() if v >= max(fit.values()) - 0.2)


def develop() -> None:
    names, text = tuning_results.groups(), _text()
    rows: dict[str, dict[str, Any]] = {}
    base = {way: _developed(0.0, way) for way in ("plain", "guided")}
    for s in SHARES:
        rows[str(s)] = {"text": text[s]}
        for way in ("plain", "guided"):
            for part, verdicts in _developed(s, way).items():
                right = _right(verdicts)
                rows[str(s)][f"{part}, {way}"] = interval(right.astype(float), names[part])
                rows[str(s)][f"{part}, {way}, minus published"] = pair(
                    right, _right(base[way][part]), names[part])  # fmt: skip
    write_whole(OUT, {"development": rows, "chosen share": chosen(rows)})
    print(json.dumps(read(OUT), indent=1))


# --- confirmation --------------------------------------------------------------------------------


def verdict(low: float) -> str:
    return "confirmed" if low > 0 else "harmless" if low > -2 else "failed"


def confirm() -> None:
    known, run, cells = read(OUT), _result("tune-confirm"), reserve_cells()
    names = [c.volume for c in cells]
    said = {(s, way): [judge(c, table[(k,)][0]) for k, c in enumerate(cells)]
            for s in SHARES for way in ("plain", "guided")
            for table in [_table(run, RESERVE, s, way == "guided")]}  # fmt: skip
    right = {k: _right(v) for k, v in said.items()}
    births, rows = np.array([c.kind == "birth" for c in cells]), {}
    for (s, way), r in right.items():
        rows[f"{s}, {way}"] = {
            "date": interval(r.astype(float), names),
            "births": float(r[births].mean()), "deaths": float(r[~births].mean()),
            "digit error rate": dates.rate([v.digit_edits for v in said[s, way]],
                                           [v.digit_length for v in said[s, way]]),
            "minus published": pair(r, right[0.0, way], names)}  # fmt: skip
    main, best = pair(right[0.5, "guided"], right[0.0, "guided"], names), known["chosen share"]
    by = {}
    for v in sorted(set(names)):
        own = np.array(names) == v
        by[v] = [int(own.sum()), *(float(right[s, "guided"][own].mean()) for s in (0.0, 0.5))]
    known["confirmation"] = {
        "cells": len(cells), "volumes": len(by), "births": int(births.sum()), "rows": rows,
        "predefined, 0.5 minus 0": main, "verdict": verdict(main["points"][1]),
        "chosen minus 0.5": pair(right[best, "guided"], right[0.5, "guided"], names),
        "guide, 0 guided minus 0 free": pair(right[0.0, "guided"], right[0.0, "plain"], names),
        "by volume: cells, 0, 0.5": by, "weights sha256": run["value"]["weights"]}  # fmt: skip
    write_whole(OUT, known)
    print(json.dumps({k: v for k, v in known["confirmation"].items() if "volume:" not in k},
                     indent=1))  # fmt: skip


def figures() -> None:
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY
    from htr_tables.experiments.partition_report import finish, plain

    known, x = read(OUT), np.array(SHARES)
    rows, seen = known["development"], known["confirmation"]
    lines = {"Swedish, new volumes": ("#1baf7a", [seen["rows"][f"{s}, guided"]["date"]
                                                  for s in SHARES]),
             "Swedish, used before": (BLUE, [rows[str(s)]["swedish, guided"] for s in SHARES]),
             "Finnish, used before": ("#eb6834", [rows[str(s)]["finnish, guided"]
                                                  for s in SHARES])}  # fmt: skip
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.5, 3.9), dpi=130, width_ratios=(1.5, 1))
    for label, (colour, v) in lines.items():
        v = 100 * np.array(v)
        a.plot(x, v[:, 0], "o-", color=colour, lw=2, label=label)
        a.fill_between(x, v[:, 1], v[:, 2], color=colour, alpha=0.12, lw=0)
    a.set_title("Whole dates right, %, guided", loc="left", fontsize=10)
    a.legend(frameon=False, fontsize=8, loc="lower center")
    b.plot(x, [rows[str(s)]["text"]["letter error rate"] for s in SHARES], "o-", color=GREY, lw=2)
    b.set_title("Running text: letters wrong, %", loc="left", fontsize=10)
    b.set_ylim(0)
    for ax in (a, b):
        ax.set_xticks(x, ["0\npublished", ".25", ".5", ".75", "1\ntrained"], fontsize=9)
        plain(ax)
    finish(fig, FIGURES / "blending.png")
    _examples()


def _examples() -> None:
    """Cells that the mean mends, breaks, and that no share reads. CC BY 4.0."""
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import FIGURES

    cells, run = reserve_cells(), _result("tune-confirm")
    tables = {s: _table(run, RESERVE, s, True) for s in (0.0, 0.5, 1.0)}
    ok = {s: _right([judge(c, t[(k,)][0]) for k, c in enumerate(cells)])
          for s, t in tables.items()}  # fmt: skip
    kinds = {"mended by the mean": ok[0.5] & ~ok[0.0], "broken by the mean": ~ok[0.5] & ok[0.0],
             "right at both": ok[0.5] & ok[0.0], "wrong at both": ~ok[0.5] & ~ok[0.0]}  # fmt: skip
    fig, axes = plt.subplots(4, 4, figsize=(11, 8.4), dpi=120)
    for row, (title, which) in zip(axes, kinds.items(), strict=True):
        some = sorted(np.flatnonzero(which), key=lambda k: date_study.order(cells[k].id))[:4]
        for ax in row:
            ax.axis("off")
        for ax, k in zip(row, some, strict=False):
            ax.imshow(date_study.opened(cloud_data.SOURCE[RESERVE] / cells[k].id))
            truth = date_norm.written(cells[k].truth, cells[k].layout)[0]
            ax.set_title(f"{title}\nlabel {truth}\n0: {tables[0.0][(k,)][0]}   "
                         f".5: {tables[0.5][(k,)][0]}", fontsize=8, loc="left")  # fmt: skip
    fig.tight_layout()
    fig.savefig(FIGURES / "blending_examples.png")
    data = cv2.imread(str(FIGURES / "blending_examples.png"))
    assert data is not None
    print("examples", data.shape)


if __name__ == "__main__":
    {"pins": pins, "prepare": prepare, "develop": develop, "confirm": confirm,
     "figures": figures}[sys.argv[1]]()  # fmt: skip
