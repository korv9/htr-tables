"""Linking rows of ward ledgers to a register extract of SwedPop's Rotemannen, on this computer.

RESTRICTED DATA. The extract holds individuals and may not be passed on. Nothing here prints or
writes a value; what the functions return stays in memory or in ignored folders, never in a cloud.

`ROTEMAN_ID` has twelve characters. SwedPop documents what goes into it (ledger, page, row), not
the layout. The layout below was inferred and holds for every id in the extract:

    LLLLL PPP S RR U     12345 067 0 08 1  (invented)
    ledger page suffix row sub-row

Compared with scans: ledger, page, row, and sub-row for two persons on one row, in one ledger.
Inferred only: that a letter as suffix is an inserted page.

Ported from `swedpop.py` and `ledger_pilot.align` of swedish-historical-htr at `b791713`.
"""

import re
from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any

from htr_tables.fields import FieldRecord, compare

LAYOUT = r"^(\d{5})(\d{3})([0-9A-Z])(\d{2})(\d)$"
REGISTER = "SwedPop Rotemannen 2.0"
TABLES = ("person", "rotemanid")


@dataclass(frozen=True, order=True)
class RotemanId:
    ledger: str
    page: int
    suffix: str  # "" when there is none
    row: int
    subrow: int  # 0 for the first person on a printed row

    def __str__(self) -> str:
        return f"{self.ledger}{self.page:03d}{self.suffix or '0'}{self.row:02d}{self.subrow}"


def parse(text: str) -> RotemanId:
    got = re.fullmatch(LAYOUT, text)
    if not got:
        raise ValueError("not a ROTEMAN_ID")  # the text itself is an identifier: not repeated
    ledger, page, suffix, row, subrow = got.groups()
    return RotemanId(ledger, int(page), "" if suffix == "0" else suffix, int(row), int(subrow))


@dataclass(frozen=True)
class RegisterRow:
    """One person on one line of a ledger. The birth date is one per person, harmonised, and the
    same in every ledger; it is not a transcription of this line."""

    id: RotemanId
    birth: tuple[str | None, str | None, str | None]  # year, month, day
    precision: str = "Exact"  # as SwedPop says: Exact, Estimated, Interpolated

    def value(self, name: str) -> str | None:
        """What may be compared with a field. Estimated dates have a month and day nobody wrote."""
        year, month, day = self.birth
        if name == "birth_year":
            return year
        if name not in ("birth_month", "birth_day") or self.precision != "Exact":
            return None
        if not self.possible:
            return None
        return month if name == "birth_month" else day

    @property
    def possible(self) -> bool:
        try:
            date(*(int(v or "x") for v in self.birth))
        except ValueError:
            return False
        return True


@dataclass(frozen=True)
class Link:
    row: RegisterRow
    status: str  # linked, ambiguous, unmatched
    reasons: tuple[str, ...] = ()


@dataclass
class Linkage:
    links: list[Link] = field(default_factory=list)
    unregistered: list[tuple[int, int]] = field(default_factory=list)  # rows without a record

    def on(self, page: int, row: int) -> list[Link]:
        return [v for v in self.links if v.status != "unmatched"
                and (v.row.id.page, v.row.id.row) == (page, row)]  # fmt: skip


def link(
    register: Iterable[RegisterRow],
    places: Collection[tuple[int, int]],
    *,
    pages: Collection[int],
    rows: int,
    blank: Collection[tuple[int, int]] = (),
) -> Linkage:
    """Each record to its (page, printed row). Never forced to be one to one.

    `places` are rows that were found in the images, `blank` those of them without visible ink.
    Every record gets a status, and rows without a record are listed: not every line has one.
    """
    entries = list(register)
    shared = Counter((e.id.page, e.id.row) for e in entries if not e.id.suffix)
    out = Linkage()
    for e in entries:
        place = (e.id.page, e.id.row)
        if e.id.suffix:
            why = "page suffix is not in the images"
        elif e.id.page not in pages:
            why = "page is not in the images"
        elif not 1 <= e.id.row <= rows:
            why = "row is not on the form"
        elif place not in places:
            why = "row was not found"
        else:
            doubts = []
            if shared[place] > 1:
                doubts.append("several persons on the row")
            if place in blank:
                doubts.append("no ink seen")
            out.links.append(Link(e, "ambiguous" if doubts else "linked", tuple(doubts)))
            continue
        out.links.append(Link(e, "unmatched", (why,)))
    used = {(v.row.id.page, v.row.id.row) for v in out.links if v.status != "unmatched"}
    out.unregistered = sorted(set(places) - used - set(blank))
    return out


def beside(records: Sequence[FieldRecord], linkage: Linkage) -> list[FieldRecord]:
    """Field records with what the register says about them, where row and field are known."""
    out = []
    for r in records:
        if r.row is not None and r.field in ("birth_year", "birth_month", "birth_day"):
            found = linkage.on(r.page, r.row)
            r = compare(r, [v.row.value(r.field) for v in found], "harmonised", REGISTER)
            if any(v.status == "ambiguous" for v in found):  # shown, but neither for nor against
                r = replace(r, reference_status="ambiguous", reference_agreement=None)
        out.append(r)
    return out


def connect(folder: Path, memory: str = "2GB") -> Any:  # noqa: ANN401
    """DuckDB over the CSV files where they lie. Every column is text, so zeros in front stay."""
    import duckdb  # the extra `registers`

    con = duckdb.connect()
    con.execute(f"SET memory_limit='{memory}'")
    for table in TABLES:
        file = folder / f"{table}.csv"
        if not file.is_file():
            raise FileNotFoundError(f"{table}.csv is not in the folder of the register")
        name = file.as_posix().replace("'", "''")
        con.execute(f"CREATE VIEW {table} AS SELECT * FROM read_csv('{name}', delim=';', "
                    "header=true, all_varchar=true, quote='\"', strict_mode=true)")  # fmt: skip
    return con


def ledger_rows(con: Any, ledger: str) -> list[RegisterRow]:  # noqa: ANN401
    """The records of one ledger, in order. Individuals: stays on this computer."""
    found = con.execute(
        "SELECT r.ROTEMAN_ID, p.BIRTH_YEAR, p.BIRTH_MONTH, p.BIRTH_DAY, p.BIRTH_ESTIMATION "
        "FROM rotemanid r JOIN person p USING (ID_I) WHERE substr(r.ROTEMAN_ID, 1, 5) = ? "
        "ORDER BY r.ROTEMAN_ID",
        [ledger],
    ).fetchall()

    def plain(v: str | None) -> str | None:
        return str(int(v)) if v and v.isdigit() else None

    return [RegisterRow(parse(i), (plain(y), plain(m), plain(d)), how or "Unknown")
            for i, y, m, d, how in found]  # fmt: skip


def summary(linkage: Linkage) -> Mapping[str, int]:
    """Counts by status. From a real extract these are restricted too."""
    return Counter(v.status for v in linkage.links)
