import ast
import inspect
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from test_joint_retrieval import SPLIT, layout, tables

import htr_tables
from htr_tables import routing
from htr_tables.baselines import Diagnosis
from htr_tables.contracts import GroundTruth, Prediction
from htr_tables.routing import (
    AGREEMENT,
    CORE,
    ENTROPY,
    FEATURES,
    IMAGE,
    SCORE,
    Outcome,
    RouterParams,
    best_limit,
    columns,
    configurations,
    describe,
    family,
    fit,
    fit_judge,
    matrix,
    simplest_good,
)
from htr_tables.routing_oracle import errors, page_oracle
from htr_tables.routing_study import Rows, allowed_folds, decide, fit_outside, inner_choices
from htr_tables.splits import FOLDS

RNG = np.random.default_rng(0)
SOURCE = Path(inspect.getfile(htr_tables)).parent


def answer(groups, method="M2-5") -> Prediction:
    return Prediction("q", 1500, 1100, method, "R", tables(groups))


def invented(n=300, seed=0) -> tuple[np.ndarray, Outcome]:
    """M2-5 wins where the mean score is above 0.6."""
    rng = np.random.default_rng(seed)
    x = rng.random((n, len(FEATURES)))
    score = x[:, columns([SCORE])[0]]
    f1 = np.stack([np.full(n, 0.8), 0.8 + 0.4 * (score - 0.6)], axis=1)
    return x, Outcome(f1, (f1 > 0.85).astype(float))


def rows(held=0, seed=0) -> Rows:
    x, known = invented(300, seed)
    fold = np.arange(300) % FOLDS
    return Rows(
        held, "k", x, known.f1, known.right, fold, np.arange(300) % 3 > 0,
        np.array([f"g{f}-{i % 7}" for i, f in enumerate(fold)]),
        tuple(allowed_folds(int(f), held) for f in fold),
    )  # fmt: skip


# --- choosing ---------------------------------------------------------------------------------


@pytest.mark.parametrize("name", list(configurations()))
def test_every_router_learns_the_obvious_and_repeats(name) -> None:
    x, known = invented()
    router = fit(configurations()[name], x, known)
    new, after = invented(200, 1)
    gain = after.f1[:, 1] - after.f1[:, 0]
    clear = np.abs(gain) > 0.06
    if configurations()[name].inputs[0] != routing.FIRST and "two qualities, ridge" not in name:
        assert (router.choose(new)[clear] == (gain[clear] > 0)).mean() > 0.9
    again = fit(configurations()[name], x, known)
    assert np.array_equal(router.gain(new), again.gain(new))


def test_limit_is_the_best_one_and_ties_keep_the_baseline() -> None:
    signal = np.array([0.9, 0.8, 0.7, 0.6])
    assert best_limit(signal, np.array([0.1, 0.2, -0.1, -0.3])) == pytest.approx(0.75)
    assert best_limit(signal, -np.ones(4)) > 0.9  # never
    assert best_limit(signal, np.ones(4)) == -np.inf  # always
    assert best_limit(signal, np.zeros(4)) > 0.9
    # Equal signals cannot be told apart, so they enter together.
    assert best_limit(np.array([0.9, 0.9, 0.5]), np.array([0.3, -0.5, 0.0])) > 0.9


def test_pages_without_a_difference_do_not_decide() -> None:
    x, known = invented()
    same = Outcome(np.repeat(known.f1[:, :1], 2, axis=1), np.repeat(known.right[:, :1], 2, axis=1))
    for name in ("rule: mean score", "logistic, weighted, C 0.1", "ridge, alpha 10"):
        assert not fit(configurations()[name], x, same).choose(x).any(), name


def test_costly_pages_count_more() -> None:
    """Many small losses against few large gains at the same signal."""
    x = np.tile(RNG.random((1, len(FEATURES))), (100, 1))
    x[:, columns([SCORE])[0]] += RNG.random(100) * 1e-3
    gain = np.where(np.arange(100) < 20, 0.5, -0.01)
    known = Outcome(np.stack([np.full(100, 0.4), 0.4 + gain], axis=1), np.zeros((100, 2)))
    assert fit(RouterParams("logistic", strength=0.01), x, known).choose(x).mean() > 0.9
    plain = RouterParams("logistic", strength=0.01, weighted=False)
    assert fit(plain, x, known).choose(x).mean() < 0.1


def test_a_complex_tier_needs_a_clear_gain() -> None:
    inner = dict.fromkeys(configurations(), 0.80)
    assert simplest_good(inner) == next(iter(configurations()))
    assert family(simplest_good(inner | {"ridge, alpha 10": 0.804})) == "M3a rule"
    assert simplest_good(inner | {"ridge, alpha 10": 0.806}) == "ridge, alpha 10"
    close = inner | {"ridge, alpha 10": 0.806, "boosting, depth 2": 0.810}
    assert simplest_good(close) == "ridge, alpha 10"
    assert simplest_good(close | {"boosting, depth 2": 0.812}) == "boosting, depth 2"


def test_budget_and_inputs() -> None:
    listed = list(configurations().values())
    assert len(listed) <= 50 and len(set(listed)) == len(listed)
    assert len(CORE) == 6 and not set(IMAGE) & {n for p in listed for n in p.inputs}
    assert "XGB" not in (SOURCE / "routing.py").read_text(encoding="utf-8").upper()


# --- features ---------------------------------------------------------------------------------


def test_features_of_an_unanswered_page_are_the_documented_defaults() -> None:
    nothing = Prediction(
        "q", 1500, 1100, "M", "R", (), decision="failed", reason="extraction_failed"
    )
    row = describe(layout("q", []), Diagnosis(), nothing, (), None, nothing)
    assert row == {n: f.missing for n, f in FEATURES.items()}
    assert matrix([row]).shape == (1, len(FEATURES))


def test_unknown_or_missing_features_are_refused() -> None:
    row = {n: f.missing for n, f in FEATURES.items()}
    with pytest.raises(ValueError, match="contract"):
        matrix([row | {"material": 1.0}])
    with pytest.raises(ValueError, match="contract"):
        matrix([{n: v for n, v in row.items() if n != ENTROPY}])
    with pytest.raises(ValueError, match="finite"):
        matrix([row | {ENTROPY: float("nan")}])


def test_agreement_compares_the_two_answers() -> None:
    query = layout("q", [x for g in SPLIT for x in g])
    a, b = answer(SPLIT, "M0+"), answer(SPLIT)
    assert describe(query, Diagnosis(), a, (), None, b)[AGREEMENT] == pytest.approx(1)
    other = answer([SPLIT[0]])
    assert describe(query, Diagnosis(), a, (), None, other)[AGREEMENT] < 0.8


def test_contract_document_lists_exactly_the_features() -> None:
    text = (SOURCE.parents[1] / "docs" / "feature-contract.md").read_text(encoding="utf-8")
    listed = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip("| ").split(" | ")]
        if line.startswith("| `") and len(cells) >= 5:
            listed[cells[0].strip("`")] = (cells[1], cells[2], float(cells[3]), cells[4])
    assert listed == {n: (f.origin, f.group, f.missing, f.needs) for n, f in FEATURES.items()}


def test_method_cannot_reach_annotations_or_oracles() -> None:
    def ours(name: str) -> set[str]:
        tree = ast.parse((SOURCE / f"{name}.py").read_text(encoding="utf-8"))
        used = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        return {m.removeprefix("htr_tables.") for m in used if "htr_tables" in m}

    allowed = {"baselines", "consensus", "contracts", "joint_retrieval", "layouts", "metrics"}
    assert ours("routing") <= allowed
    named = set(inspect.signature(describe).parameters)
    assert named == {"layout", "diagnosis", "plain", "matches", "ballot", "voted", "groups", "look"}
    for path in SOURCE.glob("*.py"):
        if path.stem.endswith("_oracle"):  # one oracle may build on another
            continue
        assert "routing_oracle" not in ours(path.stem), path.name


# --- nesting ----------------------------------------------------------------------------------


def test_folds_that_may_shape_an_answer() -> None:
    assert allowed_folds(1, 0) == (2, 3, 4)
    assert allowed_folds(0, 0) == (1, 2, 3, 4) == allowed_folds(0, None)
    for held in range(FOLDS):
        for own in range(FOLDS):
            assert not {held, own} & set(allowed_folds(own, held))


def test_outer_fold_changes_nothing_in_the_router() -> None:
    """Scores and features of the outer fold are replaced by nonsense: same router."""
    table = rows(held=2)
    out = table.fold == 2
    x, f1, right = table.x.copy(), table.f1.copy(), table.right.copy()
    x[out], f1[out], right[out] = 1e6, 1 - f1[out], 1 - right[out]
    spoilt = replace(table, x=x, f1=f1, right=right)
    new, _ = invented(50, 3)
    for name in configurations():
        a, b = fit_outside(table, name), fit_outside(spoilt, name)
        assert np.array_equal(a.gain(new), b.gain(new)), name
        if "forest" not in name and "boosting" not in name:
            p, q = inner_choices(table, name), inner_choices(spoilt, name)
            assert np.isnan(p[out]).all() and np.array_equal(p[~out], q[~out]), name


def test_scaling_is_fitted_on_training_pages_only() -> None:
    x, known = invented()
    router = fit(configurations()["ridge, alpha 10"], x, known)
    use = columns(CORE)
    assert np.allclose(router.parts.steps[0][1].mean_, x[:, use].mean(axis=0))
    router.gain(np.full((5, len(FEATURES)), 1e6))
    assert np.allclose(router.parts.steps[0][1].mean_, x[:, use].mean(axis=0))


def test_a_group_on_both_sides_is_refused() -> None:
    table = rows(held=0)
    with pytest.raises(ValueError, match="source group"):
        inner_choices(replace(table, group=np.full(300, "same")), "rule: mean score")


# --- answers ----------------------------------------------------------------------------------


def test_lines_are_copied_whole_from_one_method() -> None:
    a, b = answer(SPLIT, "M0+"), answer([SPLIT[0]])
    one, two = decide(a, b, -0.1), decide(a, b, 0.1)
    assert one.tables == a.tables and one.decision == "fallback"
    assert one.reason == "low_structural_confidence"
    assert two.tables == b.tables and two.decision == "accepted"
    nothing = replace(b, tables=(), decision="failed", reason="extraction_failed")
    assert decide(a, nothing, 0.1).tables == a.tables


@pytest.mark.parametrize("kind", routing.JUDGES)
def test_judge_gives_shares_and_survives_one_class(kind) -> None:
    x, known = invented()
    choice = (x[:, columns([SCORE])[0]] > 0.6).astype(int)
    judge = fit_judge(kind, x, choice, known)(x[:9], choice[:9])
    assert judge.shape == (9, 3) and (judge >= 0).all() and (judge <= 1).all()
    assert (judge[:, 2] == 0).all()  # no severe failure was ever seen


# --- oracles ----------------------------------------------------------------------------------


def line(*places: float) -> list[tuple[float, float]]:
    return [(p, p) for p in places]


def test_kinds_of_error() -> None:
    true = line(0, 0.2, 0.5, 1)
    found = errors(true, line(0, 0.2, 0.205, 0.54, 0.8, 1))
    assert (found["hits"], found["displaced"], found["duplicate"]) == (3, 1, 1)
    assert (found["additional"], found["missing"]) == (1, 0)
    assert errors(true, [])["missing"] == 4


def test_duplicates_do_not_raise_the_oracle() -> None:
    real = GroundTruth("q", 1500, 1100, tables([SPLIT[0]]))
    half = [SPLIT[0][0], *SPLIT[0][2:]]
    doubled = [half[0], half[1], half[1] + 1, *half[2:]]
    a = page_oracle(real, answer([half]), answer([half]))
    b = page_oracle(real, answer([half]), answer([doubled]))
    assert a["hits both +0%"] == b["hits both +0%"] == len(half)
    assert a["structure both +0%"] == 0


def test_two_halves_of_the_truth_make_a_whole() -> None:
    real, lines = GroundTruth("q", 1500, 1100, tables([SPLIT[0]])), SPLIT[0]
    a, b = answer([[lines[0], *lines[2:]]]), answer([[*lines[:3], *lines[4:]]])
    found = page_oracle(real, a, b)
    assert found["F1 both +0%"] == 1 and found["structure both +0%"] == 1
    assert found["F1 M0+ +0%"] < 1 and found["F1 M2-5 +0%"] < 1
    wrong = page_oracle(real, answer(SPLIT), answer(SPLIT))  # nobody has one table
    assert wrong["structure both +0%"] == 0
