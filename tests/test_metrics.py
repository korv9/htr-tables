"""Scores of synthetic pages against values worked out by hand.

The reference table is 1000 pixels wide with boundaries at 0, 100, 300, 600 and 1000, so a
tolerance of 2% is 20 pixels.
"""

import json
import math

import numpy as np
import pytest

from htr_tables.contracts import (
    Boundary,
    GroundTruth,
    Prediction,
    Table,
    prediction_from_dict,
    read_predictions,
    to_dict,
)
from htr_tables.geometry import from_quad
from htr_tables.metrics import (
    check_fallback,
    evaluate,
    match,
    risk_coverage,
    score_page,
    selective,
    summarise,
)

LINES = (0, 100, 300, 600, 1000)


def table(*xs, y0=0.0, y1=500.0):
    left, *internal, right = xs
    return Table(
        ((left, y0), (right, y0), (right, y1), (left, y1)),
        tuple(Boundary((x, y0), (x, y1)) for x in internal),
    )


def truth(*tables, page="p"):
    return GroundTruth(page, 3000, 1000, tables)


def guess(*tables, page="p", **kwargs):
    return Prediction(page, 3000, 1000, "m", "R", tables, **kwargs)


def score(true, found):
    return score_page(truth(*true), guess(*found))


PERFECT = table(*LINES)


def test_perfect():
    s = score([PERFECT], [PERFECT])
    assert [s.f1(t) for t in (0.01, 0.02, 0.03)] == [1, 1, 1]
    assert s.structure_right and s.columns_right and s.table_count_right
    assert s.overlaps == (1.0,) and s.displacements == (0, 0, 0, 0, 0)


@pytest.mark.parametrize(
    ("lines", "expected", "missing", "additional"),
    [
        ((0, 100, 600, 1000), 8 / 9, 1, 0),  # one missing
        ((0, 100, 200, 300, 600, 1000), 10 / 11, 0, 1),  # one additional
        ((0, 100, 100, 300, 600, 1000), 10 / 11, 0, 1),  # one drawn twice
        ((0, 90, 110, 300, 600, 1000), 10 / 11, 0, 1),  # one line hedged on both sides
        ((0, 200, 450, 800, 1000), 4 / 10, 3, 3),  # right number, wrong places
        ((0, 1000), 4 / 7, 3, 0),  # outline only
    ],
)
def test_lines_of_one_table(lines, expected, missing, additional):
    s = score([PERFECT], [table(*lines)])
    assert s.f1() == pytest.approx(expected)
    assert (s.missing, s.additional) == (missing, additional)
    assert not s.structure_right
    assert s.columns_right == (len(lines) == len(LINES))


def test_uniform_shift_passes_only_where_the_tolerance_allows():
    s = score([PERFECT], [table(*(x + 15 for x in LINES))])
    assert [s.f1(t) for t in (0.01, 0.02, 0.03)] == [0, 1, 1]
    assert s.displacements == pytest.approx([0.015] * 5)
    assert s.overlaps[0] == pytest.approx(985 / 1015)
    s = score([PERFECT], [table(*(x + 25 for x in LINES))])
    assert [s.f1(t) for t in (0.01, 0.02, 0.03)] == [0, 0, 1]
    assert not s.structure_right


def test_limit_of_the_tolerance_counts():
    assert score([PERFECT], [table(*(x + 20 for x in LINES))]).f1() == 1
    assert score([PERFECT], [table(*(x + 20.1 for x in LINES))]).f1() == 0


def test_wrong_table_width():
    s = score([PERFECT], [table(*(x * 1.1 for x in LINES))])  # off by 0, 10, 30, 60, 100
    assert [s.f1(t) for t in (0.01, 0.02, 0.03)] == pytest.approx([0.4, 0.4, 0.6])
    assert s.columns_right and not s.structure_right


def test_high_f1_does_not_hide_a_wrong_count():
    many = [50 * i for i in range(21)]
    s = score([table(*many)], [table(*sorted([*many, 525]))])
    assert s.f1() == pytest.approx(42 / 43)
    assert not s.columns_right and not s.structure_right


def slanted(top, bottom):
    return Table(PERFECT.outline, (Boundary((top, 0), (bottom, 500)),))


@pytest.mark.parametrize(
    ("line", "displacement"),
    [((300, 320), 0.0), ((310, 310), 0.01), ((300, 300), 0.02), ((320, 300), 0.02)],
)
def test_slanted_lines_differ_by_their_largest_distance(line, displacement):
    s = score([slanted(300, 320)], [slanted(*line)])
    assert s.f1() == 1
    assert max(s.displacements) == pytest.approx(displacement)
    assert score([slanted(300, 360)], [slanted(330, 330)]).f1() == pytest.approx(4 / 6)


def test_a_short_line_is_judged_by_where_it_leads():
    short = Table(PERFECT.outline, (Boundary((300, 100), (303, 150)),))  # 2.4% off at the bottom
    s = score([table(0, 300, 1000)], [short])
    assert s.f1() == pytest.approx(4 / 6)


LEFT, RIGHT = table(0, 100, 300, 600), table(600, 800, 1000)


def test_multiple_tables():
    s = score([LEFT, RIGHT], [RIGHT, LEFT])  # order does not matter
    assert s.f1() == 1 and s.structure_right
    s = score([LEFT, RIGHT], [LEFT])  # 4 of 7 lines
    assert s.f1() == pytest.approx(8 / 11)
    assert (s.tables_detected, s.overlaps) == (1, (1.0, 0.0))
    s = score([LEFT], [LEFT, table(1500, 1700, 2000)])  # 3 lines too many
    assert s.f1() == pytest.approx(8 / 11)
    assert not s.columns_right and not s.table_count_right


def test_table_across_an_opening_that_is_split_or_merged():
    split = score([PERFECT], [LEFT, table(600, 1000)])  # 4 hits, 6 found, 5 true
    assert split.f1() == pytest.approx(8 / 11)
    merged = score([LEFT, RIGHT], [table(0, 100, 300, 600, 800, 1000)])  # 4 hits, 6 found, 7 true
    assert merged.f1() == pytest.approx(8 / 13)
    for s in (split, merged):
        assert s.tables_detected == 1
        assert not s.table_count_right and not s.structure_right


def test_nothing_found():
    for s in (
        score([PERFECT], []),
        score_page(truth(PERFECT), None),
        score([PERFECT], [table(2000, 2100, 2300, 2600, 3000)]),  # right shape, wrong place
    ):
        assert (s.f1(), s.tables_detected, s.structure_right) == (0, 0, False)
        assert s.missing == 5
    assert score_page(truth(PERFECT), None).status == "missing"


def test_page_without_tables():
    assert score([], []).f1() == 1
    assert score([], []).structure_right
    assert score([], [PERFECT]).f1() == 0


# --- Attempts to cheat ------------------------------------------------------------------------


@pytest.mark.parametrize("number", [25, 50, 100, 1000])
def test_flooding_the_table_with_lines_does_not_pay(number):
    grid = table(*np.linspace(0, 1000, number + 1).tolist())
    s = score([PERFECT], [grid])
    assert s.f1() <= 2 * 5 / (number + 1 + 5)
    assert s.f1() < score([PERFECT], [table(0, 300, 600, 1000)]).f1()


def test_one_line_cannot_serve_two_boundaries():
    s = score([table(0, 490, 510, 1000)], [table(0, 500, 1000)])
    assert s.hits == (3, 3, 3) and s.f1() == pytest.approx(6 / 7)


def test_copies_of_a_table_cost():
    s = score([PERFECT], [PERFECT] * 10)
    assert s.f1() == pytest.approx(10 / 55)
    assert summarise([s])["table precision micro"] == pytest.approx(0.1)


def test_perfect_lines_in_a_giant_outline_still_lose():
    giant = Table(((-5e4, -5e4), (5e4, -5e4), (5e4, 5e4), (-5e4, 5e4)), PERFECT.boundaries)
    s = score([PERFECT], [giant])
    assert s.f1() == pytest.approx(10 / 12) and s.tables_detected == 0 and not s.structure_right


def test_flat_or_far_lines_match_nothing():
    odd = (Boundary((0, 250), (1000, 250.0000001)), Boundary((1e300, 0), (1e300, 1)))
    s = score([PERFECT], [Table(PERFECT.outline, odd)])
    assert s.f1() == pytest.approx(4 / 9)


def test_unanswered_and_unreadable_pages_count_as_zero(tmp_path):
    truths = [truth(PERFECT, page=p) for p in "abcd"]
    good, bad = to_dict(guess(PERFECT, page="a")), to_dict(guess(PERFECT, page="b"))
    bad["tables"][0]["internal"][0]["top"] = [math.nan, 0]
    path = tmp_path / "run.jsonl"
    path.write_text("\n".join(map(json.dumps, (good, bad))))
    predictions, invalid = read_predictions(path)
    wrong_size = Prediction("c", 10, 10, "m", "R", (PERFECT,))
    result = evaluate(truths, [*predictions, wrong_size], invalid)
    assert [s.status for s in result.scores] == ["ok", "invalid", "invalid", "missing"]
    assert summarise(result.scores)["boundary F1 @2%"] == 0.25


def test_runs_cannot_be_mixed_or_padded():
    truths = [truth(PERFECT, page=p) for p in "ab"]
    a = guess(PERFECT, page="a")
    oracle = Prediction("b", 3000, 1000, "m", "O-box", (PERFECT,), uses_reference=True)
    for predictions, message in (
        ([a, a], "more than one"),
        ([a, guess(page="z")], "outside"),
        ([a, oracle], "one setting"),
        ([], "no readable"),
    ):
        with pytest.raises(ValueError, match=message):
            evaluate(truths, predictions)


@pytest.mark.parametrize(
    "change",
    [
        {"uses_reference": True},
        {"setting": "X"},
        {"decision": "fallback"},
        {"reason": "unknown_template"},
        {"decision": "failed", "reason": "extraction_failed"},
        {"confidence": math.inf},
        {"surprise": 1},
        {"tables": [{"outline": [[0, 0], [1, 0], [1, 1]], "internal": []}]},
    ],
)
def test_records_that_break_the_contract(change):
    good = to_dict(guess(PERFECT))
    assert prediction_from_dict(good) == guess(PERFECT)
    with pytest.raises(ValueError):
        prediction_from_dict(good | change)


# --- Invariance -------------------------------------------------------------------------------


def test_equivalent_coordinates_give_the_same_score():
    rng = np.random.default_rng(1)
    base = score([LEFT, RIGHT], [table(0, 110, 290, 420, 600), table(590, 800, 1010)])
    assert 0 < base.f1() < 1
    for _ in range(50):
        corners = [(0, 0), (1000, 0), (1000, 500), (0, 500)]
        moved = [
            (x * 2 + a, y * 3 + b)
            for (x, y), (a, b) in zip(corners, rng.uniform(-60, 60, (4, 2)), strict=True)
        ]
        tilt = from_quad(tuple(corners), uses_reference=False).then(
            from_quad(tuple(moved), uses_reference=False).inverse()
        )

        def move(t, tilt=tilt):
            return Table(
                tuple(tilt.apply(t.outline)),
                tuple(Boundary(*tilt.apply([b.top, b.bottom])) for b in t.internal),
            )

        found = [move(table(0, 110, 290, 420, 600)), move(table(590, 800, 1010))]
        s = score([move(LEFT), move(RIGHT)], found)
        assert s.hits == base.hits
        assert s.displacements == pytest.approx(base.displacements, abs=1e-9)


def test_matching_is_the_best_in_order():
    def brute(a, b, tolerance):
        if not a or not b:
            return 0, 0.0
        options = [brute(a[1:], b, tolerance), brute(a, b[1:], tolerance)]
        gap = max(abs(a[0][0] - b[0][0]), abs(a[0][1] - b[0][1]))
        if gap <= tolerance:
            count, cost = brute(a[1:], b[1:], tolerance)
            options.append((count + 1, cost - gap))
        return max(options)

    rng = np.random.default_rng(0)
    for _ in range(200):
        a, b = (sorted(map(tuple, rng.random((n, 2)).tolist()), key=sum) for n in (4, 5))
        found = match(a, b, 0.3)
        count, cost = brute(a, b, 0.3)
        assert len(found) == count
        assert sum(found) == pytest.approx(-cost)


# --- Aggregation, fallback and abstention -----------------------------------------------------


def test_time_is_reported_with_the_number_of_pages_that_have_one():
    timed = score_page(truth(PERFECT), guess(PERFECT, seconds=2.0))
    result = summarise([timed, score([PERFECT], [PERFECT])])
    assert (result["median seconds"], result["pages with a time"]) == (2.0, 1)


def test_macro_and_micro_differ():
    small = score([table(0, 1000)], [table(0, 1000)])  # 1.0 on 2 lines
    large = score([table(*range(0, 1001, 100))], [table(0, 1000)])  # 2 of 11 lines
    result = summarise([small, large])
    assert result["boundary F1 @2%"] == pytest.approx((1 + 4 / 13) / 2)
    assert result["boundary F1 micro"] == pytest.approx(8 / 17)


def run(name, tables, decisions=None):
    predictions = []
    for page, found in zip("abcd", tables, strict=True):
        decision, reason = (decisions or {}).get(page, ("direct", ""))
        predictions.append(
            Prediction(page, 3000, 1000, name, "R", found, decision=decision, reason=reason)
        )
    return predictions


def test_fallback_and_failure_stay_in_the_main_result():
    truths = [truth(PERFECT, page=p) for p in "abcd"]
    half = (table(0, 1000),)  # F1 4/7
    baseline = run("M0+", [half, half, half, ()])
    system = run(
        "M3",
        [(PERFECT,), half, half, ()],
        {
            "a": ("accepted", ""),
            "b": ("fallback", "unknown_template"),
            "c": ("fallback", "low_structural_confidence"),
            "d": ("failed", "extraction_failed"),
        },
    )
    check_fallback(system, baseline)
    ours, theirs = evaluate(truths, system), evaluate(truths, baseline)
    result = selective(ours, theirs)
    assert result["coverage"] == 0.25
    assert result["system, accepted pages"] == 1
    assert result["baseline, accepted pages"] == pytest.approx(4 / 7)
    assert result["system, all pages"] == pytest.approx((1 + 4 / 7 + 4 / 7) / 4)
    rates = summarise(ours.scores)
    assert (rates["accepted"], rates["fallback"], rates["failed, missing or invalid"]) == (
        0.25,
        0.5,
        0.25,
    )
    assert rates["reason: unknown_template"] == rates["reason: extraction_failed"] == 0.25
    with pytest.raises(ValueError, match="fallback differs"):
        check_fallback(
            run("M3", [(PERFECT,)] * 4, {"b": ("fallback", "candidate_rejected")}), baseline
        )


def test_risk_coverage():
    curve = risk_coverage([1.0, 0.8, 0.2], [0.5, 0.5, 0.5], [0.9, 0.6, 0.1])
    assert [p["coverage"] for p in curve] == pytest.approx([1 / 3, 2 / 3, 1])
    assert [p["risk of accepted"] for p in curve] == pytest.approx([0, 0.1, 1 / 3])
    assert [p["risk of the complete system"] for p in curve] == pytest.approx(
        [1 / 3, 7 / 30, 1 / 3]
    )
    constant = risk_coverage([1.0, 0.0], [0.5, 0.5], [0.7, 0.7])  # no order to exploit
    assert [p["coverage"] for p in constant] == [1]
