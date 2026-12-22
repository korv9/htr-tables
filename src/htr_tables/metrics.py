"""Scoring of tables and column boundaries. Definitions and reasons: docs/evaluation.md."""

import math
import statistics
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import numpy as np

from htr_tables.contracts import Boundary, GroundTruth, Prediction, Table, to_dict
from htr_tables.geometry import Transform, from_quad, iou

TOLERANCES = (0.01, 0.02, 0.03)  # share of the width of the reference table
PRIMARY = 0.02
DETECTION_IOU = 0.5


def positions(lines: Iterable[Boundary], frame: Transform) -> list[tuple[float, float]]:
    """Horizontal position of each line at the top and bottom edge of the reference table."""
    found = []
    for line in lines:
        try:
            (u0, v0), (u1, v1) = frame.apply([line.top, line.bottom])
        except ValueError:  # so far away that it has no image in the table frame
            u0 = v0 = u1 = v1 = 0.0
        if abs(v1 - v0) < 1e-9:  # parallel to the table's top edge: never a column boundary
            found.append((math.inf, math.inf))
            continue
        slope = (u1 - u0) / (v1 - v0)
        found.append((u0 - slope * v0, u0 + slope * (1 - v0)))
    return sorted(found, key=sum)


def match(
    truth: Sequence[tuple[float, float]], found: Sequence[tuple[float, float]], tolerance: float
) -> list[float]:
    """Displacements of the best one-to-one matching in left-to-right order.

    Displacement is the larger of the distances at the top and bottom edge, which is the largest
    distance between the two lines anywhere in the table. As many pairs as possible are matched;
    among such matchings the total displacement is smallest.
    """
    best: list[tuple[int, float, tuple]] = [(0, 0.0, ())] * (len(found) + 1)
    for a in truth:
        row = [best[0]]
        for j, b in enumerate(found):
            option = max(best[j + 1], row[j], key=lambda s: s[:2])
            distance = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
            if distance <= tolerance + 1e-9:  # a line exactly at the tolerance counts
                count, cost, chain = best[j]
                option = max(option, (count + 1, cost - distance, (distance, chain)), key=_rank)
            row.append(option)
        best = row
    result, chain = [], best[-1][2]
    while chain:
        distance, chain = chain
        result.append(distance)
    return result[::-1]


def _rank(state: tuple[int, float, tuple]) -> tuple[int, float]:
    return state[:2]


def pair_tables(truth: Sequence[Table], found: Sequence[Table]) -> list[tuple[int, int, float]]:
    """One-to-one pairs (truth, prediction, IoU), best overlap first. Any overlap may pair."""
    overlaps = sorted(
        (
            (iou(t.outline, p.outline), i, j)
            for i, t in enumerate(truth)
            for j, p in enumerate(found)
        ),
        key=lambda o: (-o[0], o[1], o[2]),
    )
    pairs, used_truth, used_found = [], set(), set()
    for overlap, i, j in overlaps:
        if overlap > 0 and i not in used_truth and j not in used_found:
            pairs.append((i, j, overlap))
            used_truth.add(i)
            used_found.add(j)
    return pairs


def f1(hits: float, found: float, truth: float) -> float:
    """1 when there was nothing to find and nothing was predicted; 0 when nothing matched."""
    return 1.0 if found + truth == 0 else 2 * hits / (found + truth)


@dataclass(frozen=True)
class PageScore:
    page_id: str
    status: str  # ok, missing or invalid
    decision: str
    reason: str
    tables_true: int
    tables_found: int
    tables_detected: int  # pairs with IoU of at least DETECTION_IOU
    overlaps: tuple[float, ...]  # IoU of each true table with its partner; 0 when missed
    lines_true: int
    lines_found: int
    hits: tuple[int, ...]  # matched boundaries, per value in TOLERANCES
    internal_true: int
    internal_found: int
    internal_hits: int  # at PRIMARY, inner boundaries matched among themselves
    displacements: tuple[float, ...]  # of pairs matched at the widest tolerance
    column_counts_right: int  # detected tables with the right number of columns
    structure_right: bool
    seconds: float | None = None

    def f1(self, tolerance: float = PRIMARY) -> float:
        return f1(self.hits[TOLERANCES.index(tolerance)], self.lines_found, self.lines_true)

    @property
    def missing(self) -> int:
        return self.lines_true - self.hits[TOLERANCES.index(PRIMARY)]

    @property
    def additional(self) -> int:
        return self.lines_found - self.hits[TOLERANCES.index(PRIMARY)]

    @property
    def table_count_right(self) -> bool:
        return self.status == "ok" and self.tables_true == self.tables_found

    @property
    def columns_right(self) -> bool:
        return self.table_count_right and self.column_counts_right == self.tables_true


def score_page(truth: GroundTruth, prediction: Prediction | None, status: str = "ok") -> PageScore:
    """Score one page. A missing or invalid prediction is scored as an empty one."""
    if prediction and (prediction.width, prediction.height) != (truth.width, truth.height):
        prediction, status = None, "invalid"
    if prediction is None and status == "ok":
        status = "missing"
    found = prediction.tables if prediction else ()
    overlaps = [0.0] * len(truth.tables)
    hits = [0] * len(TOLERANCES)
    internal_hits = detected = counts_right = perfect = 0
    displacements: list[float] = []
    for i, j, overlap in pair_tables(truth.tables, found):
        true, guess = truth.tables[i], found[j]
        frame = from_quad(true.outline, uses_reference=True)
        a, b = positions(true.boundaries, frame), positions(guess.boundaries, frame)
        matched = [match(a, b, t) for t in TOLERANCES]
        hits = [h + len(m) for h, m in zip(hits, matched, strict=True)]
        displacements += matched[-1]
        internal_hits += len(
            match(positions(true.internal, frame), positions(guess.internal, frame), PRIMARY)
        )
        overlaps[i] = overlap
        if overlap >= DETECTION_IOU:
            detected += 1
            counts_right += len(a) == len(b)
            perfect += len(a) == len(b) == len(matched[TOLERANCES.index(PRIMARY)])
    return PageScore(
        page_id=truth.page_id,
        status=status,
        decision=prediction.decision if prediction else "failed",
        reason=prediction.reason if prediction else "extraction_failed",
        tables_true=len(truth.tables),
        tables_found=len(found),
        tables_detected=detected,
        overlaps=tuple(overlaps),
        lines_true=sum(len(t.boundaries) for t in truth.tables),
        lines_found=sum(len(t.boundaries) for t in found),
        hits=tuple(hits),
        internal_true=sum(len(t.internal) for t in truth.tables),
        internal_found=sum(len(t.internal) for t in found),
        internal_hits=internal_hits,
        displacements=tuple(displacements),
        column_counts_right=counts_right,
        structure_right=status == "ok" and perfect == len(truth.tables) == len(found),
        seconds=prediction.seconds if prediction else None,
    )


@dataclass(frozen=True)
class EvaluationResult:
    method: str
    setting: str
    scores: tuple[PageScore, ...]  # one per page of the ground truth, in its order

    def values(self, tolerance: float = PRIMARY) -> np.ndarray:
        return np.array([s.f1(tolerance) for s in self.scores])


def evaluate(
    truths: Sequence[GroundTruth], predictions: Iterable[Prediction], invalid: Iterable[str] = ()
) -> EvaluationResult:
    """Score a complete run. Every page of the ground truth counts, answered or not.

    `invalid` names pages whose stored prediction could not be read.
    """
    predictions, broken = list(predictions), set(invalid)
    pages = [t.page_id for t in truths]
    answered = [p.page_id for p in predictions]
    if not truths or len(set(pages)) != len(pages):
        raise ValueError("ground truth must hold at least one page, and each page once")
    if len(set(answered)) != len(answered) or broken & set(answered):
        raise ValueError("a page has more than one prediction")
    if unknown := (set(answered) | broken) - set(pages):
        raise ValueError(f"predictions for pages outside the evaluation: {sorted(unknown)[:3]}")
    if not predictions:
        raise ValueError("no readable predictions")
    kinds = {(p.method, p.setting) for p in predictions}
    if len(kinds) != 1:
        raise ValueError(f"one run must have one method and one setting, found {sorted(kinds)}")
    by_page = {p.page_id: p for p in predictions}
    scores = tuple(
        score_page(t, by_page.get(t.page_id), "invalid" if t.page_id in broken else "ok")
        for t in truths
    )
    return EvaluationResult(*kinds.pop(), scores)


def summarise(scores: Sequence[PageScore]) -> dict[str, float]:
    """Page means (macro) unless the name says micro. Use it per material as well."""
    if not scores:
        raise ValueError("nothing to summarise")

    def total(name: str) -> int:
        return sum(getattr(s, name) for s in scores)

    def share(name: str) -> float:
        return total(name) / len(scores)

    def ratio(a: float, b: float) -> float:
        return a / b if b else 0.0

    at = TOLERANCES.index(PRIMARY)
    moved = [d for s in scores for d in s.displacements]
    overlaps = [o for s in scores for o in s.overlaps]
    times = [s.seconds for s in scores if s.seconds is not None]
    reasons = Counter(s.reason for s in scores if s.reason)
    result = {"pages": float(len(scores))}
    result |= {
        f"boundary F1 @{t:.0%}": statistics.fmean(s.f1(t) for s in scores) for t in TOLERANCES
    }
    micro_hits = sum(s.hits[at] for s in scores)
    return result | {
        "boundary precision": statistics.fmean(ratio(s.hits[at], s.lines_found) for s in scores),
        "boundary recall": statistics.fmean(ratio(s.hits[at], s.lines_true) for s in scores),
        "boundary F1 micro": f1(micro_hits, total("lines_found"), total("lines_true")),
        "internal boundary F1": statistics.fmean(
            f1(s.internal_hits, s.internal_found, s.internal_true) for s in scores
        ),
        "missing boundaries per page": share("missing"),
        "additional boundaries per page": share("additional"),
        "median displacement of matched": statistics.median(moved) if moved else math.nan,
        "column counts right": share("columns_right"),
        "structure right": share("structure_right"),
        "table precision micro": ratio(total("tables_detected"), total("tables_found")),
        "table recall micro": ratio(total("tables_detected"), total("tables_true")),
        "mean table IoU": statistics.fmean(overlaps) if overlaps else math.nan,
        "table count right": share("table_count_right"),
        "missed tables per page": (total("tables_true") - total("tables_detected")) / len(scores),
        "additional tables per page": (total("tables_found") - total("tables_detected"))
        / len(scores),
        "accepted": sum(s.decision == "accepted" for s in scores) / len(scores),
        "fallback": sum(s.decision == "fallback" for s in scores) / len(scores),
        "failed, missing or invalid": sum(s.decision == "failed" for s in scores) / len(scores),
        **{f"reason: {name}": n / len(scores) for name, n in sorted(reasons.items())},
        "median seconds": statistics.median(times) if times else math.nan,
        "pages with a time": float(len(times)),
    }


def check_fallback(system: Iterable[Prediction], baseline: Iterable[Prediction]) -> None:
    """A page that falls back must carry exactly the tables of the baseline."""
    expected = {p.page_id: to_dict(p)["tables"] for p in baseline}
    for p in system:
        if p.decision == "fallback" and to_dict(p)["tables"] != expected.get(p.page_id):
            raise ValueError(f"{p.page_id}: fallback differs from the baseline")


def selective(
    system: EvaluationResult, baseline: EvaluationResult, tolerance: float = PRIMARY
) -> dict[str, float]:
    """Accuracy on accepted pages, never without coverage, the baseline there and all pages."""
    if [s.page_id for s in system.scores] != [s.page_id for s in baseline.scores]:
        raise ValueError("system and baseline must cover the same pages")
    ours, theirs = system.values(tolerance), baseline.values(tolerance)
    accepted = np.array([s.decision == "accepted" for s in system.scores])
    return {
        "coverage": float(accepted.mean()),
        "system, all pages": float(ours.mean()),
        "baseline, all pages": float(theirs.mean()),
        "system, accepted pages": float(ours[accepted].mean()) if accepted.any() else math.nan,
        "baseline, accepted pages": float(theirs[accepted].mean()) if accepted.any() else math.nan,
    }


def risk_coverage(
    candidate: Sequence[float], baseline: Sequence[float], confidence: Sequence[float]
) -> list[dict[str, float]]:
    """One point per distinct confidence, from the strictest threshold to full coverage.

    `candidate` is the score when the retrieved structure is always used. Pages with equal
    confidence enter together, so their order in the input cannot matter.
    """
    a, b, c = (np.asarray(v, float) for v in (candidate, baseline, confidence))
    if not len(a) or not len(a) == len(b) == len(c) or not np.isfinite(c).all():
        raise ValueError("need equally many scores and finite confidences")
    points = []
    for threshold in np.unique(c)[::-1]:
        used = c >= threshold
        points.append(
            {
                "threshold": float(threshold),
                "coverage": float(used.mean()),
                "risk of accepted": float(1 - a[used].mean()),
                "baseline risk on the same pages": float(1 - b[used].mean()),
                "risk of the complete system": float(1 - np.where(used, a, b).mean()),
            }
        )
    return points
