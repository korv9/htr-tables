"""Sprint 1.5.17: weights between a published reader and the same reader trained on dates.

pins       places in the archive of the reserve volumes of DARE, from names and sizes alone
prepare    unpacks and lists the cells of those volumes, after checks of overlap
develop    chooses the share on cells and lines used before
confirm    the reserve volumes, read once
figures    docs/figures/blending*.png

`plan_of` gives the cloud runs, `tune-sweep-ARM` and `tune-confirm-ARM`.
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

SHARES, ARMS = (0.0, 0.25, 0.5, 0.75, 1.0), ("decoder", "whole")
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
    _, step, arm = name.split("-")
    if step == "sweep":  # share 1 was read by the training run, `decoder` at 0.5 in Sprint 1.5.12
        shares, reads = [0.25, 0.75] if arm == "decoder" else [0.25, 0.5, 0.75], old["reads"]
    else:
        shares, reads = list(SHARES[1:] if arm == "whole" else SHARES), _reserve_reads()
    blend = {"file": tuning_study.weights_of(arm), "shares": shares}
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


def _developed(arm: str, share: float, way: str) -> dict[str, list[Verdict]]:
    """Verdicts on cells used before, in the order of `tuning_results.groups`."""
    known = {0.0: "published", 1.0: arm} | ({0.5: "decoder, half"} if arm == "decoder" else {})
    if share in known:
        done = tuning_results.outcomes()
        return {part: done[part][f"{known[share]}, {way}"][1] for part in done}
    run, rows = _result(f"tune-sweep-{arm}"), study.targets()
    finnish = _table(run, reading.IMAGES, share, way == "guided")
    swedish = _table(run, CELLS, share, way == "guided")
    return {
        "finnish": [judge_finnish(rows[k].text, finnish[(rows[k].page, *rows[k].polygon)][0])
                    for k in tuning_study.held_back()],
        "swedish": [judge(date_study.cells()[k], swedish[(k,)][0])
                    for k in date_study.of("evaluation")]}  # fmt: skip


def _right(verdicts: list[Verdict]) -> np.ndarray:
    return np.array([bool(v.date) for v in verdicts])


def _text(arm: str) -> dict[float, dict[str, Any]]:
    """Errors in running text, and their rise with an interval over volumes and courts."""
    from htr_tables.experiments import forgetting

    shown = [i for i in forgetting.lines() if i.dataset != "ra-alvsborgs-losen"]
    files = {0.0: "published", 0.5: f"{arm}-half", 1.0: arm}
    counts = {}
    for s in SHARES:
        said = read(forgetting.RUNS / f"{files.get(s, f'{arm}-{s}')}.json")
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
    names, made = tuning_results.groups(), read(OUT) if OUT.exists() else {}
    for arm in ARMS:
        if not list(Path("runs/cloud").glob(f"tune-sweep-{arm}-*/jobs/*.json")):
            continue
        text = _text(arm)
        rows: dict[str, dict[str, Any]] = {}
        base = {way: _developed(arm, 0.0, way) for way in ("plain", "guided")}
        for s in SHARES:
            rows[str(s)] = {"text": text[s]}
            for way in ("plain", "guided"):
                for part, verdicts in _developed(arm, s, way).items():
                    right = _right(verdicts)
                    rows[str(s)][f"{part}, {way}"] = interval(right.astype(float), names[part])
                    rows[str(s)][f"{part}, {way}, minus published"] = pair(
                        right, _right(base[way][part]), names[part])  # fmt: skip
        made[arm] = {"development": rows, "chosen share": chosen(rows)}
        print(arm, made[arm]["chosen share"])
    write_whole(OUT, made)


# --- confirmation --------------------------------------------------------------------------------


def verdict(low: float) -> str:
    return "confirmed" if low > 0 else "harmless" if low > -2 else "failed"


@lru_cache(1)
def _confirmed() -> dict[tuple[str, float, str], list[Verdict]]:
    cells, made = reserve_cells(), {}
    for arm in ARMS:
        run = _result(f"tune-confirm-{arm}")
        for s in SHARES[1:] if arm == "whole" else SHARES:
            for way in ("plain", "guided"):
                table = _table(run, RESERVE, s, way == "guided")
                made[arm if s else "published", s, way] = [
                    judge(c, table[(k,)][0]) for k, c in enumerate(cells)]  # fmt: skip
    return made


def confirm() -> None:
    known, cells, said = read(OUT), reserve_cells(), _confirmed()
    names = [c.volume for c in cells]
    right = {k: _right(v) for k, v in said.items()}
    births, rows = np.array([c.kind == "birth" for c in cells]), {}
    for (arm, s, way), r in right.items():
        found = said[arm, s, way]
        rows[f"{arm} {s}, {way}"] = {
            "date": interval(r.astype(float), names),
            "births": float(r[births].mean()), "deaths": float(r[~births].mean()),
            "digit error rate": dates.rate([x.digit_edits for x in found],
                                           [x.digit_length for x in found]),
            "minus published": pair(r, right["published", 0.0, way], names)}  # fmt: skip
    base, half = right["published", 0.0, "guided"], right["decoder", 0.5, "guided"]
    best = {arm: known[arm]["chosen share"] for arm in ARMS}
    by = {}
    for v in sorted(set(names)):
        own = np.array(names) == v
        by[v] = [int(own.sum()), float(base[own].mean()), float(half[own].mean())]
    main = pair(half, base, names)
    known["confirmation"] = {
        "cells": len(cells), "volumes": len(by), "births": int(births.sum()), "rows": rows,
        "1, predefined: decoder 0.5 minus published": main, "verdict": verdict(main["points"][1]),
        "2, chosen share of decoder minus 0.5": pair(
            right["decoder" if best["decoder"] else "published", best["decoder"], "guided"],
            half, names),
        "3, chosen share of whole minus decoder 0.5": pair(
            right["whole" if best["whole"] else "published", best["whole"], "guided"],
            half, names),
        "guide: published guided minus free": pair(
            base, right["published", 0.0, "plain"], names),
        "by volume: cells, published, decoder 0.5": by}  # fmt: skip
    write_whole(OUT, known)
    print(json.dumps({k: v for k, v in known["confirmation"].items() if "by volume" not in k},
                     indent=1))  # fmt: skip


def figures() -> None:
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import BLUE, FIGURES
    from htr_tables.experiments.partition_report import finish, plain

    known, x = read(OUT), np.array(SHARES)
    seen = known["confirmation"]["rows"]
    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6), dpi=130, width_ratios=(1.4, 1.4, 1))
    for row, arm in zip(axes, ARMS, strict=True):
        rows = known[arm]["development"]
        new = [seen[f"{arm} {s}, guided" if s else "published 0.0, guided"]["date"]
               for s in SHARES]  # fmt: skip
        lines = (("Swedish dates", (("#1baf7a", "31 new volumes", new),
                                    (BLUE, "used before", [rows[str(s)]["swedish, guided"]
                                                           for s in SHARES]))),
                 ("Finnish dates", (("#eb6834", "used before", [rows[str(s)]["finnish, guided"]
                                                                for s in SHARES]),)))  # fmt: skip
        for ax, (title, some) in zip(row, lines, strict=False):
            for colour, label, values in some:
                v = 100 * np.array(values)
                ax.plot(x, v[:, 0], "o-", color=colour, lw=2, label=label)
                ax.fill_between(x, v[:, 1], v[:, 2], color=colour, alpha=0.12, lw=0)
            ax.set_ylim(50, 95)
            ax.set_title(f"{title}, % right ({arm})", loc="left", fontsize=10)
            ax.legend(frameon=False, fontsize=8, loc="lower left")
        row[2].plot(x, [rows[str(s)]["text"]["letter error rate"] for s in SHARES], "o-",
                    color="#52514e", lw=2)  # fmt: skip
        row[2].set_title("Running text: letters wrong, %", loc="left", fontsize=10)
        row[2].set_ylim(0, 40)
        for ax in row:
            ax.set_xticks(x, ["0", ".25", ".5", ".75", "1"], fontsize=9)
            plain(ax)
    for ax in axes[1]:
        ax.set_xlabel("share of the trained weights", fontsize=9)
    finish(fig, FIGURES / "blending.png")
    _examples()


def _examples() -> None:
    """Cells that the mean mends, breaks, and that no share reads. CC BY 4.0."""
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import FIGURES

    cells, run = reserve_cells(), _result("tune-confirm-decoder")
    tables = {s: _table(run, RESERVE, s, True) for s in (0.0, 0.5)}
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
