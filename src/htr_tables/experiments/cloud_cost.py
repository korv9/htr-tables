"""What an experiment may cost: prices, the budget of the owner, bookings and measured use."""

import contextlib
import itertools
import re
import time
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from htr_tables.experiments import jobs
from htr_tables.experiments.cloud_data import EUROPE, Refused, _modal
from htr_tables.experiments.jobs import Plan
from htr_tables.experiments.worker import HERE
from htr_tables.files import read, write_whole

# Budget, set by the owner on 2026-12-23. Dollars. Only the owner changes it.
PROJECT_LIMIT = 25.00  # in all, earlier use included
EXPERIMENT_LIMIT = 2.00  # for one experiment without a new approval
# Approved by the owner on 2026-12-23 for Sprint 1.5.3: these experiments share one limit.
SPRINT_LIMIT, SPRINT = 6.00, ("folds", "mild")
# Sprint 1.5.7: everything that reads handwriting shares the $2 that the owner set on 2026-12-24.
READ_LIMIT, READ = 2.00, ("read",)
# Sprint 1.5.10: likewise for everything named `dates-`. Set by the owner on 2026-12-24.
DATES_LIMIT, DATES = 2.00, ("dates",)
# Sprint 1.5.11: benchmark, both ways of training and what judges them are one experiment.
TUNING_LIMIT, TUNING = 2.00, ("tune",)
# Sprint 1.5.13: speed test and all sets of cells are one experiment.
LEARN_LIMIT, LEARN = 2.00, ("learn",)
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


# --- money ---------------------------------------------------------------------------------------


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
            "  uv run python -m htr_tables.experiments.cloud confirm "
            "--credit <dollars left> --spend-limit 0"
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
    if what.split("-")[0] in DATES:
        return DATES_LIMIT, tuple(f"{n}-" for n in DATES)
    if what.split("-")[0] in TUNING:
        return TUNING_LIMIT, tuple(f"{n}-" for n in TUNING)
    if what.split("-")[0] in LEARN:
        return LEARN_LIMIT, tuple(f"{n}-" for n in LEARN)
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


# --- measured use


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
