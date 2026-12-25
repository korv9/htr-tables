"""Ruling evidence from the pixels of one image. Knows nothing about annotations.

The image is reduced to WIDTH pixels, thresholded against its surroundings, and opened with long
thin kernels, so that only long straight strokes survive. The result is summed in horizontal bands,
which keeps slant and breaks visible while a page shrinks to a few small arrays.
"""

from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path

import cv2
import numpy as np

WIDTH = 1200
BANDS = 32
SLOPES = np.linspace(-0.05, 0.05, 41)  # sideways shift per pixel downwards, about 3 degrees


@dataclass(frozen=True)
class ImageParams:
    contrast: int = 10  # how much darker than its surroundings ink must be, in grey levels
    kernel: int = 25  # rulings must be unbroken for 1/kernel of the page side
    flatten: bool = False  # divide by the paper background first
    ridge: bool = False  # rulings must have brighter paper on both sides, which paper edges lack


@dataclass(frozen=True)
class Masks:
    """Working image and binary ruling masks, all of the same size."""

    size: tuple[int, int]  # of the original image: width, height
    grey: np.ndarray
    ink: np.ndarray
    vertical: np.ndarray
    horizontal: np.ndarray

    @property
    def scale(self) -> tuple[float, float]:
        """Original pixels per working pixel, sideways and downwards."""
        height, width = self.grey.shape
        return self.size[0] / width, self.size[1] / height


@dataclass(frozen=True)
class Evidence:
    """Per band (rows) and working pixel (columns): share of the band that is covered."""

    size: tuple[int, int]
    height: int  # of the working image
    vertical: np.ndarray
    crossing: np.ndarray  # horizontal rulings
    ink: np.ndarray  # everything dark that is not a ruling
    brightness: np.ndarray


def read_grey(path: Path) -> np.ndarray:
    return decode_grey(np.fromfile(path, np.uint8), path.name)


def decode_grey(data: np.ndarray, name: str) -> np.ndarray:
    if not data.size:
        raise ValueError(f"{name}: empty image file")
    image = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"{name}: not a readable image")
    return image


def shrink(image: np.ndarray, width: int = WIDTH) -> np.ndarray:
    """Working image: `width` pixels wide, same proportions."""
    if image.ndim != 2 or min(image.shape) < 16:
        raise ValueError("expected a grey image of at least 16 x 16 pixels")
    full_height, full_width = image.shape
    height = max(16, round(full_height * width / full_width))
    way = cv2.INTER_AREA if width < full_width else cv2.INTER_LINEAR
    return cv2.resize(image, (width, height), interpolation=way)


def find_masks(grey: np.ndarray, size: tuple[int, int], params: ImageParams) -> Masks:
    """`grey` is the working image and `size` the width and height of the original."""
    height, width = grey.shape
    source = grey
    if params.flatten:
        background = cv2.morphologyEx(grey, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
        source = cv2.divide(grey, cv2.GaussianBlur(background, (0, 0), 12), scale=255)
    ink = cv2.adaptiveThreshold(
        source, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, params.contrast
    )
    upright, level = ink, ink
    if params.ridge:
        upright = _ridges(source, np.ones((1, 11), np.uint8), params.contrast)
        level = _ridges(source, np.ones((11, 1), np.uint8), params.contrast)
    # A slanted ruling moves sideways by a pixel or two within the kernel: thicken it first.
    tall = np.ones((max(8, height // params.kernel), 1), np.uint8)
    wide = np.ones((1, max(8, width // params.kernel)), np.uint8)
    level = cv2.dilate(level, np.ones((3, 1), np.uint8))
    horizontal = cv2.morphologyEx(level, cv2.MORPH_OPEN, wide)
    if params.ridge:  # where two rulings cross there is no ridge, which would leave a gap
        upright = cv2.max(upright, horizontal)
    upright = cv2.dilate(upright, np.ones((1, 3), np.uint8))
    vertical = cv2.morphologyEx(upright, cv2.MORPH_OPEN, tall)
    return Masks(size, grey, ink, vertical, horizontal)


def _ridges(grey: np.ndarray, across: np.ndarray, contrast: int) -> np.ndarray:
    """Dark strokes narrower than the kernel with brighter paper on both sides."""
    hat = cv2.morphologyEx(grey, cv2.MORPH_BLACKHAT, across)
    return cv2.threshold(hat, contrast - 1, 255, cv2.THRESH_BINARY)[1]


def _bands(image: np.ndarray) -> np.ndarray:
    edges = np.linspace(0, image.shape[0], BANDS + 1).astype(int).tolist()
    pieces = pairwise(edges)
    return np.stack([image[a : max(b, a + 1)].mean(0) for a, b in pieces]).astype(np.float32)


def summarise(masks: Masks) -> Evidence:
    rest = cv2.subtract(masks.ink, cv2.max(masks.vertical, masks.horizontal))
    return Evidence(
        size=masks.size,
        height=masks.grey.shape[0],
        vertical=_bands(masks.vertical > 0),
        crossing=_bands(masks.horizontal > 0),
        ink=_bands(rest > 0),
        brightness=_bands(masks.grey),
    )


@dataclass(frozen=True)
class Candidate:
    """A straight line through the bands: x = position + slope * (y - height / 2)."""

    position: float
    slope: float
    support: np.ndarray  # per band, share covered by ruling


@dataclass(frozen=True)
class Scores:
    """Radon transform over near-vertical directions: support per slope (rows) and position."""

    covered: np.ndarray  # ruling cover per band, widened by one pixel to each side
    offsets: np.ndarray  # sideways shift per slope and band
    total: np.ndarray


def score_lines(evidence: Evidence) -> Scores:
    """Broken pieces of one ruling add up, wherever the breaks are."""
    covered = evidence.vertical
    sides = np.maximum(np.roll(covered, 1, axis=1), np.roll(covered, -1, axis=1))
    covered = np.maximum(covered, sides)
    bands, width = covered.shape
    centres = band_centres(evidence) - evidence.height / 2
    offsets = np.rint(np.outer(SLOPES, centres)).astype(int)
    reach = int(np.abs(offsets).max())
    padded = np.pad(covered, ((0, 0), (reach, reach)), "edge")
    total = np.zeros((len(SLOPES), width), np.float32)
    for band, shifts in zip(padded, offsets.T + reach, strict=True):
        total += np.lib.stride_tricks.sliding_window_view(band, width)[shifts]
    return Scores(covered, offsets, total / bands)


def pick_lines(
    scores: Scores, minimum: float, gap: int, slant: np.ndarray | None = None, slack: float = 0
) -> list[Candidate]:
    """Local maxima, strongest first, at least `gap` working pixels apart.

    With `slant`, the expected slope at every position, only slopes within `slack` of it count.
    """
    total = scores.total
    bands, width = scores.covered.shape
    if slant is not None:
        total = np.where(np.abs(SLOPES[:, None] - slant) <= slack, total, 0)
    best, which = total.max(0), total.argmax(0)
    sides = np.pad(best, 1)
    tops = np.flatnonzero((best >= minimum) & (best >= sides[:-2]) & (best >= sides[2:]))
    kept: list[int] = []
    for x in tops[np.argsort(-best[tops], kind="stable")].tolist():
        if all(abs(x - other) >= gap for other in kept):
            kept.append(x)
    result = []
    for x in sorted(kept):
        path = np.clip(x + scores.offsets[which[x]], 0, width - 1)
        support = scores.covered[np.arange(bands), path]
        result.append(Candidate(float(x), float(SLOPES[which[x]]), support))
    return result


def refine(line: Candidate, evidence: Evidence, reach: int = 5) -> Candidate:
    """Least-squares fit through the centre of the ruling in every band.

    A thickened ruling has a flat maximum several pixels wide, and the search returns its left
    end. Without this step every boundary lies about 2 working pixels too far left.
    """
    down = band_centres(evidence) - evidence.height / 2
    path = np.rint(line.position + line.slope * down).astype(int)
    columns = np.clip(
        path[:, None] + np.arange(-reach, reach + 1), 0, evidence.vertical.shape[1] - 1
    )
    weight = evidence.vertical[np.arange(len(path))[:, None], columns]
    mass = weight.sum(1)
    use = mass > 0
    if use.sum() < 4:
        return line
    centre = (weight * (columns + 0.5)).sum(1)[use] / mass[use]
    slope, position = np.polyfit(down[use], centre, 1, w=np.sqrt(mass[use]))
    if abs(slope - line.slope) > 0.01 or abs(position - line.position) > reach:
        return Candidate(
            float(np.median(centre - line.slope * down[use])), line.slope, line.support
        )
    return Candidate(float(position), float(slope), line.support)


def band_centres(evidence: Evidence) -> np.ndarray:
    return (np.arange(BANDS) + 0.5) * evidence.height / BANDS
