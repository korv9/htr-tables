"""Which cells should a person look at, and what does the answer say about all cells?

Cells are drawn from strata with known chances, so the share of right cells in the whole
population can be estimated although hard cells are drawn more often.

Ported from `ledger_review.py` of swedish-historical-htr at `b791713`. The page on which a person
answers was left behind; see docs/research/knowledge-transfer.md.
"""

import math
import random
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from htr_tables.cells import ExtractedCell

# In order: a cell with several flags belongs to the first that fits.
STRATA = ("possible_second_entry", "uncertain_row", "cut_writing", "struck_through")


@dataclass(frozen=True)
class Drawn:
    cell_id: str
    stratum: str
    population: int  # cells in the stratum
    sampled: int

    @property
    def weight(self) -> float:
        return self.population / self.sampled


def stratum(cell: ExtractedCell) -> str:
    return next((s for s in STRATA if s in cell.flags), "clean")


def draw(strata: Mapping[str, str], size: int, seed: int) -> list[Drawn]:
    """`size` cells, as evenly over the strata as their sizes allow, in mixed order.

    `strata` gives the stratum of each cell id. Leave out empty cells beforehand.
    """
    groups: dict[str, list[str]] = defaultdict(list)
    for cell, name in sorted(strata.items()):
        groups[name].append(cell)
    share = dict.fromkeys(sorted(groups), 0)
    left = min(size, len(strata))
    while left:
        # One at a time to the smallest share; ties go to the larger stratum.
        free = [s for s in share if share[s] < len(groups[s])]
        share[min(free, key=lambda s: (share[s], -len(groups[s])))] += 1
        left -= 1
    rng = random.Random(seed)
    drawn = [Drawn(c, s, len(groups[s]), n) for s, n in share.items() if n
             for c in rng.sample(groups[s], n)]  # fmt: skip
    rng.shuffle(drawn)
    return drawn


def wilson(hits: int, of: int, z: float = 1.96) -> tuple[float, float]:
    p = hits / of
    middle = (p + z * z / (2 * of)) / (1 + z * z / of)
    half = z * math.sqrt(p * (1 - p) / of + z * z / (4 * of * of)) / (1 + z * z / of)
    return max(0.0, middle - half), min(1.0, middle + half)


@dataclass(frozen=True)
class Estimate:
    share: float
    low: float  # 95%, normal approximation; cells of one volume, not volumes
    high: float
    covered: int  # cells in strata that someone has looked at
    strata: Mapping[str, tuple[int, int, float, float]]  # right, seen, Wilson interval


def estimate(drawn: Sequence[Drawn], right: Mapping[str, bool]) -> Estimate:
    """Share of right cells among all cells of the strata looked at. `right` is by cell id."""
    seen: dict[str, list[bool]] = defaultdict(list)
    size = {d.stratum: d.population for d in drawn}
    for d in drawn:
        if d.cell_id in right:
            seen[d.stratum].append(right[d.cell_id])
    if not seen:
        raise ValueError("no cell of the sample has been looked at")
    whole = sum(size[s] for s in seen)
    share = spread = 0.0
    parts = {}
    for s, answers in seen.items():
        hits, n = sum(answers), len(answers)
        p, w = hits / n, size[s] / whole
        share += w * p
        if n > 1:
            spread += w * w * (1 - n / size[s]) * p * (1 - p) / (n - 1)
        parts[s] = (hits, n, *wilson(hits, n))
    half = 1.96 * math.sqrt(spread)
    return Estimate(share, max(0.0, share - half), min(1.0, share + half), whole, parts)
