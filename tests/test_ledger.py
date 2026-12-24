"""The ward ledger reader on invented pages. No archival image is needed.

Pages and cases follow test_ledger_table.py of swedish-historical-htr at b791713.
"""

import cv2
import numpy as np
import pytest
from PIL import Image

from htr_tables import ledger as L
from htr_tables.cells import from_json, to_json

FORM = L.WARD_LEDGER
FIRST, PITCH = 205, 46
ROWS = [FIRST] + [FIRST + 58 + k * PITCH for k in range(FORM.rows)]
COLS = [650 + o for o in FORM.boundaries]
FILLED = {1, 2, 3, 7, 15, 26}
PAPER, INK = (120, 170, 200), (40, 40, 40)
STRIKES = np.random.default_rng(7).integers(5, 10, FORM.rows)


def blank() -> np.ndarray:
    image = np.full((1500, 1200, 3), PAPER, np.uint8)
    for y in (90, 111):
        cv2.line(image, (20, y), (1150, y), INK, 2)
    cv2.line(image, (20, FIRST), (1150, FIRST), INK, 1)
    for x in COLS:
        cv2.line(image, (x, 60), (x, 1490), INK, 2)
    return image


def numbers(image: np.ndarray) -> None:
    for k, y in enumerate(ROWS[1:], 1):
        place = (COLS[0] - 13, y)
        cv2.putText(image, str(k), place, cv2.FONT_HERSHEY_PLAIN, 0.6, INK, 1)


def page(dotted: bool = False, angle: float = 0.0, without: range = range(0)) -> np.ndarray:
    image = blank()
    for k, y in enumerate(ROWS[1:], 1):
        if k in without:
            continue
        if dotted:
            for x in range(20, 1150, 5):
                cv2.line(image, (x, y), (x + 1, y), INK, 1)
        else:
            cv2.line(image, (20, y), (1150, y), INK, 1)
    for row in FILLED:
        place = (COLS[3] + 4, ROWS[row] - 4)
        cv2.putText(image, "1851", place, cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 0.6, (30, 30, 60), 2)
    y = ROWS[7] - 15
    cv2.line(image, (COLS[0] + 30, y), (COLS[1] - 40, y + 2), INK, 2)
    if angle:
        image = cv2.warpAffine(image, turn(angle), (1200, 1500), borderValue=PAPER)
    return image


def struck_page() -> np.ndarray:
    """Faint rulings, printed numbers, and a stronger stroke just above every ruling."""
    image = blank()
    numbers(image)
    for k, y in enumerate(ROWS[1:]):
        for x in range(20, 1150, 5):
            cv2.line(image, (x, y), (x + 1, y), (95, 125, 150), 1)
        stroke = y - int(STRIKES[k])
        cv2.line(image, (COLS[0] + 30, stroke), (COLS[7] - 4, stroke + 1), INK, 2)
    return image


def turn(angle: float) -> np.ndarray:
    return cv2.getRotationMatrix2D((600, 750), angle, 1.0)


@pytest.mark.parametrize(
    ("dotted", "angle"), [(False, 0.0), (True, 0.0), (False, 0.4), (True, -0.3)]
)
def test_lines_are_found(dotted, angle):
    found = L.find(page(dotted, angle))
    assert len(found.rows) == FORM.rows + 1 and len(found.columns) == len(COLS)
    middle = (COLS[3] + COLS[4]) / 2
    for k, y in enumerate(ROWS):
        ex, ey = turn(angle) @ [middle, y, 1]
        assert abs(found.rows[k](ex) - ey) <= 3, k
    for k in (3, 4):
        ex, ey = turn(angle) @ [COLS[k], 800, 1]
        assert abs(found.columns[k](ey) - ex) <= 3


@pytest.mark.slow
def test_page_of_cells_with_flags():
    seen = L.read_page(page(), "made", "made-volume")
    assert len(seen.cells) == 27 * 7 and not seen.refused
    years = {c.row + 1: c for c in seen.cells if c.col == 3}
    assert all(c.confidence >= 0.8 for c in years.values())
    assert {r for r, c in years.items() if "little_ink" not in c.flags} == FILLED
    assert {r for r, c in years.items() if "struck_through" in c.flags} == {7}
    assert from_json(to_json(seen)) == seen


@pytest.mark.slow
def test_missing_rulings_are_placed_and_doubted():
    image = page(without=range(10, 14))
    found = L.find(image)
    for k in range(10, 14):
        assert "interpolated" in found.doubts[k]
        assert abs(found.rows[k](800) - ROWS[k]) <= 4
    cells = L.read_page(image, "made", "made-volume").cells
    assert {c.row + 1 for c in cells if "uncertain_row" in c.flags} >= set(range(10, 15))


def test_strokes_do_not_move_the_rows():
    found = L.find(struck_page())
    middle = (COLS[3] + COLS[4]) / 2
    assert found.offset is not None
    assert max(abs(found.rows[k](middle) - ROWS[k]) for k in range(1, 28)) <= 3


def test_numbers_keep_the_chain_off_strokes():
    first, rulings = 200, [258 + k * 46 for k in range(27)]
    profile = np.zeros(1600)
    profile[first] = 1.0
    for k, y in enumerate(rulings):
        profile[y], profile[y - int(STRIKES[k])] = 0.3, 0.9
    steps = [58.0] + [46.0] * 26
    alone = L.chain(profile, {first: 0.0}, steps, 6, 0.02)[1:]
    assert sum(a != b for a, b in zip(alone, rulings, strict=True)) >= 20  # the known failure
    held = L.chain(profile, {first: 0.0}, steps, 6, 0.02, [float(y) for y in rulings], 0.05)
    assert held[1:] == rulings


def test_offset_is_the_commonest_not_the_strongest():
    places = np.arange(300.0, 300 + 27 * 46, 46)
    profile, rng = np.zeros(1700), np.random.default_rng(1)
    for n in places:
        profile[int(n + 4)] = 0.4
        profile[int(n - rng.integers(2, 9))] = 0.9
    assert L.number_offset(profile, places) == 4.0
    assert L.number_offset(np.zeros(1700), places) is None


def test_cut_strokes():
    ink = np.zeros((300, 300), np.uint8)
    cv2.line(ink, (100, 140), (100, 200), 255, 2)
    assert L.cut_strokes(ink, (50, 50, 250, 170))
    assert not L.cut_strokes(ink, (50, 50, 250, 250))


@pytest.mark.slow
def test_second_person_on_a_row():
    image = page()
    place = (COLS[3] + 2, ROWS[20] + 11)
    cv2.putText(image, "1879 Dec 31", place, cv2.FONT_HERSHEY_PLAIN, 0.8, (30, 30, 60), 1)
    cells = L.read_page(image, "made", "made-volume").cells
    assert {c.row + 1 for c in cells if "possible_second_entry" in c.flags} == {20}


def test_not_the_form():
    for image in (np.full((1500, 1200, 3), 200, np.uint8), np.full((1500, 300, 3), 200, np.uint8)):
        with pytest.raises(L.LedgerError):
            L.find(image)
    with pytest.raises(L.LedgerError):
        L.decode(b"no picture")


def test_pictures_leave_the_pdf_unchanged(tmp_path):
    pytest.importorskip("pypdf")
    sizes = [(300, 200), (310, 210)]
    pages = [Image.new("RGB", s, (200, 170, 120)) for s in sizes]
    pages[0].save(tmp_path / "two.pdf", save_all=True, append_images=pages[1:])
    got = L.embedded_images(tmp_path / "two.pdf")
    assert [L.decode(j).shape[1::-1] for j in got] == sizes
