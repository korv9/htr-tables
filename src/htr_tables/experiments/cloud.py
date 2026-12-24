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
import itertools
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path, PurePosixPath
from typing import Any

from htr_tables.experiments import jobs, worker
from htr_tables.experiments.cloud_cost import (
    BUILD_RESERVE,
    ENDED,
    FREE_STORAGE_GIB,
    GPUS,
    LONGEST,
    RATES,
    SMALL,
    STARTUP,
    book,
    budget,
    estimate,
    highest_cost,
    known_seconds,
    limit_of,
    live_rates,
    measure,
    metered,
    settle,
    spending,
    to_book,
    upper_cost,
)
from htr_tables.experiments.cloud_data import (
    ALLOWED,
    APP,
    FORBIDDEN_REMOTE,
    SUMMARY,
    VOLUMES,
    ModalStore,
    Refused,
    Store,
    _modal,
    allowlist,
    dataset_version,
    list_images,
    upload,
    verify_dataset,
)
from htr_tables.experiments.jobs import Job, Plan
from htr_tables.experiments.worker import HERE, code_hash
from htr_tables.files import file_hash, read, write_bytes_whole, write_whole
from htr_tables.separators import WEIGHTS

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

# Dates of two datasets, Sprint 1.5.10. `date_study` says what is read.
DATES_RUNS: dict[str, dict[str, Any]] = {
    "smoke": {"timeout": 240, "deadline": 60, "memory": 12288},
    "develop": {"timeout": 240, "deadline": 420, "memory": 12288},
    "formal": {"timeout": 240, "deadline": 420, "memory": 12288},
    # Sprint 1.5.10.2, `date_layout`
    "guide": {"timeout": 300, "deadline": 60, "memory": 14336},
    "ways": {"timeout": 120, "deadline": 150, "memory": 14336},
    "layout": {"timeout": 90, "deadline": 240, "memory": 14336},
    "layoutfinnish": {"timeout": 50, "deadline": 30, "memory": 14336},
    "embed": {"timeout": 300, "deadline": 420, "memory": 12288},  # 1.5.10.3
}

# Sprint 1.5.11, `tuning`. One job each, so the time of the job is the limit.
TUNE_RUNS: dict[str, dict[str, Any]] = {
    "bench": {"timeout": 150, "deadline": 60, "memory": 16384},
    "published": {"timeout": 240, "deadline": 60, "memory": 16384},
    "decoder": {"timeout": 900, "deadline": 60, "memory": 16384},
    # Moved once and refused at 60 s. Now a machine may take over for as long as a run lasts.
    "whole": {"timeout": 1800, "deadline": 1500, "memory": 16384},
    "half": {"timeout": 270, "deadline": 60, "memory": 16384},  # 1.5.12
    "sweep": {"timeout": 500, "deadline": 600, "memory": 16384},  # 1.5.17
    "confirm": {"timeout": 900, "deadline": 600, "memory": 16384},
}

DEPLOYED = HERE / "deployed.json"  # hash of the code that Modal has
# Sprint 1.5.13, `annotation_study`.
LEARN_RUNS: dict[str, dict[str, Any]] = {
    "bench": {"timeout": 300, "deadline": 60, "memory": 16384},
    "some": {"timeout": 580, "deadline": 60, "memory": 16384},
}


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
        from htr_tables.experiments.neural import plan_of

        plan = Plan(name, backend, (plan_of(name, backend == "modal-gpu"),), **NEURAL[name])
    elif name.startswith("dates-"):
        if name.split("-")[1] in ("guide", "ways", "layout", "layoutfinnish"):
            from htr_tables.experiments.date_layout import plan_of as plan_dates
        elif name == "dates-embed":
            from htr_tables.experiments.date_clusters import plan_of as plan_dates
        else:
            from htr_tables.experiments.date_study import plan_of as plan_dates

        limits = DATES_RUNS[name.split("-")[1]]
        plan = Plan(name, backend, (plan_dates(name),), workers=1, cores=2.0, **limits)
    elif name.startswith("tune-"):
        if name.startswith(("tune-sweep-", "tune-confirm-")):
            from htr_tables.experiments.blending import plan_of as plan_tuning
        else:
            from htr_tables.experiments.tuning_study import plan_of as plan_tuning

        limits = TUNE_RUNS[name.split("-")[1]]
        plan = Plan(name, backend, (plan_tuning(name),), workers=1, cores=2.0, **limits)
    elif name in ("text-read", "text-read-long"):
        from htr_tables.experiments.text_study import plan_of as plan_text

        plan = Plan(name, backend, (plan_text(name),), workers=1, cores=2.0, timeout=300,
                    deadline=900, memory=14336)  # fmt: skip
    elif name == "text-embed":  # Sprint 1.5.21
        from htr_tables.experiments.spotting import plan_of as plan_embed

        plan = Plan(name, backend, (plan_embed(name),), workers=1, cores=2.0, timeout=300,
                    deadline=900, memory=12288)  # fmt: skip
    elif name.startswith("learn-"):
        from htr_tables.experiments.annotation_study import plan_of as plan_learning

        limits = LEARN_RUNS[name.split("-")[1]]
        plan = Plan(name, backend, (plan_learning(name),), workers=1, cores=2.0, **limits)
    elif name.startswith("read-"):
        from htr_tables.experiments.reading_study import plan_of as plan_reading

        what = dict(READING[name.split("-")[1]])
        if name.startswith("read-formal-ctc"):  # five times as fast as the others
            what["deadline"] = 120
        plan = Plan(name, backend, (plan_reading(name),), workers=1, cores=2.0, **what)
    else:
        others = "smoke, pages, routers, faults, training, images, m3"
        raise SystemExit(f"experiments: {others}, {', '.join(NEURAL)}")
    if backend == "modal-gpu":
        if not name.startswith(("read-", "dates-", "tune-", "learn-", "text-")) and name not in (
            "smoke",
            "training",
            "overfit",
            "speed",
            "pilot",
            "targets",
            "rows-overfit",
            "rows-pilot",
            "folds",
            "mild",
        ):
            raise Refused(f"{name} does not use a GPU")
        plan = replace(plan, gpu=gpu or "T4")
    if backend != "local" and plan.needs & FORBIDDEN_REMOTE:
        raise Refused(f"{name} needs {', '.join(sorted(plan.needs))}, which must stay local")
    return replace(plan, workers=workers) if workers else plan


def provenance() -> dict[str, Any]:
    def git(*words: str) -> str:
        return subprocess.run(["git", *words], capture_output=True, text=True, check=True).stdout

    data = {str(p): file_hash(p) for p in (Path("benchmark/v1/pages.csv"), *ALLOWED.values())}
    return {
        "commit": git("rev-parse", "HEAD").strip(),
        "uncommitted files": len(git("status", "--short").splitlines()),
        "code": worker.code_hash(),
        "uv.lock": file_hash(Path("uv.lock")),
        "protocol": file_hash(Path("docs/experiments/protocol-v1.md")),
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


def check_deployed(file: Path = DEPLOYED) -> None:
    """Modal refuses a plan made with other code, but by then its cost is booked."""
    if not file.exists() or read(file)["code"] != code_hash():
        raise Refused("the code has changed since it was put on Modal; run `deploy` first")


def start(plan: Plan, detach: bool) -> Path:
    folder = folder_of(plan.id)
    if plan.backend == "local":
        jobs.save_plan(folder, plan, provenance())
        print(jobs.control(folder, jobs.local_submit(folder, plan.workers)))
        return folder
    check_deployed()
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
        write_bytes_whole(target, data)
        fetched += 1
    return fetched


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
                if file_hash(Path("models") / file) != known:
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
            command = [
                sys.executable,
                "-m",
                "modal",
                "deploy",
                "-m",
                "htr_tables.experiments.modal_app",
            ]
            code = code_hash()  # before, since the files may change meanwhile
            done = subprocess.run(command, check=False).returncode
            if not done:
                write_whole(DEPLOYED, {"code": code})
            raise SystemExit(done)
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
