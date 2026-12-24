"""Scores of Sprint 1.5.10. Writes `benchmark/dates-1.5.10.json`.

Main measure `date`: every part that is written is right after normalising (`date_norm`), with the
year as two digits. Shares are over all cells: an empty or strange answer is wrong. Raw text and
normalised date are never mixed. DARE says which date is meant and not how it is written, so raw
measures there compare with the nearest way of writing it and flatter the reader a little.

The two datasets are never pooled.
"""

import sys
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables import date_norm, dates
from htr_tables.bootstrap import DRAWS, _times, compare
from htr_tables.crops import ink
from htr_tables.date_norm import normalise, possible
from htr_tables.dates import Date
from htr_tables.experiments import reading
from htr_tables.experiments.cloud_cost import RATES
from htr_tables.experiments.date_study import (
    CELLS,
    CHOICE,
    EYE,
    LAYOUT,
    PER_VOLUME,
    READERS,
    TOP,
    Cell,
    answers,
    cells,
    names,
    of,
    picture,
)
from htr_tables.experiments.reading_results import auroc
from htr_tables.files import read, write_whole

OUT = Path("benchmark/dates-1.5.10.json")
FINNISH = "day month year"
Edits = tuple[int, int, int]
KINDS = {
    "right": "date right",
    "nothing": "nothing read",
    "order": "all digits right, not understood",
    "word": "day right, month word wrong",
    "word, near": "day right, month word one or two letters off",
    "letters": "letters where digits are written",
    "lost": "fewer digits",
    "added": "more digits",
    "replaced": "wrong digits",
}
VISUAL, LANGUAGE = ("lost", "added", "replaced"), ("order", "word", "word, near", "letters")


@dataclass(frozen=True)
class Verdict:
    """One reading against one label. None: that part is not written."""

    date: bool
    loose: bool  # the same, with months that are nearly spelled
    day: bool | None
    month: bool | None
    year: bool | None
    exact: bool  # raw text, but for case, spacing and separators
    impossible: bool  # a whole date came out that no calendar has
    edits: Edits  # raw text
    length: int
    digit_edits: Edits
    digit_length: int
    pairs: tuple[tuple[str, str], ...]  # digits written and read
    kind: str


def _folded(text: str) -> str:
    return dates.numbers(text).casefold()


def _judge(truth: Date | None, forms: Sequence[str], layout: str, read: str) -> Verdict:
    got, near = normalise(read, layout), normalise(read, layout, loose=True)
    found = _folded(read)
    best = min(forms, key=lambda f: sum(dates.edits(_folded(f), found)))
    real, made = dates.digits(best), dates.digits(read)

    def part(name: str) -> bool | None:
        want = getattr(truth, name) if truth else ""
        return dates.same(want, getattr(got, name) if got else "") if want else None

    day, month, year = part("day"), part("month"), part("year")
    right = truth is not None and all(p is not False for p in (day, month, year))
    if truth is not None and not truth.year and got and got.year:
        right = False  # a year was made up
    loose = right or (truth is not None and near == truth)
    whole = got is not None and got.day.isdigit() and got.month.isdigit()
    d = dates.edits(real, made)
    return Verdict(
        right, loose, day, month, year, dates.same(_folded(best), found),
        bool(whole and got and not possible(got)), dates.edits(_folded(best), found),
        len(_folded(best)), d, len(real), tuple(dates.align(real, made)),
        _kind(right, loose, day, layout, read, d),
    )  # fmt: skip


def _kind(right: bool, loose: bool, day: bool | None, layout: str, read: str, d: Edits) -> str:
    if right:
        return "right"
    if not dates.numbers(read):
        return "nothing"
    if layout == "month day" and day:
        return "word, near" if loose else "word"
    if not sum(d):
        return "order"
    if layout != "month day" and any(c.isalpha() for c in read):
        return "letters"
    _, lost, added = d
    return "lost" if lost > added else "added" if added > lost else "replaced"


def judge(cell: Cell, read: str) -> Verdict:
    return _judge(cell.truth, date_norm.written(cell.truth, cell.layout), cell.layout, read)


def judge_finnish(text: str, read: str) -> Verdict:
    """`?` in the annotation matches any one digit, as in Sprint 1.5.7."""
    return _judge(normalise(text, FINNISH), (text,), FINNISH, read)


# --- the two evaluations -------------------------------------------------------------------------


@dataclass(frozen=True)
class Reads:
    """One reader on one dataset, cell by cell."""

    groups: list[str]
    forms: list[str]
    texts: list[str]
    confidence: np.ndarray
    verdicts: list[Verdict]

    def flag(self, name: str) -> np.ndarray:
        """1, 0, or NaN where the part is not written."""
        return np.array([np.nan if (v := getattr(x, name)) is None else float(v)
                         for x in self.verdicts])  # fmt: skip


@lru_cache(8)
def swedish(reader: str) -> Reads:
    which = of("evaluation")
    got = answers(reader, read(CHOICE)[reader], which, _done())
    rows = [cells()[k] for k in which]
    return Reads([c.volume for c in rows], [c.form for c in rows], [g[0] for g in got],
                 np.array([g[1] for g in got]),
                 [judge(c, g[0]) for c, g in zip(rows, got, strict=True)])  # fmt: skip


@lru_cache(1)
def _done() -> dict[str, Any]:
    return reading.known(dataset=CELLS)


@lru_cache(8)
def finnish(reader: str) -> Reads:
    """Annotated cells of folds 2 and 3 that hold a whole date: answers of Sprint 1.5.7."""
    from htr_tables.experiments import reading_study as old

    rows = [k for k in old.of("evaluation") if dates.date_of(old.targets()[k].text)]
    got = old.answers(reader, *old.chosen(reader), rows, "A", _done_finnish())
    cells_ = [old.targets()[k] for k in rows]
    return Reads([t.group for t in cells_],
                 [dates.FORMATS[dates.format_of(t.text)] for t in cells_], [g[0] for g in got],
                 np.array([g[1] for g in got]),
                 [judge_finnish(t.text, g[0])
                  for t, g in zip(cells_, got, strict=True)])  # fmt: skip


@lru_cache(1)
def _done_finnish() -> dict[str, Any]:
    return reading.known()


SETS: dict[str, Callable[[str], Reads]] = {"swedish": swedish, "finnish": finnish}


# --- tables --------------------------------------------------------------------------------------


def interval(values: np.ndarray, groups: Sequence[str]) -> list[float]:
    """Share with its interval over groups; cells where the part is not written are left out."""
    use = ~np.isnan(values)
    names = [g for g, u in zip(groups, use, strict=True) if u]
    if len(set(names)) < 2:
        return [float(values[use].mean())] if use.any() else []
    c = compare(values[use].tolist(), [0.0] * len(names), names)
    return [c.difference, c.low, c.high]


def calibration(r: Reads) -> dict[str, Any]:
    right, sure = r.flag("date"), r.confidence
    bins = np.minimum((sure * 10).astype(int), 9)
    table = {f"{b / 10:.1f}": [int((bins == b).sum()), float(sure[bins == b].mean()),
                               float(right[bins == b].mean())]
             for b in sorted(set(bins))}  # fmt: skip
    gap = sum(n * abs(c - a) for n, c, a in table.values()) / len(right)
    ranked = right[np.argsort(-sure, kind="stable")]
    share = ranked.cumsum() / np.arange(1, len(ranked) + 1)
    return {"bins": table, "expected calibration error": float(gap),
            "mean confidence": float(sure.mean()), "auroc": auroc(sure, right == 1),
            "accepted at 95% right": float((np.flatnonzero(share >= 0.95)[-1:] + 1).sum()
                                           / len(ranked))}  # fmt: skip


def table_of(r: Reads) -> dict[str, Any]:
    v = r.verdicts
    row: dict[str, Any] = {"cells": len(v), "groups": len(set(r.groups))}
    for name in ("date", "loose", "exact", "day", "month", "year", "impossible"):
        row[name] = interval(r.flag(name), r.groups)
    row["character error rate"] = dates.rate([x.edits for x in v], [x.length for x in v])
    row["digit error rate"] = dates.rate([x.digit_edits for x in v], [x.digit_length for x in v])
    row["kinds"] = {k: sum(x.kind == k for x in v) for k in KINDS}
    row["by form"] = {
        f: [sum(g == f for g in r.forms),
            *interval(np.where(np.array(r.forms) == f, r.flag("date"), np.nan), r.groups)]
        for f in sorted(set(r.forms))
    }  # fmt: skip
    by = {g: r.flag("date")[np.array(r.groups) == g] for g in sorted(set(r.groups))}
    row["groups with ten cells, date right"] = sorted(
        round(float(x.mean()), 3) for x in by.values() if len(x) >= 10
    )
    if r.groups[0].startswith("A00"):  # volumes of DARE are public
        row["by volume"] = {g: [len(x), float(x.mean())] for g, x in by.items()}
    row["calibration"] = calibration(r)
    row["confusion"] = confusion(r)
    return row


def confusion(r: Reads) -> list[list[int]]:
    """Digits written (rows) against read (columns, the last: lost). Row 10: made up."""
    table = np.zeros((11, 11), int)
    for v in r.verdicts:
        for a, b in v.pairs:
            if a != "?" and b != "?":
                table[int(a) if a else 10, int(b) if b else 10] += 1
    return table.tolist()


def _drawn(values: np.ndarray, use: np.ndarray, groups: Sequence[str]) -> np.ndarray:
    """Mean of the used cells in each draw of whole groups. The draws are the same for all masks."""
    names, index = np.unique(np.asarray(groups, str), return_inverse=True)
    times = _times(len(names), 0, DRAWS)
    return (times @ np.bincount(index, values * use)) / (times @ np.bincount(index, use * 1.0))


def gap(a: np.ndarray, b: np.ndarray, difference: float) -> list[float]:
    return [difference, *np.nanpercentile(a - b, [2.5, 97.5]).tolist()]


def across(reader: str) -> list[float]:
    """Swedish minus Finnish. Two samples of groups that have nothing to do with each other."""
    s, f = swedish(reader), finnish(reader)
    a, b = s.flag("date"), f.flag("date")
    first = _drawn(a, np.ones(len(a), bool), s.groups)
    second = _drawn(b, np.ones(len(b), bool), f.groups)
    second = np.random.default_rng(1).permutation(second)
    return gap(first, second, float(a.mean() - b.mean()))


@lru_cache(1)
def quality() -> dict[str, np.ndarray]:
    """What can be measured in the picture alone. Higher is thought to be better in all of them."""
    found = []
    for k in of("evaluation"):
        grey = cv2.cvtColor(picture(k), cv2.COLOR_RGB2GRAY)
        top = round(TOP * len(grey))
        low, dark = grey[top:], ink(grey)
        contrast = float(np.percentile(low, 95) - np.percentile(low, 2))
        edges = float(cv2.Laplacian(low, cv2.CV_64F).std())
        found.append((contrast, edges / max(contrast, 1), float(dark[top:].mean()),
                      float(np.percentile(low, 90)), -float(dark[:top].mean())))  # fmt: skip
    names = ("contrast", "sharpness", "ink", "bright paper", "nothing above")
    return dict(zip(names, np.array(found).T, strict=True))


def factors(reader: str) -> dict[str, Any]:
    r, made = swedish(reader), {}
    right = r.flag("date")
    for name, value in quality().items():
        low, high = np.quantile(value, [1 / 3, 2 / 3])
        thirds = [value <= low, (value > low) & (value < high), value >= high]
        means = [float(right[t].mean()) for t in thirds]
        made[name] = {"worst, middle, best third": means, "best minus worst": gap(
            _drawn(right, thirds[2], r.groups), _drawn(right, thirds[0], r.groups),
            means[2] - means[0])}  # fmt: skip
    return made


def spread(r: Reads) -> dict[str, float]:
    """Do groups differ by more than chance? Groups with ten cells or more."""
    right, groups = r.flag("date"), np.array(r.groups)
    parts = [right[groups == g] for g in sorted(set(r.groups))]
    parts = [p for p in parts if len(p) >= 10]
    share = np.array([p.mean() for p in parts])
    middle = float(np.concatenate(parts).mean())
    chance = float(np.mean([middle * (1 - middle) / len(p) for p in parts]))
    return {"groups": len(parts), "lowest": float(share.min()), "highest": float(share.max()),
            "seen": float(share.std(ddof=1)), "by chance alone": chance**0.5,
            "beyond chance": max(float(share.var(ddof=1)) - chance, 0.0) ** 0.5}  # fmt: skip


def by_eye() -> dict[str, Any]:
    """Cells written down without label or answer, 48 where `fin` is wrong and 24 where right."""
    eye, right = (
        read(EYE)["cells"],
        dict(zip(of("evaluation"), swedish("fin").verdicts, strict=True)),
    )
    made: dict[str, Counter[str]] = {"fin wrong": Counter(), "fin right": Counter()}
    for k, v in right.items():
        if (seen := eye.get(cells()[k].id)) is not None:
            same = seen == cells()[k].label
            what = "as the label" if same else "part missing" if "?" in seen else "other date"
            made["fin right" if v.date else "fin wrong"][what] += 1
    wrong = 1 - float(np.mean([v.date for v in right.values()]))
    share = made["fin wrong"]["as the label"] / made["fin wrong"].total()
    return {**{k: dict(v) for k, v in made.items()}, "wrong": wrong, "room": wrong * share}


def cost() -> dict[str, Any]:
    made: dict[str, Any] = {}
    for file in Path("runs/cloud").glob("dates-formal-*/jobs/*.json"):
        row = read(file)
        args, value = row["job"]["args"], row["value"]
        n, hour = len(value["cells"]), RATES["gpu_hour_cost_l4"] + 2 * RATES["cpu_hour_cost"]
        hour += 12 * RATES["mem_gib_hour_cost"]
        made[args["reader"]] = {
            "load s": value["load s"], "read s": value["read s"],
            "cells per s": n / value["all s"], "GPU MiB": value["GPU MiB"],
            "dollars per 1,000 cells, loading left out":
                1000 * (value["all s"] - value["load s"]) / n * hour / 3600,
        }  # fmt: skip
    return made


def develop() -> None:
    """Compare ways of cutting the Swedish cells, on development volumes, and choose."""
    done, which = reading.known(dataset=CELLS), of("development", PER_VOLUME)
    rows = [cells()[k] for k in which]
    report: dict[str, Any] = {"cells": len(rows), "volumes": len({c.volume for c in rows})}
    choice = {}
    for reader in READERS:
        right = {}
        for cut in names(reader):
            got = answers(reader, cut, which, done)
            made = [judge(c, g[0]) for c, g in zip(rows, got, strict=True)]
            right[cut] = [v.date for v in made]
            kinds = {k: float(np.mean([v.date for v, c in zip(made, rows, strict=True)
                                       if c.kind == k])) for k in LAYOUT}  # fmt: skip
            c = compare(right[cut], right["whole"], [r.volume for r in rows])
            report[f"{reader}, {cut}"] = {
                "date right": float(np.mean(right[cut])), **kinds,
                "loose months": float(np.mean([v.loose for v in made])),
                "against whole": [c.difference, c.low, c.high],
            }  # fmt: skip
            print(f"{reader:5}{cut:28}", report[f"{reader}, {cut}"])
        choice[reader] = max(right, key=lambda n: float(np.mean(right[n])))  # first of equals
    write_whole(Path("benchmark/dates-development-v1.json"), report)
    write_whole(CHOICE, choice)
    print(choice)


def main() -> None:
    if sys.argv[1:] == ["develop"]:
        return develop()
    report: dict[str, Any] = {}
    for name, get in SETS.items():
        every = {reader: get(reader) for reader in READERS}
        part: dict[str, Any] = {reader: table_of(r) for reader, r in every.items()}
        groups = every["fin"].groups
        for a, b in (("fin", "lion"), ("fin", "ctc"), ("lion", "ctc")):
            for measure in ("date", "loose"):
                ours, theirs = (every[x].flag(measure).tolist() for x in (a, b))
                c = compare(ours, theirs, groups)
                part[f"{a} minus {b}, {measure}"] = [c.difference, c.low, c.high]
        right = np.array([every[k].flag("date") for k in READERS])
        part["one of three right (oracle)"] = interval(right.max(0), groups)
        part["all three right"] = interval(right.min(0), groups)
        part["right by which"] = dict(
            Counter("+".join(k for k, x in zip(READERS, c, strict=True) if x) or "none"
                    for c in right.T)
        )  # fmt: skip
        part["between groups"] = {reader: spread(r) for reader, r in every.items()}
        report[name] = part
    report["swedish minus finnish"] = {r: across(r) for r in READERS}
    report["picture quality"] = {r: factors(r) for r in READERS}
    report["by eye"], report["cost"] = by_eye(), cost()
    write_whole(OUT, report)
    print({k: report[k] for k in ("swedish minus finnish", "picture quality", "by eye", "cost")})


if __name__ == "__main__":
    main()
