import ast
import inspect
import itertools
from pathlib import Path

import numpy as np
import pytest
from test_joint_retrieval import ALL, INDEX, SPLIT, WHOLE, layout, moved, reference, tables

import htr_tables
from htr_tables.consensus import M2Params, agree, elect, group, medoid, neighbours
from htr_tables.consensus_study import configurations
from htr_tables.joint_retrieval import Index, M1Params, Match, retrieve, transfer

QUERY = layout("q", [x for g in SPLIT for x in g])
FEWER = [[x for x in SPLIT[0] if x != 220], SPLIT[1]]  # one inner boundary not annotated
MORE = [[*SPLIT[0][:-1], 660, 700], SPLIT[1]]
SHIFTED = [SPLIT[0], [x + 6 for x in SPLIT[1]]]


def match(row: int, score: float, count: int = 2) -> Match:
    whole = ((1.0, 0.5),) * count
    return Match(row, f"r{row}", count, score, 1.0, 0.5, whole, 13, (), 0.0, 0.0)


def ask(groups, scores=None, sources=None, **params):
    """Consensus of invented references, best first unless `scores` says otherwise."""
    index = Index([reference(f"r{i}", g) for i, g in enumerate(groups)], M1Params())
    scores = scores or [0.9 - 0.01 * i for i in range(len(groups))]
    found = [match(i, s, len(g)) for i, (s, g) in enumerate(zip(scores, groups, strict=True))]
    sources = sources or [(f"v{i}", f"g{i}") for i in range(len(groups))]
    built, ballot = agree(index, QUERY, found, sources, M2Params(**params))
    return [[round(b.top[0]) for b in t.boundaries] for t in built], ballot


def test_majority_overrules_the_nearest() -> None:
    built, ballot = ask([FEWER, SPLIT, SPLIT, MORE, SPLIT])
    assert built == SPLIT
    assert ballot.representative == (1,) and ballot.share == pytest.approx(0.6)
    assert ballot.groups == 3 and 0 < ballot.entropy < 1


def test_one_neighbour_is_m1() -> None:
    query = layout("q", [x for g in moved(SPLIT, 0.95, 20) for x in g])
    found = retrieve(INDEX, query, ALL)
    built, _ = agree(INDEX, query, found.matches, [("a", "a"), ("b", "b")], M2Params(neighbours=1))
    assert found.best is not None
    assert built == transfer(found.best, INDEX.references[found.best.row], query)


def test_ties_go_to_the_nearest_whatever_the_order_of_the_input() -> None:
    assert ask([FEWER, SPLIT, MORE])[0] == FEWER
    assert ask([FEWER, SPLIT, SPLIT, FEWER])[0] == FEWER
    assert ask([SPLIT, FEWER], scores=[0.5, 0.8])[1].rows == (1, 0)
    assert elect([2, 1, 1, 2], [1.0] * 4)[0] == 2
    results = [ask([SPLIT, MORE, FEWER, SPLIT, WHOLE], neighbours=5) for _ in range(3)]
    assert results[0] == results[1] == results[2]


def test_table_count_is_settled_before_the_pattern() -> None:
    """Three openings with two tables disagree on columns; two agree on one table."""
    groups = [WHOLE, WHOLE, SPLIT, FEWER, MORE]
    assert ask(groups)[0] == SPLIT
    assert ask(groups, steps=False)[0] == WHOLE


def test_a_clearly_better_reference_can_win_a_weighted_vote() -> None:
    scores = [0.9, 0.6, 0.6]
    assert ask([FEWER, SPLIT, SPLIT], scores)[0] == SPLIT
    assert ask([FEWER, SPLIT, SPLIT], scores, vote="score")[0] == SPLIT
    assert ask([FEWER, SPLIT, SPLIT], scores, vote="sharp")[0] == FEWER


def test_one_volume_cannot_outvote_the_others() -> None:
    groups = [FEWER, FEWER, FEWER, SPLIT, SPLIT]
    sources = [("a", "g"), ("a", "g"), ("b", "g"), ("c", "h"), ("d", "i")]
    assert ask(groups, sources=sources)[0] == FEWER
    assert ask(groups, sources=sources, spread="volume")[1].rows == (0, 2, 3, 4)
    built, ballot = ask(groups, sources=sources, spread="group")
    assert built == SPLIT and ballot.rows == (0, 3, 4)


def test_patterns_that_do_not_fit_together_are_never_averaged() -> None:
    built, _ = ask([SPLIT, FEWER, SHIFTED, WHOLE, SHIFTED], median=True)
    assert built == SHIFTED  # median of three openings with the same pattern
    built, _ = ask([SPLIT, FEWER, MORE], median=True)
    assert built == SPLIT  # nothing to average
    far = [SPLIT[0], [x + 60 for x in SPLIT[1]]]
    assert ask([SPLIT, far, far], median=True)[0] == SPLIT  # same counts, other places


def test_medoid_is_the_typical_member() -> None:
    odd = [SPLIT[0], [x + 25 for x in SPLIT[1]]]
    assert ask([odd, SPLIT, SPLIT], pick="medoid")[0] == SPLIT
    assert medoid([np.array([0.0]), np.array([1.0])]) == 0


def test_tight_groups_need_the_same_places() -> None:
    far = [SPLIT[0], [x + 60 for x in SPLIT[1]]]
    placed = [tables(g) for g in (SPLIT, far, SHIFTED, FEWER)]
    assert group(placed, 1500, 0.0) == [0, 0, 0, 1]
    assert group(placed, 1500, 0.02) == [0, 1, 0, 2]


def test_halves_vote_by_themselves_unless_they_collide() -> None:
    other = [SPLIT[0], [*SPLIT[1][:-1], 1400, SPLIT[1][-1] + 50]]
    left = [FEWER[0], other[1]]
    built, ballot = ask([SPLIT, left, [SPLIT[0], other[1]], [FEWER[0], SPLIT[1]], left],
                        halves=True)  # fmt: skip
    assert built == [FEWER[0], other[1]]
    wide = [[*SPLIT[0], 800], SPLIT[1]]
    late = [SPLIT[0], [x + 80 for x in [*SPLIT[1][:-1], 1310, SPLIT[1][-1]]]]
    both = [[*SPLIT[0], 800], late[1]]
    built, _ = ask([wide, late, both], halves=True)
    assert all(a[-1] <= b[0] for a, b in itertools.pairwise(built))
    assert ballot is not None and len(ballot.representative) == 2


def test_doubled_and_missing_boundaries_in_a_minority_are_ignored() -> None:
    double = [[*SPLIT[0][:3], 224, *SPLIT[0][3:]], SPLIT[1]]
    outer = [[60, *SPLIT[0]], SPLIT[1]]
    assert ask([double, SPLIT, SPLIT, outer, FEWER, SPLIT], neighbours=7)[0] == SPLIT
    # Known weakness: equal counts for different reasons support each other, unless places count.
    assert ask([double, SPLIT, outer, SPLIT, FEWER])[0] == double
    assert ask([double, SPLIT, outer, SPLIT, FEWER], tight=0.02)[0] == SPLIT


def test_few_or_no_references() -> None:
    assert ask([SPLIT, FEWER], neighbours=7)[0] == SPLIT
    assert agree(INDEX, QUERY, (), [], M2Params()) == ([], None)
    assert len(neighbours([match(0, 0.9), match(1, 0.5)], [("a", "a")] * 2,
                          M2Params(near=0.1))) == 1  # fmt: skip


def test_budget() -> None:
    listed = list(configurations().values())
    assert len(listed) <= 50 and len(set(listed)) == len(listed)
    assert listed[0] == M2Params() and all(p.neighbours > 1 for p in listed)


def test_method_cannot_reach_annotations_or_oracles() -> None:
    path = Path(inspect.getfile(htr_tables)).parent / "consensus.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    used = {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    ours = {m.removeprefix("htr_tables.") for m in used if "htr_tables" in m}
    assert ours <= {"contracts", "layouts", "joint_retrieval"}
