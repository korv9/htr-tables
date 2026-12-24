"""Which readings should a person check first, judged by what a wrong one does to the research?

Everything here is arithmetic on readings: no pictures, no networks, and no annotation in anything
that ranks. A reading is a text with a chance. Texts that mean the same are put together, and what
is left over is kept as a state of its own, `OTHER`, since readers never list everything.

    P(y)   = sum of p_i over the texts t_i with g(t_i) = y
    H      = - sum of P(y) log P(y)
    loss   = sum of P(y) L(value delivered, y)
"""

import math
import re
from collections import defaultdict
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from htr_tables.date_norm import possible, understood
from htr_tables.dates import DITTO, Date, plain

OTHER = "<other>"  # what no candidate says
UNREADABLE = "<not a date>"
Distribution = dict[Hashable, float]


# --- from text to meaning ------------------------------------------------------------------------


@dataclass(frozen=True)
class Value:
    """A date as research uses it. None: not written, or a ditto mark."""

    day: int | None
    month: int | None
    year: int | None  # with its century


def years_of(volume: str) -> tuple[int, int]:
    """First and last year in the name of a volume: `simo_muuttaneet_1870-1908_ap`."""
    found = re.search(r"(?<!\d)(1[5-9]\d\d)-(1[5-9]\d\d)(?!\d)", volume)
    if found is None:
        raise ValueError(f"no years in {volume!r}")
    return int(found[1]), int(found[2])


def whole_year(written: str, last: int) -> int | None:
    """Two digits become the latest such year that the volume can hold. An assumption: it is wrong
    for a person born more than a century before the volume ends."""
    if len(written) == 4:
        return int(written)
    if len(written) != 2 or not written.isdigit():
        return None
    year = last - last % 100 + int(written)
    return year if year <= last else year - 100


def meaning(text: str, layout: str, last: int) -> Value | str:
    """What a text says, or `UNREADABLE`. Impossible days and months are not dates."""
    found = understood(text, layout)
    if found is None:
        return UNREADABLE
    whole = [p for p in re.findall(r"\d{4}", text) if p.endswith(found.year)]
    year = whole[0] if whole and found.year.isdigit() else found.year
    return valued(Date(found.day, found.month, year), last)


def valued(date: Date, last: int) -> Value | str:
    month = None if date.month == DITTO else date.month
    if not date.day.isdigit() or (month is not None and not month.isdigit()):
        return UNREADABLE
    if not possible(Date(date.day, month or "1", "")):  # January has 31 days
        return UNREADABLE
    return Value(int(date.day), int(month) if month else None, whole_year(date.year, last))


# --- distributions -------------------------------------------------------------------------------


def grouped(candidates: Iterable[tuple[str, float]], g: Callable[[str], Hashable]) -> Distribution:
    """Chances of the texts summed over texts of one meaning. What is missing to 1 is `OTHER`."""
    made: dict[Hashable, float] = defaultdict(float)
    for text, p in candidates:
        if p < 0:
            raise ValueError("a chance is never negative")
        made[g(text)] += p
    total = sum(made.values())
    if total > 1 + 1e-6:
        raise ValueError(f"chances sum to {total}")
    if total < 1 - 1e-9:
        made[OTHER] += 1 - total
    return dict(made)


def pooled(
    readers: Sequence[tuple[str, float]], weights: Sequence[float]
) -> list[tuple[str, float]]:
    """One text from each reader, each with the chance that it is right, as one list. The readers
    are averaged by weight; that they err together is not modelled."""
    whole = sum(weights)
    return [(text, w / whole * p) for (text, p), w in zip(readers, weights, strict=True)]


def entropy(p: Distribution) -> float:
    return -sum(v * math.log(v) for v in p.values() if v > 0)


def variation(p: Distribution) -> float:
    return 1 - max(v for k, v in p.items() if k != OTHER) if set(p) - {OTHER} else 1.0


def margin(p: Distribution) -> float:
    best = sorted((v for k, v in p.items() if k != OTHER), reverse=True)
    return (best[0] if best else 0.0) - (best[1] if len(best) > 1 else 0.0)


def divergence(parts: Sequence[Distribution], weights: Sequence[float]) -> float:
    """Jensen-Shannon, of any number of distributions, in nats."""
    whole, mixed = sum(weights), defaultdict[Hashable, float](float)
    for p, w in zip(parts, weights, strict=True):
        for k, v in p.items():
            mixed[k] += w / whole * v
    inside = sum(w / whole * entropy(p) for p, w in zip(parts, weights, strict=True))
    return max(0.0, entropy(dict(mixed)) - inside)


def literal(text: str) -> str:
    return plain(text)


# --- what an error costs -------------------------------------------------------------------------


def expected_loss(
    p: Distribution, delivered: Hashable, loss: Callable[[Hashable, Hashable], float],
    prior: Mapping[Hashable, float],
) -> float:  # fmt: skip
    """`prior` says what `OTHER` may be. It comes from readings, never from annotation."""
    known = sum(v * loss(delivered, y) for y, v in p.items() if y != OTHER)
    return known + p.get(OTHER, 0.0) * sum(q * loss(delivered, y) for y, q in prior.items())


# --- choosing and correcting ---------------------------------------------------------------------


def ranked(priority: np.ndarray, tie: np.ndarray) -> np.ndarray:
    """Highest priority first; equal ones by `tie`, highest first; then by place in the list."""
    if not (np.isfinite(priority).all() and np.isfinite(tie).all()):
        raise ValueError("priorities must be finite")
    return np.lexsort((np.arange(len(priority)), -tie, -priority))


def budget(share: float, records: int) -> int:
    return math.floor(share * records + 0.5)


def found(order: np.ndarray, wrong: np.ndarray, taken: int) -> np.ndarray:
    """True for each wrong record that is among the first `taken`."""
    seen = np.zeros(len(wrong), bool)
    seen[order[:taken]] = True
    return seen & wrong


def area_under_risk(order: np.ndarray, wrong: np.ndarray) -> float:
    """Mean share of errors among what is kept, over every budget. `order`: checked first."""
    kept = wrong[order[::-1]]
    return float((np.cumsum(kept) / np.arange(1, len(kept) + 1)).mean())


# --- distributions of a whole collection ---------------------------------------------------------


def total_variation(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.abs(a / a.sum() - b / b.sum()).sum() / 2)


def moved(a: np.ndarray, b: np.ndarray) -> float:
    """Wasserstein distance of counts in even steps, in steps."""
    return float(np.abs(np.cumsum(a / a.sum() - b / b.sum())).sum())


def corrected_mean(
    said: np.ndarray, truth: np.ndarray, checked: np.ndarray, chance: np.ndarray
) -> float:
    """Active inference (Zrnic and Candes 2024): the mean of what was said plus the errors seen,
    each weighed by one over its chance of being checked. Without bias if the chances are true.
    `truth` is used only where `checked`."""
    if (chance[checked] <= 0).any():
        raise ValueError("a checked record had no chance of being checked")
    push = np.zeros(len(said))
    push[checked] = (truth[checked] - said[checked]) / chance[checked]
    return float((said + push).mean())


def chances(risk: np.ndarray, taken: int, floor: float = 0.5) -> np.ndarray:
    """Chance of being checked, in proportion to risk, mixed with an even chance by `floor`, never
    above 1, and summing to `taken`."""
    n = len(risk)
    if not 0 < taken <= n:
        raise ValueError("the budget must be between one record and all of them")
    even = np.full(n, 1 / n)
    shape = risk / risk.sum() if risk.sum() > 0 else even
    shape = (1 - floor) * shape + floor * even
    p = np.zeros(n)
    free = np.ones(n, bool)
    while True:
        p[free] = shape[free] * (taken - (~free).sum()) / shape[free].sum()
        over = free & (p > 1)
        if not over.any():
            return np.minimum(p, 1.0)
        p[over], free = 1.0, free & ~over
        if not free.any():
            return p


def beams(chance: np.ndarray, letters: Sequence[str], most: int) -> list[tuple[str, float]]:
    """The likeliest texts of a CTC reader with their chances, by prefix beam search. The chance of
    a text is summed over the ways of spelling it, so it is a little low where ways were dropped."""
    held: dict[tuple[int, ...], tuple[float, float]] = {(): (1.0, 0.0)}  # ends in blank, in letter
    for step in chance:
        likely = [int(k) for k in np.flatnonzero(step > 1e-4)]
        made: dict[tuple[int, ...], list[float]] = defaultdict(lambda: [0.0, 0.0])
        for text, (blank, letter) in held.items():
            for k in likely:
                p = float(step[k])
                if k == 0:
                    made[text][0] += (blank + letter) * p
                elif text and text[-1] == k:
                    made[text][1] += letter * p
                    made[(*text, k)][1] += blank * p
                else:
                    made[(*text, k)][1] += (blank + letter) * p
        best = sorted(made.items(), key=lambda v: -sum(v[1]))[:most]
        held = {t: (v[0], v[1]) for t, v in best}
    texts: dict[str, float] = defaultdict(float)
    for t, v in held.items():
        texts["".join(letters[k] for k in t).strip()] += sum(v)
    return sorted(texts.items(), key=lambda v: -v[1])
