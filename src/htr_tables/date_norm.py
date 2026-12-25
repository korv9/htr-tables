"""From the text of a reader to a day, month and year, when the order on the form is known.

A register has its dates in one order, given by the printed columns. That order is an input here:
it is knowledge of the form and never of the answer. The text itself is not changed, so raw and
normalised results can be reported apart.

`year day month`  Swedish death registers 1918 to 1920, date of birth: `39 16/9`, `1866 14/4`
`month day`       the same, date of death: `Jan 22`, or a ditto mark and the day
`day month year`  Finnish migration records: `28/8 74`
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date

from htr_tables.dates import DITTO, Date, date_of, edits, parts

LAYOUTS = ("year day month", "month day", "day month year")
MONTHS = {
    "1": ("jan", "januari", "janv"),
    "2": ("feb", "febr", "februari"),
    "3": ("mars", "mar"),
    "4": ("april", "apr"),
    "5": ("maj", "mai"),
    "6": ("juni", "jun"),
    "7": ("juli", "jul"),
    "8": ("aug", "augusti"),
    "9": ("sept", "sep", "september"),
    "10": ("okt", "oktober", "oct", "october"),
    "11": ("nov", "november"),
    "12": ("dec", "december"),
}
LEDGER_MONTHS = {"9": ("septr",), "10": ("oktb", "okto"), "11": ("novb", "novemb"),
                 "12": ("decb", "decemb")}  # fmt: skip
CENTURIES = ("17", "18", "19")


def month_of(word: str, loose: bool = False) -> str:
    """Number of a month, or empty. `loose` also takes a word that is one month but for one letter
    (two if it has more than four), and no other month as near."""
    word = word.casefold()
    for number, names in MONTHS.items():
        if word in names:
            return number
    if not loose or len(word) < 3:
        return ""
    near = {n: min(sum(edits(name, word)) for name in names) for n, names in MONTHS.items()}
    best = min(near.values())
    found = [n for n, d in near.items() if d == best]
    return found[0] if len(found) == 1 and best <= (1 if len(word) <= 4 else 2) else ""


def possible(date: Date) -> bool:
    if not (date.day.isdigit() and date.month.isdigit()):
        return False
    longest = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    return 1 <= int(date.month) <= 12 and 1 <= int(date.day) <= longest[int(date.month) - 1]


def _short(date: Date) -> Date:
    """No leading zeros, and two digits of the year: the century is not always written."""
    return Date(date.day.lstrip("0"), date.month.lstrip("0"),
                date.year if date.year == DITTO else date.year[-2:])  # fmt: skip


def _year_first(groups: list[str]) -> Date | None:
    """Readers often run the groups together. A cut is added only if one way gives a real date."""
    groups = groups[-3:]
    text, kept, at = "".join(groups), set(), 0
    for g in groups[:-1]:
        at += len(g)
        kept.add(at)
    found = []
    for y in (2, 4):
        for d in (1, 2):
            m = len(text) - y - d
            if m not in (1, 2) or not kept <= {y, y + d}:
                continue
            if y == 4 and text[:2] not in CENTURIES:
                continue
            found.append(Date(text[y : y + d], text[y + d :], text[:y]))
    if len(kept) == 2:  # nothing was added, so an impossible date is kept as it was read
        return found[0] if found else None
    real = [f for f in found if possible(f)]
    return real[0] if len(real) == 1 else None


def normalise(text: str, layout: str, loose: bool = False) -> Date | None:
    """What was read, as numbers without leading zeros. Empty parts were not understood."""
    if layout == "day month year":
        found = date_of(text)
        return _short(found) if found else None
    groups = [p for p in parts(text) if p[0].isdigit()]
    if layout == "year day month":
        found = _year_first(groups)
        return _short(found) if found else None
    if layout != "month day":
        raise ValueError(f"unknown layout: {layout}")
    words = [p for p in parts(text) if not p[0].isdigit()]
    months = [m for w in words if (m := DITTO if w == DITTO else month_of(w, loose))]
    day = groups[-1] if groups and len(groups[-1]) <= 2 else ""
    if not day and not months:
        return None
    return _short(Date(day, months[-1] if months else "", ""))


def label_of(text: str) -> Date:
    """A label of DARE: `16-09-39`, `22-01`, or `11-"` under a ditto mark."""
    day, month, *year = text.split("-")
    return _short(Date(day, month, year[0] if year else ""))


def written(date: Date, layout: str) -> tuple[str, ...]:
    """Ways in which a label may stand on the page. Which one does is not recorded in DARE."""
    if layout == "year day month":
        return tuple(f"{c}{date.year} {date.day}/{date.month}" for c in ("", "18", "19"))
    if layout == "month day":
        words = (DITTO,) if date.month == DITTO else MONTHS[date.month]
        return tuple(f"{w} {date.day}" for w in words)
    raise ValueError("the text of this material is annotated as written")


# --- added after Sprint 1.5.10 -------------------------------------------------------------------


def guess_layout(text: str) -> str:
    """The order of a date from how it is written, when the form is not known. Empty: not told."""
    found = parts(text)
    size = [len(p) if p[0].isdigit() else 0 for p in found]
    words = [p for p in found if p[0].isalpha()]
    if any(month_of(w, loose=True) for w in words) or (len(found) == 2 and size[:1] == [0]):
        return "month day"
    if len(size) != 3:
        return "day month year" if len(size) == 2 and max(size) <= 2 else ""
    if size[0] == 4 or size[2] == 4:
        return "year day month" if size[0] == 4 else "day month year"
    marks = [c for c in text if c in "/ "]  # the stroke joins day and month
    if marks.count("/") == 1 and len(marks) >= 2:
        return "day month year" if marks.index("/") == 0 else "year day month"
    return ""


def understood(text: str, layout: str) -> Date | None:
    """`normalise`, and what it misses: a month as a word after the year (`1829 14 nov`), a nearly
    spelled month, and day and month without a stroke if only one reading is a real date."""
    if not layout.startswith("year"):
        return normalise(text, layout, loose=True)
    found = [p for p in parts(text)]
    months = [m for p in found if p[0].isalpha() and (m := month_of(p, loose=True))]
    numbers = [p for p in found if p[0].isdigit()]
    if months and len(numbers) == 2 and len(numbers[1]) <= 2 and len(numbers[0]) in (2, 4):
        return _short(Date(numbers[1], months[0], numbers[0]))
    return normalise(text, "year day month")


def days() -> Iterator[tuple[int, int]]:
    for month, longest in enumerate((31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31), 1):
        yield from ((day, month) for day in range(1, longest + 1))


def texts_of(layout: str) -> list[str]:
    """Every way a date of this order is written, day by day of the calendar. No answers."""
    if layout == "month day":
        words = {str(k): [w for m in names for w in (m, m.capitalize())]
                 for k, names in MONTHS.items()}  # fmt: skip
        made = [f"{w}{dot} {d}" for d, m in days() for w in words[str(m)] for dot in ("", ".")]
        return made + [f"{DITTO} {d}" for d in range(1, 32)]
    short = [f"{y:02d}" for y in range(100)]
    whole = [str(y) for y in range(1780, 1930)]
    if layout == "year day month":
        return [f"{y} {d}/{m}" for y in (*short, *whole) for d, m in days()]
    if layout == "day month year":
        years = ("", f" {DITTO}", *(f" {y}" for y in (*short, *whole)))
        return [f"{d}/{m}{y}{dot}" for d, m in days() for y in years for dot in ("", ".")]
    if layout == "year month day":  # ward ledgers: `1849 Maj 5`, in three printed columns
        words = {m: [w.capitalize() for w in (*names, *LEDGER_MONTHS.get(m, ()))]
                 for m, names in MONTHS.items()}  # fmt: skip
        return [f"{y} {w}{dot} {d}" for y in range(1790, 1886) for d, m in days()
                for w in words[str(m)] for dot in ("", ".")]  # fmt: skip
    if layout == "any":  # the form is not known
        return [t for one in LAYOUTS for t in texts_of(one)]
    raise ValueError(f"unknown layout: {layout}")


@dataclass(frozen=True)
class Record:
    """What was read and what was made of it, side by side. Empty: not known."""

    raw_text: str
    layout: str
    day: str
    month: str
    year: str  # as written: `46`, `1846` or a ditto mark
    year_source: str  # written, ditto mark or missing
    normalized_date: str  # EDTF: `XX46-03-31` if no century is written, `XXXX-06-02` without year

    @property
    def status(self) -> str:
        if self.normalized_date:
            return "valid" if len(self.year) == 4 else "incomplete"
        if (
            (self.month.isdigit() and not 1 <= int(self.month) <= 12)
            or (self.day.isdigit() and not 1 <= int(self.day) <= 31)
            or self.year == "0000"
        ):
            return "invalid"
        if self.day and self.month and self.month.isdigit() and self.day.isdigit():
            return "invalid"
        return "incomplete" if self.day or self.month or self.year else "unresolved"


def normalize_date(text: str, layout: str = "") -> Record:
    """Conservative public parser. Study scoring below keeps its frozen heuristics."""
    if layout and layout not in (*LAYOUTS, "year month day"):
        raise ValueError(f"unknown date layout: {layout}")
    tokens = re.split(r"[ ./\t\n-]+", text.strip().rstrip("."))
    if not layout:
        if len(tokens[0]) == 4 and tokens[0].isdigit():
            layout = (
                "year day month"
                if len(tokens) == 3 and (re.search(r"\s[0-9]{1,2}/", text) or tokens[-1].isalpha())
                else "year month day"
            )
        elif tokens[0].isalpha():
            layout = "month day"
        elif re.match(r"^\s*\d{2}\s+\d{1,2}/", text):
            layout = "year day month"
        else:
            layout = "day month year"
    unknown = Record(text, layout, "", "", "", "missing", "")
    if not text.strip() or re.search(r"[?\[\]~]|[-/]\s*[-/]", text):
        return unknown
    order = layout.split()
    if len(tokens) > len(order):
        return unknown
    values = dict(zip(order, tokens, strict=False))
    year = values.get("year", "")
    day = values.get("day", "")
    month = values.get("month", "")
    if not re.fullmatch(r'([0-9]{2}|[0-9]{4}|")?', year) or not re.fullmatch("[0-9]{0,2}", day):
        return unknown
    if month and not re.fullmatch("[0-9]{1,2}", month):
        month = month_of(month) or next(
            (m for m, names in LEDGER_MONTHS.items() if month.casefold() in names), ""
        )
        if not month:
            return unknown
    source = "ditto mark" if year == DITTO else "written" if year else "missing"
    made = ""
    if day and month:
        try:
            date(
                int(year) if len(year) == 4 else 2000 + int(year) if year.isdigit() else 2000,
                int(month),
                int(day),
            )
        except ValueError:
            pass  # Keep the written components of an impossible date.
        else:
            digits = year if year.isdigit() else ""
            made = f"{digits.rjust(4, 'X')}-{int(month):02d}-{int(day):02d}"
    return Record(text, layout, day, month, year, source, made)


def record(text: str, layout: str = "") -> Record:
    """`layout` comes from the form, or else is guessed from the text. No century is ever added."""
    layout = layout or guess_layout(text)
    found = understood(text, layout) if layout else None
    if found is None:
        return Record(text, layout, "", "", "", "missing", "")
    whole = [p for p in parts(text) if p.isdigit() and len(p) == 4 and p.endswith(found.year)]
    year = whole[0] if whole and found.year.isdigit() else found.year
    source = "ditto mark" if year == DITTO else "written" if year else "missing"
    made = ""
    if possible(found):
        made = f"{year.rjust(4, 'X') if year.isdigit() else 'XXXX'}-{int(found.month):02d}-"
        made += f"{int(found.day):02d}"
    return Record(text, layout, found.day, found.month, year, source, made)
