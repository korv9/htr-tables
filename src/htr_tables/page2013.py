"""Read tables from PAGE 2013 XML as written by Transkribus."""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

Point = tuple[float, float]


@dataclass(frozen=True)
class Cell:
    row: int
    col: int
    polygon: list[Point]  # page pixels
    row_span: int = 1
    col_span: int = 1
    kind: str | None = None  # line, multi-line, same-as, empty; None when not annotated
    text: str | None = None  # None when not transcribed


@dataclass(frozen=True)
class Table:
    polygon: list[Point]
    cells: list[Cell] = field(default_factory=list)


@dataclass(frozen=True)
class Page:
    image: str
    width: int
    height: int
    tables: list[Table]


def _name(element: ET.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def _children(element: ET.Element, name: str) -> list[ET.Element]:
    return [child for child in element if _name(child) == name]


def _required(element: ET.Element, name: str) -> str:
    value = element.get(name)
    if value is None:
        raise ValueError(f"{_name(element)} has no {name}")
    return value


def _polygon(element: ET.Element) -> list[Point]:
    coords = _children(element, "Coords")
    points = coords[0].get("points", "") if coords else ""
    pairs = (pair.split(",") for pair in points.split())
    return [(float(x), float(y)) for x, y in pairs]


def _cell(element: ET.Element) -> Cell:
    kind = re.search(r"structure\s*\{[^}]*type:([^;}]+)", element.get("custom") or "")
    lines = [
        (unicode.text or "")
        for line in _children(element, "TextLine")
        for equiv in _children(line, "TextEquiv")[:1]
        for unicode in _children(equiv, "Unicode")
    ]
    text = "\n".join(line for line in lines if line.strip())
    return Cell(
        row=int(_required(element, "row")),
        col=int(_required(element, "col")),
        row_span=int(element.get("rowSpan", 1)),
        col_span=int(element.get("colSpan", 1)),
        polygon=_polygon(element),
        kind=kind.group(1).strip() if kind else None,
        text=text or None,
    )


def read_page(path: Path) -> Page:
    data = path.read_bytes()
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise ValueError(f"{path.name}: document type declarations are not accepted")
    pages = [e for e in ET.fromstring(data) if _name(e) == "Page"]
    if len(pages) != 1:
        raise ValueError(f"{path.name}: expected one Page, found {len(pages)}")
    page = pages[0]
    return Page(
        image=_required(page, "imageFilename"),
        width=int(_required(page, "imageWidth")),
        height=int(_required(page, "imageHeight")),
        tables=[
            Table(_polygon(t), [_cell(c) for c in _children(t, "TableCell")])
            for t in page.iter()
            if _name(t) == "TableRegion"
        ],
    )
