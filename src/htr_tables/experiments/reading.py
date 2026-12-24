"""Reading of cells as jobs, here or on Modal alike. A job gets places, never annotated text.

Pages are named by their row in the list of images. Every answer is kept with the reader, the
recipe and the polygon, and `known` finds it again, so nothing is read twice.
"""

import json
import os
import subprocess
import time
from collections.abc import Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from functools import partial
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.cell_layout import without_rules
from htr_tables.crops import Recipe, cut, pad
from htr_tables.experiments import cloud_data, worker
from htr_tables.experiments.neural import IMAGES, listed
from htr_tables.files import read

RUNS = Path("runs/cloud")
FIT = {"stretch": 0.0, "half": 0.5, "pad": 1.0}  # white added, as a share of all that fits
TASK = {IMAGES: "read-cells"}  # other data is open and needs no machine in Europe
SHORT = 256  # numbers kept of an embedding
BATCH = {"lion": 64, "fin": 64, "ctc": 32, "tab": 64}
CLEAN = "no rules"  # a tone: printed vertical rules are painted over after cutting
Polygon = Sequence[float]  # eight coordinates in the image, clockwise from top left
Place = tuple[int, Polygon]  # page and polygon


def _pictures(
    images: str, recipe: Recipe, page: tuple[int, list[Polygon]], dataset: str = IMAGES
) -> list[Any]:
    row = listed(dataset, images)[page[0]]
    data = np.frombuffer(worker.data_file(dataset, images, row["path"]), np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"row {page[0]}: not a readable image")
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    clean = recipe.tone == CLEAN
    if clean:
        recipe = replace(recipe, tone="colour")
    made = [cut(image, np.array(p, float).reshape(4, 2), recipe) for p in page[1]]
    return [without_rules(m) if clean and m is not None else m for m in made]


def _gpu_memory() -> int | None:
    """Of the machine, in MiB, since only one program runs there."""
    query = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
    try:
        return int(subprocess.run(query, capture_output=True, text=True, check=True).stdout)
    except (OSError, subprocess.CalledProcessError):
        return None


def read_cells(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """`pages` is a list of [row of the image, polygons]. Answers come in the same order."""
    from htr_tables import readers

    begun, recipe = time.perf_counter(), Recipe(**args["recipe"])
    model = readers.load(args["reader"], args["variant"])
    loaded, reading, size = time.perf_counter() - begun, 0.0, args.get("batch")
    size = size or BATCH[args["reader"]]
    found: list[list[Any] | None] = []
    waiting: list[tuple[int, np.ndarray]] = []

    def read(least: int) -> None:
        nonlocal reading
        while len(waiting) >= max(least, 1):
            now, start = waiting[:size], time.perf_counter()
            del waiting[:size]
            for (k, _), r in zip(now, model.read([m for _, m in now]), strict=True):
                found[k] = [r.text, round(r.confidence, 5), round(r.least, 5)]
            reading += time.perf_counter() - start

    pages = [(int(k), list(p)) for k, p in args["pages"]]
    # Threads open and cut the next pages while the network reads.
    with ThreadPoolExecutor(int(os.environ.get("OMP_NUM_THREADS", "2"))) as pool:
        dataset = args.get("dataset", IMAGES)
        for made in pool.map(partial(_pictures, args["images"], recipe, dataset=dataset), pages):
            for m in made:
                if m is not None:
                    waiting.append((len(found), pad(m, model.aspect * FIT[recipe.fit])))
                found.append(None)  # stays so if no part of the cell lies in the image
            read(size)
    read(1)
    return {"cells": found, "load s": round(loaded, 2), "read s": round(reading, 2),
            "all s": round(time.perf_counter() - begun, 2), "GPU MiB": _gpu_memory()}  # fmt: skip


def embed_cells(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """What the picture encoder of a reader makes of each cell: the mean over the picture, turned
    into `SHORT` numbers by a fixed random projection, which keeps distances nearly as they are."""
    import base64

    from htr_tables import readers

    model, recipe = readers.load(args["reader"]), Recipe(**args["recipe"])
    assert isinstance(model, readers.TrOCR)
    torch, made, size = model.torch, [], 96
    pages = [(int(k), list(p)) for k, p in args["pages"]]
    with ThreadPoolExecutor(int(os.environ.get("OMP_NUM_THREADS", "2"))) as pool:
        dataset, waiting = args.get("dataset", IMAGES), []
        shown = pool.map(partial(_pictures, args["images"], recipe, dataset=dataset), pages)
        blank = np.full((60, 200, 3), 255, np.uint8)
        waiting = [blank if m is None else m for page in shown for m in page]
    with torch.inference_mode():
        for k in range(0, len(waiting), size):
            pixels = model.prepared(waiting[k : k + size]).to(model.device, model.model.dtype)
            states = model.model.encoder(pixels, interpolate_pos_encoding=True).last_hidden_state
            made.append(states.float().mean(1).cpu().numpy())
    whole = np.concatenate(made)
    turn = np.random.default_rng(0).normal(size=(whole.shape[1], SHORT)) / SHORT**0.5
    short = (whole @ turn).astype(np.float16)
    return {"shape": list(short.shape), "float16": base64.b64encode(short.tobytes()).decode()}


def read_speed(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """Loading, memory and speed of each reader for batches of several sizes, on real cells."""
    from htr_tables import readers

    recipe, report = Recipe(**args["recipe"]), {}
    pages = [(int(k), list(p)) for k, p in args["pages"]]
    start = time.perf_counter()
    made = [m for p in pages for m in _pictures(args["images"], recipe, p) if m is not None]
    each = round(1000 * (time.perf_counter() - start) / len(made), 2)
    report["cut"] = {"cells": len(made), "pages": len(pages), "ms per cell": each}
    for name, variant in args["readers"]:
        start = time.perf_counter()
        model = readers.load(name, variant)
        row: dict[str, Any] = {"load s": round(time.perf_counter() - start, 2)}
        model.read(made[:4])  # the first call is slow
        start = time.perf_counter()
        model.prepared(made)
        row["prepare ms per cell"] = round(1000 * (time.perf_counter() - start) / len(made), 2)
        for size in args["sizes"]:
            use = made[: min(len(made), 4 * size)]
            start, texts = time.perf_counter(), []
            for k in range(0, len(use), size):
                texts += [r.text for r in model.read(use[k : k + size])]
            row[f"cells per s, batch {size}"] = round(
                len(use) / (time.perf_counter() - start), 1)  # fmt: skip
            row[f"GPU MiB, batch {size}"] = _gpu_memory()
        row["texts"] = texts
        report[f"{name} {variant}".strip()] = row
        del model
        readers.load.cache_clear()
        if name != "ctc":
            import torch

            torch.cuda.empty_cache()
    return {**report, "gpu": worker.gpu_name()}


def read_drawn(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """Every reader on dates drawn by code: do the machine, the weights and the program work?"""
    from htr_tables import readers

    made = []
    for text in args["texts"]:
        picture = np.full((96, 420, 3), 245, np.uint8)
        cv2.putText(picture, text, (15, 65), cv2.FONT_HERSHEY_SCRIPT_COMPLEX, 1.8, (30, 30, 60), 3)
        made.append(picture)
    report: dict[str, Any] = {}
    for name, variant in args["readers"]:
        start = time.perf_counter()
        model = readers.load(name, variant)
        loaded = time.perf_counter()
        texts = [r.text for r in model.read([pad(m, model.aspect) for m in made])]
        report[f"{name} {variant}".strip()] = {"load s": round(loaded - start, 2), "texts": texts,
                        "read s": round(time.perf_counter() - loaded, 2)}  # fmt: skip
    return {**report, "GPU MiB": _gpu_memory()}


# --- on this computer ----------------------------------------------------------------------------


def name_of(reader: str, variant: str, recipe: Mapping[str, Any], place: Place) -> str:
    return json.dumps([reader, variant, dict(sorted(recipe.items())), place[0], list(place[1])])


def known(runs: Path = RUNS, dataset: str = IMAGES) -> dict[str, list[Any] | None]:
    """Every cell of a dataset that has been read, by reader, recipe and place."""
    found: dict[str, list[Any] | None] = {}
    for file in (f for start in ("read", "dates") for f in runs.glob(f"{start}-*/jobs/*.json")):
        row = read(file)
        args = row["job"]["args"]
        if row["job"]["task"] != TASK.get(dataset, "read-open-cells"):
            continue
        if args.get("dataset", IMAGES) != dataset:
            continue
        places = [(k, p) for k, polygons in args["pages"] for p in polygons]
        for place, answer in zip(places, row["value"]["cells"], strict=True):
            found[name_of(args["reader"], args["variant"], args["recipe"], place)] = answer
    return found


def split(places: Sequence[Place], most: int) -> Iterator[list[list[Any]]]:
    """Whole pages together until there are `most` cells."""
    pages: dict[int, list[Polygon]] = {}
    for k, p in places:
        pages.setdefault(k, []).append(p)
    part, n = [], 0
    for k in sorted(pages):
        part.append([k, pages[k]])
        n += len(pages[k])
        if n >= most:
            yield part
            part, n = [], 0
    if part:
        yield part


def jobs_for(
    reader: str, wanted: Sequence[tuple[str, Recipe, Sequence[Place]]], most: int = 1500,
    done: Mapping[str, Any] | None = None, dataset: str = IMAGES,
) -> tuple[worker.Job, ...]:  # fmt: skip
    """Jobs for (variant, recipe, places), without the cells that have been read before."""

    images = cloud_data.dataset_version(cloud_data.allowlist(dataset))
    seen, made = set(known(dataset=dataset) if done is None else done), []
    other = {} if dataset == IMAGES else {"dataset": dataset}
    for variant, recipe, places in wanted:
        fresh = []
        for place in places:
            name = name_of(reader, variant, asdict(recipe), place)
            if name not in seen:
                seen.add(name)
                fresh.append(place)
        made += [worker.Job(TASK.get(dataset, "read-open-cells"), {
                    **other, "images": images, "reader": reader, "variant": variant,
                    "recipe": asdict(recipe), "pages": part})
                 for part in split(fresh, most)]  # fmt: skip
    return tuple(made)
