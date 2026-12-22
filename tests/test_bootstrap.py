import numpy as np
import pytest

from htr_tables.bootstrap import compare, interpret


def test_constant_difference_has_no_width():
    c = compare([0.6, 0.7, 0.9], [0.5, 0.6, 0.8], ["a", "a", "b"])
    assert (c.difference, c.low, c.high) == pytest.approx((0.1, 0.1, 0.1))


def test_two_groups_give_the_known_distribution():
    # Means 0 and 1: resampled means are 0, 0.5 and 1 with chances 1/4, 1/2 and 1/4.
    c = compare([0, 0, 1, 1], [0, 0, 0, 0], ["a", "a", "b", "b"])
    assert (c.difference, c.low, c.high, c.groups) == (0.5, 0, 1, 2)
    assert c.group_sd == pytest.approx(0.5**0.5)


def test_standard_error_agrees_with_the_formula():
    values = np.random.default_rng(3).normal(0.05, 0.2, 400)
    c = compare(values, np.zeros(400), [str(i) for i in range(400)])
    half = 1.96 * values.std() / 20
    assert (c.high - c.low) / 2 == pytest.approx(half, rel=0.05)


def test_pages_of_one_group_are_not_independent():
    group_effect = np.repeat(np.random.default_rng(0).normal(0, 0.2, 20), 10)
    zeros = np.zeros(200)
    grouped = compare(group_effect, zeros, [str(i // 10) for i in range(200)])
    naive = compare(group_effect, zeros, [str(i) for i in range(200)])
    assert grouped.high - grouped.low > 2.5 * (naive.high - naive.low)


def test_pairing_removes_page_difficulty():
    rng = np.random.default_rng(0)
    difficulty = rng.random(100)
    c = compare(difficulty + 0.02, difficulty, [str(i) for i in range(100)])
    assert c.low == pytest.approx(0.02) and c.verdict == "positive, below target"


def test_repeatable_and_independent_of_page_order():
    rng = np.random.default_rng(0)
    a, b, g = rng.random(60), rng.random(60), rng.integers(0, 15, 60).astype(str)
    order = rng.permutation(60)
    first = compare(a, b, g, seed=4)
    assert first == compare(a, b, g, seed=4)
    again = compare(a[order], b[order], g[order], seed=4)
    assert (again.low, again.high) == pytest.approx((first.low, first.high))
    assert first.low != compare(a, b, g, seed=5).low


def test_group_weights():
    ours, groups = [1, 1, 1, 0], ["a", "a", "a", "b"]
    c = compare(ours, [0] * 4, groups)
    assert c.difference == 0.75 and c.effective_groups == pytest.approx(16 / 10)
    assert compare(ours, [0] * 4, groups, equal_groups=True).difference == 0.5


@pytest.mark.parametrize(
    ("difference", "low", "high", "expected"),
    [
        (0.05, 0.01, 0.09, "practical improvement"),
        (0.03, 0.001, 0.06, "practical improvement"),
        (0.02, 0.01, 0.029, "positive, below target"),
        (0.02, 0.005, 0.04, "positive, below target"),
        (0.05, -0.01, 0.11, "inconclusive"),
        (0.0, -0.01, 0.01, "inconclusive"),  # below the target, yet not negative
        (-0.02, -0.04, 0.0, "inconclusive"),
        (-0.02, -0.04, -0.001, "degradation"),
    ],
)
def test_four_outcomes(difference, low, high, expected):
    assert interpret(difference, low, high) == expected


@pytest.mark.parametrize(
    ("a", "b", "groups"),
    [
        ([1, 2], [1], ["a", "b"]),
        ([1, 2], [1, 2], ["a", "a"]),
        ([1, float("nan")], [1, 2], ["a", "b"]),
    ],
)
def test_bad_input(a, b, groups):
    with pytest.raises(ValueError):
        compare(a, b, groups)
