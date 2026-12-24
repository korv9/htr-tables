"""From the text of a reader to a day, month and year, when the order on the form is known.

A register has its dates in one order, given by the printed columns. That order is an input here:
it is knowledge of the form and never of the answer. The text itself is not changed, so raw and
normalised results can be reported apart.

`year day month`  Swedish death registers 1918 to 1920, date of birth: `39 16/9`, `1866 14/4`
`month day`       the same, date of death: `Jan 22`, or a ditto mark and the day
`day month year`  Finnish migration records: `28/8 74`
"""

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
