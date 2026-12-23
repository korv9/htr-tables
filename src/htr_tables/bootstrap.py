"""Paired comparison of two methods, resampling whole source groups.

Adapted from `year_metrics.py` in the owner's swedish-historical-htr; see docs/engineering.md.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

TARGET = 0.03  # smallest gain in boundary F1 judged worth the added machinery
DRAWS = 10_000


@dataclass(frozen=True)
class Comparison:
    difference: float
    low: float  # 95% interval
    high: float
    lower_one_sided: float  # 95%, for non-inferiority checks
    pages: int
    groups: int
    effective_groups: float  # smaller than `groups` when a few groups hold most pages
    group_sd: float  # spread of the group means of the difference

    @property
    def verdict(self) -> str:
        return interpret(self.difference, self.low, self.high)


def interpret(difference: float, low: float, high: float, target: float = TARGET) -> str:
    """The four outcomes of the protocol. Missing the target is not a negative effect."""
    if high < 0:
        return "degradation"
    if low <= 0:
        return "inconclusive"
    return "practical improvement" if difference >= target else "positive, below target"


@lru_cache(maxsize=16)
def _times(groups: int, seed: int, draws: int) -> np.ndarray:
    """Drawing groups with replacement is the same as drawing how often each one occurs."""
    return np.random.default_rng(seed).multinomial(groups, np.full(groups, 1 / groups), size=draws)


def compare(
    ours: Sequence[float],
    theirs: Sequence[float],
    groups: Sequence[str],
    *,
    seed: int = 0,
    draws: int = DRAWS,
    equal_groups: bool = False,
) -> Comparison:
    """Mean difference per page with a percentile interval over resampled groups.

    With `equal_groups`, each group counts the same, whatever its number of pages.
    """
    a, b = np.asarray(ours, float), np.asarray(theirs, float)
    if a.ndim != 1 or not len(a) == len(b) == len(groups):
        raise ValueError("need one score per method and one group for each page")
    if not np.isfinite(a - b).all():
        raise ValueError("scores must be finite")
    names, index = np.unique(np.asarray(groups, str), return_inverse=True)
    if len(names) < 2:
        raise ValueError("an interval over groups needs at least two groups")
    counts = np.bincount(index).astype(float)
    sums = np.bincount(index, weights=a - b)
    means = sums / counts
    top, weight = (means, np.ones(len(names))) if equal_groups else (sums, counts)
    times = _times(len(names), seed, draws)
    statistic = (times @ top) / (times @ weight)
    low, one_sided, high = np.percentile(statistic, [2.5, 5, 97.5]).tolist()
    return Comparison(
        difference=float(top.sum() / weight.sum()),
        low=low,
        high=high,
        lower_one_sided=one_sided,
        pages=len(a),
        groups=len(names),
        effective_groups=float(counts.sum() ** 2 / (counts**2).sum()),
        group_sd=float(means.std(ddof=1)),
    )
