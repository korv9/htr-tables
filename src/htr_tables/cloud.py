"""Run experiments here or on Modal, and keep permitted data in private volumes.

check      is Modal installed and signed in? prices, use this month, spending protection
confirm    the owner writes down credit and spend limit as read on Modal's billing page
budget     metered, booked and remaining dollars
storage    volumes and what they hold; `--create` makes the missing ones
list       write the lists of permitted images, with the hash of every file
upload     send an allowlisted dataset; files that are there already are skipped
weights    send the approved pretrained weights; with the name of a reader, fetch it there
verify     read a dataset back and compare every hash
plan       show what an experiment would use and cost at most
deploy     put the code on Modal (needs confirmed spending protection, as does `start`)
start      run an experiment; `--detach` returns at once
status     progress of one experiment
download   fetch results
resume     run what is missing
cancel     stop an experiment
measure    speed and cost of finished results
compare    are two sets of results equal?

`start NAME` runs on this computer. `start NAME --on modal-cpu` runs in the cloud.
"""

import argparse
import contextlib
import csv
import hashlib
import itertools
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

from htr_tables import jobs
from htr_tables.benchmark import read_manifest
from htr_tables.dataset import COMMIT, ROOT, SPLITS
from htr_tables.jobs import Job, Plan, read, write_whole
from htr_tables.separators import WEIGHTS

APP = "htr-tables"
VOLUMES = {n: f"htr-tables-{n}" for n in ("data", "features", "experiments", "models")}
HERE = Path("runs/cloud")
# Budget, set by the owner on 2026-12-23. Dollars. Only the owner changes it.
PROJECT_LIMIT = 25.00  # in all, earlier use included
EXPERIMENT_LIMIT = 2.00  # for one experiment without a new approval
# Approved by the owner on 2026-12-23 for Sprint 1.5.3: these experiments share one limit.
SPRINT_LIMIT, SPRINT = 6.00, ("folds", "mild")
# Sprint 1.5.7: everything that reads handwriting shares the $2 that the owner set on 2026-12-24.
READ_LIMIT, READ = 2.00, ("read",)
# The controller wrote its last state itself, so the end of the run is known. Approved by the owner
# on 2026-12-24; before, only a finished run freed what it had not used.
ENDED = ("finished", "failed", "out of time")
RESERVE = 5.00  # of the credit, never used
SAFETY = 2.0  # times the estimate
METERED = 1.6  # metered cost over cost calculated from our clocks (experiment 0013)
FIRST_MONTH = (2026, 12)
SMALL = 600  # seconds of work below which this computer is the better place
LONGEST = 4 * 3600  # seconds that the controller may live
GPUS = {"T4": "gpu_hour_cost_t4", "L4": "gpu_hour_cost_l4", "A10": "gpu_hour_cost_a10g"}
FREE_STORAGE_GIB = 1024  # per month, modal.com/pricing, read 2026-12-23
IDLE = 5  # seconds an unused machine is kept, `scaledown_window` of the app
STARTUP = 60  # seconds per machine reserved for starting and closing it
BUILD_RESERVE = 0.05  # dollars set aside for building the image
# `modal billing rates`, read 2026-12-23. Dollars per hour. Used when offline.
RATES = {
    "cpu_hour_cost": 0.0473,
    "mem_gib_hour_cost": 0.008,
    "gpu_hour_cost_t4": 0.54,
    "gpu_hour_cost_l4": 0.74,
    "gpu_hour_cost_a10g": 0.99,
}
PINNED = 1.15  # price of asking for a broad region, modal.com/pricing, read 2026-12-23
# Never in a cloud: the sealed test set, collections whose terms do not allow it or are unknown, and
# Swedish scans, which are open but were not approved for it.
FORBIDDEN_REMOTE = frozenset(
    {"finnish-test", "swedpop", "ardis", "rotemansarkivet", "shibr"}
    | {"ra-ood-lines", "ra-1887-1892", "ra-alvsborgs-losen"}
)
# May be processed in private by the owner's decision of 2026-12-23 (ADR 0016), on machines in the
# European Economic Area only. Modal stores volumes in the United States.
EUROPE = frozenset({"finnish-images", "finnish-features"})


# Limits of the experiments of M6. A run that loses its machine late goes on with `resume`.
NEURAL: dict[str, dict[str, Any]] = {
    "prepare": {"workers": 4, "memory": 2048, "timeout": 300, "deadline": 420, "batch": 4},
    "overfit": {"workers": 1, "cores": 2.0, "memory": 6144, "timeout": 420, "deadline": 420},
    "speed": {"workers": 1, "cores": 2.0, "memory": 6144, "timeout": 300, "deadline": 300},
    "pilot": {"workers": 2, "cores": 2.0, "memory": 12288, "timeout": 1100, "deadline": 60},
    "targets": {"workers": 3, "cores": 2.0, "memory": 12288, "timeout": 600, "deadline": 60},
    "folds": {"workers": 4, "cores": 2.0, "memory": 12288, "timeout": 1400, "deadline": 60},
    "mild": {"workers": 2, "cores": 2.0, "memory": 12288, "timeout": 1400, "deadline": 60},
    # R4, Sprint 1.5.6.
    "rows-prepare": {"workers": 4, "memory": 3072, "timeout": 300, "deadline": 420, "batch": 4},
    "rows-overfit": {"workers": 1, "cores": 2.0, "memory": 6144, "timeout": 300, "deadline": 60},
    "rows-pilot": {"workers": 2, "cores": 2.0, "memory": 16384, "timeout": 1000, "deadline": 60},
    "try": {"workers": 1, "timeout": 600},
}
# Reading, Sprint 1.5.7. `reading_study` says what is read; a name is `read-<what>-<reader>`.
READING: dict[str, dict[str, Any]] = {
    "speed": {"timeout": 300, "deadline": 30, "memory": 12288},
    "develop": {"timeout": 100, "deadline": 330, "memory": 12288},
    "formal": {"timeout": 120, "deadline": 510, "memory": 12288},
}


class Refused(SystemExit):
    """A rule about rights or money says no."""


# --- datasets ------------------------------------------------------------------------------------

# File names and hashes of images are not published, so their lists stay beside the images. The
# summary of a list is tracked, and the list must agree with it.
SUMMARY = Path("benchmark/cloud/finnish-images.json")
ALLOWED = {
    "finnish-annotations": Path("benchmark/cloud/finnish-annotations.csv"),
    "finnish-images": ROOT / "manifests/finnish-images.csv",
    "finnish-images-pilot": ROOT / "manifests/finnish-images-pilot.csv",
}
SOURCE = {
    "finnish-annotations": ROOT / "annotations",
    "finnish-images": ROOT / "images",
    "finnish-images-pilot": ROOT / "images",
}
PILOT = 20  # training pages, spread evenly
ATTRIBUTION = f"""Page annotations of Finnish migration records, by TurkuNLP and Finland's Family
History Association. https://github.com/TurkuNLP/htr-annotations, commit {COMMIT}.
Licence: CC BY, as stated in the README of that repository. Files are unchanged.
The test set is left out because it is sealed in this project. Images are not included.
"""
RESTRICTED = """Images of Finnish migration records, property of Finland's Family History
Association (Suomen Sukuhistoriallinen Yhdistys ry), https://doi.org/10.5281/zenodo.15836012.
MAY NOT BE REDISTRIBUTED. They may train computer vision models. Kept in private for one project.
Do not share this volume, make an endpoint that shows it, or copy it elsewhere.
"""


def list_annotations() -> None:
    """Write the allowlist: training and development annotations and the README, nothing else."""
    base = SOURCE["finnish-annotations"]
    files = [base / "README.md"]
    files += [f for s in ("train", "dev") for f in (base / SPLITS[s]).rglob("*.xml")]
    target = ALLOWED["finnish-annotations"]
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as out:
        table = csv.writer(out, lineterminator="\n")
        table.writerow(("path", "bytes", "sha256"))
        for f in sorted(files, key=lambda f: f.relative_to(base).as_posix()):
            name = f.relative_to(base).as_posix()
            table.writerow((name, f.stat().st_size, jobs.file_hash(f)))


def list_images() -> None:
    """Lists of training and development images, and the summary that is tracked.

    Every file is hashed. Names come from the page manifest, so a test page cannot get in.
    """
    base, found = SOURCE["finnish-images"], []
    pages = {r.page_id: r.split for r in read_manifest() if r.split in ("train", "dev")}
    for split in ("train", "dev"):
        files = {f.stem: f for f in (base / SPLITS[split]).rglob("*.jpg")}
        for page in sorted(p for p, s in pages.items() if s == split):
            f = files[page]
            found.append((f.relative_to(base).as_posix(), f.stat().st_size, jobs.file_hash(f)))
    train = [row for row in found if row[0].startswith(SPLITS["train"])]
    summary = {}
    pilot = train[:: len(train) // PILOT][:PILOT]
    for name, rows in (("finnish-images", found), ("finnish-images-pilot", pilot)):
        ALLOWED[name].parent.mkdir(parents=True, exist_ok=True)
        with ALLOWED[name].open("w", encoding="utf-8", newline="") as out:
            table = csv.writer(out, lineterminator="\n")
            table.writerow(("path", "bytes", "sha256"))
            table.writerows(rows)
        summary[name] = {
            "version": dataset_version(_rows(name)), "files": len(rows),
            "bytes": sum(r[1] for r in rows), "sha256 of the list": jobs.file_hash(ALLOWED[name]),
        }  # fmt: skip
    write_whole(SUMMARY, summary)


def _rows(dataset: str) -> list[dict[str, str]]:
    with ALLOWED[dataset].open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def allowlist(dataset: str) -> list[dict[str, str]]:
    if dataset not in ALLOWED:
        raise Refused(f"{dataset} has no allowlist and stays on this computer")
    images = dataset.startswith("finnish-images")
    if images and jobs.file_hash(ALLOWED[dataset]) != read(SUMMARY)[dataset]["sha256 of the list"]:
        raise Refused(f"the list of {dataset} is not the one that was approved")
    rows, kinds = _rows(dataset), (".jpg",) if images else (".xml", ".md")
    for row in rows:
        path = PurePosixPath(row["path"])
        sealed = path.parts[0] == SPLITS["test"]
        if path.is_absolute() or ".." in path.parts or sealed or path.suffix not in kinds:
            raise Refused(f"{row['path']} may not be uploaded")
    return rows


class Store(Protocol):
    def sizes(self, folder: str) -> dict[str, int]: ...
    def put(self, files: Iterable[tuple[Path | bytes, str]]) -> None: ...
    def get(self, name: str) -> bytes: ...


class FolderStore:
    """A volume played by a folder: for tests, and for trying a run without the cloud."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def sizes(self, folder: str) -> dict[str, int]:
        found = (self.root / folder).rglob("*")
        return {f.relative_to(self.root).as_posix(): f.stat().st_size for f in found if f.is_file()}

    def put(self, files: Iterable[tuple[Path | bytes, str]]) -> None:
        for source, name in files:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source if isinstance(source, bytes) else source.read_bytes())

    def get(self, name: str) -> bytes:
        return (self.root / name).read_bytes()


class ModalStore:
    def __init__(self, volume: str, create: bool = False) -> None:
        self.volume = _modal().Volume.from_name(
            VOLUMES[volume], version=2, create_if_missing=create
        )

    def sizes(self, folder: str) -> dict[str, int]:
        modal = _modal()
        try:
            entries = list(self.volume.iterdir(folder or "/", recursive=True))
        except (modal.exception.NotFoundError, FileNotFoundError):
            return {}
        return {e.path.lstrip("/"): e.size for e in entries if e.type.name == "FILE"}

    def put(self, files: Iterable[tuple[Path | bytes, str]]) -> None:
        import io

        with self.volume.batch_upload(force=True) as batch:
            for source, name in files:
                batch.put_file(io.BytesIO(source) if isinstance(source, bytes) else source, name)

    def get(self, name: str) -> bytes:
        return b"".join(self.volume.read_file(name))


def upload(dataset: str, store: Store) -> dict[str, Any]:
    """Files are stored under their hash, so equal files are sent once, across versions too.

    The manifest of a version is written last. Without it, an interrupted upload is not a dataset.
    """
    rows, base = allowlist(dataset), SOURCE[dataset]
    there, wanted = store.sizes("objects"), {}
    for row in rows:
        name = f"objects/{row['sha256']}"
        if there.get(name) == int(row["bytes"]):
            continue
        if jobs.file_hash(base / row["path"]) != row["sha256"]:
            raise Refused(f"{row['path']} is not the file on the allowlist")
        wanted[name] = base / row["path"]
    store.put([(path, name) for name, path in wanted.items()])
    label = dataset_version(rows)
    note = ATTRIBUTION if dataset == "finnish-annotations" else RESTRICTED
    store.put(
        [
            (note.encode(), f"manifests/{dataset}/ATTRIBUTION.md"),
            (json.dumps({"version": label, "files": rows}).encode(),
             f"manifests/{dataset}/{label}.json"),
        ]
    )  # fmt: skip
    sent = sum(p.stat().st_size for p in wanted.values())
    return {"version": label, "files": len(rows), "sent": len(wanted), "bytes sent": sent}


def dataset_version(rows: Sequence[Mapping[str, str]]) -> str:
    return f"{COMMIT[:7]}-{jobs.digest(sorted((r['path'], r['sha256']) for r in rows))[:8]}"


def verify_dataset(dataset: str, store: Store) -> int:
    """Read every file back. Raises at the first that differs."""
    from concurrent.futures import ThreadPoolExecutor

    label = dataset_version(allowlist(dataset))
    names = {
        r["sha256"] for r in json.loads(store.get(f"manifests/{dataset}/{label}.json"))["files"]
    }
    if names != {r["sha256"] for r in allowlist(dataset)}:
        raise ValueError("the manifest in the volume is not the allowlist")
    with ThreadPoolExecutor(48) as pool:
        for name, data in zip(
            names, pool.map(lambda n: store.get(f"objects/{n}"), names), strict=True
        ):
            if hashlib.sha256(data).hexdigest() != name:
                raise ValueError(f"{name}: damaged in the volume")
    return len(names)


# --- money ---------------------------------------------------------------------------------------


def _modal() -> Any:  # noqa: ANN401
    try:
        import modal
    except ImportError:
        raise SystemExit("Modal is not installed: uv sync --extra cloud") from None
    return modal


def hourly(plan: Plan, rates: Mapping[str, float]) -> float:
    """Dollars per hour for one machine."""
    hour = plan.cores * rates["cpu_hour_cost"] + plan.memory / 1024 * rates["mem_gib_hour_cost"]
    hour += rates[GPUS[plan.gpu]] if plan.gpu else 0.0
    return hour * (PINNED if plan.needs & EUROPE else 1.0)


def highest_cost(plan: Plan, rates: Mapping[str, float] = RATES) -> float:
    """No run can pass this: each machine at its hard limits from start to the last timeout."""
    if plan.backend == "local":
        return 0.0
    seconds = plan.deadline + plan.timeout + STARTUP
    control = 0.5 * rates["cpu_hour_cost"] + 0.5 * rates["mem_gib_hour_cost"]
    return (plan.workers * hourly(plan, rates) + control) * seconds / 3600


def estimate(plan: Plan, rates: Mapping[str, float] = RATES) -> float:
    """From the time of the same jobs here. Unknown jobs are taken to use all they may."""
    work = known_seconds(plan)
    if work is None or plan.gpu:
        return highest_cost(plan, rates)
    return METERED * work * hourly(plan, rates) / 3600


def to_book(plan: Plan, rates: Mapping[str, float] = RATES) -> float:
    """Twice the estimate, and never less than the most that the run can use."""
    return max(SAFETY * estimate(plan, rates), highest_cost(plan, rates))


def known_seconds(plan: Plan, here: Path = HERE) -> float | None:
    """Work of the same jobs in an earlier run on this computer."""
    total = 0.0
    for job in plan.jobs:
        found = sorted(here.glob(f"*-local-*/jobs/{job.key}.json"))
        if not found:
            return None
        total += read(found[0])["seconds"]
    return total


def spending(here: Path = HERE) -> dict[str, float]:
    """What the owner read on the billing page this month. Modal has no interface for it."""
    path = here / "spending.json"
    if not path.exists() or read(path)["month"] != time.strftime("%Y-%m"):
        raise Refused(
            "Credit and spend limit are not confirmed for this month, so nothing billable starts.\n"
            "Open https://modal.com/settings/usage, set the spend limit to $0, then run\n"
            "  uv run python -m htr_tables.cloud confirm --credit <dollars left> --spend-limit 0"
        )
    return read(path)


@contextlib.contextmanager
def ledger(here: Path = HERE) -> Iterator[list[dict[str, Any]]]:
    """Rows of the ledger, written back at the end. One program at a time, or two overspend."""
    here.mkdir(parents=True, exist_ok=True)
    lock, path = here / "ledger.lock", here / "ledger.json"
    for _ in range(100):
        try:
            lock.touch(exist_ok=False)
            break
        except FileExistsError:
            time.sleep(0.1)
    else:
        raise Refused(f"another program uses the ledger; if none does, delete {lock}")
    try:
        rows = read(path) if path.exists() else []
        yield rows
        write_whole(path, rows)
    finally:
        lock.unlink()


@dataclass(frozen=True)
class Use:
    """Metered by Modal, before credit. The ledger is ahead of it, since metering is late."""

    total: float
    month: float


def remaining(rows: Sequence[Mapping[str, Any]], use: Use, known: Mapping[str, float]) -> float:
    """What may still be booked: within the owner's budget, and with the reserve untouched."""
    used = max(use.total, sum(row["cap"] for row in rows))
    credit = known["credit"] - (use.month - known.get("metered then", 0.0)) - (used - use.total)
    return min(PROJECT_LIMIT - used, credit - RESERVE)


def limit_of(what: str) -> tuple[float, tuple[str, ...]]:
    """The limit for an experiment, and the starts of the names that share it."""
    if what.split("-")[0] in SPRINT:
        return SPRINT_LIMIT, tuple(f"{n}-" for n in SPRINT)
    if what.split("-")[0] in READ:
        return READ_LIMIT, tuple(f"{n}-" for n in READ)
    # A changed program gives a new id, so the id alone would let a retry start a new $2.
    return EXPERIMENT_LIMIT, (re.sub(r"-modal-(cpu|gpu)-[0-9a-f]{8}$", "-modal-", what),)


def book(what: str, guess: float, cap: float, use: Use, here: Path = HERE) -> float:
    """Reserve `cap` or raise. Returns what is left."""
    known = spending(here)
    if known["spend limit"] != 0:
        raise Refused("The spend limit must be $0: free credit alone does not stop a bill")
    with ledger(here) as rows:
        limit, names = limit_of(what)
        same = sum(row["cap"] for row in rows if row["what"].startswith(names))
        if same + cap > limit:
            raise Refused(
                f"{what} would book ${same + cap:.2f}; more than ${limit:.2f} for one "
                "experiment needs the owner's approval"
            )
        left = remaining(rows, use, known)
        if cap > left:
            raise Refused(f"${cap:.3f} to book, but only ${left:.3f} is left of the budget")
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        rows.append({"what": what, "estimate": guess, "cap": cap, "status": "booked", "at": now})
        return left - cap


def settle(what: str, cost: float, here: Path = HERE) -> None:
    """A run that has ended frees what it did not use. Twice its upper cost stays booked.

    Only the latest booking is replaced, so a run that is resumed keeps the cost of both parts.
    Cancelled runs stay booked in full, because their use is not known.
    """
    with ledger(here) as rows:
        booked = [k for k, r in enumerate(rows) if r["what"] == what and r["status"] == "booked"]
        if not booked:
            return
        del rows[booked[-1]]
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        rows.append({"what": what, "upper cost": cost, "cap": SAFETY * cost, "status": "settled",
                     "at": now})  # fmt: skip


def budget(use: Use, here: Path = HERE) -> str:
    with ledger(here) as rows:
        booked = sum(r["cap"] for r in rows)
        left = remaining(rows, use, spending(here))
    return (
        f"budget ${PROJECT_LIMIT:.2f}: metered ${use.total:.4f}, booked ${booked:.4f}, "
        f"remaining ${left:.2f}"
    )


def live_rates() -> dict[str, float]:
    billing = _modal().Workspace.from_context().billing
    return {k: float(v) for k, v in billing.rates().items() if k in RATES}


def metered() -> Use:
    billing, months = _modal().Workspace.from_context().billing, []
    year, month = FIRST_MONTH
    while (year, month) <= time.localtime()[:2]:
        months.append(float(billing.summary(cycle=f"{year}-{month:02d}").metered_cost))
        year, month = (year, month + 1) if month < 12 else (year + 1, 1)
    return Use(sum(months), months[-1])


# --- experiments ---------------------------------------------------------------------------------


def experiment(name: str, backend: str, workers: int | None = None, gpu: str | None = None) -> Plan:
    from htr_tables.routing import configurations

    settings = list(configurations())
    if name == "smoke":
        args = {"gpu": True} if backend == "modal-gpu" else {}
        stages: tuple = ((Job("hardware", args),),)
        plan = Plan(name, backend, stages, 1, timeout=60, deadline=120)
    elif name == "pages":  # 24 jobs of 5 drawn pages
        drawn = [{"start": 5 * i, "pages": 5, "references": 12} for i in range(24)]
        listed = tuple(Job("synthetic-pages", a) for a in drawn)
        plan = Plan(name, backend, (listed,), timeout=60, deadline=180, batch=3)
    elif name == "routers":  # every setting of M3 on two outer folds, invented inputs
        made = [{"held": h, "name": n, "rows": 1252} for h in (0, 1) for n in settings]
        listed = tuple(Job("synthetic-router", a) for a in made)
        plan = Plan(name, backend, (listed,), timeout=60, deadline=180, batch=5)
    elif name == "faults":  # an error, a machine that dies and a job that hangs
        modes = ("none", "error", "exit", "hang")
        listed = tuple(Job("faulty", {"mode": m, "seconds": 60}) for m in modes)
        plan = Plan(name, backend, (listed,), timeout=20, deadline=120)
    elif name == "training":  # the same training twice, once with a machine that dies
        runs = [{"steps": 200, "every": 20, "die_at": d, "gpu": backend == "modal-gpu"}
                for d in (None, 130)]  # fmt: skip
        listed = tuple(Job("synthetic-training", a) for a in runs)
        plan = Plan(name, backend, (listed,), timeout=60, deadline=120)
    elif name == "m3":  # the nested choice of Sprint 1.5 on its real inputs
        real = [{"held": h, "name": n} for h in (0, 1, 2, 3, 4, None) for n in settings]
        plan = Plan(name, backend, (tuple(Job("router", a) for a in real),))
        if backend != "local":
            raise Refused("m3 must stay local: a minute here, and its inputs are not uploaded")
    elif name == "images":  # M0+ on the pilot images: hashes, speed and equal answers
        rows, pilot = allowlist("finnish-images-pilot"), "finnish-images-pilot"
        four = [{"dataset": pilot, "version": dataset_version(rows), "files": list(f)}
                for f in itertools.batched((r["path"] for r in rows), 4)]  # fmt: skip
        listed = tuple(Job("image-lines", a) for a in four)
        plan = Plan(name, backend, (listed,), timeout=120, deadline=180)
    elif name in NEURAL:  # M6, Sprints 1.5.2 and 1.5.3
        from htr_tables.neural import plan_of

        plan = Plan(name, backend, (plan_of(name, backend == "modal-gpu"),), **NEURAL[name])
    elif name.startswith("read-"):
        from htr_tables.reading_study import plan_of as plan_reading

        what = dict(READING[name.split("-")[1]])
        if name.startswith("read-formal-ctc"):  # five times as fast as the others
            what["deadline"] = 120
        plan = Plan(name, backend, (plan_reading(name),), workers=1, cores=2.0, **what)
    else:
        others = "smoke, pages, routers, faults, training, images, m3"
        raise SystemExit(f"experiments: {others}, {', '.join(NEURAL)}")
    if backend == "modal-gpu":
        if not name.startswith("read-") and name not in (
            "smoke",
            "training",
            "overfit",
            "speed",
            "pilot",
            "targets",
            "rows-overfit",
            "rows-pilot",
            *SPRINT,
        ):
            raise Refused(f"{name} does not use a GPU")
        plan = replace(plan, gpu=gpu or "T4")
    if backend != "local" and plan.needs & FORBIDDEN_REMOTE:
        raise Refused(f"{name} needs {', '.join(sorted(plan.needs))}, which must stay local")
    return replace(plan, workers=workers) if workers else plan


def provenance() -> dict[str, Any]:
    def git(*words: str) -> str:
        return subprocess.run(["git", *words], capture_output=True, text=True, check=True).stdout

    data = {str(p): jobs.file_hash(p) for p in (Path("benchmark/v1/pages.csv"), *ALLOWED.values())}
    return {
        "commit": git("rev-parse", "HEAD").strip(),
        "uncommitted files": len(git("status", "--short").splitlines()),
        "code": jobs.code_hash(),
        "uv.lock": jobs.file_hash(Path("uv.lock")),
        "protocol": jobs.file_hash(Path("docs/experiments/protocol-v1.md")),
        "data": data,
        "planned on": jobs.machine(),
        "planned at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }


def describe(plan: Plan, rates: Mapping[str, float]) -> str:
    work = known_seconds(plan)
    guess = "unknown; run it locally first" if work is None else f"{work:.0f} s"
    lines = [
        f"{plan.id}: {len(plan.jobs)} jobs on {plan.backend}",
        f"  each machine {plan.cores:g} core, {plan.memory} MiB, GPU {plan.gpu or 'none'}, "
        f"at most {plan.timeout} s per batch",
        f"  at once      {plan.workers}; no job starts after {plan.deadline} s; "
        f"{plan.attempts} attempts",
        f"  work         {guess} on this computer",
    ]
    if plan.backend != "local":
        lines += [
            f"  estimate     ${estimate(plan, rates):.4f}",
            f"  at most      ${highest_cost(plan, rates):.4f}",
            f"  to book      ${to_book(plan, rates):.4f} of ${limit_of(plan.id)[0]:.2f}",
        ]
        if work is not None and work < SMALL and not plan.gpu:
            lines.append("  advice       small enough for this computer: leave out `--on`")
    return "\n".join(lines)


def folder_of(name: str) -> Path:
    if not re.fullmatch(r"[a-z0-9-]+", name):
        raise SystemExit("an experiment id has small letters, digits and hyphens")
    return HERE / name


def start(plan: Plan, detach: bool) -> Path:
    folder = folder_of(plan.id)
    if plan.backend == "local":
        jobs.save_plan(folder, plan, provenance())
        print(jobs.control(folder, jobs.local_submit(folder, plan.workers)))
        return folder
    rates = live_rates()
    print(describe(plan, rates))
    if plan.deadline + plan.timeout + STARTUP > LONGEST:
        raise Refused(f"an experiment may last {LONGEST / 3600:.0f} hours at most")
    left = book(plan.id, estimate(plan, rates), to_book(plan, rates), metered())
    print(f"  remaining    ${left:.2f} after booking")
    jobs.save_plan(folder, plan, provenance())
    store = ModalStore("experiments")
    if f"{plan.id}/cancelled" in store.sizes(plan.id):
        store.volume.remove_file(f"{plan.id}/cancelled")
    store.put([(folder / "plan.json", f"{plan.id}/plan.json")])
    asked = time.time()
    call = _modal().Function.from_name(APP, "control").spawn(plan.id)
    write_whole(folder / "call.json", {"call": call.object_id, "asked": asked})
    print(f"started {plan.id}\nwatch: {call.get_dashboard_url()}")
    if not detach:
        while call_state(folder) == "running":
            print(json.dumps(remote_status(plan.id)), flush=True)
            time.sleep(10)
        fetch(plan.id)
    return folder


def fetch(name: str) -> int:
    count, folder = download(name), folder_of(name)
    state = folder / "state.json"
    if state.exists() and read(state)["state"] in ENDED and (folder / "call.json").exists():
        settle(name, upper_cost(folder))
    print(budget(metered()))
    return count


def call_state(folder: Path) -> str:
    try:
        return str(_modal().FunctionCall.from_id(read(folder / "call.json")["call"]).get(timeout=0))
    except TimeoutError:
        return "running"
    except Exception as error:  # whatever the controller raised is raised here again
        return f"stopped: {type(error).__name__}"


def remote_status(name: str) -> dict[str, Any]:
    store = ModalStore("experiments")
    files = store.sizes(name)
    if f"{name}/plan.json" not in files:
        raise SystemExit(f"{name} is not in the volume")
    planned = sum(len(s) for s in json.loads(store.get(f"{name}/plan.json"))["plan"]["stages"])
    state = json.loads(store.get(f"{name}/state.json")) if f"{name}/state.json" in files else {}
    count = {k: sum(f.startswith(f"{name}/{k}/") and f.endswith(".json") for f in files)
             for k in ("jobs", "failures")}  # fmt: skip
    if state.get("state") in (None, "running") and (folder_of(name) / "call.json").exists():
        state["state"] = call_state(folder_of(name))
    now = [json.loads(store.get(f)) for f in files if f.startswith(f"{name}/progress/")]
    return {
        **state,
        **({"training": now} if now else {}),
        "done": count["jobs"],
        "of": planned,
        "with an error at some time": count["failures"],
    }


def download(name: str, store: Store | None = None) -> int:
    """Fetch files that are not here. A result that is here already is never replaced."""
    folder, source = folder_of(name), store or ModalStore("experiments")
    fetched = 0
    for remote in source.sizes(name):
        inside = PurePosixPath(remote).relative_to(name)
        kinds = (".json", ".npz", ".pt")  # checkpoints end in .bin and stay in the volume
        if ".." in inside.parts or inside.suffix not in kinds or inside.name == "call.json":
            continue
        target = folder / inside
        if target.exists() and inside.parts[0] in ("jobs", "files", "plan.json"):
            continue
        data = source.get(remote)
        if inside.suffix == ".json":
            json.loads(data)
        jobs.write_bytes_whole(target, data)
        fetched += 1
    return fetched


def containers(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Life of each container, and the pauses between its jobs."""
    lives: dict[str, list[Mapping[str, Any]]] = {}
    for r in sorted(rows, key=lambda r: r["began"]):
        lives.setdefault(r["machine"]["container"], []).append(r)
    born = {k: v[0]["machine"]["container began"] for k, v in lives.items()}
    pauses = sorted(
        b["began"] - a["began"] - a["seconds"]
        for v in lives.values()
        for a, b in itertools.pairwise(v)
    )
    alive = sum(v[-1]["began"] + v[-1]["seconds"] - born[k] for k, v in lives.items())
    return {
        "containers": len(lives),
        "container seconds": round(alive, 1),
        "container start to first job s": [
            round(v[0]["began"] - born[k], 2) for k, v in lives.items()
        ],
        "median pause between jobs s": round(pauses[len(pauses) // 2], 3) if pauses else None,
    }


def upper_cost(folder: Path, rates: Mapping[str, float] = RATES) -> float:
    """As if every machine had been there from the request to the end. Our clocks miss the start of
    a machine, which is most of the bill for a short run on a GPU."""
    plan, asked = jobs.load_plan(folder, to_run=False), read(folder / "call.json")["asked"]
    seen = read(folder / "state.json")["seen"]
    if seen < asked:
        raise ValueError(f"{folder.name}: the state is older than the request; download again")
    control = 0.5 * rates["cpu_hour_cost"] + 0.5 * rates["mem_gib_hour_cost"]
    return round((seen - asked + IDLE) * (plan.workers * hourly(plan, rates) + control) / 3600, 5)


def measure(folder: Path, rates: Mapping[str, float] = RATES) -> dict[str, Any]:
    """Speed from the stored results. Cost is worked out from time, not read from a bill."""
    plan = jobs.load_plan(folder, to_run=False)
    rows = [read(f) for f in sorted((folder / "jobs").glob("*.json"))]
    began, ended = min(r["began"] for r in rows), max(r["began"] + r["seconds"] for r in rows)
    work, wall = sum(r["seconds"] for r in rows), ended - began
    report: dict[str, Any] = {
        "jobs": len(rows), "processes": len({r["process"] for r in rows}), "workers": plan.workers,
        "work s": round(work, 1), "from first to last job s": round(wall, 1),
        "work divided by time": round(work / wall, 2),
        "share of workers busy": round(work / wall / plan.workers, 2),
        "peak memory MB": max(r["peak memory MB"] for r in rows),
    }  # fmt: skip
    if (folder / "state.json").exists() and plan.backend == "local":
        state = read(folder / "state.json")
        report["whole run s"] = round(state["seen"] - state["started"], 1)
    if (folder / "call.json").exists():
        asked, state = read(folder / "call.json")["asked"], read(folder / "state.json")
        report["from request to controller s"] = round(state["started"] - asked, 1)
        report["from request to first job s"] = round(began - asked, 1)
        report["from request to finished s"] = round(state["seen"] - asked, 1)
        report |= containers(rows)
        hour = hourly(plan, rates)
        alive = report["container seconds"] + IDLE * report["containers"]
        control = 0.5 * rates["cpu_hour_cost"] + 0.5 * rates["mem_gib_hour_cost"]
        cost = alive * hour + (state["seen"] - state["started"]) * control
        report["calculated cost $"] = round(cost / 3600, 5)
        report["upper cost $"] = upper_cost(folder, rates)
    return report


# --- commands ------------------------------------------------------------------------------------


def check() -> None:
    modal = _modal()
    print(f"modal {modal.__version__}")
    try:
        rates, used = live_rates(), metered()
    except modal.exception.AuthError:
        raise SystemExit("Not signed in. Run: uv run modal setup") from None
    print(f"signed in; used this month: ${used.month:.2f}; dollars per hour: {rates}")
    try:
        known = spending()
        print(f"confirmed by the owner: credit ${known['credit']}, limit ${known['spend limit']}")
        print(budget(used))
    except Refused as reason:
        print(reason)


def storage(create: bool) -> None:
    total = 0
    for key, name in VOLUMES.items():
        try:
            sizes = ModalStore(key, create).sizes("")
        except _modal().exception.NotFoundError:
            print(f"{name}: does not exist")
            continue
        total += sum(sizes.values())
        print(f"{name}: {len(sizes)} files, {sum(sizes.values()) / 1e6:.1f} MB")
    print(f"together {total / 2**30:.3f} GiB of {FREE_STORAGE_GIB} GiB free per month")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("command")
    parser.add_argument("names", nargs="*", help="experiment, experiment id or dataset")
    parser.add_argument("--on", default="local", choices=("local", "modal-cpu", "modal-gpu"))
    parser.add_argument("--workers", type=int)
    parser.add_argument("--gpu", choices=tuple(GPUS), help="with --on modal-gpu")
    parser.add_argument("--cores", type=float)
    parser.add_argument("--memory", type=int, help="MiB")
    parser.add_argument("--tag", default="", help="keeps a repeated run apart")
    parser.add_argument("--detach", action="store_true")
    parser.add_argument("--create", action="store_true")
    parser.add_argument("--credit", type=float)
    parser.add_argument("--spend-limit", type=float)
    a = parser.parse_args()
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    one = a.names[0] if a.names else ""
    match a.command:
        case "check":
            check()
        case "confirm":
            if a.credit is None or a.spend_limit is None:
                raise SystemExit("give --credit and --spend-limit as shown on the billing page")
            write_whole(HERE / "spending.json", {"month": time.strftime("%Y-%m"),
                        "credit": a.credit, "spend limit": a.spend_limit,
                        "metered then": metered().month})  # fmt: skip
        case "budget":
            print(budget(metered()))
        case "list":
            list_images()
            print(SUMMARY.read_text(encoding="utf-8"))
        case "storage":
            storage(a.create)
        case "upload":
            print(json.dumps(upload(one, ModalStore("data"))))
        case "weights" if one:  # a reader: Modal fetches it itself
            book(f"read-weights-{one}", 0.02, 0.02, metered())
            print(f"{_modal().Function.from_name(APP, 'fetch_weights').remote(one)} files")
        case "weights":
            for file, known in WEIGHTS.items():
                if jobs.file_hash(Path("models") / file) != known:
                    raise Refused(f"{file} is not the file that was approved")
                ModalStore("models").put([(Path("models") / file, file)])
        case "verify":
            print(f"{verify_dataset(one, ModalStore('data'))} files equal the allowlist")
        case "plan":
            plan = experiment(one, a.on, a.workers, a.gpu)
            print(describe(plan, RATES if a.on == "local" else live_rates()))
        case "deploy":
            now = time.strftime("%Y-%m-%d %H:%M:%S")
            book(f"image build {now}", BUILD_RESERVE, BUILD_RESERVE, metered())
            command = [sys.executable, "-m", "modal", "deploy", "-m", "htr_tables.modal_app"]
            raise SystemExit(subprocess.run(command, check=False).returncode)
        case "start":
            plan = experiment(one, a.on, a.workers, a.gpu)
            limits = {k: v for k, v in (("cores", a.cores), ("memory", a.memory)) if v}
            name = f"{one}-{a.tag}" if a.tag else one
            start(replace(plan, name=name, **limits), a.detach)
        case "resume":
            start(jobs.load_plan(folder_of(one)), a.detach)
        case "status":
            local = (folder_of(one) / "plan.json").exists()
            here = local and jobs.load_plan(folder_of(one), to_run=False).backend == "local"
            print(json.dumps(jobs.progress(folder_of(one)) if here else remote_status(one)))
        case "download":
            print(f"{fetch(one)} files")
        case "cancel":
            ModalStore("experiments").put([(b"", f"{one}/cancelled")])
            call = read(folder_of(one) / "call.json")["call"]
            _modal().FunctionCall.from_id(call).cancel(terminate_containers=True)
            print("cancelled; results so far are kept")
        case "measure":
            print(json.dumps(measure(folder_of(one)), indent=1))
        case "compare":
            print(json.dumps(jobs.compare(folder_of(one), folder_of(a.names[1])), indent=1))
        case _:
            parser.error(f"unknown command {a.command}")


if __name__ == "__main__":
    main()
