"""Cells for other programs: HTRflow regions, PAGE XML 2019 and one JSON row per cell.

HTRflow is not needed and not imported here except in `register`, which is called by programs that
have it. What each format keeps and loses: docs/htrflow-cells.md.
"""

import dataclasses
import json
import math
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from htr_tables.cells import CellPage, ExtractedCell, Reading, from_json
from htr_tables.dates import possible

NAMESPACE = "http://schema.primaresearch.org/PAGE/gts/pagecontent/2019-07-15"
CUSTOM = ("geometry_confidence", "flags", "geometry_origin", "structure_model")
STEP, GUIDED = "tablecells", "guideddates"  # HTRflow looks steps up in lower case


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


def attach(page: CellPage, document: Any, region: Callable[..., Any],  # noqa: ANN401
           polygon: Callable[..., Any]) -> int:  # fmt: skip
    """Add tables with their cells to an HTRflow document; returns the number of cells.

    `region` and `polygon` are HTRflow's own classes. A polygon in HTRflow counts from the box of
    its parent, so the exact page coordinates also travel as `page_polygon`.
    """
    if (document.polygon.width, document.polygon.height) != (page.width, page.height):
        raise ValueError("cells and document were made from images of different size")
    count = 0
    for table in sorted({c.table for c in page.cells}):
        cells = [c for c in page.cells if c.table == table]
        shapes = [_whole(page, c.polygon) for c in cells]
        flat = [p for s in shapes for p in s]
        left, top = min(x for x, _ in flat), min(y for _, y in flat)
        right, low = max(x for x, _ in flat), max(y for _, y in flat)
        children = [
            region(polygon([(x - left, y - top) for x, y in shape]), **notes(page, cell))
            for cell, shape in zip(cells, shapes, strict=True)
            if len({x for x, _ in shape}) > 1 and len({y for _, y in shape}) > 1
        ]
        box = polygon([(left, top), (right, top), (right, low), (left, low)])
        region(box, children, segmentation_label="table", table_index=table).attach(document)
        count += len(children)
    return count


def page_xml(page: CellPage) -> str:
    """PAGE 2019 with a TableRegion per table and a TextRegion with a TableCellRole per cell.

    Confidence, flags, model and origin go into `custom`, which other programs may ignore.
    """
    ET.register_namespace("", NAMESPACE)

    def tag(name: str) -> str:
        return f"{{{NAMESPACE}}}{name}"

    def coords(parent: ET.Element, points: list[tuple[int, int]]) -> None:
        ET.SubElement(parent, tag("Coords"), points=" ".join(f"{x},{y}" for x, y in points))

    root = ET.Element(tag("PcGts"))
    about = ET.SubElement(root, tag("Metadata"))
    ET.SubElement(about, tag("Creator")).text = f"htr-tables {page.provenance.method}"
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S")
    ET.SubElement(about, tag("Created")).text = now
    ET.SubElement(about, tag("LastChange")).text = now
    sheet = ET.SubElement(root, tag("Page"), imageFilename=page.page_id,
                          imageWidth=str(page.width), imageHeight=str(page.height))  # fmt: skip
    for table in sorted({c.table for c in page.cells}):
        cells = [c for c in page.cells if c.table == table]
        flat = _whole(page, [p for c in cells for p in c.polygon])
        xs, ys = zip(*flat, strict=True)
        rows, columns = (max(getattr(c, a) + getattr(c, b) for c in cells)
                         for a, b in (("row", "row_span"), ("col", "col_span")))  # fmt: skip
        outer = ET.SubElement(sheet, tag("TableRegion"), id=f"t{table}", rows=str(rows),
                              columns=str(columns))  # fmt: skip
        coords(outer, [(min(xs), min(ys)), (max(xs), min(ys)), (max(xs), max(ys)),
                       (min(xs), max(ys))])  # fmt: skip
        for c in cells:
            extra = {k: v for k, v in notes(page, c).items() if k in CUSTOM}
            inner = ET.SubElement(outer, tag("TextRegion"), id=f"t{table}r{c.row}c{c.col}",
                                  custom=json.dumps(extra))  # fmt: skip
            coords(inner, _whole(page, c.polygon))
            role = ET.SubElement(inner, tag("Roles"))
            place = {"rowIndex": c.row, "columnIndex": c.col, "rowSpan": c.row_span,
                     "colSpan": c.col_span}  # fmt: skip
            ET.SubElement(role, tag("TableCellRole"), {k: str(v) for k, v in place.items()},
                          header="false")  # fmt: skip
            for n, r in enumerate(c.readings):
                text = ET.SubElement(inner, tag("TextEquiv"), index=str(n))
                if r.confidence is not None:
                    text.set("conf", str(r.confidence))
                text.set("comments", r.source)
                ET.SubElement(text, tag("Unicode")).text = r.text
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def records(page: CellPage, run_id: str, image_sha256: str = "") -> Iterator[dict[str, Any]]:
    """One flat row per cell, for JSON lines or a columnar store. None means unknown."""
    for cell in page.cells:
        yield {
            "run_id": run_id,
            "page_id": page.page_id,
            "document_id": page.document_id,
            "image_sha256": image_sha256 or None,
            **{k: v for k, v in notes(page, cell).items() if k != "page_polygon"},
            "polygon": [v for point in cell.polygon for v in point],
            "readings": [dataclasses.asdict(r) for r in cell.readings],
            "registered": [dataclasses.asdict(r) for r in cell.registered],
        }


def collect(page: CellPage, document: Any, source: str,  # noqa: ANN401
            least: float = 0.0) -> CellPage:  # fmt: skip
    """The page with what HTRflow read, found again by `cell_id`. Texts are not changed.

    A reading below `least` is flagged `doubtful_text`, one that is no possible date of the kind
    `day/month year` is flagged `no_date`, so this is for columns of dates. A
    flag asks for review and never alters a text.
    """
    found = {}
    for region in document.traverse():
        name = region.annotations.get("cell_id") if hasattr(region, "annotations") else None
        if name and region.transcription:
            best = region.transcription[0]
            sure = None if best.confidence is None else float(best.confidence)
            found[name] = Reading(best.text, "predicted", source, sure)
    unknown = set(found) - {page.cell_id(c) for c in page.cells}
    if unknown:
        raise ValueError(f"{len(unknown)} readings belong to cells that this page does not have")
    cells = []
    for c in page.cells:
        r = found.get(page.cell_id(c))
        if r is not None:
            flags = set(c.flags)
            if r.confidence is not None and r.confidence < least:
                flags.add("doubtful_text")
            if possible(r.text) is not True:
                flags.add("no_date")
            c = dataclasses.replace(c, readings=(*c.readings, r), flags=tuple(sorted(flags)))
        cells.append(c)
    return dataclasses.replace(page, cells=tuple(cells))


def register(steps: Any) -> None:  # noqa: ANN401
    """Make `TableCells` and `GuidedDates` known to HTRflow: `register(htrflow.pipeline.steps)`.

    HTRflow lists its steps when it is imported, so a step from outside must add itself.
    """
    from htrflow.document import Region, Text
    from htrflow.utils.geometry import Polygon

    class TableCells(steps.PipelineStep):
        """Adds cells that were found beforehand, from `<cells>/<image name>.json`."""

        def __init__(self, cells: str, least_confidence: float = 0.0) -> None:
            if not 0 <= least_confidence <= 1 or not math.isfinite(least_confidence):
                raise ValueError("least_confidence must lie between 0 and 1")
            self.cells, self.least = Path(cells), least_confidence

        def run(self, document: Any) -> Any:  # noqa: ANN401
            text = (self.cells / f"{document.image_name}.json").read_text("utf-8")
            page = from_json(text)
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

            self.reader = readers.load(reader, f"guided {layout}")
            self.batch = batch_size

        def run(self, document: Any) -> Any:  # noqa: ANN401
            import numpy as np

            image = np.array(document.image)
            active = [r for r in document.leaves() if r.is_active]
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
