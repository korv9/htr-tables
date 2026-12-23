"""Jobs of M6: prepare pages once, then train and predict. Runs here or on Modal alike.

Pages are named by their row in the list of images, so that no file name is part of a plan.
Imports PyTorch only when a network is trained.
"""

import io
import os
from collections.abc import Mapping, Sequence
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

from htr_tables import jobs
from htr_tables.separators import TALL, VERSION, WIDE, line_rows, page_array

CHUNK = 40  # pages stored together
HELD, INNER = 3, 4  # outer fold of the pilot, and the fold that stops the training
NEEDS = frozenset({"finnish-images", "finnish-annotations"})
IMAGES, MARKS = "finnish-images", "finnish-annotations"
WHOLE = 1440  # training and development pages


@lru_cache
def listed(dataset: str, version: str) -> list[dict[str, str]]:
    """The approved list, here or as stored with the data on Modal."""
    if "HTR_DATA" in os.environ:
        root = Path(os.environ["HTR_DATA"])
        return jobs.read(root / "manifests" / dataset / f"{version}.json")["files"]
    from htr_tables import cloud

    return cloud.allowlist(dataset)


def _chunk(images: str, marks: str, first: int) -> list[dict[str, Any]]:
    import tempfile

    import cv2

    from htr_tables.page2013 import read_page
    from htr_tables.truth import ground_truth

    where = {PurePosixPath(r["path"]).stem: r["path"] for r in listed(MARKS, marks)}
    pages: list[dict[str, Any]] = []
    for row in listed(IMAGES, images)[first : first + CHUNK]:
        name = PurePosixPath(row["path"]).stem
        data = np.frombuffer(jobs.data_file(IMAGES, images, row["path"]), np.uint8)
        image = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"row {first + len(pages)}: not a readable image")
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "page.xml"
            file.write_bytes(jobs.data_file(MARKS, marks, where[name]))
            truth = ground_truth(name, read_page(file), (image.shape[1], image.shape[0]))
        pages.append({"image": page_array(image), "rows": line_rows(truth),
                      "size": (truth.width, truth.height)})  # fmt: skip
    return pages


def chunk(images: str, marks: str, first: int) -> list[dict[str, Any]]:
    key = jobs.digest("pages for M6", VERSION, WIDE, TALL, images, marks, first)
    return jobs.cached(key, lambda: _chunk(images, marks, first))


def prepare(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    pages = chunk(args["images"], args["marks"], args["first"])
    return {"pages": len(pages), "lines": sum(len(p["rows"]) for p in pages)}


def load(images: str, marks: str, which: Sequence[int]) -> list[dict[str, Any]]:
    """Pages in the order asked for."""
    found: dict[int, dict[str, Any]] = {}
    for first in sorted({k // CHUNK * CHUNK for k in which}):
        part = chunk(images, marks, first)
        found |= {k: part[k - first] for k in which if first <= k < first + CHUNK}
    return [found[k] for k in which]


def segment(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """Train one network and mark the lines of the pages in `predict`."""
    import time

    import torch

    from htr_tables.segmenter import M6Params, Pages, heats, train

    begun = time.perf_counter()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if args["gpu"] and device.type != "cuda":
        raise RuntimeError("no GPU on this machine")

    def pages(which: Sequence[int]) -> Pages:
        rows = load(args["images"], args["marks"], which)
        block = torch.from_numpy(np.stack([p["image"] for p in rows])).to(device)
        return Pages(block, [p["rows"] for p in rows], [p["size"] for p in rows])

    seen, check = pages(args["train"]), pages(args["check"])
    loaded = time.perf_counter() - begun
    params = M6Params(**args["params"])
    folder, key = Path(os.environ["HTR_EXPERIMENT"]), os.environ["HTR_JOB"]
    models = Path(os.environ.get("HTR_MODELS", "models"))
    course: list[dict[str, Any]] = []

    def note(row: dict[str, Any]) -> None:
        course.append(row)
        print(f"{params.encoder} {row}", flush=True)
        if "line F1" in row:
            jobs.write_whole(folder / "progress" / f"{key}.json", {"M6": params.encoder, **row})
            jobs.persist["checkpoint"]()

    keep = jobs.checkpoint()
    net, report = train(params, seen, check, seed, models, keep.save, keep.load(), note)
    files = folder / "files" / key
    if args["predict"]:
        del seen
        start = time.perf_counter()
        maps = [heats(net, pages(args["predict"][k : k + 128]))
                for k in range(0, len(args["predict"]), 128)]  # fmt: skip
        report["predict s"] = round(time.perf_counter() - start, 2)
        data = io.BytesIO()
        np.savez_compressed(data, heats=np.concatenate(maps), pages=np.array(args["predict"]))
        jobs.write_bytes_whole(files / "heats.npz", data.getvalue())
        data = io.BytesIO()
        torch.save(net.state_dict(), data)
        jobs.write_bytes_whole(files / "best.pt", data.getvalue())
    return {**report, "torch": torch.__version__, "load s": round(loaded, 1), "key": key}


def plan_of(name: str, gpu: bool) -> tuple[jobs.Job, ...]:
    """Jobs of the experiments of Sprints 1.5.2 and 1.5.3. Reads the lists on this computer."""
    from htr_tables import cloud
    from htr_tables.benchmark import read_manifest

    rows = cloud.allowlist(IMAGES)
    base = {"images": cloud.dataset_version(rows),
            "marks": cloud.dataset_version(cloud.allowlist(MARKS))}  # fmt: skip
    if name == "prepare":
        return tuple(jobs.Job(name, {**base, "first": k}) for k in range(0, len(rows), CHUNK))
    known = {r.page_id: r for r in read_manifest()}
    records = [known[PurePosixPath(r["path"]).stem] for r in rows]
    fold = [r.fold if r.split == "train" else None for r in records]
    if name == "folds":  # the M6b of the pilot on the four folds that it left out
        made = []
        for this in (4, 0, 1, 2):
            stop = (this + 1) % 5  # as in the pilot, where fold 4 stopped the network of fold 3
            seen = [k for k, f in enumerate(fold) if f is not None and f not in (this, stop)]
            stopped, outer = ([k for k, f in enumerate(fold) if f == n] for n in (stop, this))
            made.append(jobs.Job("segment", {
                **base, "gpu": gpu, "train": seen, "check": stopped[::2],
                "predict": stopped + outer,
                "params": {"epochs": 20, "most_seconds": 1200.0, "encoder": "resnet18"},
            }))  # fmt: skip
        return tuple(made)
    train = [k for k, f in enumerate(fold) if f is not None and f not in (HELD, INNER)]
    inner, held = ([k for k, f in enumerate(fold) if f == n] for n in (INNER, HELD))
    dev = [k for k, r in enumerate(records) if r.split == "dev"]
    common: dict[str, Any] = {}
    if name == "overfit":  # can the networks learn eight pages by heart?
        few = train[:: len(train) // 8][:8]
        parts: tuple[list[int], ...] = (few, few, [])
        common = {"epochs": 100, "every": 20, "patience": 99, "batch": 4, "augment": False,
                  "most_seconds": 240.0}  # fmt: skip
    elif name == "speed":  # the work of the pilot on a few pages; the second epoch is the measure
        parts = (train[:: len(train) // 160][:160], inner[::10], [])
        common = {"epochs": 3, "every": 3}
    elif name == "pilot":
        parts = (train, inner[::2], inner + held + dev)
        common = {"epochs": 20, "most_seconds": 900.0}
    elif name == "mild":  # weaker augmentation: M6b as in the pilot, M6a as in `targets`
        parts = (train, inner[::2], inner)
        common = {"augment": "mild", "most_seconds": 1200.0}
    elif name == "targets":  # shorter, and judged on the inner fold only
        parts = (train, inner[::2], inner)
        common = {"epochs": 8, "most_seconds": 420.0}
    elif name == "try":  # on this computer: does everything fit together?
        parts = (train[:4], inner[:2], held[:2])
        common = {"epochs": 2, "every": 1, "batch": 2, "width": 4}
    else:
        raise ValueError(f"unknown experiment: {name}")
    kinds: tuple[dict[str, Any], ...] = ({"encoder": "scratch"}, {"encoder": "resnet18"})
    if name == "mild":
        kinds = ({"encoder": "resnet18", "epochs": 20}, {"epochs": 8})
    if name == "targets":
        kinds = ({}, {"target": "binary"}, {"augment": False})
    return tuple(
        jobs.Job("segment", {**base, "gpu": gpu, "train": parts[0], "check": parts[1],
                             "predict": parts[2], "params": {**common, **kind}})
        for kind in kinds
    )  # fmt: skip
