"""From a cell polygon to the picture that a reader sees. Pixels and geometry only."""

from dataclasses import dataclass

import cv2
import numpy as np

WHITE = (255, 255, 255)
REACH = 0.3  # of the cell height: how far an adaptive edge may move


@dataclass(frozen=True)
class Recipe:
    """How to cut. The first values are what HTRflow does with a cell."""

    shape: str = "mask"  # mask: white outside the polygon; box: all of the box; straight: deskewed
    margin: float = 0.0  # cell heights added above and below
    side: float = 0.0  # cell heights added left and right
    adaptive: bool = False  # move the upper and lower edge to where least is written
    # `stretch` to the input of the reader. `pad` first adds white on the right until nothing
    # needs stretching, `half` adds until it is half as wide as that.
    fit: str = "stretch"
    tone: str = "colour"  # colour, grey, contrast (CLAHE), flat (paper divided away)
    height: int = 0  # first shrink to this many pixels, to see what resolution is worth


def wider(polygon: np.ndarray, up: float, down: float, side: float) -> np.ndarray:
    """Corners clockwise from top left, moved along the edges by pixels."""
    a, b, c, d = polygon.astype(float)
    left, right, top, low = d - a, c - b, b - a, c - d
    for v in (left, right, top, low):
        v /= max(float(np.hypot(*v)), 1e-6)
    return np.array([a - up * left - side * top, b - up * right + side * top,
                     c + down * right + side * low, d + down * left - side * low])  # fmt: skip


def cell_height(polygon: np.ndarray) -> float:
    a, b, c, d = polygon.astype(float)
    return float(np.hypot(*(d - a)) + np.hypot(*(c - b))) / 2


def ink(grey: np.ndarray) -> np.ndarray:
    """Darkness against the paper around, 0 to 1."""
    paper = cv2.medianBlur(grey, 2 * (min(grey.shape) // 4) + 1) if min(grey.shape) > 8 else grey
    return np.clip(paper.astype(float) - grey, 0, 255) / 255


def quiet(image: np.ndarray, polygon: np.ndarray) -> tuple[float, float]:
    """How far to move the upper and lower edge outwards, in pixels, to cut the least writing."""
    tall = cell_height(polygon)
    reach = REACH * tall
    whole = straighten(image, wider(polygon, reach, reach, 0.0))
    dark = ink(cv2.cvtColor(whole, cv2.COLOR_RGB2GRAY))
    rows = cv2.blur(dark.mean(1).reshape(-1, 1), (1, max(1, round(tall / 20)))).ravel()
    size = len(rows) / (tall + 2 * reach)  # rows per pixel
    steps = np.linspace(-0.1 * tall, reach, 17)  # inwards a little, outwards more
    # Staying put wins a tie, so blank paper is not added for nothing.
    cost = 0.02 * np.abs(steps) / tall

    def best(at: np.ndarray) -> float:
        k = np.clip((at * size).astype(int), 0, len(rows) - 1)
        return float(steps[int(np.argmin(rows[k] + cost))])

    return best(reach - steps), best(reach + tall + steps)


def straighten(image: np.ndarray, polygon: np.ndarray) -> np.ndarray:
    a, b, c, d = polygon
    wide = max(2, round(float(np.hypot(*(b - a)) + np.hypot(*(c - d))) / 2))
    tall = max(2, round(cell_height(polygon)))
    goal = np.array([[0, 0], [wide, 0], [wide, tall], [0, tall]], np.float32) - 0.5
    matrix = cv2.getPerspectiveTransform(polygon.astype(np.float32) - 0.5, goal)
    return cv2.warpPerspective(image, matrix, (wide, tall), flags=cv2.INTER_LINEAR,
                               borderMode=cv2.BORDER_REPLICATE)  # fmt: skip


def cut(image: np.ndarray, polygon: np.ndarray, recipe: Recipe) -> np.ndarray | None:
    """RGB picture of a cell, or None if nothing of it lies in the image."""
    tall = cell_height(polygon)
    up = down = recipe.margin * tall
    if recipe.adaptive:
        up, down = quiet(image, polygon)
    shape = wider(polygon, up, down, recipe.side * tall)
    low = np.maximum(np.floor(shape.min(0)), 0).astype(int)
    high = np.minimum(np.ceil(shape.max(0)), image.shape[1::-1]).astype(int)
    if (high - low < 2).any():
        return None
    if recipe.shape == "straight":
        made = straighten(image, shape)
    else:
        made = image[low[1] : high[1], low[0] : high[0]].copy()
        if recipe.shape == "mask":
            inside = np.zeros(made.shape[:2], np.uint8)
            cv2.fillPoly(inside, [np.round(shape - low).astype(np.int32)], 1)
            made[inside == 0] = WHITE
    return _toned(made, recipe)


def _toned(made: np.ndarray, recipe: Recipe) -> np.ndarray:
    if recipe.height and made.shape[0] > recipe.height:
        wide = max(2, round(made.shape[1] * recipe.height / made.shape[0]))
        made = cv2.resize(made, (wide, recipe.height), interpolation=cv2.INTER_AREA)
    if recipe.tone != "colour":
        grey = cv2.cvtColor(made, cv2.COLOR_RGB2GRAY)
        if recipe.tone == "contrast":
            grey = cv2.createCLAHE(2.0, (4, 4)).apply(grey)
        elif recipe.tone == "flat":
            grey = np.round(255 * (1 - ink(grey))).astype(np.uint8)
            dark = int(np.percentile(grey, 2))
            scaled = (grey.astype(float) - dark) * 255 / max(255 - dark, 1)
            grey = np.clip(scaled, 0, 255).astype(np.uint8)
        elif recipe.tone != "grey":
            raise ValueError(f"unknown tone {recipe.tone!r}")
        made = cv2.cvtColor(grey, cv2.COLOR_GRAY2RGB)
    return made


def pad(made: np.ndarray, aspect: float) -> np.ndarray:
    """White on the right until the picture is `aspect` times as wide as tall."""
    more = round(made.shape[0] * aspect) - made.shape[1]
    if more <= 0:
        return made
    return cv2.copyMakeBorder(made, 0, 0, 0, more, cv2.BORDER_CONSTANT, value=WHITE)
