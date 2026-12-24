"""Jobs of M6: which pages they use, what may leave the volume, and maps joined with references."""

import json
from pathlib import PurePosixPath

import numpy as np
import pytest

from htr_tables.experiments import cloud, cloud_cost, cloud_data, jobs, neural
from htr_tables.experiments.neural_study import alone, heat_and_references, joined
from htr_tables.separators import heat_graph
from tests.test_separators import LAYOUT, heat, table, truth


def test_settings_are_few_and_plans_stay_within_two_dollars() -> None:
    assert len(alone()) == len(joined()) == 12
    for name in ("overfit", "speed", "pilot", "targets"):
        job = jobs.Job("segment", {})
        count = 3 if name == "targets" else 2
        plan = jobs.Plan(name, "modal-gpu", ((job,) * count,), gpu="A10", **cloud.NEURAL[name])
        assert plan.needs & cloud_data.EUROPE and not plan.needs & cloud_data.FORBIDDEN_REMOTE
        assert cloud_cost.to_book(plan) < cloud_cost.EXPERIMENT_LIMIT


@pytest.mark.skipif(
    not cloud_data.ALLOWED["finnish-images"].exists(), reason="needs the local lists"
)
def test_no_source_group_is_shared_and_no_test_page_is_used() -> None:
    from htr_tables.benchmark import read_manifest

    known = {r.page_id: r for r in read_manifest()}
    rows = cloud_data.allowlist("finnish-images")
    records = [known[PurePosixPath(r["path"]).stem] for r in rows]
    outer = {r.group_id for r in records if r.split == "train" and r.fold == neural.HELD}
    for name in ("overfit", "speed", "pilot", "targets"):
        for job in neural.plan_of(name, True):
            train, check = ([records[k] for k in job.args[p]] for p in ("train", "check"))
            assert all(r.split == "train" for r in (*train, *check))
            assert not outer & {r.group_id for r in (*train, *check)}
            if name != "overfit":
                assert not {r.group_id for r in train} & {r.group_id for r in check}
    held = {k for k, r in enumerate(records) if r.split == "train" and r.fold == neural.HELD}
    assert held <= set(neural.plan_of("pilot", True)[0].args["predict"])
    assert not held & set(neural.plan_of("targets", True)[0].args["predict"])


@pytest.mark.skipif(
    not cloud_data.ALLOWED["finnish-images"].exists(), reason="needs the local lists"
)
def test_the_five_folds_are_apart_and_trained_as_in_the_pilot() -> None:
    from htr_tables.benchmark import read_manifest

    known = {r.page_id: r for r in read_manifest()}
    records = [known[PurePosixPath(r["path"]).stem] for r in cloud_data.allowlist("finnish-images")]
    pilot = neural.plan_of("pilot", True)[1].args["params"]
    held = []
    for job in neural.plan_of("folds", True):
        a = job.args
        outer = [
            k for k in a["predict"] if records[k].fold == (records[a["check"][0]].fold - 1) % 5
        ]
        groups = [{records[k].group_id for k in part} for part in (a["train"], a["check"], outer)]
        assert not groups[0] & groups[1] and not groups[2] & (groups[0] | groups[1])
        assert all(records[k].split == "train" for k in (*a["train"], *a["predict"]))
        assert {**a["params"], "most_seconds": 0} == {**pilot, "most_seconds": 0}
        held += outer
    assert sorted(held) == [k for k, r in enumerate(records) if r.split == "train" and r.fold != 3]


def test_checkpoints_stay_in_the_volume(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cloud, "HERE", tmp_path / "here")
    store = cloud_data.FolderStore(tmp_path / "volume")
    store.put([(json.dumps({"a": 1}).encode(), "run/jobs/k.json"),
               (b"map", "run/files/k/heats.npz"),
               (b"state", "run/checkpoints/k/last.bin")])  # fmt: skip
    assert cloud.download("run", store) == 2
    assert (tmp_path / "here/run/files/k/heats.npz").read_bytes() == b"map"
    assert not list((tmp_path / "here").rglob("*.bin"))


def test_references_add_votes_but_not_sides() -> None:
    maps = heat(truth(table(0.05, 0.3, 0.48), table(0.52, 0.8, 0.95)))
    wrong = [table(0.05, 0.2, 0.7, 0.95)]  # one table where the network sees two
    own = heat_graph(maps, LAYOUT)
    joint = heat_and_references(maps, LAYOUT, [wrong, wrong], 0.8, {"M3": wrong})
    at = [int(np.abs(joint.x - x).argmin()) for x in own.x]
    assert joint.ruled[at] == pytest.approx(own.ruled)
    others = np.setdiff1d(np.arange(len(joint.x)), at)
    assert len(others) and not joint.ruled[others].any()  # beside a line is not on a line
    assert {a for g in joint.gaps[0] for a in g} <= set(at)
    assert joint.roles[1:, others].any() and joint.roles[0, at[0], 0] > 0.9
