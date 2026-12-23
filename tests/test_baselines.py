import ast
import inspect
from dataclasses import fields, replace
from pathlib import Path

import cv2
import numpy as np
import pytest
from drawing import page, rule, table, truth, writing

from htr_tables import baselines, rulings
from htr_tables.baselines import M0Params, M0PlusParams, agreement, predict
from htr_tables.contracts import GroundTruth, Prediction
from htr_tables.metrics import PageScore, score_page

COLUMNS = [200.0, 330, 420, 700, 760, 1180, 1300]  # the halves do not repeat each other
BOTH = pytest.mark.parametrize("params", [M0Params(), M0PlusParams()], ids=["M0", "M0+"])


@pytest.fixture
def run(tmp_path: Path):
    def predicted(image: np.ndarray, params: M0Params | M0PlusParams | None = None) -> Prediction:
        path = tmp_path / "page.png"
        path.write_bytes(cv2.imencode(".png", image)[1].tobytes())
        return predict(path, "synthetic", params or M0PlusParams())[0]

    return predicted


def score(true: GroundTruth, prediction: Prediction) -> PageScore:
    return score_page(true, prediction)


@BOTH
def test_clean_table_in_original_pixels(run, params) -> None:
    image = page()
    true = truth(image, table(image, COLUMNS))
    result = score(true, run(image, params))
    assert result.structure_right
    assert result.f1(0.01) == 1
    assert max(result.displacements) < 0.005


@BOTH
@pytest.mark.parametrize("scale", [0.5, 1, 2.5])
def test_any_resolution(run, params, scale: float) -> None:
    image = page()
    drawn = table(image, COLUMNS)
    size = (round(1500 * scale), round(1100 * scale))
    found = run(cv2.resize(image, size, interpolation=cv2.INTER_AREA), params)
    assert (found.width, found.height) == size
    xs = [line.top[0] / scale for line in found.tables[0].boundaries]
    assert xs == pytest.approx([line.top[0] for line in drawn.boundaries], abs=5)


def test_no_leftward_bias(run) -> None:
    """A thick ruling has a flat maximum; the answer must be its middle, not its left end."""
    image = page()
    drawn = table(image, COLUMNS)
    for line in drawn.boundaries:
        rule(image, line.top, line.bottom, thick=7)
    found = run(image).tables[0]
    shifts = [a.top[0] - b.top[0] for a, b in zip(found.boundaries, drawn.boundaries, strict=True)]
    assert abs(np.mean(shifts)) < 1.0


def test_broken_and_faded_rulings(run) -> None:
    image = page()
    true = truth(image, table(image, COLUMNS, ink=185))
    for y in range(170, 1000, 120):
        image[y : y + 35, 150:1350] = 215
    assert score(true, run(image)).structure_right


@BOTH
def test_uneven_light(run, params) -> None:
    image = page()
    true = truth(image, table(image, COLUMNS))
    light = np.linspace(0.45, 1.0, image.shape[1])
    image = (image * light).astype(np.uint8)
    assert score(true, run(image, params)).f1() == 1


def test_slanted_table(run) -> None:
    image = page()
    true = truth(image, table(image, COLUMNS, slope=0.03))
    assert score(true, run(image)).structure_right
    without = score(true, run(image, replace(M0PlusParams(), tilted=False)))
    assert without.f1() < 1


def test_handwriting_is_not_a_ruling(run) -> None:
    image = page()
    true = truth(image, table(image, COLUMNS))
    writing(image, (430, 160, 690, 990))
    writing(image, (770, 160, 1170, 990), seed=2)
    assert score(true, run(image)).structure_right


def test_crossed_out_region(run) -> None:
    image = page()
    true = truth(image, table(image, COLUMNS))
    for x in range(780, 980, 20):
        rule(image, (x, 400), (x - 60, 600), ink=60)
    assert score(true, run(image)).structure_right


def test_narrow_and_wide_columns(run) -> None:
    image = page()
    true = truth(image, table(image, [150.0, 185, 220, 900, 930, 1350]))
    assert score(true, run(image)).structure_right


def test_double_ruling_is_one_boundary(run) -> None:
    image = page()
    true = truth(image, table(image, COLUMNS))
    for x in COLUMNS:
        rule(image, (x + 7, 150), (x + 7, 1000))
    assert score(true, run(image)).columns_right


def test_missing_ruling_is_not_invented(run) -> None:
    image = page()
    true = truth(image, table(image, COLUMNS, skip=(3,)))
    result = score(true, run(image))
    assert (result.missing, result.additional) == (1, 0)


@BOTH
def test_two_tables_of_an_opening(run, params) -> None:
    image = page(2000)
    left = table(image, [100.0, 200, 300, 700, 800, 950])
    right = table(image, [1040.0, 1140, 1240, 1640, 1740, 1890])
    assert score(truth(image, left, right), run(image, params)).structure_right


def test_two_different_halves_that_touch_are_one_table(run) -> None:
    image = page(2000)
    true = truth(image, table(image, [100.0, 180, 260, 340, 1000, 1500, 1620, 1890]))
    assert run(image).tables and score(true, run(image)).tables_found == 1


def test_dark_scan_border_is_not_a_table_side(run) -> None:
    image = page(1700, 1200)
    true = truth(image, table(image, [x + 100 for x in COLUMNS]))
    image[:, :90] = image[:, -90:] = 12
    image[:40] = image[-40:] = 12
    assert score(true, run(image)).structure_right


def test_margin_line_outside_the_table(run) -> None:
    """A page edge parallel to the table, with nothing written between them."""
    image = page()
    true = truth(image, table(image, COLUMNS))
    rule(image, (1420, 0), (1420, 1100))
    assert score(true, run(image)).structure_right


def test_open_outer_column(run) -> None:
    """No ruling on the outer side but writing up to the paper edge."""
    image = page()
    true = truth(image, table(image, [2.0, 200, 420, 700, 1180, 1300], skip=(0,)))
    writing(image, (6, 160, 195, 990))
    result = run(image)
    assert score(true, result).columns_right


@BOTH
@pytest.mark.parametrize("kind", ["blank", "writing", "black"])
def test_no_table_is_an_explicit_failure(run, params, kind: str) -> None:
    image = page(paper=0) if kind == "black" else page()
    if kind == "writing":
        writing(image, (100, 100, 1400, 1000))
    result = run(image, params)
    assert result.decision == "failed"
    assert result.reason == "extraction_failed"
    assert not result.tables


def test_unreadable_image_raises(tmp_path: Path) -> None:
    (tmp_path / "x.jpg").write_bytes(b"not an image")
    with pytest.raises(ValueError, match=r"x\.jpg"):
        predict(tmp_path / "x.jpg", "x", M0PlusParams())


def test_diagnosis_explains_every_line(tmp_path: Path) -> None:
    image = page()
    table(image, COLUMNS)
    rule(image, (1420, 0), (1420, 1100))
    (tmp_path / "a.png").write_bytes(cv2.imencode(".png", image)[1].tobytes())
    prediction, seen = predict(tmp_path / "a.png", "a", M0PlusParams())
    assert prediction.seconds and seen.layout == "one table" and not seen.failure
    rejected = [line for line in seen.lines if not line.accepted]
    assert rejected and all(line.reason for line in rejected)
    assert sum(line.accepted for line in seen.lines) == len(prediction.tables[0].boundaries)


def test_same_answer_every_time(run) -> None:
    image = page()
    table(image, COLUMNS, slope=0.01)
    assert run(image).tables == run(image).tables


def test_agreement() -> None:
    assert agreement([0, 1, 4, 10], [100, 110, 140, 200]) == 1
    assert agreement([0, 5, 10], [0, 1, 10]) == 0  # the outer lines do not count
    assert agreement([0, 5, 10], [0, 1, 5, 10]) == pytest.approx(2 / 3)


@pytest.mark.parametrize("module", [baselines, rulings])
def test_automatic_path_cannot_reach_annotations(module) -> None:
    """The modules behind `predict` import nothing that reads truth, pages, forms or folds."""
    allowed = {"htr_tables.contracts", "htr_tables.rulings"}
    tree = ast.parse(inspect.getsource(module))
    names = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    names |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert {n for n in names if n.startswith("htr_tables")} <= allowed
    assert list(inspect.signature(predict).parameters) == ["path", "page_id", "params"]
    settings = {f.name for c in (M0Params, M0PlusParams) for f in fields(c)}
    assert not settings & {"columns", "form", "material", "truth", "outline"}


def test_page_name_does_not_matter(tmp_path: Path) -> None:
    image = page()
    table(image, COLUMNS)
    data = cv2.imencode(".png", image)[1].tobytes()
    found = []
    for name in ("printed_form_7", "hand_drawn_1850"):
        (tmp_path / f"{name}.png").write_bytes(data)
        found.append(predict(tmp_path / f"{name}.png", name, M0PlusParams())[0].tables)
    assert found[0] == found[1]


def test_dense_rows_do_not_cut_the_columns(run) -> None:
    """Every crossing interrupts the bright-on-both-sides test; the gaps must be filled."""
    image = page()
    true = truth(image, table(image, COLUMNS, rows=45))
    assert score(true, run(image)).structure_right
