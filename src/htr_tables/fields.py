"""One value of one person: where it stands, what was read, what a register says, what a person saw.

Five things are kept apart and never copied into each other:

1. what is written: known only through `reviews`, by a person who had not seen the rest
2. what a model reads: `predicted_text`, as it came
3. what a register records, and
4. what a database has harmonised: `reference_value`, with `reference_kind` saying which of them
5. what a person has verified: `verified_text`

`normalized_value` is a reading of 2 by rule. When the rule is not sure it is None.
"""

import calendar
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from typing import Any, Literal, get_args

from htr_tables.cells import CellPage, ExtractedCell
from htr_tables.dates import date_of
from htr_tables.geometry import Quad, check_quad
from htr_tables.profiles import Kind, SourceProfile

SCHEMA = "htr-tables/field/1"
MONTHS = ("jan", "feb", "mar", "apr", "maj", "jun", "jul", "aug", "sep", "okt", "nov", "dec")
ReferenceKind = Literal["registered", "harmonised"]
Status = Literal["unverified", "verified", "corrected", "unreadable"]
Geometry = Literal["right", "cut", "wrong place", "unsure"]


def _century(two: str, period: tuple[int, int]) -> str | None:
    """The only year of the period that ends so. None if there is no such year, or several."""
    fits = [y for y in range(period[0], period[1] + 1) if y % 100 == int(two)]
    return str(fits[0]) if len(fits) == 1 else None


def _day(year: str, month: str, day: str) -> str | None:
    y, m, d = int(year), int(month), int(day)
    if not 1 <= m <= 12 or not 1 <= d <= calendar.monthrange(y, m)[1]:
        return None
    return f"{y:04d}-{m:02d}-{d:02d}"


def normalise(text: str, kind: Kind, period: tuple[int, int]) -> str | None:
    """The value of a text, or None when it cannot be told. Never a guess, never a correction.

    A year of two digits gets its century from the period of the entries, so this is wrong for an
    entry from another time. Birth years are never completed.
    """
    plain = " ".join(text.split())
    if kind in ("text", "mark"):
        return plain or None
    if kind == "month":
        name = plain.rstrip(".").lower().replace("mai", "maj").replace("oct", "okt")
        fits = [i for i, m in enumerate(MONTHS, 1) if len(name) >= 3 and name.startswith(m)]
        return str(fits[0]) if fits else None
    if kind == "year":
        return plain if re.fullmatch(r"1[5-9]\d\d", plain) else None
    if kind in ("day", "number"):
        if not re.fullmatch(r"\d{1,5}", plain) or (kind == "day" and not 1 <= int(plain) <= 31):
            return None
        return str(int(plain))
    if kind == "year day/month":
        got = re.fullmatch(r"(\d{4}|\d\d)(?: (\d{1,2})/(\d{1,2}))?", plain)
        if not got:
            return None
        year, day, month = got[1], got[2], got[3]
    else:
        found = date_of(plain)
        if found is None or not re.fullmatch(r"\d\d|\d{4}", found.year):
            return None
        year, day, month = found.year, found.day, found.month
        if not (day.isdigit() and month.isdigit()):
            return None
    full = year if len(year) == 4 else _century(year, period)
    if full is None or day is None:
        return full
    return _day(full, month, day)


@dataclass(frozen=True)
class HumanReview:
    reviewer: str  # a pseudonym
    at: str  # ISO 8601
    text: str | None  # as written; None: cannot be read
    geometry: Geometry
    saw_reference: bool  # before the text was given. Then it verifies nothing
    saw_prediction: bool

    def __post_init__(self) -> None:
        if self.geometry not in get_args(Geometry):
            raise ValueError(f"unknown judgement: {self.geometry!r}")


@dataclass(frozen=True)
class FieldRecord:
    # place
    source: str
    volume_id: str
    page: int
    row: int | None  # as printed, from 1. None: the rows found are not those of the form
    column: int | None  # as numbered on the form, from 1
    field: str | None
    cell_id: str
    polygon: Quad  # pixels of the original image
    # values
    predicted_text: str | None
    normalized_value: str | None
    reference_value: str | None = None
    reference_kind: ReferenceKind | None = None
    reference_status: str = "none"  # none, linked, ambiguous
    reference_agreement: bool | None = None
    # quality
    geometry_confidence: float | None = None
    recognition_confidence: float | None = None
    flags: tuple[str, ...] = ()
    verification_status: Status = "unverified"
    verified_text: str | None = None
    requires_review: bool = True
    reviews: tuple[HumanReview, ...] = ()
    # origin
    document_id: str = ""
    image_sha256: str = ""
    geometry_origin: str = "predicted"
    structure_model: str = ""
    reader: str = ""
    register: str = ""
    run_id: str = ""
    schema: str = SCHEMA

    def __post_init__(self) -> None:
        check_quad(self.polygon)
        for sure in (self.geometry_confidence, self.recognition_confidence):
            if sure is not None and not 0 <= sure <= 1:
                raise ValueError("confidence must lie between 0 and 1")
        if self.verification_status not in get_args(Status):
            raise ValueError(f"unknown status: {self.verification_status!r}")
        if self.verification_status != "unverified" and not self.reviews:
            raise ValueError("only a review by a person can verify")
        if self.reference_agreement is not None and self.reference_value is None:
            raise ValueError("nothing to agree with")
        if (self.reference_value is None) != (self.reference_kind is None):
            raise ValueError("a reference value needs its kind, and the other way round")


def columns_of(page: CellPage, profile: SourceProfile, first: int | None = None) -> dict[int, int]:
    """Number on the form of the first column of each table, or nothing when it cannot be told.

    With `first`, the reader of the page knew the form and says where it began. Without it, tables
    are taken from left to right and must have exactly as many columns as the form.
    """
    if not profile.fields:
        return {}
    tables = sorted(range(len(page.grids)), key=lambda t: page.grids[t].table.outline[0][0])
    counts = [page.grids[t].columns for t in tables]
    if first is None and sum(counts) != len(profile.fields):
        return {}
    starts, at = {}, first or 1
    for t, count in zip(tables, counts, strict=True):
        starts[t] = at
        at += count
    return starts if at - 1 <= len(profile.fields) else {}


def from_page(
    page: CellPage,
    profile: SourceProfile,
    volume: str,
    folio: int,
    *,
    first: int | None = None,
    run_id: str = "",
    image_sha256: str = "",
) -> list[FieldRecord]:
    """A record per cell. Cells whose place on the form is unknown stay, without row or field."""
    starts = columns_of(page, profile, first)
    out = []
    for c in page.cells:
        column = starts[c.table] + c.col if c.table in starts else None
        field = profile.field(column) if column else None
        whole = profile.rows is not None and page.grids[c.table].rows == profile.rows
        read = next((r for r in c.readings if r.kind == "predicted"), None)
        out.append(FieldRecord(
            source=profile.name, volume_id=volume, page=folio,
            row=c.row + 1 if whole else None, column=column, field=field.name if field else None,
            cell_id=page.cell_id(c), polygon=c.polygon,
            predicted_text=read.text if read else None,
            normalized_value=normalise(read.text, field.kind, profile.period)
            if read and field else None,
            geometry_confidence=c.confidence,
            recognition_confidence=read.confidence if read else None,
            flags=tuple(c.flags), document_id=page.document_id, image_sha256=image_sha256,
            geometry_origin=page.origin,
            structure_model=f"{page.provenance.method} {page.provenance.version}".strip(),
            reader=read.source if read else "", run_id=run_id,
        ))  # fmt: skip
    return out


def compare(
    record: FieldRecord, values: Sequence[str | None], kind: ReferenceKind, register: str
) -> FieldRecord:
    """The record beside what a register says. The reading stays as it is.

    Several persons on one row, or a value that the register does not have, give no agreement:
    choosing the value that fits would make agreement out of doubt.
    """
    known = [v for v in values if v is not None]
    if not values:
        return record
    if len(values) > 1 or not known:
        status = "ambiguous" if len(values) > 1 else "linked"
        return replace(record, reference_status=status, register=register)
    mine = record.normalized_value
    return replace(record, reference_value=known[0], reference_kind=kind, register=register,
                   reference_status="linked",
                   reference_agreement=None if mine is None else mine == known[0])  # fmt: skip


def review(record: FieldRecord, seen: HumanReview) -> FieldRecord:
    """Adds a judgement; earlier ones stay. Agreement with a register never verifies anything."""
    record = replace(record, reviews=(*record.reviews, seen))
    if seen.saw_reference or seen.saw_prediction or seen.geometry != "right":
        return record
    if seen.text is None:
        return replace(record, verification_status="unreadable", verified_text=None)
    same = record.predicted_text is not None and seen.text == record.predicted_text
    status: Status = "verified" if same or record.predicted_text is None else "corrected"
    return replace(record, verification_status=status, verified_text=seen.text,
                   requires_review=False)  # fmt: skip


def to_json(record: FieldRecord) -> str:
    return json.dumps(asdict(record), ensure_ascii=False)


def from_json(text: str) -> FieldRecord:
    """Reads what `to_json` wrote. Raises ValueError when the record breaks the contract."""
    try:
        data: Mapping[str, Any] = json.loads(text)
        if data["schema"] != SCHEMA:
            raise ValueError(f"unknown schema {data['schema']!r}")
        a, b, c, d = ((float(x), float(y)) for x, y in data["polygon"])
        reviews = tuple(HumanReview(**r) for r in data["reviews"])
        flags = tuple(data["flags"])
        return FieldRecord(**{**data, "polygon": (a, b, c, d), "flags": flags, "reviews": reviews})
    except (KeyError, TypeError) as error:
        raise ValueError(f"malformed record: {type(error).__name__}: {error}") from error


def cell_of(page: CellPage, record: FieldRecord) -> ExtractedCell:
    """Back to the cell, and so to the pixels."""
    for cell in page.cells:
        if page.cell_id(cell) == record.cell_id:
            return cell
    raise KeyError(record.cell_id)
