"""Run experiments here or on Modal, and keep permitted data in private volumes.

check      is Modal installed and signed in? prices, use this month, spending protection
confirm    the owner writes down credit and spend limit as read on Modal's billing page
storage    volumes and what they hold; `--create` makes the missing ones
upload     send an allowlisted dataset; files that are there already are skipped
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
import csv
import hashlib
import itertools
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

from htr_tables import jobs
from htr_tables.dataset import COMMIT, ROOT, SPLITS
from htr_tables.jobs import Job, Plan, read, write_whole

APP = "htr-tables"
VOLUMES = {n: f"htr-tables-{n}" for n in ("data", "features", "experiments", "models")}
HERE = Path("runs/cloud")
PROJECT_LIMIT = 0.20  # dollars in all, set by the owner on 2026-12-23 for the validation
FREE_STORAGE_GIB = 1024  # per month, modal.com/pricing, read 2026-12-23
IDLE = 5  # seconds an unused machine is kept, `scaledown_window` of the app
STARTUP = 60  # seconds per machine reserved for starting and closing it
BUILD_RESERVE = 0.05  # dollars set aside for building the image
# `modal billing rates`, read 2026-12-23. Dollars per hour. Used when offline.
RATES = {"cpu_hour_cost": 0.0473, "mem_gib_hour_cost": 0.008, "gpu_hour_cost_t4": 0.54}
# The rights holder has not said whether the images, or features of them, may be processed in a
# cloud. Removing a name here needs that answer and the owner's decision.
FORBIDDEN_REMOTE = frozenset({"finnish-images", "finnish-features", "swedpop", "ardis"})


class Refused(SystemExit):
    """A rule about rights or money says no."""


# --- datasets ------------------------------------------------------------------------------------

ALLOWED = {"finnish-annotations": Path("benchmark/cloud/finnish-annotations.csv")}
SOURCE = {"finnish-annotations": ROOT / "annotations"}
ATTRIBUTION = f"""Page annotations of Finnish migration records, by TurkuNLP and Finland's Family
History Association. https://github.com/TurkuNLP/htr-annotations, commit {COMMIT}.
Licence: CC BY, as stated in the README of that repository. Files are unchanged.
The test set is left out because it is sealed in this project. Images are not included.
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


def allowlist(dataset: str) -> list[dict[str, str]]:
    if dataset not in ALLOWED:
        raise Refused(f"{dataset} has no allowlist and stays on this computer")
    with ALLOWED[dataset].open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        path = PurePosixPath(row["path"])
        sealed = path.parts[0] == SPLITS["test"]
        if path.is_absolute() or ".." in path.parts or sealed or path.suffix not in (".xml", ".md"):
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
    store.put(
        [
            (ATTRIBUTION.encode(), f"manifests/{dataset}/ATTRIBUTION.md"),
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


def highest_cost(plan: Plan, rates: Mapping[str, float] = RATES) -> float:
    """No run can pass this: each machine at its hard limits from start to the last timeout."""
    if plan.backend == "local":
        return 0.0
    hour = plan.cores * rates["cpu_hour_cost"] + plan.memory / 1024 * rates["mem_gib_hour_cost"]
    if plan.gpu:
        hour += rates[f"gpu_hour_cost_{plan.gpu.lower()}"]
    seconds = plan.deadline + plan.timeout + STARTUP
    control = 0.5 * rates["cpu_hour_cost"] + 0.5 * rates["mem_gib_hour_cost"]
    return (plan.workers * hour + control) * seconds / 3600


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


def allow(cap: float, metered: float, here: Path = HERE) -> None:
    """Raise unless the highest possible cost fits credit, protection and the project limit."""
    known = spending(here)
    if known["spend limit"] != 0:
        raise Refused("The spend limit must be $0: free credit alone does not stop a bill")
    ledger = read(here / "ledger.json") if (here / "ledger.json").exists() else []
    used = max(metered, sum(row["cap"] for row in ledger))
    if used + cap > min(PROJECT_LIMIT, known["credit"]):
        raise Refused(
            f"at most ${cap:.3f} more on top of ${used:.3f} counted passes the limit of "
            f"${min(PROJECT_LIMIT, known['credit']):.2f}"
        )


def book(what: str, cap: float, here: Path = HERE) -> None:
    path = here / "ledger.json"
    rows = read(path) if path.exists() else []
    write_whole(path, [*rows, {"what": what, "cap": cap, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}])


def settle(what: str, cost: float, here: Path = HERE) -> None:
    """Replace what was booked for a finished run by twice its calculated cost.

    The first runs were metered at 1.6 times what our clocks saw.
    """
    path = here / "ledger.json"
    rows = [r for r in read(path) if r["what"] != what] if path.exists() else []
    write_whole(path, [*rows, {"what": what, "cap": 2 * cost, "at": "settled"}])


def live_rates() -> dict[str, float]:
    billing = _modal().Workspace.from_context().billing
    return {k: float(v) for k, v in billing.rates().items() if k in RATES}


def metered() -> float:
    return float(_modal().Workspace.from_context().billing.summary().metered_cost)


# --- experiments ---------------------------------------------------------------------------------


def experiment(name: str, backend: str, workers: int | None = None) -> Plan:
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
    elif name == "m3":  # the nested choice of Sprint 1.5 on its real inputs
        real = [{"held": h, "name": n} for h in (0, 1, 2, 3, 4, None) for n in settings]
        plan = Plan(name, backend, (tuple(Job("router", a) for a in real),))
    else:
        raise SystemExit("experiments: smoke, pages, routers, faults, m3")
    if backend == "modal-gpu":
        if name != "smoke":
            raise Refused("no method here uses a GPU; only `smoke` may ask for one")
        plan = replace(plan, gpu="T4")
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
    hour = plan.cores * rates["cpu_hour_cost"] + plan.memory / 1024 * rates["mem_gib_hour_cost"]
    if plan.gpu:
        hour += rates[f"gpu_hour_cost_{plan.gpu.lower()}"]
    guess = "unknown; run it locally first" if work is None else f"{work:.0f} s"
    lines = [
        f"{plan.id}: {len(plan.jobs)} jobs on {plan.backend}",
        f"  each job     {plan.cores:g} core, {plan.memory} MiB, GPU {plan.gpu or 'none'}, "
        f"at most {plan.timeout} s",
        f"  at once      {plan.workers}; no job starts after {plan.deadline} s; "
        f"{plan.attempts} attempts",
        f"  work         {guess} on this computer",
    ]
    if plan.backend != "local":
        if work is not None:
            lines.append(f"  expected     ${work * hour / 3600:.4f} if a cloud core is as fast")
        lines.append(f"  at most      ${highest_cost(plan, rates):.4f}")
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
    cap = highest_cost(plan, rates)
    allow(cap, metered())
    jobs.save_plan(folder, plan, provenance())
    book(plan.id, cap)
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
    if (folder / "jobs").exists() and read(folder / "state.json")["state"] == "finished":
        settle(name, measure(folder)["calculated cost $"])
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
    return {
        **state,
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
        if ".." in inside.parts or inside.suffix != ".json" or inside.name == "call.json":
            continue
        target = folder / inside
        if target.exists() and inside.parts[0] in ("jobs", "plan.json"):
            continue
        write_whole(target, json.loads(source.get(remote)))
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
        hour = plan.cores * rates["cpu_hour_cost"] + plan.memory / 1024 * rates["mem_gib_hour_cost"]
        alive = report["container seconds"] + IDLE * report["containers"]
        control = 0.5 * rates["cpu_hour_cost"] + 0.5 * rates["mem_gib_hour_cost"]
        cost = alive * hour + (state["seen"] - state["started"]) * control
        report["calculated cost $"] = round(cost / 3600, 5)
    return report


# --- commands ------------------------------------------------------------------------------------


def check() -> None:
    modal = _modal()
    print(f"modal {modal.__version__}")
    try:
        rates, used = live_rates(), metered()
    except modal.exception.AuthError:
        raise SystemExit("Not signed in. Run: uv run modal setup") from None
    print(f"signed in; used this month: ${used:.2f}; dollars per hour: {rates}")
    try:
        known = spending()
        print(f"confirmed by the owner: credit ${known['credit']}, limit ${known['spend limit']}")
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
                        "credit": a.credit, "spend limit": a.spend_limit})  # fmt: skip
        case "storage":
            storage(a.create)
        case "upload":
            print(json.dumps(upload(one, ModalStore("data"))))
        case "verify":
            print(f"{verify_dataset(one, ModalStore('data'))} files equal the allowlist")
        case "plan":
            plan = experiment(one, a.on, a.workers)
            print(describe(plan, RATES if a.on == "local" else live_rates()))
        case "deploy":
            allow(BUILD_RESERVE, metered())
            book("image build", BUILD_RESERVE)
            command = [sys.executable, "-m", "modal", "deploy", "-m", "htr_tables.modal_app"]
            raise SystemExit(subprocess.run(command, check=False).returncode)
        case "start":
            plan = experiment(one, a.on, a.workers)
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
