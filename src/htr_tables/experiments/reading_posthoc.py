"""Questions asked after the scores of Sprint 1.5.7 were seen. Exploratory, never for a choice.

Writes `benchmark/reading-posthoc-1.5.7.json`.
"""

from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables import dates
from htr_tables.bootstrap import compare
from htr_tables.experiments import cloud_cost, jobs
from htr_tables.experiments.reading_results import Reads, gap, kinds, reads
from htr_tables.experiments.reading_study import READERS, targets
from htr_tables.files import read, write_whole

OUT = Path("benchmark/reading-posthoc-1.5.7.json")
POWER = 2.8  # standard errors that a difference must have: 5% two-sided, 80% power


def same_records(a: Reads, b: Reads) -> np.ndarray:
    ids = {t.id for t in b.rows}
    return np.array([t.id in ids for t in a.rows])


def rows_by_reading() -> dict[str, Any]:
    """R4 against R3 on fold 3, now with the text as the judge."""
    report = {}
    for old, new in (("D", "D4"), ("C", "C4")):
        a, b = reads("fin", old), reads("fin", new)
        keep = same_records(a, b)
        report[f"{new} - {old}"] = {
            "records": len(b.rows),
            "delivered": [float((a.right & a.placed)[keep].mean()),
                          float((b.right & b.placed).mean())],
            "difference": gap(b.right & b.placed, (a.right & a.placed)[keep], b.rows),
        }  # fmt: skip
    return report


def wrong_places() -> dict[str, Any]:
    """Are wrong columns spread out, or whole tables that are off by one?"""
    r = reads("fin", "D")
    tables: dict[tuple[int, int], list[bool]] = defaultdict(list)
    for t, v in zip(r.rows, r.links, strict=True):
        if v.polygon is not None:
            tables[t.page, t.table].append(not v.variable)
    share = np.array([np.mean(v) for v in tables.values()])
    lost = np.array([sum(v) for v in tables.values()])
    return {"tables": len(tables), "all records right": int((share == 0).sum()),
            "all records wrong": int((share == 1).sum()),
            "mixed": int(((share > 0) & (share < 1)).sum()),
            "wrong records in tables that are wholly wrong": int(lost[share == 1].sum()),
            "wrong records": int(lost.sum())}  # fmt: skip


def years() -> dict[str, Any]:
    """Years of four digits: how many, when, and how well read. For the comparison with ARDIS."""
    found: Counter[tuple[str, str]] = Counter()
    for t in targets():
        d = dates.date_of(t.text)
        y = d.year if d else dates.digits(t.text) if dates.format_of(t.text) == "Y" else ""
        if len(y) == 4 and "?" not in y:
            found[t.role, "1891-1978, no 188x" if 1891 <= int(y) <= 1978 else
                  "1880-1889" if 1880 <= int(y) <= 1889 else "other"] += 1  # fmt: skip
    report: dict[str, Any] = {"cells": {f"{a}, {b}": n for (a, b), n in sorted(found.items())}}
    for reader in READERS:
        r, right = reads(reader, "A"), []
        for t, s in zip(r.rows, r.text, strict=True):
            d = dates.date_of(t.text)
            if d and len(d.year) == 4 and "?" not in d.year and len(dates.parts(t.text)) == 3:
                right.append(dates.digits(s).endswith(d.year))  # the year ends the text
        report[f"{reader}: reading ends with the right year"] = [len(right), float(np.mean(right))]
    return report


def detectable() -> dict[str, Any]:
    """Smallest difference between two readers that the kept folds can show, from the spread
    between source groups that was seen here. An estimate, not a promise."""
    report = {}
    pairs = {"unlike readers (fin, lion)": (reads("fin", "A").right, reads("lion", "A").right),
             "one reader, other crops (fin on A, B)": (reads("fin", "A").right,
                                                       reads("fin", "B").right)}  # fmt: skip
    rows = reads("fin", "A").rows
    parts = {}
    for where, folds in (("fold 1 alone", (1,)), ("folds 0 and 1", (0, 1))):
        n = np.array(list(Counter(t.group for t in targets() if t.fold in folds).values()))
        parts[where] = float(n.sum() ** 2 / (n**2).sum())
    for name, (a, b) in pairs.items():
        c = compare(a.astype(float).tolist(), b.astype(float).tolist(), [t.group for t in rows])
        error = (c.high - c.low) / 3.92
        report[name] = {"evaluation folds": round(POWER * error, 3)} | {
            where: round(POWER * error * (c.effective_groups / e) ** 0.5, 3)
            for where, e in parts.items()}  # fmt: skip
    return {**report, "effective groups": {k: round(v, 1) for k, v in parts.items()}}


def confident_and_wrong() -> dict[str, Any]:
    """What are the errors that the best reader is sure of?"""
    r, names = reads("fin", "D"), np.array(kinds("fin"))
    sure = r.confidence >= 0.95
    bad = sure & ~(r.right & r.placed)
    return {"sure (0.95)": int(sure.sum()), "not delivered": int(bad.sum()),
            "kinds": dict(Counter(names[bad].tolist()).most_common())}  # fmt: skip


def second_try() -> dict[str, Any]:
    """`fin` sometimes answers nothing and is sure of it. What if `lion` is asked then?"""
    report = {}
    for c in ("A", "D"):
        a, b = reads("fin", c), reads("lion", c)
        empty = a.flag("empty") & np.array([v.polygon is not None for v in a.links])
        both = np.where(empty, b.right, a.right)
        report[c] = {"empty": int(empty.sum()), "of these right by lion": int(b.right[empty].sum()),
                     "median confidence of an empty answer": float(np.median(a.confidence[empty])),
                     "gain": gap(both, a.right, a.rows)}  # fmt: skip
    return report


def costs() -> dict[str, Any]:
    """Speed and price from the stored runs on Modal. Prices are worked out from time."""
    from htr_tables.experiments import reading

    report: dict[str, Any] = {"pilot": {}, "formal": {}}
    for file in reading.RUNS.glob("read-speed-*/jobs/*.json"):
        row = read(file)["value"]
        gpu = row.pop("gpu")
        hour = cloud_cost.hourly(jobs.load_plan(file.parents[1], to_run=False), cloud_cost.RATES)
        for name, v in row.items():
            v.pop("texts", None)
            if "cells per s, batch 64" in v:
                v["$ per 1,000 cells, batch 64"] = round(
                    1000 / v["cells per s, batch 64"] * hour / 3600, 5)  # fmt: skip
            report["pilot"][f"{gpu}: {name}"] = v
    for reader in READERS:
        (folder,) = reading.RUNS.glob(f"read-formal-{reader}-modal-gpu-*")
        cells = sum(len(read(f)["value"]["cells"]) for f in (folder / "jobs").glob("*.json"))
        report["formal"][reader] = {
            "cells": cells, "upper cost $": cloud_cost.upper_cost(folder),
            "$ per 1,000 cells, everything": round(1000 * cloud_cost.upper_cost(folder) / cells, 5),
            "cells per s": round(cells / sum(read(f)["value"]["all s"]
                                             for f in (folder / "jobs").glob("*.json")), 1),
        }  # fmt: skip
    return report


def main() -> None:
    write_whole(Path("benchmark/reading-cost-1.5.7.json"), costs())
    write_whole(OUT, {
        "label": "post-hoc, after the evaluation folds were scored",
        "rows judged by reading": rows_by_reading(), "wrong columns": wrong_places(),
        "years": years(), "detectable difference": detectable(),
        "sure and wrong": confident_and_wrong(), "empty answers": second_try()})  # fmt: skip


if __name__ == "__main__":  # by name, as in `reading_study`
    from htr_tables.experiments import reading_posthoc

    reading_posthoc.main()
