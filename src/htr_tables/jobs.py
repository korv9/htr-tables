"""Experiments as lists of small jobs that any machine can run. Knows nothing about Modal.

An experiment is a folder: `plan.json` says what to run, `jobs/<key>.json` holds one result each,
`failures/<key>.json` the last error. Every job writes only its own files, so many machines may
write at once, and an interrupted experiment goes on by running the jobs that have no result.
"""

import hashlib
import json
import os
import pickle
import platform
import shutil
import subprocess
import sys
import time
import traceback
import uuid
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.baseline_study import peak_memory, quiet_worker

PACKAGES = ("numpy", "opencv-python-headless", "pillow", "scikit-learn", "scipy", "matplotlib")


def digest(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def file_hash(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def code_hash() -> str:
    """All modules of the package, whatever the line endings of the checkout."""
    files = sorted(Path(__file__).parent.glob("*.py"))
    return digest([(f.name, f.read_text(encoding="utf-8")) for f in files])


def write_whole(path: Path, data: object) -> None:
    """A reader sees the old file or the new one, never half of it."""
    write_bytes_whole(path, json.dumps(data, indent=1).encode())


def write_bytes_whole(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.{uuid.uuid4().hex}.part")
    part.write_bytes(data)
    part.replace(path)


def read(path: Path) -> Any:  # noqa: ANN401
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Job:
    task: str
    args: Mapping[str, Any]
    seed: int = 0

    @property
    def key(self) -> str:
        return digest(self.task, dict(self.args), self.seed)


# --- what survives a machine ----------------------------------------------------------------------

# On Modal, `modal_app` puts the commit of a volume here. On this computer, writing is enough.
persist: dict[str, Callable[[], None]] = {"checkpoint": lambda: None, "cache": lambda: None}


class Checkpoint:
    """State of one long job. A job that is run again finds what the lost machine had saved.

    The state is bytes, so a task may use any format. Each file begins with the hash of the rest,
    and the one before is kept, so a file that was cut off is noticed and passed over.
    """

    def __init__(self, folder: Path) -> None:
        self.last, self.previous = folder / "last.bin", folder / "previous.bin"

    def save(self, state: bytes) -> None:
        if self.last.exists():
            self.last.replace(self.previous)
        write_bytes_whole(self.last, hashlib.sha256(state).digest() + state)
        persist["checkpoint"]()

    def load(self) -> bytes | None:
        for path in (self.last, self.previous):
            data = path.read_bytes() if path.exists() else b""
            if data and hashlib.sha256(data[32:]).digest() == data[:32]:
                return data[32:]
        return None


def checkpoint() -> Checkpoint:
    """Of the job that is running."""
    return Checkpoint(Path(os.environ["HTR_EXPERIMENT"]) / "checkpoints" / os.environ["HTR_JOB"])


def cached(key: str, make: Callable[[], Any]) -> Any:  # noqa: ANN401
    """Result of `make`, kept under a name from `feature_key` or `digest` if a cache is set up."""
    if "HTR_CACHE" not in os.environ:
        return make()
    path = Path(os.environ["HTR_CACHE"]) / f"{key}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())  # own data, from a private folder or volume
    made = make()
    write_bytes_whole(path, pickle.dumps(made))
    persist["cache"]()
    return made


# --- tasks ---------------------------------------------------------------------------------------

FORM = ((260, 380, 500, 940, 1080, 1320, 1520), (1700, 1800, 2260, 2460, 2600, 2780, 2960))
STUDIES = {  # the research code as it is; `develop` and `isolate` stay local on purpose
    "baseline_study": ("grid", "predict"),
    "retrieval_study": ("layouts", "grid", "predict", "controls"),
    "consensus_study": ("neighbours", "grid", "predict"),
    "routing_study": ("inputs", "rows", "select", "quality", "ablate"),
}


def drawn_opening(rng: np.random.Generator, form: Sequence[Sequence[float]]) -> tuple:
    """An invented, ruled opening about as large as a photograph, and its tables."""
    import cv2

    from htr_tables.contracts import Boundary, Table

    height, width = 2300, 3200
    image = np.clip(rng.normal(215, 3, (height, width)), 0, 255).astype(np.uint8)
    top, bottom, shift = 320, 2050, float(rng.uniform(-40, 40))
    tables = []
    for part in form:
        lines = [round(x + shift + float(rng.uniform(-3, 3))) for x in part]
        for x in lines:
            cv2.line(image, (x, top), (x, bottom), 90, 5)
        for y in np.linspace(top, bottom, 28).round().astype(int):
            cv2.line(image, (lines[0], int(y)), (lines[-1], int(y)), 90, 3)
        ends = tuple(Boundary((float(x), float(top)), (float(x), float(bottom))) for x in lines)
        a, b = ends[0], ends[-1]
        tables.append(Table((a.top, b.top, b.bottom, a.bottom), ends[1:-1]))
    return image, tuple(tables)


def _look(image: np.ndarray, name: str) -> tuple:
    from htr_tables.baselines import M0PlusParams, m0_plus
    from htr_tables.layouts import read_layout
    from htr_tables.rulings import find_masks, shrink, summarise

    params, size = M0PlusParams(), (image.shape[1], image.shape[0])
    tables, seen = m0_plus(summarise(find_masks(shrink(image), size, params.image)), params)
    return tables, read_layout(name, size, seen)


@lru_cache(1)
def _drawn_index(references: int) -> Any:  # noqa: ANN401
    from htr_tables.joint_retrieval import Index, M1Params

    key = digest("drawn references", references, code_hash())
    return Index(cached(key, lambda: _drawn_references(references)), M1Params())


def _drawn_references(references: int) -> list:
    from htr_tables.layouts import as_reference

    found = []
    for k in range(references):
        rng = np.random.default_rng([1, k])
        form = [[x + (k % 8) * 9 * (i % 3) for i, x in enumerate(part)] for part in FORM]
        image, tables = drawn_opening(rng, form)
        found.append(as_reference(_look(image, f"reference {k}")[1], tables))
    return found


def synthetic_pages(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """M0+, M1 search and M2-5 on drawn pages. Shows speed and equality, not quality."""
    from htr_tables.consensus import M2Params, agree
    from htr_tables.joint_retrieval import retrieve

    index = _drawn_index(int(args["references"]))
    n = len(index.references)
    who, answers = [(str(k), str(k)) for k in range(n)], []
    for page in range(args["start"], args["start"] + args["pages"]):
        image, _ = drawn_opening(np.random.default_rng([2, seed, page]), FORM)
        plain, query = _look(image, "query")
        near = retrieve(index, query, np.ones(n, bool))
        voted, _ = agree(index, query, near.matches, who, M2Params())
        answers.append(
            {
                name: [[[b.top[0], b.bottom[0]] for b in t.boundaries] for t in tables]
                for name, tables in (("M0+", plain), ("M2-5", voted))
            }
        )
    return {"answers": answers}


def synthetic_rows(rows: int, seed: int) -> Any:  # noqa: ANN401
    """Invented inputs of M3 with the shape of the real ones."""
    from htr_tables.routing import FEATURES
    from htr_tables.routing_study import Rows, allowed_folds
    from htr_tables.splits import FOLDS

    rng = np.random.default_rng(seed)
    x = rng.random((rows, len(FEATURES)))
    fold = np.arange(rows) % FOLDS
    better = np.clip(0.8 + 0.4 * (x[:, :3].mean(1) - 0.5) + rng.normal(0, 0.1, rows), 0, 1)
    f1 = np.column_stack([np.clip(rng.normal(0.8, 0.1, rows), 0, 1), better])
    met = tuple(allowed_folds(int(f), 0) for f in fold)
    return Rows(0, "synthetic", x, f1, (f1 > 0.9).astype(float), fold, rng.random(rows) < 0.7,
                np.array([f"group {i % 340}" for i in range(rows)]), met)  # fmt: skip


def synthetic_router(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """One setting of M3 on one outer fold: nested choice and prediction, on invented inputs."""
    from dataclasses import replace

    from htr_tables.routing_study import fit_outside, inner_choices

    table = synthetic_rows(int(args["rows"]), seed)
    table = replace(table, held=args["held"])
    test = table.fold == table.held
    inner = inner_choices(table, args["name"])
    return {
        "inner": inner[~test].tolist(),
        "outer": fit_outside(table, args["name"]).gain(table.x[test]).tolist(),
    }


def router(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """The same on the measured inputs of Sprint 1.5. They describe restricted images."""
    from htr_tables.routing_study import fit_outside, inner_choices, load_rows

    folder = Path(os.environ.get("HTR_WORKSPACE", ".")) / "runs" / "1.5"
    table = load_rows(args["held"], folder)
    inner = inner_choices(table, args["name"])[table.fold != args["held"]]
    outer: list[float] = []
    if args["held"] is not None:
        test = table.fold == args["held"]
        outer = fit_outside(table, args["name"]).gain(table.x[test]).tolist()
    return {"inner": inner.tolist(), "outer": outer}


def study(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """One command of a study module, in the workspace, exactly as it is run by hand."""
    module, command = args["module"], args["command"]
    if command not in STUDIES.get(module, ()):
        raise ValueError(f"{module} {command} is not a job")
    where = Path(os.environ.get("HTR_WORKSPACE", ".")).absolute()
    result = subprocess.run(
        [sys.executable, "-m", f"htr_tables.{module}", command],
        cwd=where, capture_output=True, text=True, check=False,
    )  # fmt: skip
    if result.returncode:
        raise RuntimeError(result.stderr[-2000:])
    return {"log": result.stdout[-2000:]}


def hardware_check(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """Does the machine have what was asked for?"""
    if not args.get("gpu"):
        return {"numbers": np.random.default_rng(seed).random(3).tolist()}
    query = ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]
    return {"gpu": subprocess.run(query, capture_output=True, text=True, check=True).stdout.strip()}


def data_file(dataset: str, version: str, path: str) -> bytes:
    """A listed file, here or on Modal, after its hash has been checked against the list."""
    if "HTR_DATA" not in os.environ:
        from htr_tables import cloud

        row = next(r for r in cloud.allowlist(dataset) if r["path"] == path)
        data = (cloud.SOURCE[dataset] / path).read_bytes()
    else:
        root = Path(os.environ["HTR_DATA"])
        rows = read(root / "manifests" / dataset / f"{version}.json")["files"]
        row = next(r for r in rows if r["path"] == path)
        data = (root / "objects" / row["sha256"]).read_bytes()
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise ValueError(f"{row['sha256'][:12]}: the file is not the one on the list")
    return data


def image_lines(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """M0+ on real images. The answer holds column positions, which are restricted too."""
    import cv2

    from htr_tables.baselines import M0PlusParams, m0_plus
    from htr_tables.rulings import find_masks, shrink, summarise

    found, params = [], M0PlusParams()
    for path in args["files"]:
        data = data_file(args["dataset"], args["version"], path)
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError("not a readable image")
        masks = find_masks(shrink(image), (image.shape[1], image.shape[0]), params.image)
        tables, _ = m0_plus(summarise(masks), params)
        found.append([[x for b in t.boundaries for x in (*b.top, *b.bottom)] for t in tables])
    return {"lines": found}


def synthetic_training(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """Fits a line by small random steps, with checkpoints, as a network would be trained.

    With `die_at`, the process ends there without warning unless it began from a checkpoint.
    """
    rng, kept = np.random.default_rng(seed), checkpoint().load()
    weights, begin = np.zeros(8), 0
    if kept:
        state = json.loads(kept)
        weights, begin = np.array(state["weights"]), state["step"]
        rng.bit_generator.state = state["random"]
    goal = np.arange(8.0)
    for step in range(begin, args["steps"]):
        if step == args["die_at"] and not kept:
            os._exit(3)
        x = rng.normal(size=(16, 8))
        weights -= 0.05 * x.T @ (x @ (weights - goal)) / len(x)
        if (step + 1) % args["every"] == 0:
            now = {"weights": weights.tolist(), "step": step + 1, "random": rng.bit_generator.state}
            checkpoint().save(json.dumps(now).encode())
    device = hardware_check({"gpu": True}, seed)["gpu"] if args["gpu"] else "CPU"
    return {"weights": weights.tolist(), "began at step": begin, "device": device}


def faulty(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """Fails the first time in the way that is asked for, then works. Tests recovery."""
    mark = Path(os.environ["HTR_EXPERIMENT"]) / "marks" / args["mode"]
    if mark.exists() or args["mode"] == "none":
        return {"numbers": np.random.default_rng(seed).random(3).tolist()}
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.touch()
    if os.name == "posix":  # a Modal volume keeps what was written before `sync`
        subprocess.run(["sync", str(mark.parent)], check=True)
    if args["mode"] == "error":
        raise OSError("planned error")
    if args["mode"] == "exit":
        os._exit(3)
    time.sleep(float(args["seconds"]))  # longer than the timeout of the plan
    return {"numbers": []}


def prepare(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    from htr_tables import neural

    return neural.prepare(args, seed)


def segment(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    from htr_tables import neural

    return neural.segment(args, seed)


def prepare_tables(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    from htr_tables import neural

    return neural.prepare_tables(args, seed)


def segment_rows(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    from htr_tables import neural

    return neural.segment_rows(args, seed)


def read_cells(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    from htr_tables import reading

    return reading.read_cells(args, seed)


def read_speed(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    from htr_tables import reading

    return reading.read_speed(args, seed)


@dataclass(frozen=True)
class Task:
    run: Callable[[Mapping[str, Any], int], dict[str, Any]]
    needs: frozenset[str]  # data that must be on the machine; decides where a job may run


TASKS = {
    "synthetic-pages": Task(synthetic_pages, frozenset()),
    "synthetic-router": Task(synthetic_router, frozenset()),
    "hardware": Task(hardware_check, frozenset()),
    "faulty": Task(faulty, frozenset()),
    "synthetic-training": Task(synthetic_training, frozenset()),
    "image-lines": Task(image_lines, frozenset({"finnish-images"})),
    "prepare": Task(prepare, frozenset({"finnish-annotations", "finnish-images"})),
    "segment": Task(segment, frozenset({"finnish-annotations", "finnish-images"})),
    "prepare-tables": Task(prepare_tables, frozenset({"finnish-annotations", "finnish-images"})),
    "segment-rows": Task(segment_rows, frozenset({"finnish-annotations", "finnish-images"})),
    "read-cells": Task(read_cells, frozenset({"finnish-images"})),
    "read-speed": Task(read_speed, frozenset({"finnish-images"})),
    "router": Task(router, frozenset({"finnish-features"})),
    "study": Task(study, frozenset({"finnish-annotations", "finnish-images"})),
}


# --- running -------------------------------------------------------------------------------------


def machine() -> dict[str, Any]:
    return {
        "system": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "logical processors": os.cpu_count(),
        "python": platform.python_version(),
        "packages": {p: version(p) for p in PACKAGES},
    }


def run_job(folder: Path, job: Job, backend: str, place: Mapping[str, Any] | None = None) -> bool:
    """Run and store one job. False if a result was there already."""
    target = folder / "jobs" / f"{job.key}.json"
    if target.exists():
        return False
    # The seed also covers code that draws from the global generator. No task should.
    np.random.seed(job.seed)
    os.environ["HTR_EXPERIMENT"], os.environ["HTR_JOB"] = str(folder), job.key
    began, clock, used = time.time(), time.perf_counter(), time.process_time()
    try:
        value = TASKS[job.task].run(job.args, job.seed)
    except Exception:
        error = {"job": asdict(job), "at": time.time(), "error": traceback.format_exc()[-4000:]}
        write_whole(folder / "failures" / target.name, error)
        raise
    record = {
        "job": asdict(job),
        "value": value,
        "began": began,
        "seconds": time.perf_counter() - clock,
        "processor seconds": time.process_time() - used,
        "peak memory MB": round(peak_memory() / 1e6),
        "process": f"{platform.node()}:{os.getpid()}",
        "backend": backend,
        "code": code_hash(),
        "machine": {**machine(), **(place or {})},
    }
    write_whole(target, record)
    shutil.rmtree(folder / "checkpoints" / job.key, ignore_errors=True)
    return True


@dataclass(frozen=True)
class Plan:
    """What to run and the most it may use. Stages run in order, jobs of a stage side by side."""

    name: str
    backend: str
    stages: tuple[tuple[Job, ...], ...]
    workers: int = 2
    cores: float = 1.0
    memory: int = 1024  # MiB, a hard limit in the cloud
    gpu: str | None = None
    timeout: int = 300  # seconds per batch
    batch: int = 1  # jobs that a cloud machine takes at a time
    deadline: int = 600  # seconds from start; no job begins later
    attempts: int = 2

    @property
    def jobs(self) -> list[Job]:
        return [j for stage in self.stages for j in stage]

    @property
    def id(self) -> str:
        return f"{self.name}-{self.backend}-{digest([j.key for j in self.jobs], code_hash())[:8]}"

    @property
    def needs(self) -> set[str]:
        return set().union(*(TASKS[j.task].needs for j in self.jobs))


def save_plan(folder: Path, plan: Plan, provenance: Mapping[str, Any]) -> None:
    """The first provenance is kept, so that a resumed run cannot rewrite its history."""
    path = folder / "plan.json"
    kept = read(path)["provenance"] if path.exists() else dict(provenance)
    write_whole(path, {"id": plan.id, "plan": asdict(plan), "provenance": kept})


def load_plan(folder: Path, to_run: bool = True) -> Plan:
    """Only the code that made a plan may run it. Anyone may read it."""
    data = read(folder / "plan.json")
    fields = data["plan"]
    stages = tuple(tuple(Job(**j) for j in stage) for stage in fields.pop("stages"))
    plan = Plan(stages=stages, **fields)
    if to_run and plan.id != data["id"]:
        raise ValueError(f"{data['id']} was planned with other code; start a new experiment")
    return plan


def missing(folder: Path, jobs: Collection[Job]) -> list[Job]:
    return [j for j in jobs if not (folder / "jobs" / f"{j.key}.json").exists()]


def progress(folder: Path) -> dict[str, Any]:
    jobs = load_plan(folder, to_run=False).jobs
    done = len(jobs) - len(missing(folder, jobs))
    state = read(folder / "state.json") if (folder / "state.json").exists() else {}
    failed = [f.stem for f in (folder / "failures").glob("*.json")]
    open_failures = [k for k in failed if not (folder / "jobs" / f"{k}.json").exists()]
    return {**state, "done": done, "of": len(jobs), "failed and not repaired": open_failures}


Submit = Callable[[list[Job]], Iterator[object]]  # yields how many jobs ended, or an error


def control(folder: Path, submit: Submit, sync: Callable[[], None] = lambda: None) -> str:
    """Run what is missing. Safe to call again after any interruption."""
    plan, start = load_plan(folder), time.time()

    def note(state: str) -> str:
        write_whole(folder / "state.json", {"state": state, "started": start, "seen": time.time()})
        sync()
        return state

    note("running")
    for number, stage in enumerate(plan.stages, 1):
        for _ in range(plan.attempts):
            left = missing(folder, stage)
            if not left:
                break
            if time.time() - start > plan.deadline:
                return note("out of time")
            n = len(stage) - len(left)
            for ended in submit(left):
                n += ended if isinstance(ended, int) else 0
                print(f"stage {number}: {n} of {len(stage)}", flush=True)
            sync()
        if missing(folder, stage):
            return note("failed")
    return note("finished")


def local_submit(folder: Path, workers: int) -> Submit:
    def submit(jobs: list[Job]) -> Iterator[object]:
        with ProcessPoolExecutor(workers, initializer=quiet_worker) as pool:
            for future in as_completed([pool.submit(run_job, folder, j, "local") for j in jobs]):
                yield future.exception() or 1  # the job has stored its error; `control` tries again

    return submit


# --- comparing -----------------------------------------------------------------------------------


def largest_difference(a: Any, b: Any) -> float:  # noqa: ANN401
    """Between two results. Infinite if their form, texts or whole numbers differ."""
    if isinstance(a, dict) and isinstance(b, dict) and a.keys() == b.keys():
        return max((largest_difference(a[k], b[k]) for k in a), default=0.0)
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return max((largest_difference(x, y) for x, y in zip(a, b, strict=True)), default=0.0)
    if isinstance(a, float) and isinstance(b, float):
        return 0.0 if a == b or (a != a and b != b) else abs(a - b)
    return 0.0 if type(a) is type(b) and a == b else float("inf")


def flips(a: Mapping[str, Any], b: Mapping[str, Any]) -> int:
    """Router results: on how many pages would another method be chosen?"""
    return sum(
        int(((np.array(a[k]) > 0) != (np.array(b[k]) > 0)).sum())
        for k in ("inner", "outer")
        if k in a
    )


def compare(one: Path, other: Path) -> dict[str, Any]:
    names = {f.name for f in (one / "jobs").glob("*.json")}
    both = sorted(names & {f.name for f in (other / "jobs").glob("*.json")})
    gaps, changed = [], 0
    for name in both:
        a, b = (read(folder / "jobs" / name)["value"] for folder in (one, other))
        gaps.append(largest_difference(a, b))
        changed += flips(a, b) if "inner" in a else 0
    return {
        "jobs compared": len(both),
        "exactly equal": sum(g == 0 for g in gaps),
        "largest difference": max(gaps, default=None),
        "choices that change": changed,
    }


# --- caching -------------------------------------------------------------------------------------


def feature_key(
    kind: str, page_hash: str, params: Mapping[str, Any], group: str = "",
    references: Mapping[str, str] | None = None,
) -> str:  # fmt: skip
    """Name of a cached intermediate result: everything that it depends on.

    M0+ and the layout of a page need the page and fixed parameters, so any fold may reuse them.
    M1 and M2 also depend on the reference pages, given as {hash of page and annotation: source
    group}. Another held-out fold means other references and so another name. A pool that holds
    the group of the page itself is refused.
    """
    if kind in ("M1", "M2") and not references:
        raise ValueError(f"{kind} depends on its references; name them")
    if references and (not group or group in references.values()):
        raise ValueError("the references include the source group of the page, or it is unknown")
    return digest(kind, page_hash, dict(params), sorted(references or ()), code_hash())
