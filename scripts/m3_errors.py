"""Kinds of errors in the stored answers of M3, for planning. Runs no method, chooses nothing.

Needs the ignored runs of Sprint 1.5. Usage: uv run python scripts/m3_errors.py
"""

import json
import pickle
from collections import Counter
from pathlib import Path

from htr_tables.experiments.routing_report import M3, Routing
from htr_tables.metrics import PageScore

OUT = Path("benchmark/m3-errors.json")
KINDS = ("displaced", "duplicate", "additional", "missing", "in tables without partner")


def first_fault(s: PageScore) -> str:
    if s.structure_right:
        return "none"
    if not s.table_count_right:
        return "number of tables"
    if s.tables_detected < s.tables_true:
        return "outline of a table"
    if s.column_counts_right < s.tables_true:
        return "number of columns"
    return "only the place of a line"


def main() -> None:
    report = Routing()
    with Path("runs/1.5/oracle.pkl").open("rb") as file:  # own data
        pages = pickle.load(file)
    result = {}
    for name, rows in report.where.items():
        scores = [report.scores[M3][i] for i in rows]
        lines: Counter[str] = Counter()
        for i in rows:
            lines += Counter(pages[i][f"errors {('M0+', 'M2-5')[report.choice[M3][i]]}"])
        if lines["true"] != sum(s.lines_true for s in scores):
            raise ValueError("the stored errors belong to other pages")
        wrong = [s for s in scores if not s.structure_right]
        result[name] = {
            "pages": len(rows),
            "F1 below 0.5": sum(s.f1() < 0.5 for s in scores),
            "F1 below 0.8": sum(s.f1() < 0.8 for s in scores),
            "lines": {k: lines[k] for k in ("true", "found", "hits", *KINDS)},
            "pages by first fault": dict(Counter(first_fault(s) for s in scores)),
            "wrong pages with the right number of tables and one or two line errors": sum(
                s.table_count_right and s.missing + s.additional <= 2 for s in wrong
            ),
        }
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(OUT)


if __name__ == "__main__":
    main()
