import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from htr_tables import cloud, jobs
from htr_tables.cloud import FolderStore, Refused
from htr_tables.jobs import Job, Plan, Task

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
    assert jobs.read(tmp_path / "plan.json")["provenance"] == {"commit": "first"}
    monkeypatch.setattr(jobs, "code_hash", lambda: "changed")
    with pytest.raises(ValueError, match="other code"):
        jobs.load_plan(tmp_path)
    assert jobs.progress(tmp_path)["of"] == 1  # reading is allowed


def test_results_do_not_depend_on_worker_or_order(tmp_path: Path) -> None:
    listed = tuple(
        Job("synthetic-router", {"held": h, "name": n, "rows": 200})
        for h in (0, 1)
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
    assert result == {"jobs compared": 6, "exactly equal": 6, "largest difference": 0.0,
                      "choices that change": 0}  # fmt: skip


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
    monkeypatch.setitem(cloud.SOURCE, DATA, base)
    monkeypatch.setitem(cloud.ALLOWED, DATA, tmp_path / "allowed.csv")
    cloud.list_annotations()
    return FolderStore(tmp_path / "volume")


def test_upload_sends_each_content_once_and_leaves_the_test_set(small: FolderStore) -> None:
    first = cloud.upload(DATA, small)
    assert (first["files"], first["sent"]) == (4, 3)  # b and c are equal
    assert cloud.upload(DATA, small)["sent"] == 0
    assert cloud.verify_dataset(DATA, small) == 3
    everything = [small.get(n) for n in small.sizes("")]
    assert b"sealed" not in everything
    assert any(b"CC BY" in e and b"TurkuNLP" in e for e in everything)


def test_a_new_version_sends_only_what_changed(small: FolderStore) -> None:
    old = cloud.upload(DATA, small)["version"]
    (cloud.SOURCE[DATA] / "training-set" / "a.xml").write_text("three", encoding="utf-8")
    with pytest.raises(Refused, match="not the file on the allowlist"):
        cloud.upload(DATA, FolderStore(small.root.parent / "empty"))
    cloud.list_annotations()
    new = cloud.upload(DATA, small)
    assert new["sent"] == 1 and new["version"] != old
    assert len([n for n in small.sizes("manifests") if n.endswith(".json")]) == 2


def test_damage_in_the_volume_is_found(small: FolderStore) -> None:
    cloud.upload(DATA, small)
    name = next(iter(small.sizes("objects")))
    (small.root / name).write_bytes(b"bad")
    with pytest.raises(ValueError, match="damaged"):
        cloud.verify_dataset(DATA, small)


@pytest.mark.parametrize("path", ["test-set/x.xml", "../x.xml", "/x.xml", "training-set/x.jpg"])
def test_forbidden_paths_are_refused_even_if_listed(small: FolderStore, path: str) -> None:
    cloud.ALLOWED[DATA].write_text(f"path,bytes,sha256\n{path},1,0\n", encoding="utf-8")
    with pytest.raises(Refused, match="may not be uploaded"):
        cloud.upload(DATA, small)


@pytest.mark.parametrize("name", ["finnish-images", "finnish-features", "swedpop", "ardis"])
def test_restricted_data_have_no_way_out(name: str) -> None:
    assert name in cloud.FORBIDDEN_REMOTE
    with pytest.raises(Refused, match="stays on this computer"):
        cloud.allowlist(name)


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


# --- money and rights ----------------------------------------------------------------------------


def test_real_inputs_may_run_here_only() -> None:
    assert len(cloud.experiment("m3", "local").jobs) == 174
    with pytest.raises(Refused, match="must stay local"):
        cloud.experiment("m3", "modal-cpu")
    with pytest.raises(Refused, match="no method here uses a GPU"):
        cloud.experiment("pages", "modal-gpu")
    assert cloud.experiment("smoke", "modal-gpu").gpu == "T4"


def test_nothing_billable_without_confirmed_protection(tmp_path: Path, monkeypatch) -> None:
    with pytest.raises(Refused, match="not confirmed"):
        cloud.allow(0.01, 0.0, tmp_path)
    known = {"month": time.strftime("%Y-%m"), "credit": 30.0, "spend limit": 5.0}
    jobs.write_whole(tmp_path / "spending.json", known)
    with pytest.raises(Refused, match=r"must be \$0"):
        cloud.allow(0.01, 0.0, tmp_path)
    jobs.write_whole(tmp_path / "spending.json", known | {"spend limit": 0.0})
    monkeypatch.setattr(cloud, "PROJECT_LIMIT", 2.0)
    cloud.allow(1.9, 0.0, tmp_path)
    cloud.book("a run", 1.9, tmp_path)
    with pytest.raises(Refused, match="passes the limit"):
        cloud.allow(0.2, 0.0, tmp_path)
    cloud.settle("a run", 0.01, tmp_path)
    cloud.allow(1.9, 0.0, tmp_path)
    jobs.write_whole(tmp_path / "ledger.json", [])
    with pytest.raises(Refused, match="passes the limit"):
        cloud.allow(0.2, 1.9, tmp_path)
    jobs.write_whole(tmp_path / "spending.json", known | {"spend limit": 0.0, "month": "2020-01"})
    with pytest.raises(Refused, match="not confirmed"):
        cloud.allow(0.01, 0.0, tmp_path)


def test_highest_cost_by_hand() -> None:
    p = replace(cloud.experiment("pages", "modal-cpu"), workers=4, deadline=600, timeout=240)
    # 4 machines and the controller for 900 s = 0.25 h
    assert cloud.highest_cost(p) == pytest.approx(0.25 * (4 * 0.0553 + 0.02765))
    assert cloud.highest_cost(replace(p, gpu="T4")) > 0.5
    assert cloud.highest_cost(cloud.experiment("pages", "local")) == 0


def test_download_never_replaces_a_result(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(cloud, "HERE", tmp_path / "here")
    store = FolderStore(tmp_path / "volume")
    store.put([(b'{"v": 1}', "x-1/jobs/a.json"), (b'{"state": "running"}', "x-1/state.json")])
    assert cloud.download("x-1", store) == 2
    store.put([(b'{"v": 2}', "x-1/jobs/a.json"), (b'{"state": "finished"}', "x-1/state.json")])
    cloud.download("x-1", store)
    assert jobs.read(tmp_path / "here/x-1/jobs/a.json") == {"v": 1}
    assert jobs.read(tmp_path / "here/x-1/state.json") == {"state": "finished"}


def test_research_code_and_local_runs_do_not_need_modal() -> None:
    code = (
        "import sys; sys.modules['modal'] = None\n"
        "import htr_tables.jobs, htr_tables.cloud as c, json\n"
        "print(json.dumps(len(c.experiment('pages', 'local').jobs)))"
    )
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert json.loads(done.stdout) == 24
    for path in (Path(jobs.__file__).parent).glob("*.py"):
        if path.name not in ("modal_app.py", "cloud.py"):
            assert "import modal" not in path.read_text(encoding="utf-8"), path.name


def test_synthetic_rows_have_the_shape_of_the_real_ones() -> None:
    table = jobs.synthetic_rows(100, 3)
    assert np.array_equal(table.x, jobs.synthetic_rows(100, 3).x)
    assert table.f1.shape == (100, 2)


def test_the_cloud_controller_repairs_and_stops(tmp_path: Path, monkeypatch) -> None:
    """The functions of the app with the volume and the machines replaced."""
    modal = pytest.importorskip("modal")
    from htr_tables import modal_app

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
    monkeypatch.setattr(modal, "current_function_call_id", lambda: "call-1")
    real = modal_app.work
    control = modal_app.control.local

    class Cpu(Machines):
        local = staticmethod(real.local)

    monkeypatch.setattr(modal_app, "work", Cpu())
    assert control(p.id) == "finished"
    assert limits["max_containers"] == 3 and limits["cpu"] == (1.0, 1.0)
    result = jobs.read(tmp_path / p.id / "jobs" / f"{number(1).key}.json")
    assert result["backend"] == "modal-cpu"

    stopped = replace(p, name="stopped")
    jobs.save_plan(tmp_path / stopped.id, stopped, {})
    (tmp_path / stopped.id / "cancelled").touch()
    assert control(stopped.id) == "failed"
    assert jobs.progress(tmp_path / stopped.id)["done"] == 0

    with pytest.raises(PermissionError, match="may not be in the cloud"):
        modal_app._work("x", [{"task": "router", "args": {}, "seed": 0}], "modal-cpu", time.time())


def test_a_killed_worker_does_not_lose_the_experiment(tmp_path: Path) -> None:
    listed = tuple(Job("faulty", {"mode": m, "seconds": 0}) for m in ("none", "error", "exit"))
    jobs.save_plan(tmp_path, plan(listed, attempts=4), {})
    assert jobs.control(tmp_path, jobs.local_submit(tmp_path, 1)) == "finished"
    assert jobs.progress(tmp_path)["done"] == 3


def test_container_times_by_hand() -> None:
    def row(box: str, began: float, seconds: float) -> dict:
        return {"began": began, "seconds": seconds,
                "machine": {"container": box, "container began": 100.0}}  # fmt: skip

    found = cloud.containers([row("a", 105, 2), row("a", 107.5, 1), row("b", 101, 4)])
    assert found["containers"] == 2
    assert found["container seconds"] == 8.5 + 5
    assert found["container start to first job s"] == [1, 5]
    assert found["median pause between jobs s"] == 0.5
