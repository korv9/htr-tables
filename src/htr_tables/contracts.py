"""Typed records for tables, ground truth and predictions. Conventions: docs/evaluation.md.

All geometry is in pixels of the original image. Columns and boundaries are numbered from 0,
left to right. A table with n columns has n + 1 boundaries: its two outer sides and n - 1 inside.
"""

import dataclasses
import json
import math
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any, Literal, get_args

from htr_tables.geometry import Point, Quad, check_quad
from htr_tables.page2013 import Cell

Setting = Literal["R", "U", "O-box", "O-form"]
Decision = Literal["direct", "accepted", "fallback", "failed"]
Reason = Literal[
    "", "candidate_rejected", "unknown_template", "low_structural_confidence", "extraction_failed"
]
ORACLES = ("O-box", "O-form")


@dataclass(frozen=True)
class Boundary:
    """A straight column boundary that may slant."""

    top: Point
    bottom: Point

    def __post_init__(self) -> None:
        if not all(map(math.isfinite, (*self.top, *self.bottom))):
            raise ValueError("boundary has a coordinate that is not finite")
        if self.bottom[1] <= self.top[1]:
            raise ValueError("a boundary must run downwards")


@dataclass(frozen=True)
class Column:
    index: int
    left: Boundary
    right: Boundary


@dataclass(frozen=True)
class Table:
    """The outline gives the two external boundaries; `internal` holds those between columns.

    Inner boundaries are not required to be ordered, distinct or inside the outline. Such faults
    in a prediction are scored, not hidden.
    """

    outline: Quad
    internal: tuple[Boundary, ...] = ()
    cells: tuple[Cell, ...] = ()  # annotated cells; positions without a cell are missing

    def __post_init__(self) -> None:
        check_quad(self.outline)
        self.external  # noqa: B018 - validates the sides

    @property
    def external(self) -> tuple[Boundary, Boundary]:
        top_left, top_right, bottom_right, bottom_left = self.outline
        return Boundary(top_left, bottom_left), Boundary(top_right, bottom_right)

    @property
    def boundaries(self) -> tuple[Boundary, ...]:
        left, right = self.external
        return (left, *self.internal, right)

    @property
    def columns(self) -> tuple[Column, ...]:
        lines = self.boundaries
        return tuple(Column(i, a, b) for i, (a, b) in enumerate(pairwise(lines)))


@dataclass(frozen=True)
class GroundTruth:
    """Annotated tables of one page or scanned opening."""

    page_id: str
    width: int
    height: int
    tables: tuple[Table, ...]


@dataclass(frozen=True)
class Prediction:
    page_id: str
    width: int
    height: int
    method: str
    setting: Setting
    tables: tuple[Table, ...] = ()
    decision: Decision = "direct"
    reason: Reason = ""  # why the retrieved structure was not used
    confidence: float | None = None
    seconds: float | None = None
    references: tuple[str, ...] = ()  # page ids of the reference pages used
    provenance: tuple[str, ...] = ()  # coordinate steps, copied from Transform.steps
    uses_reference: bool = False  # copied from Transform.uses_reference
    code_version: str = ""

    def __post_init__(self) -> None:
        for name, allowed in (("setting", Setting), ("decision", Decision), ("reason", Reason)):
            if getattr(self, name) not in get_args(allowed):
                raise ValueError(f"unknown {name}: {getattr(self, name)!r}")
        if (self.decision in ("fallback", "failed")) != bool(self.reason):
            raise ValueError("a reason belongs to a fallback or a failure, and only there")
        if self.decision == "failed" and self.tables:
            raise ValueError("a failed extraction has no tables")
        for value in (self.confidence, self.seconds):
            if value is not None and not math.isfinite(value):
                raise ValueError("confidence and seconds must be finite")
        if self.uses_reference and self.setting not in ORACLES:
            raise ValueError("annotated coordinates of the page were used outside an oracle run")


def to_dict(record: GroundTruth | Prediction) -> dict[str, Any]:
    return dataclasses.asdict(record)


def _table(data: dict[str, Any]) -> Table:
    def point(value: list[float]) -> Point:
        x, y = value
        return float(x), float(y)

    a, b, c, d = map(point, data["outline"])
    return Table(
        (a, b, c, d),
        tuple(Boundary(point(e["top"]), point(e["bottom"])) for e in data["internal"]),
    )


def prediction_from_dict(data: dict[str, Any]) -> Prediction:
    """Read a stored prediction. Raises ValueError when it breaks the contract."""
    try:
        values = dict(data)
        values["tables"] = tuple(_table(t) for t in values.get("tables", ()))
        for name in ("references", "provenance"):
            values[name] = tuple(values.get(name, ()))
        return Prediction(**values)
    except (KeyError, TypeError) as error:
        raise ValueError(f"malformed prediction: {type(error).__name__}: {error}") from error


def read_predictions(path: Path) -> tuple[list[Prediction], list[str]]:
    """Predictions from a file with one JSON record per line, and the ids of unreadable ones.

    A record that breaks the contract is not repaired. Its page is scored as a failure.
    """
    predictions, invalid = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        data = json.loads(line)
        page_id = data["page_id"]
        try:
            predictions.append(prediction_from_dict(data))
        except ValueError:
            invalid.append(page_id)
    return predictions, invalid
