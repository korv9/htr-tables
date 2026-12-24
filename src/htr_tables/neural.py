"""Jobs of M6 and R4: prepare once, then train and predict. Runs here or on Modal alike.

Pages are named by their row in the list of images, so that no file name is part of a plan.
Imports PyTorch only when a network is trained.
"""

import hashlib
import io
import os
import time
from collections.abc import Iterator, Mapping, Sequence
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

from htr_tables import jobs
from htr_tables.contracts import GroundTruth
from htr_tables.row_maps import ROWS_VERSION, frame_of, quick_f1, row_targets, table_array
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


def _opened(images: str, marks: str, first: int) -> Iterator[tuple[int, np.ndarray, GroundTruth]]:
    """Grey images of one chunk with their annotation."""
    import tempfile

    import cv2

    from htr_tables.page2013 import read_page
    from htr_tables.truth import ground_truth

    where = {PurePosixPath(r["path"]).stem: r["path"] for r in listed(MARKS, marks)}
    for k, row in enumerate(listed(IMAGES, images)[first : first + CHUNK], first):
        name = PurePosixPath(row["path"]).stem
        data = np.frombuffer(jobs.data_file(IMAGES, images, row["path"]), np.uint8)
        image = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError(f"row {k}: not a readable image")
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "page.xml"
            file.write_bytes(jobs.data_file(MARKS, marks, where[name]))
            yield k, image, ground_truth(name, read_page(file), (image.shape[1], image.shape[0]))


def _chunk(images: str, marks: str, first: int) -> list[dict[str, Any]]:
    return [{"image": page_array(image), "rows": line_rows(truth),
             "size": (truth.width, truth.height)}
            for _, image, truth in _opened(images, marks, first)]  # fmt: skip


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


# --- tables, for rows ----------------------------------------------------------------------------


def _tables(images: str, marks: str, first: int, outlines: Mapping[str, Any]) -> list[dict]:
    """Annotated tables of a chunk with targets, and tables at outlines that a method predicted."""
    made = []
    for k, image, truth in _opened(images, marks, first):
        for t, table in enumerate(truth.tables):
            made.append({"page": k, "table": t, "kind": "true",
                         "image": table_array(image, table.outline),
                         "rows": row_targets(table, frame_of(table.outline))})  # fmt: skip
        for t, q in enumerate(outlines.get(str(k), ())):
            a, b, c, d = ((float(x), float(y)) for x, y in q)
            made.append({"page": k, "table": t, "kind": "found",
                         "image": table_array(image, (a, b, c, d)),
                         "rows": np.zeros((0, 5), np.float32)})  # fmt: skip
    return made


def tables(images: str, marks: str, part: Mapping[str, Any]) -> list[dict[str, Any]]:
    key = jobs.digest("tables for R4", ROWS_VERSION, WIDE, TALL, images, marks, dict(part))
    return jobs.cached(key, lambda: _tables(images, marks, part["first"], part["outlines"]))


def prepare_tables(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    made = tables(args["images"], args["marks"], args["part"])
    return {"tables": len(made), "lines": sum(len(p["rows"]) for p in made)}


# --- training ------------------------------------------------------------------------------------


def _start(args: Mapping[str, Any]) -> tuple[Any, Any, dict[str, Any]]:
    """Device, parameters, and what `train` needs to report and to go on after a crash."""
    import torch

    from htr_tables.segmenter import M6Params

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if args["gpu"] and device.type != "cuda":
        raise RuntimeError("no GPU on this machine")
    params = M6Params(**args["params"])

    def note(row: dict[str, Any]) -> None:
        print(f"{params.encoder} {row}", flush=True)
        if "line F1" in row:
            where = Path(os.environ["HTR_EXPERIMENT"]) / "progress"
            jobs.write_whole(where / f"{os.environ['HTR_JOB']}.json", {"M6": params.encoder, **row})
            jobs.persist["checkpoint"]()

    keep = jobs.checkpoint()
    return device, params, {"folder": Path(os.environ.get("HTR_MODELS", "models")),
                            "save": keep.save, "kept": keep.load(), "note": note}  # fmt: skip


def _keep(net: Any, maps: np.ndarray, **names: Any) -> None:  # noqa: ANN401
    import torch

    files = Path(os.environ["HTR_EXPERIMENT"]) / "files" / os.environ["HTR_JOB"]
    data = io.BytesIO()
    np.savez_compressed(data, heats=maps, **names)
    jobs.write_bytes_whole(files / "heats.npz", data.getvalue())
    data = io.BytesIO()
    torch.save(net.state_dict(), data)
    jobs.write_bytes_whole(files / "best.pt", data.getvalue())


def segment(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """Train one network and mark the lines of the pages in `predict`."""
    import torch

    from htr_tables.segmenter import Pages, heats, train

    begun = time.perf_counter()
    device, params, rest = _start(args)

    def pages(which: Sequence[int]) -> Pages:
        rows = load(args["images"], args["marks"], which)
        block = torch.from_numpy(np.stack([p["image"] for p in rows])).to(device)
        return Pages(block, [p["rows"] for p in rows], [p["size"] for p in rows])

    seen, check = pages(args["train"]), pages(args["check"])
    loaded = time.perf_counter() - begun
    net, report = train(params, seen, check, seed, **rest)
    if args["predict"]:
        del seen
        start = time.perf_counter()
        maps = [heats(net, pages(args["predict"][k : k + 128]))
                for k in range(0, len(args["predict"]), 128)]  # fmt: skip
        report["predict s"] = round(time.perf_counter() - start, 2)
        _keep(net, np.concatenate(maps), pages=np.array(args["predict"]))
    return {**report, "torch": torch.__version__, "load s": round(loaded, 1),
            "key": os.environ["HTR_JOB"]}  # fmt: skip


def segment_rows(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """R4: the same training on single tables. `train` and `check` are pages; their annotated
    tables are used. Maps are kept for every table of the pages in `predict`."""
    import torch

    from htr_tables.segmenter import Pages, heats, train

    begun = time.perf_counter()
    device, params, rest = _start(args)
    wanted = {k: set(args[k]) for k in ("train", "check", "predict")}
    sets: dict[str, list[dict[str, Any]]] = {k: [] for k in wanted}
    for part in args["parts"]:
        for t in tables(args["images"], args["marks"], part):
            for name in ("train", "check"):
                if t["page"] in wanted[name] and t["kind"] == "true" and len(t["rows"]):
                    sets[name].append(t)
            if t["page"] in wanted["predict"]:
                sets["predict"].append(t)

    def block(rows: Sequence[dict[str, Any]]) -> Pages:
        images = torch.from_numpy(np.stack([p["image"] for p in rows])).to(device)
        return Pages(images, [p["rows"] for p in rows], [(WIDE, TALL)] * len(rows))

    def judge(net: Any, pages: Pages) -> tuple[float, float]:  # noqa: ANN401
        return quick_f1(heats(net, pages), pages.rows), 0.0

    begin = None
    if args.get("begin"):  # weights of a column network, checked by hash
        where = args["begin"]
        data = (Path(os.environ["HTR_EXPERIMENT"]).parent / where["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != where["sha256"]:
            raise ValueError("not the column network that was named")
        begin = torch.load(io.BytesIO(data), map_location="cpu", weights_only=True)
    seen, check = block(sets["train"]), block(sets["check"])
    counts = {k: len(v) for k, v in sets.items()}
    sets["train"], sets["check"] = [], []
    loaded = time.perf_counter() - begun
    net, report = train(params, seen, check, seed, judge=judge, begin=begin, **rest)
    if sets["predict"]:
        del seen
        start, todo = time.perf_counter(), sets["predict"]
        maps = [heats(net, block(todo[k : k + 128])) for k in range(0, len(todo), 128)]
        report["predict s"] = round(time.perf_counter() - start, 2)
        _keep(net, np.concatenate(maps), kinds=np.array([t["kind"] for t in todo]),
              places=np.array([(t["page"], t["table"]) for t in todo]))  # fmt: skip
    return {**report, "tables": counts, "torch": torch.__version__, "load s": round(loaded, 1),
            "key": os.environ["HTR_JOB"]}  # fmt: skip


COLUMNS = "pilot-modal-gpu-48a737e8"  # M6b of outer fold 3; saw folds 0 to 2, stopped on fold 4


def rows_plan(name: str, gpu: bool) -> tuple[jobs.Job, ...]:
    """Jobs of Sprint 1.5.6: outer fold 3, inner fold 4. Outlines come from `row_study outlines`."""
    from htr_tables import cloud
    from htr_tables.benchmark import read_manifest

    rows = cloud.allowlist(IMAGES)
    base = {"images": cloud.dataset_version(rows),
            "marks": cloud.dataset_version(cloud.allowlist(MARKS))}  # fmt: skip
    outlines = jobs.read(Path("runs/1.5.6/outlines.json"))
    known = {r.page_id: r for r in read_manifest()}
    records = [known[PurePosixPath(r["path"]).stem] for r in rows]
    fold = {k: r.fold for k, r in enumerate(records) if r.split == "train"}
    parts = [{"first": first, "outlines": {str(k): outlines[str(k)]
              for k in range(first, first + CHUNK) if str(k) in outlines}}
             for first in sorted({k // CHUNK * CHUNK for k in fold})]  # fmt: skip
    if name == "rows-prepare":
        return tuple(jobs.Job("prepare-tables", {**base, "part": p}) for p in parts)
    train = [k for k, f in fold.items() if f not in (HELD, INNER)]
    inner, held = ([k for k, f in fold.items() if f == n] for n in (INNER, HELD))
    file = next((cloud.HERE / COLUMNS / "files").glob("0f774726eac26363/best.pt"))
    begin = {"file": f"{COLUMNS}/files/0f774726eac26363/best.pt",
             "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}  # fmt: skip
    common: dict[str, Any] = {"encoder": "resnet18", "augment": "rows"}
    sets: dict[str, list[int]] = {"train": train, "check": inner[::2], "predict": inner + held}
    starts: tuple[Any, ...] = (None, begin)
    if name == "rows-overfit":  # can it learn a few tables by heart?
        few = train[:: len(train) // 5][:5]
        sets = {"train": few, "check": few, "predict": []}
        common |= {"augment": False, "epochs": 200, "every": 40, "patience": 99, "batch": 4,
                   "most_seconds": 200.0}  # fmt: skip
        starts = (None,)
    elif name == "rows-pilot":
        common |= {"epochs": 10, "most_seconds": 800.0}
    else:
        raise ValueError(f"unknown experiment: {name}")
    use = {k // CHUNK * CHUNK for v in sets.values() for k in v}
    return tuple(jobs.Job("segment-rows", {
        **base, "gpu": gpu, "parts": [p for p in parts if p["first"] in use], **sets,
        "begin": start, "params": common}) for start in starts)  # fmt: skip


def plan_of(name: str, gpu: bool) -> tuple[jobs.Job, ...]:
    """Jobs of the experiments of Sprints 1.5.2 and 1.5.3. Reads the lists on this computer."""
    if name.startswith("rows-"):
        return rows_plan(name, gpu)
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
