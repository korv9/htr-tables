import pytest

from htr_tables.geometry import (
    UNIT,
    area,
    check_quad,
    crop,
    from_quad,
    intersection,
    iou,
    normalise_page,
)

LEANING = ((1210.0, 340.0), (4080.0, 402.0), (4031.0, 5870.0), (1155.0, 5795.0))
POINTS = [(0.0, 0.0), (1210.0, 340.0), (9503.5, 17.25), (2500.0, 6999.0)]


def rectangle(x0, y0, x1, y1):
    return ((x0, y0), (x1, y0), (x1, y1), (x0, y1))


@pytest.mark.parametrize(
    "transform",
    [
        crop(137.0, 42.0),
        normalise_page(9504, 7000),
        from_quad(LEANING, uses_reference=False),
        from_quad(LEANING, uses_reference=False, size=(1200, 2000)),
        crop(1210.0, 340.0).inverse().then(from_quad(LEANING, uses_reference=False)),
    ],
    ids=["crop", "page", "table", "rectified", "crop to table"],
)
def test_round_trip_is_exact_to_a_millionth_of_a_pixel(transform):
    back = transform.inverse().apply(transform.apply(POINTS))
    for (x, y), (u, v) in zip(POINTS, back, strict=True):
        assert (u, v) == pytest.approx((x, y), abs=1e-6)


def test_known_positions():
    assert crop(10, 20).apply([(15, 20)]) == [(5, 0)]
    assert normalise_page(200, 100).apply([(50, 100)]) == [(0.25, 1.0)]
    corners = from_quad(LEANING, uses_reference=False).apply(LEANING)
    for found, expected in zip(corners, UNIT, strict=True):
        assert found == pytest.approx(expected, abs=1e-9)
    straight = from_quad(rectangle(100, 200, 300, 600), uses_reference=False, size=(50, 80))
    assert straight.apply([(200, 400)])[0] == pytest.approx((25, 40))


def test_frames_must_fit_and_history_is_kept():
    to_crop = crop(10, 20)
    chain = to_crop.inverse().then(normalise_page(200, 100))
    assert (chain.source, chain.target) == ("crop", "page")
    assert chain.steps == ("inverse of crop at (10, 20)", "divide by (200, 100)")
    with pytest.raises(ValueError, match="cannot go from frame 'crop'"):
        to_crop.then(normalise_page(200, 100))


def test_use_of_annotated_coordinates_follows_through_every_step():
    annotated = from_quad(LEANING, uses_reference=True)
    assert annotated.inverse().uses_reference
    assert annotated.inverse().then(normalise_page(10, 10)).uses_reference
    assert not from_quad(LEANING, uses_reference=False).inverse().uses_reference


def test_overlap():
    square = rectangle(0, 0, 10, 10)
    assert area(square) == 100
    assert iou(square, square) == 1
    assert intersection(square, rectangle(5, 5, 15, 15)) == 25
    assert iou(square, rectangle(5, 5, 15, 15)) == pytest.approx(25 / 175)
    assert iou(square, rectangle(10, 0, 20, 10)) == 0
    assert iou(square, rectangle(2, 2, 4, 4)) == pytest.approx(0.04)
    diamond = ((5, 0), (10, 5), (5, 10), (0, 5))
    assert iou(square, diamond) == pytest.approx(0.5)
    assert iou(diamond, square) == pytest.approx(0.5)


@pytest.mark.parametrize(
    "quad",
    [
        ((0, 0), (0, 10), (10, 10), (10, 0)),  # anticlockwise
        ((0, 0), (10, 0), (10, 0), (0, 10)),  # two equal corners
        ((0, 0), (10, 10), (10, 0), (0, 10)),  # crosses itself
        ((0, 0), (10, 0), (float("nan"), 10), (0, 10)),
    ],
)
def test_bad_outlines_are_refused(quad):
    with pytest.raises(ValueError, match="outline"):
        check_quad(quad)
