"""Scores of the formal reading of Sprint 1.5.7. Writes `benchmark/reading-1.5.7.json`.

Main measure: all digits of a record right and in order (`digits`). `delivered` asks for more: the
cell must also be the right variable in a row of the right person, by position on the page.
Shares are over all records. A record without a cell counts as wrong. Intervals: 95%, over groups.
"""

import itertools
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables import dates
from htr_tables.bootstrap import compare
from htr_tables.experiments import reading
from htr_tables.experiments.reading_study import (
    BEST,
    READERS,
    Link,
    Target,
    answers,
    chosen,
    linked,
    places_wanted,
    targets,
)
from htr_tables.files import write_whole

OUT = Path("benchmark/reading-1.5.7.json")
SURE, POOR = 0.75, 0.1  # overlap of a well-placed cell, and below which there is no cell
CUT, STRANGE = 0.9, 0.1  # less of the record than this, or more of others, spoils a crop
BINS = (0, 0.1, 0.3, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0001)
BUDGETS, WANTED = (0.05, 0.1, 0.2, 0.3), (0.9, 0.95, 0.99)


@dataclass(frozen=True)
class Reads:
    """One reader under one configuration, record by record."""

    rows: list[Target]
    links: list[Link]
    text: list[str]
    confidence: np.ndarray
    least: np.ndarray
    scores: list[dates.Score]

    def flag(self, name: str) -> np.ndarray:
        return np.array([bool(getattr(s, name)) for s in self.scores])

    @property
    def right(self) -> np.ndarray:
        return self.flag("digits")

    @property
    def placed(self) -> np.ndarray:
        return np.array([v.placed for v in self.links])

    @property
    def iou(self) -> np.ndarray:
        return np.array([v.iou for v in self.links])


@lru_cache(1)
def _known() -> dict[str, Any]:
    return reading.known()


@lru_cache(64)
def reads(reader: str, configuration: str, role: str = "evaluation") -> Reads:
    variant, recipe = chosen(reader)
    which = [k for k in places_wanted(role) if targets()[k].id in linked()[configuration]]
    got = answers(reader, variant, recipe, which, configuration, _known())
    rows = [targets()[k] for k in which]
    text = [g[0] if g else "" for g in got]
    return Reads(rows, [linked()[configuration][t.id] for t in rows], text,
                 np.array([g[1] if g else 0.0 for g in got]),
                 np.array([g[2] if g else 0.0 for g in got]),
                 [dates.score(t.text, s) for t, s in zip(rows, text, strict=True)])  # fmt: skip


def share(flags: np.ndarray, rows: Sequence[Target]) -> list[float]:
    """Share and its interval."""
    c = compare(flags.astype(float).tolist(), [0.0] * len(flags), [t.group for t in rows])
    return [round(v, 4) for v in (c.difference, c.low, c.high)]


def gap(ours: np.ndarray, theirs: np.ndarray, rows: Sequence[Target]) -> list[float]:
    c = compare(ours.astype(float).tolist(), theirs.astype(float).tolist(), [t.group for t in rows])
    return [round(v, 4) for v in (c.difference, c.low, c.high)]


def averaged(flags: np.ndarray, rows: Sequence[Target]) -> dict[str, float]:
    """The view of earlier sprints: mean over pages for each material, then over materials."""
    pages: dict[tuple[str, int], list[bool]] = defaultdict(list)
    for t, f in zip(rows, flags, strict=True):
        pages[t.material, t.page].append(bool(f))
    each = {m: float(np.mean([np.mean(v) for (n, _), v in pages.items() if n == m]))
            for m in ("printed", "hand-drawn")}  # fmt: skip
    return {**each, "averaged": sum(each.values()) / 2}


def rates(r: Reads, use: np.ndarray | None = None) -> dict[str, Any]:
    s = r.scores if use is None else [v for v, u in zip(r.scores, use, strict=True) if u]
    n = len(s)
    whole = [v.date for v in s if v.date is not None]
    edits = np.array([v.digit_edits for v in s]).reshape(-1, 3).sum(0).tolist()
    return {
        "records": n, "literal": sum(v.exact for v in s) / n,
        "numbers": sum(v.numbers for v in s) / n, "digits": sum(v.digits for v in s) / n,
        "date": sum(map(bool, whole)) / max(1, len(whole)), "dates": len(whole),
        "CER literal": dates.rate([v.plain_edits for v in s], [v.plain_length for v in s]),
        "CER normalised": dates.rate([v.number_edits for v in s], [v.number_length for v in s]),
        "DER": dates.rate([v.digit_edits for v in s], [v.digit_length for v in s]),
        "digits replaced, lost, added": edits, "empty": sum(v.empty for v in s),
        "letters": sum(v.letters for v in s),
    }  # fmt: skip


def by(r: Reads, label: Callable[[Target], str]) -> dict[str, Any]:
    names = np.array([label(t) for t in r.rows])
    return {n: rates(r, names == n) for n in sorted(set(names))}


def confusion(r: Reads) -> dict[str, Any]:
    """Annotated digit against read digit, `-` for none, and the share right at each place."""
    table = np.zeros((11, 11), int)
    place: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for t, s in zip(r.rows, r.text, strict=True):
        names, k = dates.places_of(t.text), 0
        for a, b in dates.align(dates.digits(t.text), dates.digits(s)):
            if a != "?":
                table[int(a) if a else 10, int(b) if b.isdigit() else 10] += 1
            if a:
                if names and a != "?":
                    place[names[k]][0] += a == b
                    place[names[k]][1] += 1
                k += 1
    each = {n: [*place[n], place[n][0] / place[n][1]] for n in dates.PLACES}
    return {"table": table.tolist(), "places": each}


def recognition(reader: str) -> dict[str, Any]:
    r, seen = reads(reader, "A"), Counter(dates.numbers(t.text) for t in targets())
    groups = defaultdict(list)
    for t, f in zip(r.rows, r.right, strict=True):
        groups[t.group].append(f)
    level = [float(np.mean(v)) for v in groups.values() if len(v) >= 10]
    return {
        **rates(r), "digits, interval": share(r.right, r.rows),
        "by page": averaged(r.right, r.rows),
        "formats": by(r, lambda t: dates.format_of(t.text)),
        "material": by(r, lambda t: t.material),
        "length": by(r, lambda t: str(min(8, len(dates.digits(t.text))))),
        "rarity": by(r, lambda t: "once" if seen[dates.numbers(t.text)] == 1 else "again"),
        "unread digit": by(r, lambda t: "with ?" if "?" in t.text else "fully read"),
        "groups of 10 or more": np.percentile(level, [0, 25, 50, 75, 100]).round(3).tolist(),
        "number of them": len(level), **confusion(r),
    }  # fmt: skip


@lru_cache(1)
def _neighbours() -> dict[tuple[int, int, int], dict[int, str]]:
    """Annotated dates of each column, by row."""
    found: dict[tuple[int, int, int], dict[int, str]] = defaultdict(dict)
    for t in targets():
        found[t.page, t.table, t.col][t.row] = dates.digits(t.text)
    return found


def of_another(r: Reads) -> np.ndarray:
    """Wrong for this record, but the date of the record above or below."""
    made = []
    for t, s, right in zip(r.rows, r.text, r.right, strict=True):
        column, d = _neighbours()[t.page, t.table, t.col], dates.digits(s)
        near = [column.get(t.row + k) for k in (-1, 1)]
        made.append(not right and len(d) >= 2 and d in near)
    return np.array(made)


def segmentation(reader: str, configuration: str) -> dict[str, Any]:
    r = reads(reader, configuration)
    ids = {t.id for t in r.rows}
    a = reads(reader, "A")
    keep = np.array([t.id in ids for t in a.rows])
    first = a.right[keep]
    has = np.array([v.polygon is not None for v in r.links])
    delivered, sure = r.right & r.placed, r.iou >= SURE
    links = r.links
    return {
        "records": len(ids), "cells found": int(has.sum()), "IoU .75": int(sure.sum()),
        "right person and variable": int(r.placed.sum()),
        "digits, of all": share(r.right, r.rows), "delivered, of all": share(delivered, r.rows),
        "delivered, by page": averaged(delivered, r.rows),
        "digits, of IoU .75": float(r.right[sure].mean()),
        "digits, of cells found": float(r.right[has].mean()),
        "same records with annotated cells": float(first.mean()),
        "loss of digits": gap(r.right, first, r.rows),
        "loss of delivered": gap(delivered, first, r.rows),
        "right text, wrong person": int((r.right & has & ~np.array(
            [v.person for v in links])).sum()),
        "right text, wrong variable": int((r.right & has & ~np.array(
            [v.variable for v in links])).sum()),
        "right text, wrong place": int((r.right & ~r.placed).sum()),
        "any text in a wrong place": int((has & ~r.placed).sum()),
        "date of the neighbour": int(of_another(r).sum()),
        "missing": int((r.iou < POOR).sum()), "duplicates": sum(v.more > 0 for v in links),
        "gained by the automatic cell": int((r.right & ~first).sum()),
        "lost by the automatic cell": int((~r.right & first).sum()),
    }  # fmt: skip


KINDS = ("delivered, good crop", "delivered, poor crop", "missing cell", "right text, wrong person",
         "right text, wrong variable", "date of the neighbour", "crop cuts writing",
         "crop holds other cells", "crop differs otherwise", "reader: empty",
         "reader: more digits than written", "reader: fewer digits", "reader: wrong digits",
         "annotation doubtful")  # fmt: skip


def kinds(reader: str, configuration: str = "D") -> list[str]:
    """One name per record. A failure is the crop's only if the annotated crop was read right."""
    r, first = reads(reader, configuration), reads(reader, "A").right
    swap, made = of_another(r), []
    for k, (t, v) in enumerate(zip(r.rows, r.links, strict=True)):
        right, score = r.right[k], r.scores[k]
        if right and v.placed:
            made.append(KINDS[0] if v.iou >= SURE else KINDS[1])
        elif v.iou < POOR:
            made.append(KINDS[2])
        elif right:
            made.append(KINDS[4] if v.person else KINDS[3])
        elif swap[k] and first[k]:
            made.append(KINDS[5])
        elif first[k]:
            made.append(KINDS[6] if v.cover < CUT else KINDS[7] if v.foreign > STRANGE
                        else KINDS[8])  # fmt: skip
        elif dates.possible(t.text) is False or dates.format_of(t.text) == "other":
            made.append(KINDS[13])
        elif score.empty:
            made.append(KINDS[9])
        else:
            more = len(dates.digits(r.text[k])) - score.digit_length
            made.append(KINDS[10] if more > 0 else KINDS[11] if more < 0 else KINDS[12])
    return made


def auroc(value: np.ndarray, good: np.ndarray) -> float:
    from sklearn.metrics import roc_auc_score

    return float(roc_auc_score(good, value))


def geometry(reader: str) -> dict[str, Any]:
    """Overlap against reading, on the records of D that have a cell."""
    r, first = reads(reader, "D"), reads(reader, "A").right
    has = r.iou > 0
    cover, foreign = (np.array([getattr(v, n) for v in r.links]) for n in ("cover", "foreign"))
    rows = []
    for low, high in itertools.pairwise(BINS):
        u = has & (r.iou >= low) & (r.iou < high)
        if u.any():
            rows.append({"from": low, "to": min(high, 1.0), "records": int(u.sum()),
                         "digits": float(r.right[u].mean()),
                         "digits with annotated cell": float(first[u].mean()),
                         "delivered": float((r.right & r.placed)[u].mean())})  # fmt: skip
    legible, below = has & first, has & (r.iou < SURE)
    tests = {"IoU": r.iou, "cover": cover, "less of others": -foreign}
    return {
        "bins": rows, "records below .75": int(below.sum()),
        "digits below .75": float(r.right[below].mean()),
        "delivered below .75": float((r.right & r.placed)[below].mean()),
        "share of all delivered that lie below .75": float(
            (r.right & r.placed & below).sum() / (r.right & r.placed).sum()),
        "AUROC for right digits": {k: auroc(v[has], r.right[has]) for k, v in tests.items()},
        "AUROC, records read right with the annotated cell": {
            k: auroc(v[legible], r.right[legible]) for k, v in tests.items()},
    }  # fmt: skip


# --- confidence ----------------------------------------------------------------------------------


@lru_cache(1)
def _trust() -> tuple[np.ndarray, np.ndarray]:
    """Geometry confidence of Sprint 1.5.5, trained on the four other folds, and page starts."""
    from htr_tables.experiments.common import load_pickle

    kept = load_pickle(Path("runs/1.5.5/quality.pkl"))
    pages = kept["page"]
    return kept["scores"]["boosting"], np.searchsorted(pages, np.arange(pages.max() + 2))


def signals(reader: str, role: str) -> dict[str, np.ndarray]:
    r, (trust, start) = reads(reader, "D", role), _trust()
    others = [reads(n, "D", role) for n in READERS if n != reader]
    mine = [dates.digits(s) for s in r.text]
    agree = np.mean([[a == dates.digits(b) for a, b in zip(mine, o.text, strict=True)]
                     for o in others], axis=0)  # fmt: skip
    place = np.array([trust[start[t.i] + v.index] if v.index >= 0 else 0.0
                      for t, v in zip(r.rows, r.links, strict=True)])  # fmt: skip
    form = np.array([dates.date_of(s) is not None for s in r.text], float)
    calendar = np.array([dates.possible(s) is True for s in r.text], float)
    return {"reader": r.confidence, "least sure letter": r.least, "geometry": place,
            "reader x geometry": r.confidence * place, "other readers agree": agree,
            "looks like a date": form, "possible date": calendar}  # fmt: skip


def _combined(reader: str, good: np.ndarray) -> np.ndarray:
    """Logistic regression over all signals, fitted on the development records only."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    model.fit(np.column_stack(list(signals(reader, "development").values())), good)
    x = np.column_stack(list(signals(reader, "evaluation").values()))
    return model.predict_proba(x)[:, 1]


def coverage(value: np.ndarray, good: np.ndarray) -> dict[str, float]:
    """Largest share of records that can be accepted, surest first, at each share right."""
    order = np.argsort(-value, kind="stable")
    held = np.cumsum(good[order]) / np.arange(1, len(good) + 1)
    # Records with equal confidence are accepted together, and the first 50 prove nothing.
    last = np.append(np.diff(value[order]) != 0, True)
    fine = np.arange(len(good)) >= 49
    return {f"{w:.0%}": float((np.flatnonzero((held >= w) & last & fine).max(initial=-1) + 1)
                              / len(good)) for w in WANTED}  # fmt: skip


def review(reader: str) -> dict[str, Any]:
    from sklearn.metrics import average_precision_score

    r, dev = reads(reader, "D"), reads(reader, "D", "development")
    goals = {"digits": (r.right, dev.right),
             "delivered": (r.right & r.placed, dev.right & dev.placed)}  # fmt: skip
    report: dict[str, Any] = {}
    for goal, (good, before) in goals.items():
        every = {**signals(reader, "evaluation"), "combined": _combined(reader, before)}
        report[goal] = {"share right": float(good.mean())}
        for name, value in every.items():
            order = np.argsort(value, kind="stable")
            held = np.cumsum(good[order[::-1]]) / np.arange(1, len(good) + 1)
            points = np.linspace(0, len(good) - 1, 41).astype(int)[1:]
            report[goal][name] = {
                "AUROC": auroc(value, good),
                "PR AUC of errors": float(average_precision_score(~good, -value)),
                "errors found": {f"{b:.0%}": float((~good[order[: int(b * len(good))]]).sum()
                                                   / (~good).sum()) for b in BUDGETS},
                "coverage": coverage(value, good),
                "curve": [[round((k + 1) / len(good), 4), round(float(held[k]), 4)]
                          for k in points],
            }  # fmt: skip
    has = r.confidence > 0
    step = np.clip((r.confidence * 10).astype(int), 0, 9)
    report["calibration"] = [
        [k / 10, int((has & (step == k)).sum()), float(r.confidence[has & (step == k)].mean()),
         float(r.right[has & (step == k)].mean())]
        for k in range(10) if (has & (step == k)).any()]  # fmt: skip
    report["calibration error"] = float(sum(
        n * abs(a - b) for _, n, a, b in report["calibration"]) / has.sum())  # fmt: skip
    sure = r.confidence >= np.quantile(r.confidence[has], 0.9)
    report["surest tenth"] = {
        "records": int(sure.sum()), "digits": float(r.right[sure].mean()),
        "wrong person or variable": float((~r.placed)[sure].mean()),
        "right text in a wrong place": int((sure & r.right & ~r.placed).sum())}  # fmt: skip
    return report


# --- several readers -----------------------------------------------------------------------------


def together(configuration: str, best: str) -> dict[str, Any]:
    """Do the readers fail on different records? The vote is a rule fixed before scoring."""
    each = {n: reads(n, configuration) for n in READERS}
    rows, right = each[best].rows, {n: r.right for n, r in each.items()}
    text = {n: [dates.digits(s) for s in r.text] for n, r in each.items()}
    voted, agreed = [], []
    for k in range(len(rows)):
        most, n = Counter(text[r][k] for r in READERS if text[r][k]).most_common(1)[0] if any(
            text[r][k] for r in READERS) else ("", 0)  # fmt: skip
        voted.append(dates.same(dates.digits(rows[k].text), most if n > 1 else text[best][k]))
        agreed.append(n)
    vote, count = np.array(voted), np.array(agreed)
    some = np.any(list(right.values()), axis=0)
    return {
        "any reader right": share(some, rows), "vote": share(vote, rows),
        "vote against best": gap(vote, right[best], rows),
        "only this reader right": {n: int((right[n] & ~np.any(
            [right[m] for m in READERS if m != n], axis=0)).sum()) for n in READERS},
        "agreeing": {str(n): [int((count == n).sum()), float(vote[count == n].mean())]
                     for n in (1, 2, 3) if (count == n).any()},
    }  # fmt: skip


def main() -> None:
    a = {n: reads(n, "A").right for n in READERS}
    rows, best = reads(READERS[0], "A").rows, max(a, key=lambda n: a[n].mean())
    report: Mapping[str, Any] = {
        "records": len(rows), "groups": len({t.group for t in rows}), "best": best,
        "recipes": {n: [chosen(n)[0], vars(chosen(n)[1])] for n in READERS},
        "recognition": {n: recognition(n) for n in READERS},
        "readers compared": {f"{x} - {y}": {
            c: gap(reads(x, c).right, reads(y, c).right, reads(x, c).rows) for c in ("A", "D")}
            for x, y in (("lion", "fin"), ("lion", "ctc"), ("fin", "ctc"))},
        "segmentation": {n: {c: segmentation(n, c) for c in linked() if c in "ABCD" or n == BEST}
                         for n in READERS},
        "kinds": {n: dict(Counter(kinds(n))) for n in READERS},
        "geometry": {n: geometry(n) for n in READERS},
        "review": {n: review(n) for n in READERS},
        "together": {c: together(c, best) for c in ("A", "D")},
    }  # fmt: skip
    write_whole(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT, report)


if __name__ == "__main__":  # by name, as in `reading_study`
    from htr_tables.experiments import reading_results

    reading_results.main()
