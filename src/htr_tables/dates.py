"""Handwritten dates as text: comparing a reading with an annotation. No images, no models.

Three ways to compare, each looser than the one before. The first is the literal text.

plain    Unicode NFC, white space runs become one space
numbers  the groups of digits in order; what stands between them does not matter
digits   all digits in a row

Annotators write the month under the day as `28/8` and leave out many full stops that are on the
page, so the separator is a convention and not a reading. `?` marks a digit that they could not
read: it matches any one digit. Nothing is corrected, and no missing century is filled in.
"""

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import astuple, dataclass

DITTO = '"'
FORMATS = {
    "dmY": "day, month, year of four digits",
    "dmy": "day, month, year of two digits",
    "dm": "day and month",
    'dm"': "day, month and ditto mark",
    "Y": "year alone",
    "other": "other",
}
PLACES = ("day tens", "day ones", "month tens", "month ones",
          "year thousands", "year hundreds", "year tens", "year ones")  # fmt: skip
_MARKS = re.compile(r"[\"\u201c-\u201f\u2033]|''|,,|\u2019\u2019|\u00b4\u00b4|``")
_PARTS = re.compile(r'[0-9?]+|"|[^\W\d_]+')


def plain(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text).replace("\xa0", " ")).strip()


def parts(text: str) -> tuple[str, ...]:
    """Groups of digits, ditto marks, groups of letters. `28/8` and `28.8.` are equal."""
    return tuple(_PARTS.findall(_MARKS.sub(DITTO, unicodedata.normalize("NFKC", plain(text)))))


def numbers(text: str) -> str:
    return " ".join(parts(text))


def digits(text: str) -> str:
    return "".join(c for c in numbers(text) if c in "0123456789?")


@dataclass(frozen=True)
class Date:
    day: str
    month: str
    year: str  # as written: four digits, two, a ditto mark, or empty


def date_of(text: str) -> Date | None:
    """Day before month, as in the material. A century written apart is joined to its year."""
    p = parts(text)
    n = [len(x) if x[0] in "0123456789?" else 0 for x in p]
    if len(p) in (2, 3) and n[0] in (1, 2) and n[1] in (1, 2):
        if len(p) == 2:
            return Date(p[0], p[1], "")
        if p[2] == DITTO or n[2] in (2, 4):
            return Date(p[0], p[1], p[2])
    if len(p) == 4 and n == [2, n[1], n[2], 2] and n[1] in (1, 2) and n[2] in (1, 2):
        return Date(p[1], p[2], p[0] + p[3])
    return None


def format_of(text: str) -> str:
    d = date_of(text)
    if d:
        return {0: "dm", 1: 'dm"', 2: "dmy", 4: "dmY"}[len(d.year)]
    return "Y" if len(parts(text)) == 1 and len(digits(text)) == 4 else "other"


def possible(text: str) -> bool | None:
    """Could this be a day of a year? None if it is no date or has an unread digit."""
    d = date_of(text)
    if d is None or "?" in text:
        return None
    longest = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    return 1 <= int(d.month) <= 12 and 1 <= int(d.day) <= longest[int(d.month) - 1]


def same(truth: str, read: str) -> bool:
    """Equal, where `?` in the annotation stands for any one digit."""
    return len(truth) == len(read) and all(
        a == b or (a == "?" and b.isdigit()) for a, b in zip(truth, read, strict=True)
    )


def align(truth: str, read: str) -> list[tuple[str, str]]:
    """Cheapest edit as pairs. An empty first part is an insertion, an empty second a deletion."""
    n, m = len(truth), len(read)
    cost = [[i + j if not i or not j else 0 for j in range(m + 1)] for i in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            step = cost[i - 1][j - 1] + (not same(truth[i - 1], read[j - 1]))
            cost[i][j] = min(step, cost[i - 1][j] + 1, cost[i][j - 1] + 1)
    pairs, i, j = [], n, m
    while i or j:
        if i and j and cost[i][j] == cost[i - 1][j - 1] + (not same(truth[i - 1], read[j - 1])):
            i, j = i - 1, j - 1
            pairs.append((truth[i], read[j]))
        elif i and cost[i][j] == cost[i - 1][j] + 1:
            i -= 1
            pairs.append((truth[i], ""))
        else:
            j -= 1
            pairs.append(("", read[j]))
    return pairs[::-1]


def edits(truth: str, read: str) -> tuple[int, int, int]:
    """Substitutions, deletions and insertions."""
    s = d = i = 0
    for a, b in align(truth, read):
        if not a:
            i += 1
        elif not b:
            d += 1
        elif not same(a, b):
            s += 1
    return s, d, i


def places_of(text: str) -> tuple[str, ...]:
    """What each digit of a date stands for, in the order of `digits`."""
    d = date_of(text)
    if d is None or len(parts(text)) == 4:
        return ()
    found: list[str] = []
    for value, names in ((d.day, PLACES[:2]), (d.month, PLACES[2:4]),
                         (d.year.replace(DITTO, ""), PLACES[4:])):  # fmt: skip
        found += names[len(names) - len(value) :]
    return tuple(found)


@dataclass(frozen=True)
class Score:
    """One reading against one annotation. Counts of characters are kept for error rates."""

    exact: bool
    numbers: bool
    digits: bool
    date: bool | None  # None: the annotation is no whole date
    plain_edits: tuple[int, int, int]
    plain_length: int
    number_edits: tuple[int, int, int]
    number_length: int
    digit_edits: tuple[int, int, int]
    digit_length: int
    empty: bool
    letters: bool  # letters in the reading where the annotation has none


def score(truth: str, read: str) -> Score:
    a, b = plain(truth), plain(read)
    na, nb, da, db = numbers(truth), numbers(read), digits(truth), digits(read)
    ta, tb = date_of(truth), date_of(read)
    whole = None
    if ta:
        whole = tb is not None and all(map(same, astuple(ta), astuple(tb)))
    return Score(
        same(a, b), same(na, nb), same(da, db), whole,
        edits(a, b), len(a), edits(na, nb), len(na), edits(da, db), len(da),
        not b, any(c.isalpha() for c in nb) and not any(c.isalpha() for c in na),
    )  # fmt: skip


def rate(found: Sequence[tuple[int, int, int]], lengths: Sequence[int]) -> float:
    """Edits over length, summed first. Can pass 1 when much is made up."""
    return sum(map(sum, found)) / max(1, sum(lengths))
