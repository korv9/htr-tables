"""Cells built from column boundaries and row lines. Typed records, crops and JSON.

All geometry is in pixels of the original image (docs/evaluation.md). The column model stays in
`contracts.Table`; this module adds rows and what follows from them. Nothing here reads annotations.
What was predicted, what was annotated and what a register says are different fields or records.
"""

import dataclasses
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import cached_property
from typing import TYPE_CHECKING, Any, Literal, get_args

import cv2
import numpy as np

from htr_tables.contracts import Boundary, Table
from htr_tables.files import unique_fields
from htr_tables.geometry import Point, Quad, Transform, check_quad, from_quad
from htr_tables.geometry import crop as crop_frame
from htr_tables.page2013 import Cell
from htr_tables.writer import PageWriter

if TYPE_CHECKING:
    import pyarrow as pa

SCHEMA = "htr-tables/cells/1"
Origin = Literal["predicted", "oracle", "annotated"]  # oracle: any true coordinate was used
Flag = Literal[
    "outside_image",  # clipped before cropping
    "uncertain_column",  # a side of the cell has weak support
    "uncertain_row",  # its upper or lower line has weak support
    "uncertain_division",  # one table or two was a close call
    "odd_height",  # far from the usual height of a row in the table
    "narrow_column",  # may be the fold of the book
    "no_rows_found",  # the table is one undivided row
    "doubtful_text",  # the reader was less sure than asked for
    "possible_second_entry",  # writing where a second person of the same printed row would stand
    "cut_writing",  # a stroke crosses the edge of the crop
    "struck_through",  # a long stroke through the row. The entry is still a record
    "little_ink",  # looks empty; only a reader can say that it is
    "no_date",  # in a column of dates: the text is no possible day and month
    "redacted",  # cell content or region was masked for PII protection
]


@dataclass(frozen=True)
class RowLine:
    """A straight line between two rows, that may slant. Runs from left to right."""

    left: Point
    right: Point

    def __post_init__(self) -> None:
        if not all(map(math.isfinite, (*self.left, *self.right))):
            raise ValueError("row line has a coordinate that is not finite")
        if self.right[0] <= self.left[0]:
            raise ValueError("a row line must run to the right")

    def at(self, x: float) -> float:
        (x0, y0), (x1, y1) = self.left, self.right
        return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


@dataclass(frozen=True)
class Grid:
    """One table with n + 1 row lines for n rows, from the top. Confidences are 0 to 1."""

    table: Table
    lines: tuple[RowLine, ...]
    line_confidence: tuple[float, ...] = ()
    boundary_confidence: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        for found, lines, name in (
            (self.line_confidence, self.lines, "row line"),
            (self.boundary_confidence, self.table.boundaries, "boundary"),
        ):
            if any(not 0 <= value <= 1 for value in found):
                raise ValueError(f"{name} confidence must lie between 0 and 1")
            if found and len(found) != len(lines):
                raise ValueError(f"need one confidence for each {name}")

    @property
    def rows(self) -> int:
        return max(0, len(self.lines) - 1)

    @property
    def columns(self) -> int:
        return len(self.table.boundaries) - 1


@dataclass(frozen=True)
class Reading:
    """A text for a cell. `source` is a model with its version, or an annotator."""

    text: str
    kind: Literal["predicted", "annotated"]
    source: str
    confidence: float | None = None
    model_id: str | None = None
    model_version: str | None = None
    decoding_method: str | None = None
    run_id: str | None = None
    normalized_date: str | None = None
    date_status: str | None = None
    date_layout: str | None = None

    def validate(self) -> None:
        if (
            not isinstance(self.text, str)
            or not isinstance(self.source, str)
            or not self.source.strip()
            or self.kind not in ("predicted", "annotated")
        ):
            raise ValueError("expected string text, source and predicted or annotated kind")
        if self.confidence is not None and (
            type(self.confidence) not in (int, float) or not 0 <= self.confidence <= 1
        ):
            raise ValueError("reading confidence must lie between 0 and 1")
        if self.date_status is not None and self.date_status not in (
            "valid",
            "incomplete",
            "unresolved",
            "invalid",
        ):
            raise ValueError("invalid date status")
        for value in (
            self.model_id,
            self.model_version,
            self.decoding_method,
            self.run_id,
            self.normalized_date,
            self.date_status,
            self.date_layout,
        ):
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError("expected non-empty reading metadata")


@dataclass(frozen=True)
class RegisteredValue:
    """What a register says about the person. Harmonised: not what is written in the cell."""

    value: str
    register: str
    record: str


@dataclass(frozen=True)
class ExtractedCell:
    table: int
    row: int
    col: int
    polygon: Quad  # top left, top right, bottom right, bottom left
    row_span: int = 1
    col_span: int = 1
    confidence: float | None = None  # that geometry and place are right; None: not estimated
    flags: tuple[Flag, ...] = ()
    readings: tuple[Reading, ...] = ()
    registered: tuple[RegisteredValue, ...] = ()

    def __post_init__(self) -> None:
        check_quad(self.polygon)
        object.__setattr__(self, "polygon", _quad(self.polygon))
        if any(
            type(i) is not int
            for i in (self.table, self.row, self.col, self.row_span, self.col_span)
        ):
            raise ValueError("indices and spans must be integers")
        if min(self.table, self.row, self.col) < 0 or min(self.row_span, self.col_span) < 1:
            raise ValueError("indices start at 0 and spans at 1")
        unknown = set(self.flags) - set(get_args(Flag))
        if unknown:
            raise ValueError(f"unknown flags: {sorted(unknown)}")
        if self.confidence is not None and (
            type(self.confidence) not in (int, float) or not 0 <= self.confidence <= 1
        ):
            raise ValueError("confidence must lie between 0 and 1")

    @property
    def box(self) -> tuple[float, float, float, float]:
        xs, ys = zip(*self.polygon, strict=True)
        return min(xs), min(ys), max(xs), max(ys)


@dataclass(frozen=True)
class Provenance:
    method: str
    version: str = ""  # code or model version
    experiment: str = ""
    steps: tuple[str, ...] = ()  # coordinate steps, as in `Transform.steps`
    references: tuple[str, ...] = ()


@dataclass(frozen=True)
class CellPage:
    """All cells of one image. `refused` are places in the grid that no valid cell fits."""

    page_id: str
    document_id: str
    width: int
    height: int
    origin: Origin
    provenance: Provenance
    grids: tuple[Grid, ...] = ()
    cells: tuple[ExtractedCell, ...] = ()
    refused: tuple[tuple[int, int, int], ...] = ()
    schema: str = SCHEMA
    image_filename: str | None = None
    image_sha256: str | None = None
    run_id: str | None = None

    def __post_init__(self) -> None:
        # Defensively copy sequences used in the cached geometry fingerprint.
        object.__setattr__(self, "cells", tuple(self.cells))
        object.__setattr__(self, "grids", tuple(self.grids))
        object.__setattr__(self, "refused", tuple(tuple(p) for p in self.refused))
        for name in ("document_id", "page_id", "image_filename", "run_id"):
            value = getattr(self, name)
            if value is None and name in ("run_id", "image_filename"):
                continue
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.image_sha256 is not None and (
            not isinstance(self.image_sha256, str)
            or not re.fullmatch("[0-9a-f]{64}", self.image_sha256)
        ):
            raise ValueError("invalid image_sha256")
        if (
            type(self.width) is not int
            or type(self.height) is not int
            or self.schema != SCHEMA
            or min(self.width, self.height) < 1
        ):
            raise ValueError("invalid schema or image size")
        if self.origin not in get_args(Origin):
            raise ValueError(f"unknown origin: {self.origin!r}")
        if len(self._places) != len(self.cells):
            raise ValueError("two cells have the same place")

    @cached_property
    def geometry_id(self) -> str:
        def points(values: Sequence[Point]) -> list[tuple[float, float]]:
            return [(float(x), float(y)) for x, y in values]

        grids = [
            (
                points(g.table.outline),
                [points((b.top, b.bottom)) for b in g.table.internal],
                [points((line.left, line.right)) for line in g.lines],
            )
            for g in self.grids
        ]
        cells = sorted(
            (c.table, c.row, c.col, c.row_span, c.col_span, points(c.polygon)) for c in self.cells
        )
        raw = json.dumps(
            [self.width, self.height, grids, cells, sorted(self.refused)], allow_nan=False
        )
        return hashlib.sha256(raw.encode()).hexdigest()

    @cached_property
    def _scope(self) -> str:
        raw = json.dumps([self.document_id, self.page_id, self.image_sha256, self.geometry_id])
        return hashlib.sha256(raw.encode()).hexdigest()

    @cached_property
    def _places(self) -> dict[tuple[int, int, int], ExtractedCell]:
        return {(c.table, c.row, c.col): c for c in self.cells}

    def cell_id(self, cell: ExtractedCell) -> str:
        original = self._places.get((cell.table, cell.row, cell.col))
        if original is None or (cell.polygon, cell.row_span, cell.col_span) != (
            original.polygon,
            original.row_span,
            original.col_span,
        ):
            raise ValueError("cell geometry does not belong to this page")
        return f"{self._scope}/t{cell.table}/r{cell.row}/c{cell.col}"

    @property
    def write(self) -> PageWriter:
        """Write a snapshot or projection. Existing targets raise FileExistsError by default."""
        return PageWriter(
            lambda: to_json(self),
            lambda: records(self, self.run_id, include_registered=False),
            lambda name: page_xml(self, image_filename=name),
            tuple((i, j) for i, g in enumerate(self.grids) for j in range(g.rows)),
            self._identity(),
        )

    def _identity(self) -> dict[str, Any]:
        return dict(
            document_id=self.document_id,
            page_id=self.page_id,
            image_filename=self.image_filename,
            image_width=self.width,
            image_height=self.height,
            image_sha256=self.image_sha256,
            geometry_id=self.geometry_id,
            run_id=self.run_id,
            geometry_origin=self.origin,
            provenance=dataclasses.asdict(self.provenance),
        )

    def to_arrow(self, level: str = "cell") -> "pa.Table":
        """Return the cell, row or reading projection with a stable schema. Requires PyArrow."""
        return self.write.to_arrow(level)


def corners(boundaries: Sequence[Boundary], lines: Sequence[RowLine]) -> np.ndarray:
    """Where every row line meets every column boundary: row lines x boundaries x (x, y)."""
    top = np.array([b.top for b in boundaries], float)
    low = np.array([b.bottom for b in boundaries], float)
    lean = (low[:, 0] - top[:, 0]) / (low[:, 1] - top[:, 1])  # x = start + lean * y
    start = top[:, 0] - lean * top[:, 1]
    left = np.array([v.left for v in lines], float)
    right = np.array([v.right for v in lines], float)
    rise = (right[:, 1] - left[:, 1]) / (right[:, 0] - left[:, 0])  # y = level + rise * x
    level = left[:, 1] - rise * left[:, 0]
    y = (level[:, None] + rise[:, None] * start) / (1 - rise[:, None] * lean)
    return np.stack([start + lean * y, y], axis=2)


def quads(points: np.ndarray) -> np.ndarray:
    """Cells of a grid of corners: rows x columns x 4 corners x 2, clockwise from top left."""
    return np.stack([points[:-1, :-1], points[:-1, 1:], points[1:, 1:], points[1:, :-1]], axis=2)


def build(
    grids: Sequence[Grid], size: tuple[int, int], weak: float = 0.5
) -> tuple[tuple[ExtractedCell, ...], tuple[tuple[int, int, int], ...]]:
    """Cells of all tables, and the places where lines cross so that no cell exists.

    A place is never given to another cell instead: rows and columns keep their numbers.
    """
    cells, refused = [], []
    width, height = size
    for t, grid in enumerate(grids):
        if grid.rows < 1 or grid.columns < 1:
            continue
        shapes = quads(corners(grid.table.boundaries, grid.lines))
        tall = shapes[:, :, 3, 1] - shapes[:, :, 0, 1]
        wide = shapes[:, :, 1, 0] - shapes[:, :, 0, 0]
        usual, whole = float(np.median(tall)), float(wide.sum(1).mean())
        for r in range(grid.rows):
            for c in range(grid.columns):
                a, b, e, d = ((float(x), float(y)) for x, y in shapes[r, c])
                quad: Quad = (a, b, e, d)
                flags: list[Flag] = []
                xs, ys = shapes[r, c].T
                if min(xs.min(), ys.min()) < 0 or xs.max() > width or ys.max() > height:
                    flags.append("outside_image")
                sure = 1.0
                if grid.boundary_confidence:
                    side = min(grid.boundary_confidence[c : c + 2])
                    sure *= side
                    if side < weak:
                        flags.append("uncertain_column")
                if grid.line_confidence:
                    side = min(grid.line_confidence[r : r + 2])
                    sure *= side
                    if side < weak:
                        flags.append("uncertain_row")
                if grid.rows == 1:
                    flags.append("no_rows_found")
                elif not 0.6 <= tall[r, c] / max(usual, 1e-9) <= 1.7:
                    flags.append("odd_height")
                if wide[r, c] < 0.025 * whole:
                    flags.append("narrow_column")
                known = bool(grid.boundary_confidence or grid.line_confidence)
                try:
                    cells.append(
                        ExtractedCell(
                            t, r, c, quad, confidence=sure if known else None, flags=tuple(flags)
                        )
                    )
                except ValueError:
                    refused.append((t, r, c))
    return tuple(cells), tuple(refused)


@dataclass(frozen=True)
class Crop:
    """Pixels of one cell, and the map from the image to them."""

    image: np.ndarray
    frame: Transform


def cut(image: np.ndarray, cell: ExtractedCell, margin: float = 0.0) -> Crop:
    """Original pixels of the box around the cell, `margin` cell heights wider on each side.

    Clipped to the image. Raises ValueError when nothing of the cell lies in the image.
    """
    x0, y0, x1, y1 = cell.box
    extra = margin * (y1 - y0)
    high, wide = image.shape[:2]
    left, top = max(0, math.floor(x0 - extra)), max(0, math.floor(y0 - extra))
    right, low = min(wide, math.ceil(x1 + extra)), min(high, math.ceil(y1 + extra))
    if right <= left or low <= top:
        raise ValueError("the cell lies outside the image")
    return Crop(image[top:low, left:right].copy(), crop_frame(left, top))


def straighten(image: np.ndarray, cell: ExtractedCell, height: int = 64) -> Crop:
    """The cell as an upright rectangle, `height` pixels high, white outside the image."""
    a, b, e, d = cell.polygon
    tall = (math.dist(a, d) + math.dist(b, e)) / 2
    wide = (math.dist(a, b) + math.dist(d, e)) / 2
    size = max(1, round(wide * height / tall)), height
    frame = from_quad(cell.polygon, uses_reference=False, size=size)
    # OpenCV puts pixel centres at whole numbers; ours are at + 0.5.
    half = np.array([[1, 0, 0.5], [0, 1, 0.5], [0, 0, 1]])
    matrix = np.linalg.inv(half) @ np.array(frame.matrix) @ half
    done = cv2.warpPerspective(
        image,
        matrix,
        size,
        flags=cv2.INTER_AREA if tall > height else cv2.INTER_LINEAR,
        borderValue=(255, 255, 255),
    )
    return Crop(done, frame)


def to_json(page: CellPage) -> str:
    for c in page.cells:
        for reading in c.readings:
            reading.validate()
    return json.dumps(
        dict(dataclasses.asdict(page), geometry_id=page.geometry_id),
        ensure_ascii=False,
        allow_nan=False,
    )


def _point(value: Sequence[float]) -> Point:
    x, y = value
    return float(x), float(y)


def _quad(value: Sequence[Sequence[float]]) -> Quad:
    a, b, c, d = map(_point, value)
    return a, b, c, d


def from_json(text: str) -> CellPage:
    """Reads what `to_json` wrote. Raises ValueError when the record breaks the contract."""
    try:
        data: dict[str, Any] = json.loads(text, object_pairs_hook=unique_fields)
        if data["schema"] != SCHEMA:
            raise ValueError(f"unknown schema {data['schema']!r}")
        grids = tuple(
            Grid(
                Table(
                    _quad(g["table"]["outline"]),
                    tuple(
                        Boundary(_point(b["top"]), _point(b["bottom"]))
                        for b in g["table"]["internal"]
                    ),
                    tuple(
                        Cell(**{**a, "polygon": list(map(_point, a["polygon"]))})
                        for a in g["table"].get("cells", ())
                    ),
                ),
                tuple(RowLine(_point(v["left"]), _point(v["right"])) for v in g["lines"]),
                tuple(g["line_confidence"]),
                tuple(g["boundary_confidence"]),
            )
            for g in data["grids"]
        )
        cells = tuple(
            ExtractedCell(
                **{
                    **c,
                    "polygon": _quad(c["polygon"]),
                    "flags": tuple(c["flags"]),
                    "readings": tuple(Reading(**r) for r in c["readings"]),
                    "registered": tuple(RegisteredValue(**r) for r in c["registered"]),
                }
            )
            for c in data["cells"]
        )
        source = data["provenance"]
        expected = data.pop("geometry_id", None)
        page = CellPage(
            **{
                **data,
                "grids": grids,
                "cells": cells,
                "refused": tuple((t, r, c) for t, r, c in data["refused"]),
                "provenance": Provenance(
                    **{
                        **source,
                        "steps": tuple(source["steps"]),
                        "references": tuple(source["references"]),
                    }
                ),
            }
        )
        if expected is not None and expected != page.geometry_id:
            raise ValueError("geometry_id mismatch")
        for c in cells:
            for r in c.readings:
                r.validate()
        return page
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"malformed cell page: {type(error).__name__}: {error}") from error


def _state(cell: ExtractedCell) -> str:
    """`empty` only if something read the cell and found nothing. Geometry cannot know."""
    if not cell.readings:
        return "unknown"
    return "text" if any(r.text for r in cell.readings) else "empty"


def notes(page: CellPage, cell: ExtractedCell) -> dict[str, Any]:
    """What a region must carry so that its cell can be found again."""
    return {
        "geometry_id": page.geometry_id,
        "image_sha256": page.image_sha256,
        "cell_id": page.cell_id(cell),
        "page_id": page.page_id,
        "box": list(cell.box),
        "document_id": page.document_id,
        "table_index": cell.table,
        "row_index": cell.row,
        "col_index": cell.col,
        "row_span": cell.row_span,
        "col_span": cell.col_span,
        "cell_state": _state(cell),
        "geometry_confidence": cell.confidence,
        "flags": list(cell.flags),
        "page_polygon": [round(v, 2) for point in cell.polygon for v in point],
        "geometry_origin": page.origin,
        "structure_model": f"{page.provenance.method} {page.provenance.version}".strip(),
        "experiment": page.provenance.experiment,
    }


def records(
    page: CellPage, run_id: str | None, image_sha256: str = "", *, include_registered: bool = True
) -> Iterator[dict[str, Any]]:
    """One flat row per cell, for JSON lines or a columnar store. None means unknown."""
    if image_sha256 and page.image_sha256 and image_sha256 != page.image_sha256:
        raise ValueError("image_sha256 mismatch")
    for cell in page.cells:
        for reading in cell.readings:
            reading.validate()
        row = {
            **page._identity(),
            "run_id": run_id,
            **{k: v for k, v in notes(page, cell).items() if k != "page_polygon"},
            "image_sha256": image_sha256 or page.image_sha256,
            "polygon": [v for point in cell.polygon for v in point],
            "readings": [dataclasses.asdict(r) for r in cell.readings],
        }
        if include_registered:
            # Preserve the original, page-local identifier in the legacy register export.
            row["cell_id"] = f"{page.page_id}/t{cell.table}/r{cell.row}/c{cell.col}"
            row["registered"] = [dataclasses.asdict(r) for r in cell.registered]
        yield row


NAMESPACE = "http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15"
CUSTOM = ("geometry_confidence", "flags", "geometry_origin", "structure_model")
_XML_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _xml_text(value: str) -> str:
    """Strip characters disallowed by XML 1.0 while keeping tab, LF and CR."""
    return _XML_ILLEGAL.sub("", value)


def _whole(page: CellPage, points: Any) -> list[tuple[int, int]]:  # noqa: ANN401
    """Whole pixels inside the image, as HTRflow and PAGE want them."""
    return [
        (min(page.width, max(0, round(x))), min(page.height, max(0, round(y)))) for x, y in points
    ]


def page_xml(page: CellPage, *, image_filename: str | None = None) -> str:
    """PAGE 2019 with a TableRegion per table and a TextRegion with a TableCellRole per cell.

    Confidence, flags, model and origin go into `custom`, which other programs may ignore.
    """

    def coords(parent: ET.Element, points: list[tuple[int, int]]) -> None:
        if len(set(points)) < 3:
            raise ValueError("polygon collapses after clipping and rounding")
        ET.SubElement(parent, "Coords", points=" ".join(f"{x},{y}" for x, y in points))

    root = ET.Element("PcGts", xmlns=NAMESPACE)
    about = ET.SubElement(root, "Metadata")
    ET.SubElement(about, "Creator").text = _xml_text(f"htr-tables {page.provenance.method}")
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
    ET.SubElement(about, "Created").text = now
    ET.SubElement(about, "LastChange").text = now
    sheet = ET.SubElement(
        root,
        "Page",
        imageFilename=_xml_text(image_filename or page.image_filename or page.page_id),
        imageWidth=str(page.width),
        imageHeight=str(page.height),
    )
    for table in sorted({c.table for c in page.cells}):
        cells = [c for c in page.cells if c.table == table]
        flat = _whole(page, [p for c in cells for p in c.polygon])
        xs, ys = zip(*flat, strict=True)
        rows, columns = (
            max(getattr(c, a) + getattr(c, b) for c in cells)
            for a, b in (("row", "row_span"), ("col", "col_span"))
        )
        if table < len(page.grids):
            rows = max(rows, page.grids[table].rows)
            columns = max(columns, page.grids[table].columns)
        outer = ET.SubElement(
            sheet, "TableRegion", id=f"t{table}", rows=str(rows), columns=str(columns)
        )
        coords(
            outer, [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)), (min(xs), max(ys))]
        )
        for c in cells:
            extra = {k: v for k, v in notes(page, c).items() if k in CUSTOM}
            extra.update(
                page._identity(),
                cell_id=page.cell_id(c),
                readings=[
                    {k: v for k, v in dataclasses.asdict(r).items() if k != "text"}
                    for r in c.readings
                ],
            )
            inner = ET.SubElement(
                outer,
                "TextRegion",
                id=f"t{table}r{c.row}c{c.col}",
                custom=_xml_text(json.dumps(extra)),
            )
            coords(inner, _whole(page, c.polygon))
            role = ET.SubElement(inner, "Roles")
            place = {
                "rowIndex": c.row,
                "columnIndex": c.col,
                "rowSpan": c.row_span,
                "colSpan": c.col_span,
            }
            ET.SubElement(
                role, "TableCellRole", {k: str(v) for k, v in place.items()}, header="false"
            )
            for n, r in enumerate(c.readings):
                r.validate()
                text = ET.SubElement(inner, "TextEquiv", index=str(n))
                if r.confidence is not None:
                    text.set("conf", str(r.confidence))
                text.set("comments", _xml_text(r.source))
                ET.SubElement(text, "Unicode").text = _xml_text(r.text)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)
