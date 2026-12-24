"""Cutting cells, on drawn images."""

from dataclasses import replace

import numpy as np
import pytest

from htr_tables.crops import Recipe, cut, pad, wider

CELL = np.array([[100, 100], [200, 110], [200, 150], [100, 140]], float)


@pytest.fixture
def page():
    image = np.full((300, 400, 3), 200, np.uint8)
    image[:, 95:98] = 0
    return image


def test_mask_whitens_what_lies_outside_the_polygon_and_box_does_not(page):
    mask, box = cut(page, CELL, Recipe()), cut(page, CELL, Recipe("box"))
    assert mask.shape == box.shape == (50, 100, 3)
    assert (mask[0, -1] == 255).all() and (mask[-1, 0] == 255).all()
    assert (mask[25, 50] == 200).all() and (box == 200).all()


def test_margin_is_in_cell_heights(page):
    assert cut(page, CELL, Recipe("box", 0.1)).shape[0] in (58, 59)
    assert cut(page, CELL, Recipe("box", 0.0, 0.1)).shape[1] >= 107
    grown = wider(CELL, 4, 4, 0)
    assert np.allclose(grown[0], [100, 96]) and np.allclose(grown[3], [100, 144])


def test_straightened_cell_has_its_own_size(page):
    assert cut(page, CELL, Recipe("straight")).shape == (40, 100, 3)


def test_adaptive_edges_avoid_writing_and_stay_on_blank_paper(page):
    straight = np.array([[100, 100], [200, 100], [200, 160], [100, 160]], float)
    assert cut(page, straight, Recipe("box", adaptive=True)).shape[0] == 60
    page[92:108, 110:190] = 20  # writing that the upper edge cuts through
    assert cut(page, straight, Recipe("box", adaptive=True)).shape[0] > 66


def test_a_cell_outside_the_image_gives_nothing(page):
    assert cut(page, CELL + 1000, Recipe()) is None
    assert cut(page, CELL - [150, 0], Recipe()) is not None


def test_tones_keep_the_shape(page):
    for tone in ("colour", "grey", "contrast", "flat"):
        assert cut(page, CELL, Recipe("box", tone=tone)).shape == (50, 100, 3)
    with pytest.raises(ValueError, match="unknown tone"):
        cut(page, CELL, replace(Recipe(), tone="blue"))
    assert cut(page, CELL, Recipe("box", height=25)).shape == (25, 50, 3)


def test_padding_is_white_on_the_right():
    made = pad(np.zeros((10, 20, 3), np.uint8), 5)
    assert made.shape == (10, 50, 3) and (made[:, 20:] == 255).all()
    assert pad(made, 1) is made
