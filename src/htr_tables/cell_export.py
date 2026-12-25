"""Cells for other programs: HTRflow regions, PAGE XML 2019 and one JSON row per cell.

HTRflow is imported only for registration or attachment without explicit region classes.
What each format keeps and loses: docs/htrflow-cells.md.
"""

import dataclasses
import math
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from htr_tables.cells import NAMESPACE as NAMESPACE
from htr_tables.cells import CellPage, Reading, _whole, from_json
from htr_tables.cells import notes as notes
from htr_tables.cells import page_xml as page_xml
from htr_tables.cells import records as records
from htr_tables.date_norm import normalize_date
from htr_tables.files import file_hash

STEP, GUIDED = "tablecells", "guideddates"  # HTRflow looks steps up in lower case


def _check_image(page: CellPage, document: Any) -> None:  # noqa: ANN401
    """Use a file digest when the pinned HTRflow document exposes its local source."""
    if not page.image_sha256:
        return
    digest = getattr(document, "image_sha256", None)
    source = getattr(document, "_image_path", None)
    if source is not None:
        digest = file_hash(Path(source))
    if digest is not None and digest != page.image_sha256:
        raise ValueError("HTRflow image_sha256 mismatch")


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
    _check_image(page, document)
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
    date_layout: str | None = None,
    model_id: str | None = None,
    model_version: str | None = None,
    decoding_method: str | None = None,
    run_id: str | None = None,
) -> CellPage:
    """Append the first prediction per cell. Date validation is opt-in for general tables."""
    _check_image(page, document)
    found: dict[str, tuple[Reading, ...]] = {}
    expected = {page.cell_id(c): c for c in page.cells}
    offsets = {
        id(child): (parent.polygon.xmin, parent.polygon.ymin)
        for parent in getattr(document, "regions", ())
        if hasattr(parent.polygon, "xmin")
        for child in parent.regions
    }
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
        for field in ("geometry_id", "image_sha256"):
            if region.annotations.get(field, getattr(page, field)) != getattr(page, field):
                raise ValueError(f"cell {name} has a different {field}")
        if name in expected:
            if id(region) in offsets:
                x, y = offsets[id(region)]
                actual = [(u + x, v + y) for u, v in region.polygon]
                if actual != _whole(page, expected[name].polygon):
                    raise ValueError(f"cell {name} has a different polygon")
            values = notes(page, expected[name])
            for field in (
                "page_polygon",
                "box",
                "table_index",
                "row_index",
                "col_index",
                "row_span",
                "col_span",
            ):
                if region.annotations.get(field, values[field]) != values[field]:
                    raise ValueError(f"cell {name} has a different {field}")
        if region.transcription:
            texts = region.transcription if alternatives else region.transcription[:1]
            found[name] = tuple(
                Reading(
                    t.text,
                    "predicted",
                    source,
                    None if t.confidence is None else float(t.confidence),
                    model_id=model_id,
                    model_version=model_version,
                    decoding_method=decoding_method,
                    run_id=run_id,
                )
                for t in texts
            )
        else:
            found[name] = ()
    return with_readings(page, found, least=least, check_dates=check_dates, date_layout=date_layout)


def with_readings(
    page: CellPage,
    results: Mapping[str, Reading | Sequence[Reading]],
    *,
    least: float = 0.0,
    check_dates: bool = False,
    date_layout: str | None = None,
) -> CellPage:
    """Append a page's readings by cell ID. Only the first new candidate drives flags."""
    if not 0 <= least <= 1:
        raise ValueError("least must lie between 0 and 1")
    if date_layout is not None:
        normalize_date("", date_layout)
    unknown = set(results) - {page.cell_id(c) for c in page.cells}
    if unknown:
        raise ValueError(f"{len(unknown)} results refer to cells that this page does not have")
    cells = []
    for c in page.cells:
        value = results.get(page.cell_id(c), ())
        readings = (value,) if isinstance(value, Reading) else tuple(value)
        for reading in readings:
            if not isinstance(reading, Reading):
                raise ValueError("expected Reading objects")
            reading.validate()
        if check_dates or date_layout:
            normalized = []
            for item in readings:
                parsed = normalize_date(item.text, date_layout or "")
                normalized.append(
                    dataclasses.replace(
                        item,
                        normalized_date=parsed.normalized_date or None,
                        date_status=parsed.status,
                        date_layout=parsed.layout,
                    )
                )
            readings = tuple(normalized)
        if readings:
            r = readings[0]
            flags = set(c.flags)
            if r.confidence is not None and r.confidence < least:
                flags.add("doubtful_text")
            if (check_dates or date_layout) and not r.normalized_date:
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
            stem = Path(page.image_filename).stem if page.image_filename else page.page_id
            if stem != document.image_name:
                raise ValueError(f"expected image stem {stem!r}, got {document.image_name!r}")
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
