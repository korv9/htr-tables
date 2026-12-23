"""M4 on invented lines."""

import itertools
from pathlib import Path

import numpy as np
import pytest

from htr_tables import fusion, fusion_oracle, fusion_study, separators
from htr_tables.baselines import Diagnosis, Line
from htr_tables.contracts import Boundary, GroundTruth, Prediction, Table
from htr_tables.fusion import LEFT, RIGHT, Graph, M4Params, best_path, build, draw, fuse, value_of
from htr_tables.layouts import Layout
from htr_tables.metrics import score_page
from htr_tables.rulings import BANDS, WIDTH

LAYOUT = Layout("p", (1200, 800), np.array([]), np.array([]), 0.1, 0.9, (0.0, 0.0))


def table(*x: float) -> Table:
    top, bottom = 80.0, 720.0
    a, *inner, b = (v * 1200 for v in x)
    return Table(
        ((a, top), (b, top), (b, bottom), (a, bottom)),
        tuple(Boundary((v, top), (v, bottom)) for v in inner),
    )


def seen(*x: float) -> tuple[Diagnosis, np.ndarray]:
    """Upright rulings at these places."""
    image = np.zeros((BANDS, WIDTH))
    for v in x:
        image[:, round(v * WIDTH)] = 1
    lines = [Line(v * WIDTH, 0.0, 1.0, 0.0, 0.0, True, "") for v in x]
    return Diagnosis(lines=lines), image


def graph(plain: list[Table], placed: list[list[Table]], marks: tuple, score: float) -> Graph:
    diagnosis, image = seen(*marks)
    answers = {"M0+": plain, "M2-5": placed[0] if placed else [], "M3": plain}
    return build(LAYOUT, diagnosis, plain, placed, score, image, answers, 0.006)


def random_graph(rng: np.random.Generator, n: int) -> Graph:
    x = np.sort(rng.random(n))
    roles = (rng.random((4, n, 3)) < 0.4).astype(float)
    pairs = list(itertools.combinations(range(n), 2))
    votes = tuple(tuple(p for p in pairs if rng.random() < 0.2) for _ in range(4))
    empty: tuple = ((),) * 4
    return Graph(x, np.zeros(n), rng.random(n), rng.random(n), x > 2, roles, votes, empty, 0.6)


def every_path(n: int, tables: int) -> list[tuple[tuple[int, ...], ...]]:
    """All ways to choose tables from left to right; a side may be shared by two tables."""
    whole = [c for k in range(2, n + 1) for c in itertools.combinations(range(n), k)]
    if tables == 1:
        return [(c,) for c in whole]
    return [(a, b) for a in whole for b in whole if a[-1] <= b[0]]


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("tables", [1, 2])
def test_no_other_path_is_worth_more(seed: int, tables: int) -> None:
    g = random_graph(np.random.default_rng(seed), 6)
    p = M4Params(price=0.8, narrow=0.5)
    path, total = best_path(g, p, tables)
    assert total == pytest.approx(max(value_of(q, g, p) for q in every_path(6, tables)))
    assert value_of(path, g, p) == pytest.approx(total)
    assert len(path) == tables


def test_references_add_a_line_that_m0_missed_and_drop_one_it_invented() -> None:
    true = (0.1, 0.2, 0.4, 0.7, 0.9)
    plain = [table(0.1, 0.2, 0.55, 0.7, 0.9)]  # 0.4 missing, 0.55 is a stroke of ink
    diagnosis, image = seen(*true)
    image[: BANDS // 2, round(0.55 * WIDTH)] = 1
    diagnosis.lines.append(Line(0.55 * WIDTH, 0.0, 0.5, 0.0, 0.0, True, ""))
    placed = [[table(*(v + d for v in true))] for d in (0.002, -0.002, 0.003, 0.0, 0.001)]
    g = build(LAYOUT, diagnosis, plain, placed, 0.8, image, {"M3": plain}, 0.006)
    path, gain = fuse(g, M4Params(own=0.0, neighbours=2.0, price=1.8))
    assert path is not None and gain > 0
    drawn = draw(path, g, LAYOUT, plain)
    truth = GroundTruth("p", 1200, 800, (table(*true),))
    assert score_page(truth, Prediction("p", 1200, 800, "M4", "R", tuple(drawn))).structure_right


def test_without_trust_the_references_cannot_change_the_columns() -> None:
    plain = [table(0.1, 0.3, 0.5, 0.9)]
    other = [[table(0.15, 0.6, 0.8)]] * 5
    g = graph(plain, other, (0.1, 0.3, 0.5, 0.9), 0.2)
    path, _ = fuse(g, M4Params(own=0.5, neighbours=2.0, price=1.3, votes=1.0))
    assert path == g.answers["M3"]


def test_margin_keeps_the_answer_of_m3() -> None:
    plain = [table(0.1, 0.2, 0.9)]
    g = graph(plain, [[table(0.1, 0.2, 0.5, 0.9)]] * 5, (0.1, 0.2, 0.5, 0.9), 0.9)
    assert fuse(g, M4Params())[0] is not None
    assert fuse(g, M4Params(margin=100.0))[0] is None


def test_two_sides_at_the_fold_stay_two_lines() -> None:
    plain = [table(0.1, 0.3, 0.495), table(0.5, 0.7, 0.9)]
    g = graph(plain, [], (0.1, 0.3, 0.5, 0.7, 0.9), 0.0)
    left, right = g.answers["M0+"]
    assert left[-1] != right[0]
    path, _ = fuse(g, M4Params())
    assert path is not None and len(path) == 2


def test_union_and_single_stay_inside_the_tables_of_their_frame() -> None:
    plain = [table(0.1, 0.3, 0.9)]
    g = graph(plain, [[table(0.05, 0.6, 0.95)]] * 5, (0.05, 0.1, 0.3, 0.6, 0.9, 0.95), 0.9)
    for kind in ("union", "single"):
        path, _ = fuse(g, M4Params(kind=kind))
        assert path is not None
        assert g.x[path[0][0]] == pytest.approx(0.1) and g.x[path[0][-1]] == pytest.approx(0.9)
    path, _ = fuse(g, M4Params(kind="union"))
    assert path is not None and len(path[0]) == 4


def test_empty_page_and_page_without_references() -> None:
    nothing = graph([], [], (), 0.0)
    assert fuse(nothing, M4Params())[0] is None
    base = Prediction("p", 1200, 800, "M3", "R", decision="failed", reason="extraction_failed")
    assert fusion_study.finish(nothing, M4Params(), LAYOUT, base).tables == ()
    plain = [table(0.1, 0.5, 0.9)]
    path, _ = fuse(graph(plain, [], (0.1, 0.5, 0.9), 0.0), M4Params())
    assert path is not None and len(path[0]) == 3


def test_support_follows_a_slanted_line_and_its_breaks() -> None:
    image = np.zeros((BANDS, WIDTH))
    centres = (np.arange(BANDS) + 0.5) * 800 / BANDS
    for row, y in enumerate(centres):
        if row != 12:
            image[row, round(600 + 0.05 * (y - 400))] = 1
    covered, longest = fusion.support_at(image, LAYOUT, 0.5, 0.05)
    assert 0.9 < covered < 1 and 0.4 < longest < covered
    assert fusion.support_at(image, LAYOUT, 0.8, 0.05) == (0.0, 0.0)


def test_listed_settings() -> None:
    listed = fusion_study.configurations()
    assert len(listed) <= 50 and len(set(listed.values())) == len(listed)
    assert {fusion_study.family(n) for n in listed} == set(fusion_study.FAMILIES)
    assert LEFT != RIGHT


def test_a_richer_family_must_win_by_a_step() -> None:
    assert fusion_study.simplest_good({"M4a, x": 0.8, "M4b, x": 0.804, "M4c, x": 0.804}) == "M4a, x"
    assert fusion_study.simplest_good({"M4a, x": 0.8, "M4b, x": 0.806, "M4c, x": 0.82}) == "M4c, x"


def test_the_choice_of_m3_for_the_outer_fold_is_not_an_inner_one() -> None:
    kept = {
        "selected": dict.fromkeys(range(5), "r"),
        "gains": {"r": np.array([7.0])},
        "inner gains": {(h, "r"): np.array([float(h)]) for h in range(5)},
    }
    assert fusion_study.m3_gains(0, 2, kept) == {0: 0.0, 1: 1.0, 2: 7.0, 3: 3.0, 4: 4.0}


# --- oracle ----------------------------------------------------------------------------------


def test_the_oracle_draws_the_page_only_if_every_line_is_in_the_pool() -> None:
    truth = GroundTruth("p", 1200, 800, (table(0.1, 0.3, 0.5, 0.9),))
    plain = [table(0.1, 0.3, 0.9)]
    g = graph(plain, [[table(0.1, 0.5, 0.7, 0.9)]] * 3, (0.1, 0.3, 0.9), 0.8)
    far = separators.distances(truth, g, LAYOUT)
    own, everything = g.roles[0].any(1), np.ones(len(g.x), bool)
    assert not fusion_oracle.drawn_ceiling(truth, g, LAYOUT, [plain], own, far)
    assert fusion_oracle.drawn_ceiling(truth, g, LAYOUT, [plain], everything, far)
    found = separators.partners(far[0], own)
    assert found.count(-1) == 1 and g.x[found[1]] == pytest.approx(0.3)


def test_nothing_imports_the_oracle_and_the_method_reads_no_annotation() -> None:
    folder = Path(fusion.__file__).parent
    for path in folder.glob("*.py"):
        if path.stem != "fusion_oracle":
            assert "fusion_oracle" not in path.read_text(encoding="utf-8"), path.name
    text = Path(fusion.__file__).read_text(encoding="utf-8")
    for name in ("GroundTruth", "truths", "metrics", "forms", "benchmark"):
        assert name not in text.split('"""', 2)[2]
