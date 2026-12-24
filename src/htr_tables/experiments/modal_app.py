"""The functions that run on Modal. The only module that imports `modal` when loaded.

`control` lives in the cloud and starts `work` for each job, so nothing depends on the computer
that asked for the run. There is no web endpoint and no schedule: an idle app costs nothing.
Limits given here are defaults; `control` applies those of the plan.
"""

import contextlib
import itertools
import os
import time
from collections.abc import Iterator
from dataclasses import asdict
from pathlib import Path

import modal

from htr_tables.experiments import jobs, worker
from htr_tables.experiments.cloud_cost import LONGEST
from htr_tables.experiments.cloud_data import APP, EUROPE, FORBIDDEN_REMOTE, VOLUMES
from htr_tables.files import read, write_whole

CONTAINER = {
    "OPENBLAS_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "HTR_CACHE": "/cache",
    "HTR_DATA": "/data",
}
image = (
    modal.Image.debian_slim("3.12")
    .uv_sync(extra_options="--no-dev --extra research --extra reports")
    .env(CONTAINER)
    .add_local_python_source("htr_tables")
)
neural_image = (  # apart, since PyTorch is some gigabytes that only the GPU needs
    modal.Image.debian_slim("3.12")
    .uv_sync(
        extra_options="--no-dev --extra research --extra reports --extra neural --extra reading"
    )
    .env({**CONTAINER, "OMP_NUM_THREADS": "2", "HTR_MODELS": "/models",
          "CUBLAS_WORKSPACE_CONFIG": ":4096:8"})
    .add_local_python_source("htr_tables")
)  # fmt: skip
app = modal.App(APP, image=image, tags={"project": "htr-tables"})
experiments = modal.Volume.from_name(VOLUMES["experiments"], version=2)
cache = modal.Volume.from_name(VOLUMES["features"], version=2)
ROOT = Path("/experiments")
data = modal.Volume.from_name(VOLUMES["data"], version=2).read_only()
MOUNTS: dict = {str(ROOT): experiments, "/cache": cache, "/data": data}
models = modal.Volume.from_name(VOLUMES["models"], version=2).read_only()
SAVE = 10  # seconds between commits: more often costs time, less often loses more in a crash
BORN = time.time()  # of this container, as near as our code can see


def _work(name: str, batch: list[dict], backend: str, last_start: float) -> int:
    """Run a batch. An error in one job does not stop the others."""
    for job in batch:
        if jobs.TASKS[job["task"]].needs & FORBIDDEN_REMOTE:
            raise PermissionError(f"{job['task']} needs data that may not be in the cloud")
        abroad = not os.environ.get("MODAL_REGION", "").startswith("eu")
        if jobs.TASKS[job["task"]].needs & EUROPE and abroad:
            raise PermissionError(f"{job['task']} may run in Europe only")
    experiments.reload()
    cache.reload()
    data.reload()
    worker.persist.update(checkpoint=experiments.commit, cache=cache.commit)
    if (ROOT / name / "cancelled").exists():
        raise RuntimeError("the experiment was cancelled")
    place = {
        "container": os.environ.get("MODAL_TASK_ID", ""),
        "container began": BORN,
        "region": os.environ.get("MODAL_REGION", ""),
        "cloud": os.environ.get("MODAL_CLOUD_PROVIDER", ""),
    }
    saved, done = time.monotonic(), 0
    try:
        for job in batch:
            if time.time() > last_start:
                raise TimeoutError("the deadline of the experiment has passed")
            with contextlib.suppress(Exception):  # stored by `run_job`; `control` tries again
                jobs.run_job(ROOT / name, jobs.Job(**job), backend, place)
                done += 1
            if time.monotonic() - saved > SAVE:
                experiments.commit()
                saved = time.monotonic()
        return done
    finally:
        experiments.commit()


@app.function(volumes=MOUNTS, cpu=(1, 1), memory=(1024, 1024), timeout=300,
              max_containers=4, scaledown_window=5)  # fmt: skip
def work(name: str, batch: list[dict], last_start: float) -> int:
    return _work(name, batch, "modal-cpu", last_start)


@app.function(volumes={**MOUNTS, "/models": models}, image=neural_image, cpu=(1, 1),
              memory=(1024, 1024), timeout=120,
              gpu="T4", max_containers=1, scaledown_window=5)  # fmt: skip
def work_gpu(name: str, batch: list[dict], last_start: float) -> int:
    return _work(name, batch, "modal-gpu", last_start)


@app.function(volumes={"/weights": modal.Volume.from_name(VOLUMES["models"], version=2)},
              env={"HTR_MODELS": "/weights"}, cpu=(1, 1), memory=(1024, 1024), timeout=600,
              max_containers=1, scaledown_window=5)  # fmt: skip
def fetch_weights(name: str) -> int:
    """An approved reader, straight from its publisher. Files are checked against known hashes."""
    from htr_tables import readers

    count = readers.fetch(name)
    modal.Volume.from_name(VOLUMES["models"], version=2).commit()
    return count


@app.function(volumes={str(ROOT): experiments}, cpu=(0.125, 0.5), memory=(256, 512),
              timeout=LONGEST, max_containers=4, scaledown_window=5)  # fmt: skip
def control(name: str) -> str:
    """Modal may move this function to another machine; it then goes on from the volume."""
    folder = ROOT / name
    experiments.reload()  # a machine that is used again still sees the volume as it was
    plan = jobs.load_plan(folder)
    clock = folder / "deadline.json"
    if not clock.exists():  # written by the first machine, kept if the function is moved
        write_whole(clock, {"call": modal.current_function_call_id(),
                                 "last start": time.time() + plan.deadline})  # fmt: skip
    kept = read(clock)
    if kept["call"] != modal.current_function_call_id():  # asked for again: a new deadline
        kept = {"call": modal.current_function_call_id(), "last start": time.time() + plan.deadline}
        write_whole(clock, kept)
    experiments.commit()
    machine = work_gpu.with_options(gpu=plan.gpu) if plan.gpu else work
    chosen = machine.with_options(
        cpu=(plan.cores, plan.cores), memory=(plan.memory, plan.memory),
        timeout=plan.timeout, max_containers=plan.workers,
        region="eu" if plan.needs & EUROPE else None,
    )  # fmt: skip

    def submit(left: list[jobs.Job]) -> Iterator[object]:
        # Sorted by key, which is random but fixed, slow kinds of jobs are spread over the batches.
        order = [asdict(j) for j in sorted(left, key=lambda j: j.key)]
        rows = [(name, list(b), kept["last start"]) for b in itertools.batched(order, plan.batch)]
        yield from chosen.starmap(rows, order_outputs=False, return_exceptions=True)
        experiments.reload()

    print(f"{name}: {plan.workers} at a time on {os.environ.get('MODAL_REGION', 'any region')}")
    return jobs.control(folder, submit, experiments.commit)
