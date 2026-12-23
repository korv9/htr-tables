import ast
import inspect
from pathlib import Path

import numpy as np
import pytest
from drawing import page, table, truth

import htr_tables
from htr_tables.baseline_report import auroc, failures, spearman
from htr_tables.baseline_study import choose, configurations, criterion
from htr_tables.contracts import Prediction, Table
from htr_tables.metrics import score_page
from htr_tables.nearest_reference import align, nearest, reference, search, signature, transfer
from htr_tables.oracle_study import lines_in_true_box
from htr_tables.rulings import ImageParams, find_masks, shrink, summarise
from htr_tables.splits import PageRecord

ONE = [200.0, 330, 420, 700, 1000, 1300]
OTHER = [200.0, 600, 900, 1100, 1300]


def evidence(image):
    size = (image.shape[1], image.shape[0])
    return summarise(find_masks(shrink(image), size, ImageParams(ridge=True)))


def drawn(columns, **options):
    image = page()
    return image, table(image, columns, **options)


def test_nearest_layout_is_found_and_copied() -> None:
    pool = []
    for name, columns in (("one", ONE), ("other", OTHER)):
        image, true = drawn(columns)
        pool.append(reference(name, evidence(image), true))
    image, true = drawn([0.7 * x + 150 for x in ONE])  # same form, smaller and moved
    found = nearest(signature(evidence(image), true.outline), pool)
    assert found.page_id == "one"
    copied = transfer(found, true.outline, (0.0, 1.0), uses_reference=True)
    guess = Prediction("synthetic", 1500, 1100, "x", "O-box", (copied,), uses_reference=True)
    assert score_page(truth(image, true), guess).structure_right


def test_alignment_repairs_a_wide_outline() -> None:
    image, true = drawn(ONE)
    seen = evidence(image)
    found = reference("one", seen, true)
    wide = ((156.0, 150.0), (1344.0, 150.0), (1344.0, 1000.0), (156.0, 1000.0))  # 4% on each side
    query = signature(seen, wide)
    plain = transfer(found, wide, (0.0, 1.0), uses_reference=False)
    moved = transfer(found, wide, align(query, found), uses_reference=False)
    scores = [
        score_page(truth(image, true), Prediction("synthetic", 1500, 1100, "x", "R", (t,))).f1()
        for t in (plain, moved)
    ]
    assert scores[0] < 0.7 and scores[1] == 1


def test_joint_search_finds_form_and_frame_in_a_much_too_wide_outline() -> None:
    pool = []
    for name, columns in (("other", OTHER), ("one", ONE)):
        image, true = drawn(columns)
        pool.append(reference(name, evidence(image), true))
    image, true = drawn(ONE)
    wide = ((60.0, 150.0), (1440.0, 150.0), (1440.0, 1000.0), (60.0, 1000.0))  # 10% on each side
    query = signature(evidence(image), wide)
    best, sides = search(query, np.stack([r.signature for r in pool]))
    assert pool[best].page_id == "one"
    copied = transfer(pool[best], wide, sides, uses_reference=False)
    guess = Prediction("synthetic", 1500, 1100, "x", "R", (copied,))
    assert score_page(truth(image, true), guess).f1() == 1


def test_lines_in_true_box_keep_only_inner_lines() -> None:
    image, true = drawn(ONE)
    line = {"slope": 0.0, "reason": ""}
    lines = [{**line, "position": x * 0.8} for x in (100, 200, 330, 420, 700, 1000, 1300, 1400)]
    lines.append({**line, "position": 400.0, "reason": "weak_support"})
    result = lines_in_true_box(truth(image, true), lines)
    assert [round(b.top[0]) for b in result[0].internal] == [330, 420, 700, 1000]


def imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}


def test_oracle_code_is_imported_by_nothing() -> None:
    folder = Path(inspect.getfile(htr_tables)).parent
    for path in folder.glob("*.py"):
        assert "htr_tables.oracle_study" not in imports(path), path.name


def test_configurations_stay_within_the_budget() -> None:
    for method in ("M0", "M0+"):
        listed = list(configurations(method).values())
        assert len(listed) <= 50
        assert len(set(listed)) == len(listed)


def record(i: int, fold: int, material: str) -> PageRecord:
    return PageRecord(f"p{i}", "train", material, f"d{i}", f"g{i}", fold)


def test_choice_ignores_the_held_out_fold() -> None:
    image, true = drawn(ONE)
    pages = truth(image, true)
    good = score_page(pages, Prediction("synthetic", 1500, 1100, "x", "R", (true,)))
    bad = score_page(pages, None)
    records = [record(i, i // 2, ("printed", "hand-drawn")[i % 2]) for i in range(4)]
    first, second = [good, good, bad, bad], [bad, bad, good, good]
    assert choose([first, second], records, held_out=0) == 1
    assert choose([first, second], records, held_out=1) == 0
    assert choose([first, second], records, held_out=None) == 0  # tie: first listed


def test_criterion_weighs_materials_equally() -> None:
    assert criterion(np.array([1.0, 1, 1, 0]), np.array([True, True, True, False])) == 0.5


def test_failure_categories() -> None:
    image, true = drawn(ONE)
    pages = truth(image, true)

    def seen(columns, **options) -> set[str]:
        _, found = drawn(columns, **options)
        return failures(pages, Prediction("synthetic", 1500, 1100, "x", "R", (found,)), [])

    assert seen(ONE) == set()
    assert seen([100.0, *ONE]) == {"extra outer border"}
    assert seen(ONE[1:]) == {"missing outer border"}
    assert seen([x for x in ONE if x != 700]) == {"missing internal column"}
    assert seen(sorted([*ONE, 735])) == {"duplicate column line"}
    assert seen(sorted([*ONE, 850])) == {"stray line inside table"}
    assert seen(ONE, top=60) == {"header inside table"}
    halves = tuple(Table(((a, 0), (b, 0), (b, 9), (a, 9))) for a, b in ((0, 5), (6, 11)))
    assert "tables split wrongly" in failures(
        pages, Prediction("synthetic", 1500, 1100, "x", "R", halves), []
    )
    empty = Prediction(
        "synthetic", 1500, 1100, "x", "R", (), decision="failed", reason="extraction_failed"
    )
    assert failures(pages, empty, []) == {"failed localisation"}


def test_rank_statistics() -> None:
    a = np.array([1.0, 2, 2, 4])
    assert spearman(a, a) == pytest.approx(1)
    assert spearman(a, -a) == pytest.approx(-1)
    assert auroc(np.array([1.0, 2, 3, 4]), np.array([False, False, True, True])) == 1
    assert auroc(np.ones(4), np.array([False, False, True, True])) == 0.5
