"""The three functions that run on Modal. The only module that imports `modal` when loaded.

`control` lives in the cloud and starts `work` for each job, so nothing depends on the computer
that asked for the run. There is no web endpoint and no schedule: an idle app costs nothing.
Limits given here are defaults; `control` applies those of the plan.
"""

import os
import time
from collections.abc import Iterator
from dataclasses import asdict
from pathlib import Path

import modal

from htr_tables import jobs
from htr_tables.cloud import APP, FORBIDDEN_REMOTE, VOLUMES

image = (
    modal.Image.debian_slim("3.12")
    .uv_sync(extra_options="--no-dev")
    .env({"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
    .add_local_python_source("htr_tables")
)
app = modal.App(APP, image=image, tags={"project": "htr-tables"})
experiments = modal.Volume.from_name(VOLUMES["experiments"], version=2)
ROOT = Path("/experiments")
LONGEST = 4 * 3600


def _work(name: str, job: dict, backend: str, last_start: float) -> bool:
    task = jobs.TASKS[job["task"]]
    if task.needs & FORBIDDEN_REMOTE:
        raise PermissionError(f"{job['task']} needs data that may not be in the cloud")
    if time.time() > last_start:
        raise TimeoutError("the deadline of the experiment has passed")
    experiments.reload()
    if (ROOT / name / "cancelled").exists():
        raise RuntimeError("the experiment was cancelled")
    try:
        return jobs.run_job(ROOT / name, jobs.Job(**job), backend)
    finally:
        experiments.commit()


@app.function(volumes={str(ROOT): experiments}, cpu=(1, 1), memory=(1024, 1024), timeout=300,
              max_containers=4, scaledown_window=10)  # fmt: skip
def work(name: str, job: dict, last_start: float) -> bool:
    return _work(name, job, "modal-cpu", last_start)


@app.function(volumes={str(ROOT): experiments}, cpu=(1, 1), memory=(1024, 1024), timeout=120,
              gpu="T4", max_containers=1, scaledown_window=10)  # fmt: skip
def work_gpu(name: str, job: dict, last_start: float) -> bool:
    return _work(name, job, "modal-gpu", last_start)


@app.function(volumes={str(ROOT): experiments}, cpu=(0.125, 0.5), memory=(256, 512),
              timeout=LONGEST, max_containers=1)  # fmt: skip
def control(name: str) -> str:
    """Modal may move this function to another machine; it then goes on from the volume."""
    folder = ROOT / name
    plan = jobs.load_plan(folder)
    clock = folder / "deadline.json"
    if not clock.exists():  # written by the first machine, kept if the function is moved
        jobs.write_whole(clock, {"call": modal.current_function_call_id(),
                                 "last start": time.time() + plan.deadline})  # fmt: skip
    kept = jobs.read(clock)
    if kept["call"] != modal.current_function_call_id():  # asked for again: a new deadline
        kept = {"call": modal.current_function_call_id(), "last start": time.time() + plan.deadline}
        jobs.write_whole(clock, kept)
    experiments.commit()
    chosen = (work_gpu if plan.backend == "modal-gpu" else work).with_options(
        cpu=(plan.cores, plan.cores), memory=(plan.memory, plan.memory),
        timeout=plan.timeout, max_containers=plan.workers,
    )  # fmt: skip

    def submit(left: list[jobs.Job]) -> Iterator[object]:
        rows = [(name, asdict(j), kept["last start"]) for j in left]
        yield from chosen.starmap(rows, order_outputs=False, return_exceptions=True)
        experiments.reload()

    print(f"{name}: {plan.workers} at a time on {os.environ.get('MODAL_REGION', 'any region')}")
    return jobs.control(folder, submit, experiments.commit)
