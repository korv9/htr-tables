import ast
import inspect
from pathlib import Path

import numpy as np
import pytest
from drawing import page, table, truth

import htr_tables
from htr_tables.baselines import M0PlusParams, m0_plus
from htr_tables.contracts import Boundary, Prediction, Table
from htr_tables.joint_retrieval import (
    Index,
    M1Params,
    _fit,
    pair_up,
    retrieve,
    transfer,
)
from htr_tables.layouts import Layout, as_reference, read_layout
from htr_tables.metrics import score_page
from htr_tables.retrieval_study import allowed_rows, configurations, most_frequent
from htr_tables.rulings import find_masks, shrink, summarise
from htr_tables.splits import PageRecord, reference_pool

LEFT = [100, 160, 220, 420, 480, 620, 700]
SPLIT = [[*LEFT], [760 + x - 60 for x in (60, 200, 330, 380, 560, 660)]]  # two tables
WHOLE = [[100, 190, 420, 520, 690, 800, 930, 1010, 1180, 1400]]  # one table over the fold
P = M1Params()


def layout(name: str, lines, strong=1.0, size=(1500, 1100)) -> Layout:
    x = np.array(sorted(lines), float) / size[0]
    return Layout(name, size, x, np.full(len(x), strong), 0.15, 0.9, (0.0, 0.0))


def tables(groups, size=(1500, 1100)) -> tuple[Table, ...]:
    top, bottom = 0.15 * size[1], 0.9 * size[1]
    result = []
    for lines in groups:
        a, b = float(lines[0]), float(lines[-1])
        inner = tuple(Boundary((float(x), top), (float(x), bottom)) for x in lines[1:-1])
        result.append(Table(((a, top), (b, top), (b, bottom), (a, bottom)), inner))
    return tuple(result)


def reference(name: str, groups):
    seen = layout(name, [x for g in groups for x in g])
    return as_reference(seen, tables(groups))


INDEX = Index([reference("split", SPLIT), reference("whole", WHOLE)], P)
ALL = np.ones(2, bool)


def moved(groups, scale: float, shift: float):
    return [[750 + scale * (x - 750) + shift for x in g] for g in groups]


def predicted(query: Layout, index: Index = INDEX) -> tuple[Prediction, object]:
    found = retrieve(index, query, np.ones(len(index.counts), bool))
    assert found.best
    placed = transfer(found.best, index.references[found.best.row], query)
    return Prediction(query.page_id, *query.size, "M1", "R", tuple(placed)), found


def right(groups, query: Layout, index: Index = INDEX) -> bool:
    from htr_tables.contracts import GroundTruth

    guess, _ = predicted(query, index)
    return score_page(
        GroundTruth(query.page_id, *query.size, tables(groups)), guess
    ).structure_right


@pytest.mark.parametrize("scale, shift", [(1, 0), (0.85, 0), (1.2, 0), (1, 120), (0.9, -90)])
@pytest.mark.parametrize("groups", [SPLIT, WHOLE])
def test_scale_and_shift_are_recovered(groups, scale, shift) -> None:
    target = moved(groups, scale, shift)
    assert right(target, layout("q", [x for g in target for x in g]))


def test_table_count_comes_from_the_reference() -> None:
    for groups, count, name in ((SPLIT, 2, "split"), (WHOLE, 1, "whole")):
        guess, found = predicted(layout("q", [x for g in groups for x in g]))
        assert len(guess.tables) == count
        assert guess.references == () and found.best.page_id == name
        other = found.hypothesis(3 - count)  # the competing hypothesis is always kept
        assert other is not None and other.score < found.best.score


@pytest.mark.parametrize("gone", [(0,), (0, 6), (2, 3), (12,)])
def test_missing_rulings_including_outer_ones(gone) -> None:
    lines = [x for g in SPLIT for x in g]
    assert right(SPLIT, layout("q", [x for i, x in enumerate(lines) if i not in gone]))


def test_false_and_doubled_rulings_are_tolerated() -> None:
    lines = [x for g in SPLIT for x in g]
    assert right(SPLIT, layout("q", [*lines, 20, 45, 1470, 1488, 300, 428, 1190]))


def test_cropped_opening_keeps_the_visible_part_in_place() -> None:
    """The left quarter of the opening is cut off; the frame must not shrink to fit."""
    kept = [x - 200 for g in SPLIT for x in g if x > 230]
    guess, found = predicted(layout("q", kept))
    assert found.best.page_id == "split"
    assert found.best.scale == pytest.approx(1, abs=0.03)
    assert guess.tables[1].external[0].top[0] == pytest.approx(SPLIT[1][0] - 200, abs=15)


def test_tables_of_an_opening_may_move_separately() -> None:
    target = [SPLIT[0], [x + 18 for x in SPLIT[1]]]  # a wider fold
    query = layout("q", [x for g in target for x in g])
    worst = []
    for piecewise in (True, False):
        index = Index(INDEX.references, M1Params(piecewise=piecewise))
        placed = [x for t in predicted(query, index)[0].tables for x in _positions(t)]
        wanted = [x for g in target for x in g]
        worst.append(max(abs(a - b) for a, b in zip(placed, wanted, strict=True)))
    assert worst[0] < 3 and worst[1] > 2 * worst[0]


def _positions(table: Table) -> list[float]:
    return [b.top[0] for b in table.boundaries]


def test_too_little_support_is_an_explicit_failure() -> None:
    assert retrieve(INDEX, layout("q", [300, 700]), ALL).failure == "too_few_rulings"
    assert retrieve(INDEX, layout("q", []), ALL).failure == "too_few_rulings"
    assert retrieve(INDEX, layout("q", LEFT), np.zeros(2, bool)).failure == "empty_pool"
    crowd = retrieve(INDEX, layout("q", [10, 11, 12, 13]), ALL)
    assert crowd.best is None and crowd.failure == "too_few_matches"


def test_implausible_scale_is_never_used() -> None:
    small = moved(SPLIT, 0.4, 0)
    found = retrieve(INDEX, layout("q", [x for g in small for x in g]), ALL)
    if found.best:
        assert 1 / P.largest * 0.95 <= found.best.scale <= P.largest * 1.05
        assert found.best.score < 0.8


def test_few_or_bunched_pairs_cannot_stretch_a_table() -> None:
    a = np.array([0.5, 0.501])
    scale, centre = _fit(a, np.array([0.5, 0.508]), np.ones(2), 1.0, 0.5, 0.3)
    assert abs(scale - 1) < 0.05 and abs(centre - 0.5) < 0.01


def test_pairs_are_one_to_one_and_in_order() -> None:
    a, x = np.array([0.1, 0.2, 0.205, 0.5]), np.array([0.101, 0.203, 0.499, 0.501])
    pairs, total = pair_up(a, np.ones(4), x, np.ones(4), 0.01)
    assert len({i for i, _ in pairs}) == len({j for _, j in pairs}) == len(pairs) == 3
    assert pairs == sorted(pairs) and pairs == sorted(pairs, key=lambda p: p[1])
    assert total == pytest.approx(0.9 + 0.8 + 0.9)
    assert pair_up(a, np.ones(4), np.empty(0), np.empty(0), 0.01) == ([], 0.0)


def test_pool_is_respected_and_result_repeats() -> None:
    query = layout("q", [x for g in SPLIT for x in g])
    only = retrieve(INDEX, query, np.array([False, True]))
    assert {m.page_id for m in only.matches} == {"whole"}
    assert retrieve(INDEX, query, ALL) == retrieve(INDEX, query, ALL)


def test_query_name_and_order_of_the_index_do_not_matter() -> None:
    query = layout("q", [x for g in SPLIT for x in g])
    turned = Index(INDEX.references[::-1], P)
    a, b = predicted(query)[0], predicted(query, turned)[0]
    c = predicted(Layout("other", *list(vars(query).values())[1:]))[0]
    assert a.tables == b.tables == c.tables


def test_pools_follow_the_split_rule() -> None:
    records = [
        PageRecord(f"p{i}", "train", "printed", f"d{i}", f"g{i // 2}", (i // 2) % 5)
        for i in range(30)
    ]
    rows = allowed_rows(records)
    for i, r in enumerate(records):
        for held in range(5):
            expected = {p.page_id for p in reference_pool(r, records, held)}
            assert {records[j].page_id for j in np.flatnonzero(rows[i, held])} == expected
            assert not rows[i, held, i]


def test_most_frequent_template_is_the_typical_page_of_the_commonest_pattern() -> None:
    odd = [[*LEFT[:2], 300, *LEFT[3:]], SPLIT[1]]
    pages = [reference("a", odd), reference("b", SPLIT), reference("c", SPLIT)]
    pages.append(reference("d", WHOLE))
    assert most_frequent(pages, np.ones(4, bool)) == 1
    assert most_frequent(pages, np.array([False, False, False, True])) == 3


def test_budget() -> None:
    listed = list(configurations().values())
    assert len(listed) <= 50 and len(set(listed)) == len(listed)


def test_from_pixels_to_columns_on_a_slanted_page() -> None:
    def look(columns, **options):
        image = page()
        true = table(image, columns, **options)
        size = (image.shape[1], image.shape[0])
        params = M0PlusParams()
        _, seen = m0_plus(summarise(find_masks(shrink(image), size, params.image)), params)
        return truth(image, true), read_layout("synthetic", size, seen)

    first = [200.0, 330, 420, 700, 1000, 1300]
    known, seen = look(first)
    other, also = look([200.0, 600, 900, 1100, 1300])
    index = Index([as_reference(also, other.tables), as_reference(seen, known.tables)], P)
    asked, query = look([0.9 * x + 60 for x in first], slope=0.02)
    found = retrieve(index, query, ALL)
    assert found.best and found.best.row == 1
    placed = transfer(found.best, index.references[1], query)
    guess = Prediction("synthetic", asked.width, asked.height, "M1", "R", tuple(placed))
    assert score_page(asked, guess).structure_right


def imports(name: str) -> set[str]:
    path = Path(inspect.getfile(htr_tables)).parent / f"{name}.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}


def test_automatic_path_cannot_reach_annotations_or_oracles() -> None:
    allowed = {"contracts", "rulings", "baselines", "layouts"}
    for name in ("layouts", "joint_retrieval"):
        used = {m.removeprefix("htr_tables.") for m in imports(name) if "htr_tables" in m}
        assert used <= allowed, name
    folder = Path(inspect.getfile(htr_tables)).parent
    for path in folder.glob("*.py"):
        assert "htr_tables.retrieval_oracle" not in imports(path.stem), path.name
