"""The committed manifest obeys the split rules, and the frozen protocol has not changed."""

import collections
import csv
import json

import pytest

from htr_tables.benchmark import (
    FROZEN,
    OUT,
    file_hashes,
    freeze,
    interval_study,
    manifest,
    metric_study,
    read_manifest,
    settings,
    truths,
)
from htr_tables.contracts import GroundTruth, Table
from htr_tables.splits import assign_folds, reference_pool

PAGES = read_manifest()


def test_no_source_group_or_volume_is_on_both_sides_of_a_fold():
    for key in ("group_id", "document_id"):
        folds = collections.defaultdict(set)
        for p in PAGES:
            if p.split == "train":
                folds[getattr(p, key)].add(p.fold)
        assert all(len(f) == 1 for f in folds.values())
    assert {p.fold for p in PAGES if p.split != "train"} == {None}


def test_folds_can_be_made_again_from_the_manifest():
    training = {p.page_id: (p.group_id, p.material) for p in PAGES if p.split == "train"}
    assert assign_folds(training) == {p.group_id: p.fold for p in PAGES if p.split == "train"}


def test_official_splits_and_cohorts_have_the_verified_sizes():
    assert collections.Counter(p.split for p in PAGES) == {"train": 1252, "dev": 188, "test": 192}
    with (OUT / "pages.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    tags = collections.Counter(c for r in rows for c in r["cohorts"].split())
    assert tags == {
        "no_training_volume": 74,
        "no_training_or_dev_volume": 64,
        "no_training_parish": 19,
        "no_training_group": 19,
        "no_training_or_dev_group": 15,
    }
    assert {r["split"] for r in rows if r["cohorts"]} == {"test"}


def test_reference_pools_for_real_queries():
    for query in PAGES[::97]:
        pool = reference_pool(query, PAGES, query.fold)
        assert len(pool) > 900
        assert {p.split for p in pool} == {"train"}
        assert query.group_id not in {p.group_id for p in pool}


def test_manifest_round_trip(tmp_path):
    path = tmp_path / "pages.csv"
    path.write_text(manifest(PAGES[:5], {}), encoding="utf-8")
    assert read_manifest(path) == PAGES[:5]


def test_truth_of_test_pages_cannot_be_read_by_mistake(tmp_path):
    with pytest.raises(ValueError, match="sealed"):
        truths(tmp_path, [p for p in PAGES if p.split == "test"][:1])


def test_frozen_protocol_is_unchanged(tmp_path):
    frozen = json.loads((OUT / "freeze.json").read_text(encoding="utf-8"))
    assert frozen["enforced sha256"] == file_hashes(FROZEN)
    assert frozen["settings"] == settings()
    with pytest.raises(SystemExit, match="does not change"):
        freeze(tmp_path, [], OUT / "freeze.json")


def test_studies_run_on_synthetic_pages(monkeypatch):
    monkeypatch.setattr("htr_tables.benchmark.WORKERS", 1)
    outline = ((0.0, 0.0), (900.0, 0.0), (900.0, 500.0), (0.0, 500.0))
    page = GroundTruth("p", 1000, 600, (Table(outline),))
    result = metric_study([page])
    assert result["probes"]["truth"]["boundary F1 @2%"] == 1
    assert result["probes"]["truth + 1 random line per table"]["boundary F1 @2%"] == 0.8
    simulated = interval_study([str(i) for i in range(60)], runs=300, draws=300)
    assert 0.88 < simulated["normal, rho 0.0"]["coverage"] <= 1
