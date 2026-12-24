"""Five folds of M6b: folds of a network, the averaged interval, where a line was lost."""

from types import SimpleNamespace

import numpy as np
import pytest

from htr_tables.experiments.validation_report import F1, Validation, origin
from htr_tables.experiments.validation_study import folds_of


def network(train: list[int], check: list[int]) -> dict:
    return {"job": {"args": {"train": train, "check": check}}}


def test_the_folds_of_a_network_come_from_its_pages() -> None:
    pages = {k: k % 5 for k in range(20)}
    assert folds_of(network([0, 1, 2, 5], [4, 9]), pages) == (3, 4)
    with pytest.raises(ValueError, match="mixed"):
        folds_of(network([0, 1, 2, 4], [4]), pages)  # a page fold on both sides
    with pytest.raises(ValueError, match="mixed"):
        folds_of(network([0, 1], [4]), pages)  # two folds left out


def test_the_average_counts_both_materials_the_same() -> None:
    rng = np.random.default_rng(0)
    printed = np.arange(300) < 240
    gain = np.where(printed, 0.04, 0.10) + rng.normal(0, 0.01, 300)
    v: Validation = object.__new__(Validation)
    v.printed, v.fold, v.where = printed, np.zeros(300, int), {"all": np.arange(300)}
    v.group = np.array([f"{k % 40}" for k in range(300)])
    ours = {"a": gain, "b": np.zeros(300)}
    v.scores = {n: [SimpleNamespace(f1=lambda x=x: x) for x in s] for n, s in ours.items()}  # type: ignore[assignment]
    v.got = lambda name, value: ours[name]  # type: ignore[method-assign]
    found = v.balanced("a", "b", F1, (0,))
    assert found["difference"] == pytest.approx(0.07, abs=0.002)  # not 0.052, the mean per page
    assert found["low"] < found["difference"] < found["high"] < 0.08


def test_a_lost_line_is_blamed_on_the_first_step_that_lost_it() -> None:
    assert origin({"read": True, "map": 0.9}).startswith("read from the map")
    assert origin({"read": False, "map": 0.9}).startswith("in the map")
    assert origin({"read": False, "map": 0.1}) == "not in the map"
