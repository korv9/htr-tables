"""Arithmetic of impact-aware review, by examples worked out by hand. No data needed."""

import math

import numpy as np
import pytest

from htr_tables import impact
from htr_tables.impact import OTHER, UNREADABLE, Value

FINNISH = "day month year"


def test_years_get_the_latest_century_that_the_volume_can_hold() -> None:
    assert impact.years_of("simo_muuttaneet_1870-1908_ap_36") == (1870, 1908)
    assert [impact.whole_year(y, 1908) for y in ("74", "05", "11", "1788", "")] == [
        1874, 1905, 1811, 1788, None]  # fmt: skip


def test_texts_with_one_meaning() -> None:
    said = [impact.meaning(t, FINNISH, 1908) for t in ("31/7 49", "31.7.1849", "31 7 49.")]
    assert set(said) == {Value(31, 7, 1849)}
    assert impact.meaning("31/2 49", FINNISH, 1908) == UNREADABLE
    assert impact.meaning("Skomakare", FINNISH, 1908) == UNREADABLE


def test_chances_are_summed_by_meaning_and_the_rest_is_kept() -> None:
    texts = [("5/3 52", 0.4), ("5/3. 52", 0.3), ("5/3 82", 0.1)]
    p = impact.grouped(texts, lambda t: impact.meaning(t, FINNISH, 1908).year)  # type: ignore[union-attr]
    assert p == pytest.approx({1852: 0.7, 1882: 0.1, OTHER: 0.2})
    want = -(0.7 * math.log(0.7) + 0.1 * math.log(0.1) + 0.2 * math.log(0.2))
    assert impact.entropy(p) == pytest.approx(want)
    assert impact.entropy(impact.grouped(texts, impact.literal)) > impact.entropy(p)
    assert impact.margin(p) == pytest.approx(0.6)
    assert impact.variation(p) == pytest.approx(0.3)
    with pytest.raises(ValueError, match="sum to"):
        impact.grouped([("a", 0.7), ("b", 0.7)], str)


def test_divergence_of_equal_and_of_opposite_readers() -> None:
    a, b = {1: 1.0}, {2: 1.0}
    assert impact.divergence([a, a], [1, 1]) == 0
    assert impact.divergence([a, b], [1, 1]) == pytest.approx(math.log(2))


def test_expected_loss_counts_what_no_candidate_says() -> None:
    def loss(a: object, b: object) -> float:
        return float((a == 1849) != (b == 1849))

    p = {1849: 0.5, 1949: 0.3, OTHER: 0.2}
    assert impact.expected_loss(p, 1849, loss, {1849: 0.25, 1850: 0.75}) == pytest.approx(0.45)


def test_a_budget_is_kept_by_every_order() -> None:
    wrong = np.array([True, False, True, False, True])
    order = impact.ranked(np.array([0.1, 0.9, 0.9, 0.2, 0.0]), np.array([0, 0, 1, 0, 0.0]))
    assert order.tolist() == [2, 1, 3, 0, 4]
    assert [impact.budget(s, 5) for s in (0, 0.1, 0.5, 1)] == [0, 1, 3, 5]
    assert impact.found(order, wrong, 1).tolist() == [False, False, True, False, False]
    assert impact.found(order, wrong, 5).sum() == 3
    with pytest.raises(ValueError, match="finite"):
        impact.ranked(np.array([np.nan]), np.zeros(1))


def test_area_under_risk() -> None:
    # Kept in the order 1, 0: shares of errors 0/1 and 1/2.
    assert impact.area_under_risk(np.array([0, 1]), np.array([True, False])) == 0.25


def test_distances_between_counts() -> None:
    a, b = np.array([2, 2, 0.0]), np.array([0, 2, 2.0])
    assert impact.total_variation(a, b) == 0.5
    assert impact.moved(a, b) == 1.0


def test_estimates_have_no_bias_and_keep_the_budget() -> None:
    rng = np.random.default_rng(0)
    truth = rng.integers(0, 2, 60).astype(float)
    said = np.where(rng.random(60) < 0.3, 1 - truth, truth)
    p = impact.chances(rng.random(60), 12)
    assert p.sum() == pytest.approx(12)
    assert p.min() > 0
    assert p.max() <= 1
    drawn = [impact.corrected_mean(said, truth, rng.random(60) < p, p) for _ in range(20_000)]
    assert np.mean(drawn) == pytest.approx(truth.mean(), abs=0.005)
    assert impact.chances(np.array([1.0, 0, 0]), 3).tolist() == [1, 1, 1]


def test_unchecked_truth_is_never_looked_at() -> None:
    truth = np.array([1.0, np.nan])
    checked, p = np.array([True, False]), np.array([0.5, 0.5])
    assert impact.corrected_mean(np.array([0.0, 1.0]), truth, checked, p) == pytest.approx(1.5)


def test_beams_sum_the_ways_of_spelling_a_text() -> None:
    chance = np.array([[0.4, 0.6], [0.4, 0.6]])  # blank, a
    found = {t: p for t, p in impact.beams(chance, ("", "a"), 5) if p}
    assert found == pytest.approx({"a": 0.84, "": 0.16})  # aa, a-, -a


def test_weighted_auroc_counts_ties_as_half() -> None:
    from htr_tables.experiments.impact_study import _aurocs

    value, wrong = np.array([1.0, 2, 2, 3]), np.array([False, False, True, True])
    # Pairs of wrong over right: 2>1, 2=2, 3>1, 3>2 make 3.5 of 4. Second row leaves out the tie.
    w = np.array([[1, 1, 1, 1], [1, 0, 1, 1]])
    assert _aurocs(value, wrong, w).tolist() == [0.875, 1.0]


def test_no_priority_knows_the_annotation() -> None:
    """Truth, variable and person of the ranked records may change without moving the queue."""
    from dataclasses import replace

    from htr_tables.experiments import impact_study as study
    from htr_tables.experiments import impact_views as views

    rng = np.random.default_rng(1)

    def one(k: int) -> study.Record:
        year, ok = 1850 + int(rng.integers(40)), rng.random(3) < 0.7
        reads = {n: (f"1/2 {year + (0 if good else 7)}" if rng.random() > 0.1 else "Anna",
                     float(rng.uniform(0.3, 1)), 0.5)
                 for n, good in zip(("fin", "lion", "ctc"), ok, strict=True)}  # fmt: skip
        return study.Record(str(k), f"g{k % 9}", "p", "birth", 1908, FINNISH, reads, k % 11 > 0,
                            float(rng.random()), bool(k % 3), f"1/2 {year}", Value(1, 2, year),
                            bool(k % 5), bool(k % 7))  # fmt: skip

    rows = [one(k) for k in range(240)]
    old, new = rows[:120], rows[120:]
    lied = [replace(r, text="", truth=Value(9, 9, 1700), variable=False, person=False) for r in new]
    made = views.queue("register", old, new)
    assert made == views.queue("register", old, lied)
    assert [r["rank"] for r in made] == list(range(1, 121))
    a, b = study.risks("register", old, new), study.risks("register", old, lied)
    assert all(np.array_equal(a[s], b[s]) for s in a)
    faith = study.beliefs("register", old, new)
    aimed = [study.aimed("register", some, faith, study.QUESTIONS["Q1"]) for some in (new, lied)]
    assert np.array_equal(*aimed)
