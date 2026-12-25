"""Cells for other programs: HTRflow regions, PAGE XML 2019 and one JSON row per cell.

HTRflow is imported only for registration or attachment without explicit region classes.
What each format keeps and loses: docs/htrflow-cells.md.
"""

import dataclasses
import json
import math
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from htr_tables.cells import CellPage, ExtractedCell, Reading, from_json
from htr_tables.dates import possible

NAMESPACE = "http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15"
CUSTOM = ("geometry_confidence", "flags", "geometry_origin", "structure_model")
STEP, GUIDED = "tablecells", "guideddates"  # HTRflow looks steps up in lower case
_XML_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _xml_text(value: str) -> str:
    """Strip characters disallowed by XML 1.0 while keeping tab, LF and CR."""
    return _XML_ILLEGAL.sub("", value)


def _whole(page: CellPage, points: Any) -> list[tuple[int, int]]:  # noqa: ANN401
    """Whole pixels inside the image, as HTRflow and PAGE want them."""
    return [(min(page.width, max(0, round(x))), min(page.height, max(0, round(y))))
            for x, y in points]  # fmt: skip


def _state(cell: ExtractedCell) -> str:
    """`empty` only if something read the cell and found nothing. Geometry cannot know."""
    if not cell.readings:
        return "unknown"
    return "text" if any(r.text for r in cell.readings) else "empty"


def notes(page: CellPage, cell: ExtractedCell) -> dict[str, Any]:
    """What a region must carry so that its cell can be found again."""
    return {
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


def attach(page: CellPage, document: Any, region: Callable[..., Any] | None = None,  # noqa: ANN401
           polygon: Callable[..., Any] | None = None) -> int:  # fmt: skip
    """Add tables with their cells to an HTRflow document; returns the number of cells.

    `region` and `polygon` are HTRflow's own classes. A polygon in HTRflow counts from the box of
    its parent. The `page_polygon` annotation rounds page coordinates to hundredths of a pixel.
    """
    if region is None and polygon is None:
        try:
            from htrflow.document import Region
            from htrflow.utils.geometry import Polygon
        except ModuleNotFoundError as exc:
            if exc.name != "htrflow":
                raise
            raise ModuleNotFoundError(
                "Install HTRflow as described in docs/htrflow-cells.md"
            ) from exc
        region, polygon = Region, Polygon
    if region is None or polygon is None:
        raise ValueError("provide both Region and Polygon or neither")
    if getattr(document, "regions", ()):
        raise ValueError("attach requires an unsegmented document")
    if not page.cells:
        raise ValueError("no cells to attach, refusing to read the whole page")
    if (document.polygon.width, document.polygon.height) != (page.width, page.height):
        raise ValueError("cells and document were made from images of different size")
    shapes_by_id = {page.cell_id(c): _whole(page, c.polygon) for c in page.cells}
    for name, shape in shapes_by_id.items():
        if len({x for x, _ in shape}) < 2 or len({y for _, y in shape}) < 2:
            raise ValueError(f"{name}: cell has no width or height after clipping and rounding")
    count = 0
    for table in sorted({c.table for c in page.cells}):
        cells = [c for c in page.cells if c.table == table]
        shapes = [shapes_by_id[page.cell_id(c)] for c in cells]
        flat = [p for s in shapes for p in s]
        left, top = min(x for x, _ in flat), min(y for _, y in flat)
        right, low = max(x for x, _ in flat), max(y for _, y in flat)
        children = [
            region(polygon([(x - left, y - top) for x, y in shape]), **notes(page, cell))
            for cell, shape in zip(cells, shapes, strict=True)
        ]
        box = polygon([(left, top), (right, top), (right, low), (left, low)])
        region(box, children, segmentation_label="table", table_index=table).attach(document)
        count += len(children)
    return count


def page_xml(page: CellPage) -> str:
    """PAGE 2019 with a TableRegion per table and a TextRegion with a TableCellRole per cell.

    Confidence, flags, model and origin go into `custom`, which other programs may ignore.
    """

    def coords(parent: ET.Element, points: list[tuple[int, int]]) -> None:
        ET.SubElement(parent, "Coords", points=" ".join(f"{x},{y}" for x, y in points))

    root = ET.Element("PcGts", xmlns=NAMESPACE)
    about = ET.SubElement(root, "Metadata")
    ET.SubElement(about, "Creator").text = _xml_text(f"htr-tables {page.provenance.method}")
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
    ET.SubElement(about, "Created").text = now
    ET.SubElement(about, "LastChange").text = now
    sheet = ET.SubElement(root, "Page", imageFilename=_xml_text(page.page_id),
                          imageWidth=str(page.width), imageHeight=str(page.height))  # fmt: skip
    for table in sorted({c.table for c in page.cells}):
        cells = [c for c in page.cells if c.table == table]
        flat = _whole(page, [p for c in cells for p in c.polygon])
        xs, ys = zip(*flat, strict=True)
        rows, columns = (max(getattr(c, a) + getattr(c, b) for c in cells)
                         for a, b in (("row", "row_span"), ("col", "col_span")))  # fmt: skip
        outer = ET.SubElement(sheet, "TableRegion", id=f"t{table}", rows=str(rows),
                              columns=str(columns))  # fmt: skip
        coords(outer, [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)),
                       (min(xs), max(ys))])  # fmt: skip
        for c in cells:
            extra = {k: v for k, v in notes(page, c).items() if k in CUSTOM}
            inner = ET.SubElement(outer, "TextRegion", id=f"t{table}r{c.row}c{c.col}",
                                  custom=_xml_text(json.dumps(extra)))  # fmt: skip
            coords(inner, _whole(page, c.polygon))
            role = ET.SubElement(inner, "Roles")
            place = {"rowIndex": c.row, "columnIndex": c.col, "rowSpan": c.row_span,
                     "colSpan": c.col_span}  # fmt: skip
            ET.SubElement(role, "TableCellRole", {k: str(v) for k, v in place.items()},
                          header="false")  # fmt: skip
            for n, r in enumerate(c.readings):
                text = ET.SubElement(inner, "TextEquiv", index=str(n))
                if r.confidence is not None:
                    text.set("conf", str(r.confidence))
                text.set("comments", _xml_text(r.source))
                ET.SubElement(text, "Unicode").text = _xml_text(r.text)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def records(
    page: CellPage, run_id: str, image_sha256: str = "", *, include_registered: bool = True
) -> Iterator[dict[str, Any]]:
    """One flat row per cell, for JSON lines or a columnar store. None means unknown."""
    for cell in page.cells:
        row = {
            "run_id": run_id,
            "page_id": page.page_id,
            "document_id": page.document_id,
            "image_sha256": image_sha256 or None,
            **{k: v for k, v in notes(page, cell).items() if k != "page_polygon"},
            "polygon": [v for point in cell.polygon for v in point],
            "readings": [dataclasses.asdict(r) for r in cell.readings],
        }
        if include_registered:
            row["registered"] = [dataclasses.asdict(r) for r in cell.registered]
        yield row


def collect(page: CellPage, document: Any, source: str,  # noqa: ANN401
            least: float = 0.0) -> CellPage:  # fmt: skip
    """The page with what HTRflow read, found again by `cell_id`. Texts are not changed.

    A reading below `least` is flagged `doubtful_text`, one that is no possible date of the kind
    `day/month year` is flagged `no_date`, so this is for columns of dates. A
    flag asks for review and never alters a text.
    """
    return collect_readings(page, document, source, least, check_dates=True)


def collect_readings(
    page: CellPage,
    document: Any,  # noqa: ANN401
    source: str,
    least: float = 0.0,
    *,
    check_dates: bool = False,
    alternatives: bool = False,
) -> CellPage:
    """Append the first prediction per cell. Date validation is opt-in for general tables."""
    found: dict[str, tuple[Reading, ...]] = {}
    for region in document.traverse():
        if "cell_id" not in getattr(region, "annotations", {}):
            continue
        name = region.annotations["cell_id"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"invalid cell_id: {name!r}")
        if name in found:
            raise ValueError(f"duplicate cell_id: {name}")
        if region.annotations.get("document_id", page.document_id) != page.document_id:
            raise ValueError(f"cell {name} belongs to another document")
        if region.annotations.get("page_id", page.page_id) != page.page_id:
            raise ValueError(f"cell {name} belongs to another page")
        if region.transcription:
            texts = region.transcription if alternatives else region.transcription[:1]
            found[name] = tuple(
                Reading(
                    t.text,
                    "predicted",
                    source,
                    None if t.confidence is None else float(t.confidence),
                )
                for t in texts
            )
        else:
            found[name] = ()
    return with_readings(page, found, least=least, check_dates=check_dates)


def with_readings(
    page: CellPage,
    results: Mapping[str, Reading | Sequence[Reading]],
    *,
    least: float = 0.0,
    check_dates: bool = False,
) -> CellPage:
    """Append a page's readings by cell ID. Only the first new candidate drives flags."""
    if not 0 <= least <= 1:
        raise ValueError("least must lie between 0 and 1")
    unknown = set(results) - {page.cell_id(c) for c in page.cells}
    if unknown:
        raise ValueError(f"{len(unknown)} results refer to cells that this page does not have")
    cells = []
    for c in page.cells:
        value = results.get(page.cell_id(c), ())
        readings = (value,) if isinstance(value, Reading) else tuple(value)
        for reading in readings:
            if not isinstance(reading, Reading) or not isinstance(reading.text, str):
                raise ValueError("expected Reading objects with string text")
            if not reading.source.strip() or reading.kind not in ("predicted", "annotated"):
                raise ValueError("supply a reading source and a predicted or annotated kind")
            if reading.confidence is not None and not 0 <= reading.confidence <= 1:
                raise ValueError("reading confidence must lie between 0 and 1")
        if readings:
            r = readings[0]
            flags = set(c.flags)
            if r.confidence is not None and r.confidence < least:
                flags.add("doubtful_text")
            if check_dates and possible(r.text) is not True:
                flags.add("no_date")
            c = dataclasses.replace(
                c, readings=(*c.readings, *readings), flags=tuple(sorted(flags))
            )
        cells.append(c)
    return dataclasses.replace(page, cells=tuple(cells))


def register(steps: Any = None) -> None:  # noqa: ANN401
    """Make `TableCells` and `GuidedDates` known to HTRflow: `register(htrflow.pipeline.steps)`.

    HTRflow lists its steps when it is imported, so a step from outside must add itself.
    """
    try:
        from htrflow.document import Region, Text

        if steps is None:
            from htrflow.pipeline import steps as pipeline_steps

            steps = pipeline_steps
    except ModuleNotFoundError as exc:
        if exc.name != "htrflow":
            raise
        raise ModuleNotFoundError(
            "Install HTRflow in the adapter environment as described in docs/htrflow-cells.md"
        ) from exc
    from htrflow.utils.geometry import Polygon

    for key in (STEP, GUIDED):
        if key in steps.STEPS and getattr(steps.STEPS[key], "__module__", "") != __name__:
            raise ValueError(f"HTRflow step {key} is already registered by another provider")
    if STEP in steps.STEPS and GUIDED in steps.STEPS:
        return

    class TableCells(steps.PipelineStep):
        """Adds cells that were found beforehand, from `<cells>/<image name>.json`."""

        def __init__(
            self, cells: str, least_confidence: float = 0.0, document_id: str | None = None
        ) -> None:
            if not 0 <= least_confidence <= 1 or not math.isfinite(least_confidence):
                raise ValueError("least_confidence must lie between 0 and 1")
            self.cells, self.least = Path(cells), least_confidence
            self.document_id = document_id

        def run(self, document: Any) -> Any:  # noqa: ANN401
            text = (self.cells / f"{document.image_name}.json").read_text("utf-8")
            page = from_json(text)
            if page.page_id != document.image_name:
                raise ValueError(f"page_id {page.page_id!r} does not match {document.image_name!r}")
            if self.document_id is not None and page.document_id != self.document_id:
                raise ValueError("cell page belongs to another document")
            attach(page, document, Region, Polygon)
            for cell in document.leaves():  # doubtful cells stay, but are not read
                sure = cell.annotations.get("geometry_confidence")
                if sure is not None and sure < self.least:
                    cell.is_active = False
            return document

    class GuidedDates(steps.PipelineStep):
        """Reads every active cell with a reader that may write dates only, in one `layout`.

        Cells flagged `little_ink` are left unread: the guide makes a date of an empty cell. The
        picture is the box around the cell, without HTRflow's mask, since writing crosses lines.
        """

        def __init__(self, reader: str, layout: str, batch_size: int = 8) -> None:
            from htr_tables import readers
            from htr_tables.date_norm import LAYOUTS

            if reader not in ("lion", "fin", "tab"):
                raise ValueError("GuidedDates needs a TrOCR reader: lion, fin or tab")
            if layout not in (*LAYOUTS, "year month day", "any"):
                raise ValueError(f"unknown date layout: {layout}")
            if batch_size < 1:
                raise ValueError("batch_size must be positive")
            if not readers.folder_of(reader).is_dir():
                raise FileNotFoundError(
                    f"Missing local reader weights at {readers.folder_of(reader)}"
                )
            self.reader = readers.load(reader, f"guided {layout}")
            self.batch = batch_size

        def run(self, document: Any) -> Any:  # noqa: ANN401
            import numpy as np

            image = np.array(document.image)
            active = [r for r in document.leaves() if r.is_active]
            if any("page_polygon" not in r.annotations for r in active):
                raise ValueError("GuidedDates requires attached date cells")
            cells = [r for r in active if "little_ink" not in r.annotations.get("flags", ())]
            for k in range(0, len(cells), self.batch):
                part, shown = cells[k : k + self.batch], []
                for cell in part:
                    xs, ys = np.array(cell.annotations["page_polygon"]).reshape(-1, 2).T
                    shown.append(image[max(round(ys.min()), 0) : round(ys.max()),
                                       max(round(xs.min()), 0) : round(xs.max())])  # fmt: skip
                for cell, r in zip(part, self.reader.read(shown), strict=True):
                    cell.transcription = [Text(r.text, r.confidence)]
            return document

    steps.STEPS[STEP] = TableCells
    steps.STEPS[GUIDED] = GuidedDates
