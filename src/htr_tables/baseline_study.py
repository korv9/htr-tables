"""Tune, run and score M0 and M0+ under protocol v1. Output goes to the ignored folder `runs/`.

grid      scores every listed configuration on all training pages
predict   out-of-fold predictions with parameters chosen on the other folds, from images only
isolate   repeats 20 predictions while annotation files cannot be opened
develop   parameters from all five folds, development split, meant to be run once per method
resolution  scores of M0+ on every sixth page after shrinking the original
timing    one process, one thread: seconds and memory per page
"""

import argparse
import contextlib
import ctypes
import json
import pickle
import statistics
import sys
import time
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.baselines import (
    ADAPTIVE,
    RIDGE,
    Diagnosis,
    M0Params,
    M0PlusParams,
    m0,
    m0_plus,
    predict,
)
from htr_tables.benchmark import read_manifest, truths
from htr_tables.contracts import GroundTruth, Prediction, Table, read_predictions, to_dict
from htr_tables.dataset import ROOT
from htr_tables.metrics import PageScore, score_page
from htr_tables.rulings import ImageParams, find_masks, read_grey, score_lines, shrink, summarise
from htr_tables.splits import FOLDS, PageRecord

RUNS = Path("runs/1.2")
WORKERS = 3
WIDTHS = (3000, 2000, 1200, 800, 600)  # of the shrunk original, in pixels
Params = M0Params | M0PlusParams


def m0_configurations() -> dict[str, M0Params]:
    """All 18 combinations of contrast, kernel and peak. The first listed wins ties."""
    return {
        f"contrast {c}, kernel 1/{k}, peak {p}": M0Params(ImageParams(c, k), p)
        for c in (10, 6, 14)
        for k in (25, 40)
        for p in (0.5, 0.3, 0.7)
    }


def m0_plus_configurations() -> dict[str, M0PlusParams]:
    """The design, one change at a time, and a few combinations. At most 50 (protocol 5.3).

    The one-at-a-time rows are also the ablations.
    """
    base = M0PlusParams()
    single: dict[str, dict[str, Any]] = {
        "design": {},
        "image: adaptive threshold": {"image": ADAPTIVE},
        "image: background flattened": {"image": replace(RIDGE, flatten=True)},
        "image: contrast 6": {"image": replace(RIDGE, contrast=6)},
        "image: contrast 14": {"image": replace(RIDGE, contrast=14)},
        "image: kernel 1/15": {"image": replace(RIDGE, kernel=15)},
        "image: kernel 1/40": {"image": replace(RIDGE, kernel=40)},
        "no slant": {"tilted": False},
        "no guided search": {"guided": False},
        "no refit": {"refit": False},
        "no joining of broken rulings": {"broken": False},
        "no twin suppression": {"twin": 0.0},
        "no margin rule": {"empty": 0.0},
        "no paper-edge rule": {"beyond": 9.0},
        "no closing of open columns": {"open_ink": 9.0},
        "no relative support": {"relative": 0.0},
        "always two tables if possible": {"repeat": 0.0},
        "crossings required 0.2": {"contact": 0.2},
        "crossings required 0.5": {"contact": 0.5},
        "support 0.3": {"support": 0.3},
        "support 0.5": {"support": 0.5},
        "relative 0.7": {"relative": 0.7},
        "relative 0.8": {"relative": 0.8},
        "slant 0.015": {"slant": 0.015},
        "gap 7": {"gap": 7},
        "gap 14": {"gap": 14},
        "twin 0.9": {"twin": 0.9},
        "margin 0.2": {"empty": 0.2},
        "margin 0.45": {"empty": 0.45},
        "beyond 0.3": {"beyond": 0.3},
        "open column 0.15": {"open_ink": 0.15},
        "open column 0.6": {"open_ink": 0.6},
        "agreement 0.2": {"repeat": 0.2},
        "agreement 0.45": {"repeat": 0.45},
        "agreement 0.55": {"repeat": 0.55},
        "fold 0": {"fold": 0.0},
        "fold 0.1": {"fold": 0.1},
    }
    combined: dict[str, dict[str, Any]] = {
        "contrast 6, support 0.5": {"image": replace(RIDGE, contrast=6), "support": 0.5},
        "contrast 6, relative 0.7": {"image": replace(RIDGE, contrast=6), "relative": 0.7},
        "contrast 6, kernel 1/15": {"image": replace(RIDGE, contrast=6, kernel=15)},
        "contrast 14, kernel 1/40": {"image": replace(RIDGE, contrast=14, kernel=40)},
        "agreement 0.45, open column 0.6": {"repeat": 0.45, "open_ink": 0.6},
        "agreement 0.45, fold 0": {"repeat": 0.45, "fold": 0.0},
        "agreement 0.45, contrast 6": {"repeat": 0.45, "image": replace(RIDGE, contrast=6)},
        "gap 14, twin 0.9": {"gap": 14, "twin": 0.9},
        "gap 7, twin 0.9": {"gap": 7, "twin": 0.9},
        "support 0.5, relative 0.7": {"support": 0.5, "relative": 0.7},
        "kernel 1/15, support 0.3": {"image": replace(RIDGE, kernel=15), "support": 0.3},
    }
    return {name: replace(base, **change) for name, change in (single | combined).items()}


def configurations(method: str) -> dict[str, Params]:
    found: dict[str, Params] = {}
    found.update(m0_configurations() if method == "M0" else m0_plus_configurations())
    if len(found) > 50:
        raise ValueError("protocol v1 allows 50 configurations")
    return found


def quiet_worker() -> None:
    """One thread each and, on Windows, below normal priority, so other work goes first."""
    cv2.setNumThreads(1)
    if sys.platform == "win32":
        kernel = ctypes.windll.kernel32
        kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)


def in_parallel(work: Callable[[Any], Any], jobs: Sequence[Any]) -> list[Any]:
    with ProcessPoolExecutor(WORKERS, initializer=quiet_worker) as pool:
        return list(pool.map(work, jobs, chunksize=4))


def image_files(root: Path = ROOT) -> dict[str, Path]:
    return {p.stem: p for p in (root / "images").rglob("*.jpg")}


def _grid_page(job: tuple[Path, GroundTruth]) -> dict[str, list[PageScore]]:
    path, truth = job
    image = read_grey(path)
    size, image = (image.shape[1], image.shape[0]), shrink(image)
    result: dict[str, list[PageScore]] = {}

    def score(method: str, tables: Iterable[Table]) -> PageScore:
        guess = Prediction(truth.page_id, truth.width, truth.height, method, "R", tuple(tables))
        return score_page(truth, guess)

    masks = {p: find_masks(image, size, p) for p in {c.image for c in m0_configurations().values()}}
    result["M0"] = [score("M0", m0(masks[c.image], c)) for c in m0_configurations().values()]
    plus = m0_plus_configurations().values()
    evidence = {p: summarise(find_masks(image, size, p)) for p in {c.image for c in plus}}
    lines = {p: score_lines(e) for p, e in evidence.items()}
    result["M0+"] = [score("M0+", m0_plus(evidence[c.image], c, lines[c.image])[0]) for c in plus]
    return result


def grid(records: Sequence[PageRecord], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    listed = {m: {n: asdict(c) for n, c in configurations(m).items()} for m in ("M0", "M0+")}
    (out / "configurations.json").write_text(json.dumps(listed, indent=1), encoding="utf-8")
    images = image_files()
    pages = truths(ROOT, records)
    rows = in_parallel(_grid_page, [(images[t.page_id], t) for t in pages])
    scores = {m: [[row[m][i] for row in rows] for i in range(len(listed[m]))] for m in listed}
    with (out / "grid.pkl").open("wb") as file:  # own data, read back by this module only
        pickle.dump(scores, file)


def load_grid(out: Path) -> dict[str, list[list[PageScore]]]:
    with (out / "grid.pkl").open("rb") as file:
        return pickle.load(file)


def criterion(values: np.ndarray, printed: np.ndarray) -> float:
    """Average of the printed mean and the hand-drawn mean (protocol 5.2)."""
    return float(values[printed].mean() + values[~printed].mean()) / 2


def choose(
    scores: Sequence[Sequence[PageScore]], records: Sequence[PageRecord], held_out: int | None
) -> int:
    """Best configuration on the pages outside the held-out fold; ties go to the first listed.

    Nothing is fitted to pages, so leaving out one of the four other folds at a time gives every
    page the same prediction, and the four parts can be averaged as one set.
    """
    use = np.array([r.fold != held_out for r in records])
    printed = np.array([r.material == "printed" for r in records])[use]
    means = [criterion(np.array([s.f1() for s in row])[use], printed) for row in scores]
    return int(np.argmax(means))


def _predict_page(job: tuple[Path, str, Params]) -> tuple[Prediction, Diagnosis]:
    return predict(*job)


def write_run(results: Iterable[tuple[Prediction, Diagnosis]], out: Path, name: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    results = list(results)
    predictions = [json.dumps(to_dict(p)) for p, _ in results]
    diagnoses = [json.dumps({"page_id": p.page_id, **asdict(d)}) for p, d in results]
    (out / f"{name}.jsonl").write_text("\n".join(predictions) + "\n", encoding="utf-8")
    (out / f"{name}.diagnosis.jsonl").write_text("\n".join(diagnoses) + "\n", encoding="utf-8")


def chosen(method: str, records: Sequence[PageRecord], out: Path) -> dict[int | None, str]:
    """Name of the configuration per held-out fold; None stands for all five folds."""
    scores, names = load_grid(out)[method], list(configurations(method))
    folds: list[int | None] = [*range(FOLDS), None]
    return {fold: names[choose(scores, records, fold)] for fold in folds}


def predict_out_of_fold(records: Sequence[PageRecord], out: Path) -> None:
    images = image_files()
    selection = {m: chosen(m, records, out) for m in ("M0", "M0+")}
    for method, names in selection.items():
        params = configurations(method)
        jobs = [(images[r.page_id], r.page_id, params[names[r.fold]]) for r in records]
        write_run(in_parallel(_predict_page, jobs), out, f"{method}-oof")
    text = {m: {str(k): v for k, v in names.items()} for m, names in selection.items()}
    (out / "selection.json").write_text(json.dumps(text, indent=1), encoding="utf-8")


def develop(records: Sequence[PageRecord], out: Path) -> None:
    images = image_files()
    train = [r for r in records if r.split == "train"]
    dev = [r for r in records if r.split == "dev"]
    for method in ("M0", "M0+"):
        target = out / f"{method}-dev.jsonl"
        if target.exists():
            raise SystemExit(f"{target}: the development split is scored once per frozen method")
        params = configurations(method)[chosen(method, train, out)[None]]
        jobs = [(images[r.page_id], r.page_id, params) for r in dev]
        write_run(in_parallel(_predict_page, jobs), out, f"{method}-dev")


def close_annotations(also: Sequence[str] = ()) -> list[str]:
    """From now on, opening anything in the data folder but images is an error in this process.

    `also` names further files. Returns the list that later attempts are added to.
    """
    data = str(ROOT.absolute()).lower()
    allowed = str((ROOT / "images").absolute()).lower()
    blocked: list[str] = []

    def guard(event: str, arguments: tuple[Any, ...]) -> None:
        if event == "open" and isinstance(arguments[0], str | bytes | Path):
            name = arguments[0].decode() if isinstance(arguments[0], bytes) else str(arguments[0])
            full = str(Path(name).absolute()).lower()
            closed = Path(name).name in ("pages.csv", *also)
            if closed or (full.startswith(data) and not full.startswith(allowed)):
                blocked.append(name)
                raise PermissionError(f"closed during the isolation check: {name}")

    sys.addaudithook(guard)
    with contextlib.suppress(PermissionError, StopIteration):
        next((ROOT / "annotations").rglob("*.xml")).read_bytes()
    if not blocked:
        raise SystemExit("the guard does not work: an annotation could be opened")
    blocked.clear()
    return blocked


def isolate(records: Sequence[PageRecord], out: Path, pages: int = 20) -> None:
    """Repeat predictions while opening anything in the data folder but images is an error."""
    images, sample = image_files(), records[:: max(1, len(records) // pages)][:pages]
    selection = json.loads((out / "selection.json").read_text(encoding="utf-8"))
    stored = {m: read_predictions(out / f"{m}-oof.jsonl")[0] for m in ("M0", "M0+")}
    close_annotations()
    for method, predictions in stored.items():
        by_page = {p.page_id: p for p in predictions}
        params = configurations(method)
        for r in sample:
            again, _ = predict(images[r.page_id], "unnamed", params[selection[method][str(r.fold)]])
            if again.tables != by_page[r.page_id].tables:
                raise SystemExit(f"{method} {r.page_id}: prediction differs without annotations")
    print(f"identical predictions on {len(sample)} pages; attempts to open annotations: 0")


def timing(records: Sequence[PageRecord], out: Path, pages: int = 120) -> None:
    quiet_worker()
    images, sample = image_files(), records[:: max(1, len(records) // pages)][:pages]
    selection = json.loads((out / "selection.json").read_text(encoding="utf-8"))
    report: dict[str, Any] = {"pages": len(sample)}
    for method in ("M0", "M0+"):
        params = configurations(method)[selection[method]["None"]]
        seconds, reading, sizes = [], [], []
        for r in sample:
            start = time.perf_counter()
            image = read_grey(images[r.page_id])
            reading.append(time.perf_counter() - start)
            sizes.append(image.size / 1e6)
            prediction, _ = predict(images[r.page_id], r.page_id, params)
            seconds.append(prediction.seconds or 0.0)
        report[method] = {
            "median s": round(statistics.median(seconds), 4),
            "p95 s": round(float(np.percentile(seconds, 95)), 4),
            "median s, reading the JPEG": round(statistics.median(reading), 4),
            "rank correlation with megapixels": round(
                float(np.corrcoef(_ranks(sizes), _ranks(seconds))[0, 1]), 3
            ),
        }
    report["peak memory MB, whole process"] = round(peak_memory() / 1e6)
    (out / "timing.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


def _resolution_page(job: tuple[Path, GroundTruth, M0PlusParams]) -> list[tuple[float, bool]]:
    path, truth, params = job
    image, result = read_grey(path), []
    for width in WIDTHS:
        small = shrink(image, width) if width < image.shape[1] else image
        size = (truth.width, truth.height)
        tables, _ = m0_plus(summarise(find_masks(shrink(small), size, params.image)), params)
        guess = Prediction(truth.page_id, *size, "M0+", "R", tuple(tables))
        score = score_page(truth, guess)
        result.append((score.f1(), score.structure_right))
    return result


def resolution(records: Sequence[PageRecord], out: Path) -> None:
    images, sample = image_files(), records[::6]
    selection = json.loads((out / "selection.json").read_text(encoding="utf-8"))
    params = configurations("M0+")[selection["M0+"]["None"]]
    pages = truths(ROOT, sample)
    rows = in_parallel(_resolution_page, [(images[t.page_id], t, params) for t in pages])
    report: dict[str, Any] = {}
    for material in ("printed", "hand-drawn"):
        use = [row for row, r in zip(rows, sample, strict=True) if r.material == material]
        means = np.array(use, float).mean(0).round(3).tolist()
        report[material] = {"pages": len(use)} | {
            str(w): {"boundary F1 @2%": a, "structure right": b}
            for w, (a, b) in zip(WIDTHS, means, strict=True)
        }
    (out / "resolution.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


def _ranks(values: Sequence[float]) -> np.ndarray:
    return np.argsort(np.argsort(values, kind="stable"), kind="stable")


def peak_memory() -> int:
    """Largest working set of this process so far, in bytes."""
    if sys.platform != "win32":
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024

    class Counters(ctypes.Structure):
        _fields_ = (
            ("cb", ctypes.c_ulong),
            ("faults", ctypes.c_ulong),
            *((name, ctypes.c_size_t) for name in ("peak", "now", "a", "b", "c", "d", "e", "f")),
        )

    counters = Counters()
    process = ctypes.c_void_p(-1)  # this process
    size = ctypes.sizeof(counters)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(process, ctypes.byref(counters), size):
        raise OSError("cannot read the memory counters")
    return int(counters.peak)


COMMANDS = {
    "grid": grid,
    "predict": predict_out_of_fold,
    "isolate": isolate,
    "develop": develop,
    "resolution": resolution,
    "timing": timing,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=list(COMMANDS))
    parser.add_argument("--out", type=Path, default=RUNS)
    args = parser.parse_args()
    records = read_manifest()
    train = [r for r in records if r.split == "train"]
    start = time.perf_counter()
    COMMANDS[args.command](records if args.command == "develop" else train, args.out)
    print(f"{args.command}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
