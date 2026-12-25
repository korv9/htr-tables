import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from htr_tables.experiments import cloud, cloud_cost, cloud_data, jobs, worker
from htr_tables.experiments.cloud_data import FolderStore, Refused
from htr_tables.experiments.jobs import Job, Plan, Task
from htr_tables.files import file_hash, read, write_whole

DATA = "finnish-annotations"


def plan(*stages: tuple[Job, ...], **limits: object) -> Plan:
    return Plan("test", "local", stages, **limits)  # type: ignore[arg-type]


def here(folder: Path) -> jobs.Submit:
    """Runs jobs in this process, and like the real ones reports errors instead of raising."""

    def submit(left: list[Job]):
        for job in left:
            try:
                yield jobs.run_job(folder, job, "local")
            except Exception as error:
                yield error

    return submit


def number(n: int) -> Job:
    return Job("hardware", {"n": n}, seed=n)


def test_a_finished_job_is_never_run_again(tmp_path: Path) -> None:
    jobs.save_plan(tmp_path, plan((number(1), number(2))), {"commit": "a"})
    assert jobs.run_job(tmp_path, number(1), "local")
    before = (tmp_path / "jobs" / f"{number(1).key}.json").read_bytes()
    assert jobs.control(tmp_path, here(tmp_path)) == "finished"
    assert (tmp_path / "jobs" / f"{number(1).key}.json").read_bytes() == before
    assert jobs.progress(tmp_path)["done"] == 2


def test_a_job_that_fails_once_is_tried_again(tmp_path: Path, monkeypatch) -> None:
    calls = []

    def shaky(args, seed):
        calls.append(seed)
        if len(calls) == 1:
            raise OSError("machine lost")
        return {"numbers": [1.0]}

    monkeypatch.setitem(jobs.TASKS, "hardware", Task(shaky, frozenset()))
    jobs.save_plan(tmp_path, plan((number(1),)), {})
    assert jobs.control(tmp_path, here(tmp_path)) == "finished"
    assert len(calls) == 2
    assert "machine lost" in next((tmp_path / "failures").iterdir()).read_text(encoding="utf-8")
    assert jobs.progress(tmp_path)["failed and not repaired"] == []


def test_a_broken_stage_stops_the_next_and_attempts_are_limited(tmp_path: Path) -> None:
    bad = Job("study", {"module": "routing_study", "command": "develop"})  # not a permitted command
    jobs.save_plan(tmp_path, plan((bad,), (number(1),)), {})
    assert jobs.control(tmp_path, here(tmp_path)) == "failed"
    assert jobs.progress(tmp_path)["failed and not repaired"] == [bad.key]
    assert not (tmp_path / "jobs").exists()


def test_no_job_starts_after_the_deadline(tmp_path: Path) -> None:
    jobs.save_plan(tmp_path, plan((number(1),), deadline=-1), {})
    assert jobs.control(tmp_path, here(tmp_path)) == "out of time"
    assert jobs.progress(tmp_path)["done"] == 0


def test_a_plan_from_other_code_is_not_resumed(tmp_path: Path, monkeypatch) -> None:
    jobs.save_plan(tmp_path, plan((number(1),)), {"commit": "first"})
    jobs.save_plan(tmp_path, plan((number(1),)), {"commit": "second"})
    assert read(tmp_path / "plan.json")["provenance"] == {"commit": "first"}
    monkeypatch.setattr(jobs, "code_hash", lambda: "changed")
    with pytest.raises(ValueError, match="other code"):
        jobs.load_plan(tmp_path)
    assert jobs.progress(tmp_path)["of"] == 1  # reading is allowed


@pytest.mark.slow
def test_results_do_not_depend_on_worker_or_order(tmp_path: Path) -> None:
    listed = tuple(
        Job("synthetic-router", {"held": h, "name": n, "rows": 200})
        for h in (0,)
        for n in ("rule: mean score", "logistic, weighted, C 0.1", "forest, gain, depth 3")
    )
    one, two = tmp_path / "one", tmp_path / "two"
    for folder, submit, order in (
        (one, here(one), listed),
        (two, jobs.local_submit(two, 2), listed[::-1]),
    ):
        jobs.save_plan(folder, plan(order), {})
        assert jobs.control(folder, submit) == "finished"
    result = jobs.compare(one, two)
    assert result == {"jobs compared": 3, "exactly equal": 3, "largest difference": 0.0,
                      "choices that change": 0}  # fmt: skip


@pytest.mark.slow
def test_synthetic_pages_are_read_by_all_methods() -> None:
    value = jobs.synthetic_pages({"start": 0, "pages": 1, "references": 5}, 0)
    (page,) = value["answers"]
    assert page["M0+"] and len(page["M2-5"]) == 2


def test_comparison_sees_small_and_large_differences() -> None:
    a = {"inner": [0.5, float("nan")], "outer": [1e-9]}
    b = {"inner": [0.5, float("nan")], "outer": [-1e-9]}
    assert jobs.largest_difference(a, a) == 0
    assert jobs.largest_difference(a, b) == pytest.approx(2e-9)
    assert jobs.flips(a, b) == 1
    assert jobs.largest_difference({"x": [1]}, {"x": [1, 2]}) == float("inf")


def test_cache_names_follow_references_only_where_they_matter() -> None:
    params = {"support": 0.4}
    assert jobs.feature_key("M0+", "page", params) == jobs.feature_key("M0+", "page", params)
    one, two = {"a": "Oulu", "b": "Turku"}, {"a": "Oulu"}
    keys = {jobs.feature_key("M1", "page", params, "Eura", r) for r in (one, two)}
    assert len(keys) == 2
    with pytest.raises(ValueError, match="source group"):
        jobs.feature_key("M2", "page", params, "Oulu", one)
    with pytest.raises(ValueError, match="source group"):
        jobs.feature_key("M2", "page", params, "", one)
    with pytest.raises(ValueError, match="depends on its references"):
        jobs.feature_key("M1", "page", params, "Oulu")


# --- data ----------------------------------------------------------------------------------------


@pytest.fixture
def small(tmp_path: Path, monkeypatch) -> FolderStore:
    base = tmp_path / "source"
    (base / "training-set").mkdir(parents=True)
    for name, text in (("a", "one"), ("b", "two"), ("c", "two")):
        (base / "training-set" / f"{name}.xml").write_text(text, encoding="utf-8")
    (base / "development-set").mkdir()
    (base / "test-set").mkdir()
    (base / "test-set" / "sealed.xml").write_text("sealed", encoding="utf-8")
    (base / "README.md").write_text("CC BY", encoding="utf-8")
    monkeypatch.setitem(cloud_data.SOURCE, DATA, base)
    monkeypatch.setitem(cloud_data.ALLOWED, DATA, tmp_path / "allowed.csv")
    cloud_data.list_annotations()
    return FolderStore(tmp_path / "volume")


def test_upload_sends_each_content_once_and_leaves_the_test_set(small: FolderStore) -> None:
    first = cloud_data.upload(DATA, small)
    assert (first["files"], first["sent"]) == (4, 3)  # b and c are equal
    assert cloud_data.upload(DATA, small)["sent"] == 0
    assert cloud_data.verify_dataset(DATA, small) == 3
    everything = [small.get(n) for n in small.sizes("")]
    assert b"sealed" not in everything
    assert any(b"CC BY" in e and b"TurkuNLP" in e for e in everything)


def test_a_new_version_sends_only_what_changed(small: FolderStore) -> None:
    old = cloud_data.upload(DATA, small)["version"]
    (cloud_data.SOURCE[DATA] / "training-set" / "a.xml").write_text("three", encoding="utf-8")
    with pytest.raises(Refused, match="not the file on the allowlist"):
        cloud_data.upload(DATA, FolderStore(small.root.parent / "empty"))
    cloud_data.list_annotations()
    new = cloud_data.upload(DATA, small)
    assert new["sent"] == 1 and new["version"] != old
    assert len([n for n in small.sizes("manifests") if n.endswith(".json")]) == 2


def test_damage_in_the_volume_is_found(small: FolderStore) -> None:
    cloud_data.upload(DATA, small)
    name = next(iter(small.sizes("objects")))
    (small.root / name).write_bytes(b"bad")
    with pytest.raises(ValueError, match="damaged"):
        cloud_data.verify_dataset(DATA, small)


@pytest.mark.parametrize("path", ["test-set/x.xml", "../x.xml", "/x.xml", "training-set/x.jpg"])
def test_forbidden_paths_are_refused_even_if_listed(small: FolderStore, path: str) -> None:
    cloud_data.ALLOWED[DATA].write_text(f"path,bytes,sha256\n{path},1,0\n", encoding="utf-8")
    with pytest.raises(Refused, match="may not be uploaded"):
        cloud_data.upload(DATA, small)


@pytest.mark.parametrize("name", ["finnish-test", "swedpop", "ardis"])
def test_restricted_data_have_no_way_out(name: str) -> None:
    assert name in cloud_data.FORBIDDEN_REMOTE
    with pytest.raises(Refused, match="stays on this computer"):
        cloud_data.allowlist(name)


def test_the_real_allowlist_holds_no_test_page() -> None:
    root = Path(__file__).parents[1]
    split = {}
    for line in (root / "benchmark/v1/pages.csv").read_text(encoding="utf-8").splitlines()[1:]:
        page, part = line.split(",")[:2]
        split[page] = part
    listed = (root / "benchmark/cloud/finnish-annotations.csv").read_text(encoding="utf-8")
    stems = {Path(row.split(",")[0]).stem for row in listed.splitlines()[1:]}
    assert not stems & {p for p, part in split.items() if part == "test"}
    assert len(stems & split.keys()) > 1400


def test_the_swedish_cells_sent_come_from_no_kept_volume() -> None:
    root = Path(__file__).parents[1]
    role = read(root / "benchmark/dates-volumes-v1.json")
    listed = (root / "benchmark/cloud/dare-cells.csv").read_text(encoding="utf-8")
    sent = {v for v in role if f"{v}_" in listed or f"{v}-" in listed}
    assert {role[v] for v in sent} == {"development", "evaluation"}
    assert sum(r == "reserve" for r in role.values()) == 31
    assert jobs.TASKS["read-open-cells"].needs == {"dare-cells"}


# --- money and rights ----------------------------------------------------------------------------


def test_real_inputs_may_run_here_only() -> None:
    assert len(cloud.experiment("m3", "local").jobs) == 174
    with pytest.raises(Refused, match="must stay local"):
        cloud.experiment("m3", "modal-cpu")
    with pytest.raises(Refused, match="does not use a GPU"):
        cloud.experiment("pages", "modal-gpu")
    assert cloud.experiment("smoke", "modal-gpu").gpu == "T4"


NONE = cloud_cost.Use(0.0, 0.0)


def confirm(folder: Path, **changes: object) -> None:
    known = {"month": time.strftime("%Y-%m"), "credit": 30.0, "spend limit": 0.0}
    write_whole(folder / "spending.json", known | changes)


def test_nothing_billable_without_confirmed_protection(tmp_path: Path) -> None:
    with pytest.raises(Refused, match="not confirmed"):
        cloud_cost.book("x", 0.01, 0.01, NONE, tmp_path)
    confirm(tmp_path, **{"spend limit": 5.0})
    with pytest.raises(Refused, match=r"must be \$0"):
        cloud_cost.book("x", 0.01, 0.01, NONE, tmp_path)
    confirm(tmp_path, month="2020-01")
    with pytest.raises(Refused, match="not confirmed"):
        cloud_cost.book("x", 0.01, 0.01, NONE, tmp_path)
    assert not (tmp_path / "ledger.json").exists()


def test_the_budget_of_the_owner() -> None:
    assert (cloud_cost.MORE, cloud_cost.EXPERIMENT_LIMIT, cloud_cost.RESERVE) == (16, 6, 4)
    assert pytest.approx(25.96) == cloud_cost.PROJECT_LIMIT
    assert cloud_cost.SAFETY == 2


def test_booking_stops_at_each_limit(tmp_path: Path) -> None:
    confirm(tmp_path)
    write_whole(tmp_path / "ledger.json", [  # ended before the budget: the meter stands for it
        {"what": "run", "cap": 4.0, "status": "booked", "at": "2026-12-24T16:00:00"}])  # fmt: skip
    use = cloud_cost.Use(9.96, 9.96)
    assert cloud_cost.book("other", 1, 5.5, use, tmp_path) == pytest.approx(10.5)
    with pytest.raises(Refused, match="owner's approval"):  # its earlier booking still counts
        cloud_cost.book("run", 1, 2.1, use, tmp_path)
    cloud_cost.book("third", 1, 5.5, use, tmp_path)
    with pytest.raises(Refused, match=r"only \$5.000 is left"):
        cloud_cost.book("fourth", 1, 5.5, use, tmp_path)
    cloud_cost.settle("third", 0.5, tmp_path)
    assert cloud_cost.book("fourth", 1, 5.5, use, tmp_path) == pytest.approx(4.0)
    # What Modal has metered counts when it is more than the ledger knows.
    with pytest.raises(Refused, match="is left"):
        cloud_cost.book("x", 0.1, 0.2, cloud_cost.Use(25.9, 25.9), tmp_path)


def test_the_reserve_of_the_credit_is_never_booked(tmp_path: Path) -> None:
    confirm(tmp_path, credit=20.0)
    with pytest.raises(Refused, match="is left"):
        cloud_cost.book("x", 1, 1.0, cloud_cost.Use(15.5, 15.5), tmp_path)


def test_a_changed_program_does_not_start_a_new_limit(tmp_path: Path) -> None:
    confirm(tmp_path)
    cloud_cost.book("maps-modal-gpu-f6dc32fa", 2.7, 5.4, NONE, tmp_path)
    with pytest.raises(Refused, match="owner's approval"):
        cloud_cost.book("maps-modal-gpu-0968c3b1", 0.4, 0.8, NONE, tmp_path)
    cloud_cost.book("other-modal-gpu-0968c3b1", 0.4, 0.8, NONE, tmp_path)


def test_experiments_of_the_sprint_share_six_dollars(tmp_path: Path) -> None:
    confirm(tmp_path)
    cloud_cost.book("folds-modal-gpu-a", 2, 4.5, NONE, tmp_path)
    with pytest.raises(Refused, match="owner's approval"):
        cloud_cost.book("mild-modal-gpu-b", 1, 1.6, NONE, tmp_path)
    cloud_cost.book("mild-modal-gpu-b", 0.7, 1.4, NONE, tmp_path)


def test_reading_dates_is_one_experiment(tmp_path: Path) -> None:
    confirm(tmp_path)
    cloud_cost.book("dates-smoke-modal-gpu-a", 2.2, 4.5, NONE, tmp_path)
    with pytest.raises(Refused, match="owner's approval"):
        cloud_cost.book("dates-formal-modal-gpu-b", 0.8, 1.6, NONE, tmp_path)


def test_the_reserve_of_the_credit_is_kept(tmp_path: Path) -> None:
    confirm(tmp_path, credit=6.0, **{"metered then": 10.0})
    known = cloud_cost.spending(tmp_path)
    assert cloud_cost.remaining([], cloud_cost.Use(10, 10), known) == pytest.approx(2)
    # Half a dollar metered since, and another half booked but not metered yet.
    rows = [{"what": "a", "cap": 1.04, "at": "2026-12-25T00:00:00"}]
    assert cloud_cost.remaining(rows, cloud_cost.Use(10.5, 10.5), known) == pytest.approx(1)


def test_two_programs_cannot_book_at_once(tmp_path: Path, monkeypatch) -> None:
    confirm(tmp_path)
    (tmp_path / "ledger.lock").touch()
    monkeypatch.setattr(cloud.time, "sleep", lambda _: None)
    with pytest.raises(Refused, match="another program"):
        cloud_cost.book("x", 0.1, 0.2, NONE, tmp_path)


def test_twice_the_estimate_is_booked(monkeypatch) -> None:
    p = cloud.experiment("pages", "modal-cpu")
    monkeypatch.setattr(cloud_cost, "known_seconds", lambda _: None)
    assert cloud_cost.to_book(p) == pytest.approx(2 * cloud_cost.highest_cost(p))
    monkeypatch.setattr(cloud_cost, "known_seconds", lambda _: 36_000.0)
    assert cloud_cost.to_book(p) == pytest.approx(2 * 1.6 * 10 * 0.0553)
    monkeypatch.setattr(cloud_cost, "known_seconds", lambda _: 1.0)
    assert cloud_cost.to_book(p) == cloud_cost.highest_cost(p)  # never less than the run can use


@pytest.mark.parametrize(("gpu", "price"), [("T4", 0.54), ("L4", 0.74), ("A10", 0.99)])
def test_gpus_are_priced(gpu: str, price: float) -> None:
    p = cloud.experiment("training", "modal-gpu", gpu=gpu)
    assert p.gpu == gpu and cloud_cost.hourly(p, cloud_cost.RATES) == pytest.approx(0.0553 + price)


def test_highest_cost_by_hand() -> None:
    p = replace(cloud.experiment("pages", "modal-cpu"), workers=4, deadline=600, timeout=240)
    # 4 machines and the controller for 900 s = 0.25 h
    assert cloud_cost.highest_cost(p) == pytest.approx(0.25 * (4 * 0.0553 + 0.02765))
    assert cloud_cost.highest_cost(replace(p, gpu="T4")) > 0.5
    assert cloud_cost.highest_cost(cloud.experiment("pages", "local")) == 0


def test_download_never_replaces_a_result(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(cloud, "HERE", tmp_path / "here")
    store = FolderStore(tmp_path / "volume")
    store.put([(b'{"v": 1}', "x-1/jobs/a.json"), (b'{"state": "running"}', "x-1/state.json")])
    assert cloud.download("x-1", store) == 2
    store.put([(b'{"v": 2}', "x-1/jobs/a.json"), (b'{"state": "finished"}', "x-1/state.json")])
    cloud.download("x-1", store)
    assert read(tmp_path / "here/x-1/jobs/a.json") == {"v": 1}
    assert read(tmp_path / "here/x-1/state.json") == {"state": "finished"}


@pytest.mark.slow
def test_research_code_and_local_runs_do_not_need_modal() -> None:
    code = (
        "import sys; sys.modules['modal'] = None\n"
        "import htr_tables.experiments.jobs, htr_tables.experiments.cloud as c, json\n"
        "print(json.dumps(len(c.experiment('pages', 'local').jobs)))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert json.loads(done.stdout) == 24


def test_synthetic_rows_have_the_shape_of_the_real_ones() -> None:
    table = jobs.synthetic_rows(100, 3)
    assert np.array_equal(table.x, jobs.synthetic_rows(100, 3).x)
    assert table.f1.shape == (100, 2)


@pytest.mark.slow
def test_the_cloud_controller_repairs_and_stops(tmp_path: Path, monkeypatch) -> None:
    """The functions of the app with the volume and the machines replaced."""
    modal = pytest.importorskip("modal")
    from htr_tables.experiments import modal_app

    p = replace(plan((number(1), number(2), number(3))), backend="modal-cpu", workers=3, batch=2)

    class Volume:  # the plan is seen only after `reload`, as on a machine that is used again
        commit = staticmethod(lambda: None)

        @staticmethod
        def reload() -> None:
            if not (tmp_path / p.id).exists():
                jobs.save_plan(tmp_path / p.id, p, {})

    limits: dict[str, object] = {}

    class Machines:
        def with_options(self, **given: object) -> "Machines":
            limits.update(given)
            return self

        def starmap(self, rows, **_):
            for n, row in enumerate(rows):
                try:
                    if n == 0 and not (tmp_path / "lost").exists():
                        (tmp_path / "lost").touch()
                        raise OSError("machine lost")
                    yield modal_app.work.local(*row)
                except Exception as error:
                    yield error

    monkeypatch.setattr(modal_app, "ROOT", tmp_path)
    monkeypatch.setattr(modal_app, "experiments", Volume)
    monkeypatch.setattr(modal_app, "cache", Volume)
    monkeypatch.setattr(modal_app, "data", Volume)
    monkeypatch.setattr(worker, "persist", dict(worker.persist))
    monkeypatch.setattr(modal, "current_function_call_id", lambda: "call-1")
    real = modal_app.work
    control = modal_app.control.local

    class Cpu(Machines):
        local = staticmethod(real.local)

    monkeypatch.setattr(modal_app, "work", Cpu())
    # Modal warns on local calls with mounts. The test substitutes all volumes above.
    local_warning = (
        "The (control|work) function is executing locally "
        "and will not have access to the mounted Volume data"
    )
    with pytest.warns(UserWarning, match=local_warning):
        assert control(p.id) == "finished"
    assert limits["max_containers"] == 3 and limits["cpu"] == (1.0, 1.0)
    result = read(tmp_path / p.id / "jobs" / f"{number(1).key}.json")
    assert result["backend"] == "modal-cpu"

    stopped = replace(p, name="stopped")
    jobs.save_plan(tmp_path / stopped.id, stopped, {})
    (tmp_path / stopped.id / "cancelled").touch()
    with pytest.warns(UserWarning, match=local_warning):
        assert control(stopped.id) == "failed"
    assert jobs.progress(tmp_path / stopped.id)["done"] == 0

    with pytest.raises(PermissionError, match="Europe only"):
        modal_app._work("x", [{"task": "router", "args": {}, "seed": 0}], "modal-cpu", time.time())


@pytest.mark.slow
def test_a_killed_worker_does_not_lose_the_experiment(tmp_path: Path) -> None:
    listed = tuple(Job("faulty", {"mode": m, "seconds": 0}) for m in ("none", "error", "exit"))
    jobs.save_plan(tmp_path, plan(listed, attempts=4), {})
    assert jobs.control(tmp_path, jobs.local_submit(tmp_path, 1)) == "finished"
    assert jobs.progress(tmp_path)["done"] == 3


def test_container_times_by_hand() -> None:
    def row(box: str, began: float, seconds: float) -> dict:
        return {"began": began, "seconds": seconds,
                "machine": {"container": box, "container began": 100.0}}  # fmt: skip

    found = cloud_cost.containers([row("a", 105, 2), row("a", 107.5, 1), row("b", 101, 4)])
    assert found["containers"] == 2
    assert found["container seconds"] == 8.5 + 5
    assert found["container start to first job s"] == [1, 5]
    assert found["median pause between jobs s"] == 0.5


@pytest.mark.slow
def test_training_goes_on_from_its_checkpoint(tmp_path: Path) -> None:
    listed = cloud.experiment("training", "local").stages[0]
    jobs.save_plan(tmp_path, plan(listed, attempts=4), {})
    assert jobs.control(tmp_path, jobs.local_submit(tmp_path, 1)) == "finished"
    whole, broken = (read(tmp_path / "jobs" / f"{j.key}.json")["value"] for j in listed)
    assert (whole["began at step"], broken["began at step"]) == (0, 120)
    assert whole["weights"] == broken["weights"]
    assert not list((tmp_path / "checkpoints").iterdir())


def test_a_damaged_checkpoint_is_passed_over(tmp_path: Path) -> None:
    kept = worker.Checkpoint(tmp_path)
    assert kept.load() is None
    kept.save(b"one")
    kept.save(b"two")
    assert kept.load() == b"two"
    kept.last.write_bytes(kept.last.read_bytes()[:-1])
    assert kept.load() == b"one"


def test_cache_makes_a_thing_once(tmp_path: Path, monkeypatch) -> None:
    made = []

    def make() -> int:
        made.append(1)
        return len(made)

    assert (worker.cached("k", make), worker.cached("k", make)) == (1, 2)  # no cache set up
    monkeypatch.setenv("HTR_CACHE", str(tmp_path))
    assert (worker.cached("k", make), worker.cached("k", make), worker.cached("other", make)) == (
        3,
        3,
        4,
    )


def test_settling_counts_machines_from_the_request(tmp_path: Path) -> None:
    p = replace(cloud.experiment("training", "modal-gpu"), workers=1)
    jobs.save_plan(tmp_path, p, {})
    write_whole(tmp_path / "call.json", {"asked": 1000.0})
    write_whole(tmp_path / "state.json", {"started": 1003.0, "seen": 1052.0})
    machine = {"container": "a", "container began": 1036.0}
    record = {"began": 1037.0, "seconds": 10.0, "process": 1, "peak memory MB": 1}
    write_whole(tmp_path / "jobs" / "x.json", record | {"machine": machine})
    found = cloud_cost.measure(tmp_path)
    assert found["upper cost $"] == pytest.approx(57 * (0.5953 + 0.02765) / 3600, abs=1e-5)
    assert found["upper cost $"] > 2 * found["calculated cost $"]


def test_settling_replaces_the_latest_booking_only(tmp_path: Path) -> None:
    confirm(tmp_path)
    cloud_cost.book("read-a", 0.2, 0.4, NONE, tmp_path)
    cloud_cost.settle("read-a", 0.05, tmp_path)
    cloud_cost.book("read-a", 0.2, 0.4, NONE, tmp_path)  # resumed
    cloud_cost.settle("read-a", 0.1, tmp_path)
    cloud_cost.settle("read-a", 0.0, tmp_path)  # nothing is booked, so nothing is freed
    rows = read(tmp_path / "ledger.json")
    assert [r["cap"] for r in rows] == pytest.approx([0.1, 0.2])
    assert "cancelled" not in cloud_cost.ENDED and "running" not in cloud_cost.ENDED


IMAGES = "finnish-images-pilot"


@pytest.fixture
def pictures(tmp_path: Path, monkeypatch) -> FolderStore:
    """Two invented files listed as pilot images."""
    folder = tmp_path / "images" / "training-set"
    folder.mkdir(parents=True)
    rows = ["path,bytes,sha256"]
    for n in range(2):
        (folder / f"{n}.jpg").write_bytes(bytes([n]) * 10)
        rows.append(f"training-set/{n}.jpg,10,{file_hash(folder / f'{n}.jpg')}")
    listed = tmp_path / "list.csv"
    listed.write_text("\n".join(rows) + "\n", encoding="utf-8")
    monkeypatch.setitem(cloud_data.ALLOWED, IMAGES, listed)
    monkeypatch.setitem(cloud_data.SOURCE, IMAGES, tmp_path / "images")
    monkeypatch.setattr(cloud_data, "SUMMARY", tmp_path / "summary.json")
    write_whole(cloud_data.SUMMARY, {IMAGES: {"sha256 of the list": file_hash(listed)}})
    return FolderStore(tmp_path / "volume")


def test_images_travel_by_an_approved_list(pictures: FolderStore, monkeypatch) -> None:
    sent = cloud_data.upload(IMAGES, pictures)
    assert sent["sent"] == 2 and cloud_data.upload(IMAGES, pictures)["sent"] == 0
    assert cloud_data.verify_dataset(IMAGES, pictures) == 2
    note = pictures.get(f"manifests/{IMAGES}/ATTRIBUTION.md").decode()
    assert "MAY NOT BE REDISTRIBUTED" in note
    here = worker.data_file(IMAGES, sent["version"], "training-set/1.jpg")
    monkeypatch.setenv("HTR_DATA", str(pictures.root))
    assert worker.data_file(IMAGES, sent["version"], "training-set/1.jpg") == here
    for file in (pictures.root / "objects").iterdir():
        file.write_bytes(b"damaged")
    with pytest.raises(ValueError, match="not the one on the list"):
        worker.data_file(IMAGES, sent["version"], "training-set/1.jpg")


def test_a_changed_list_or_a_test_image_is_refused(pictures: FolderStore) -> None:
    listed = cloud_data.ALLOWED[IMAGES]
    listed.write_text("path,bytes,sha256\ntest-set/a.jpg,1,0\n", encoding="utf-8")
    with pytest.raises(Refused, match="not the one that was approved"):
        cloud_data.upload(IMAGES, pictures)
    write_whole(cloud_data.SUMMARY, {IMAGES: {"sha256 of the list": file_hash(listed)}})
    with pytest.raises(Refused, match="may not be uploaded"):
        cloud_data.upload(IMAGES, pictures)


def test_real_images_are_read_in_europe_only(tmp_path: Path, monkeypatch) -> None:
    modal_app = pytest.importorskip("htr_tables.experiments.modal_app")
    job = Job("image-lines", {"files": []})
    for region in ("us-east", ""):
        monkeypatch.setenv("MODAL_REGION", region)
        with pytest.raises(PermissionError, match="Europe only"):
            modal_app._work("x", [{"task": job.task, "args": job.args, "seed": 0}], "modal-cpu", 0)
    pinned = Plan("x", "modal-cpu", ((job,),))
    free = Plan("x", "modal-cpu", ((number(1),),))
    assert cloud_cost.hourly(pinned, cloud_cost.RATES) == pytest.approx(
        1.15 * cloud_cost.hourly(free, cloud_cost.RATES)
    )
