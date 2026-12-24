"""What could be gained at most? ORACLE code of Sprint 1.5. Imported by nothing but its test.

Uses the annotation of the page to be read, so nothing here is a method. Four kinds of freedom,
from least to most; only the first is what M3 has:

page           take all lines from M0+ or all from M2-5
boundary       take any subset of the lines that either of them drew, where they were drawn
refinement     the same, and move each line by up to 1% or 2% of the table width
new lines      also draw lines that neither of them drew; this reaches everything by definition
"""

import json
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.contracts import GroundTruth, Prediction, Table
from htr_tables.experiments.common import load_pickle, save_pickle
from htr_tables.experiments.retrieval_study import index_for, pooled, world
from htr_tables.experiments.routing_study import RUNS, settings, sources, voted
from htr_tables.geometry import from_quad
from htr_tables.joint_retrieval import M1Params
from htr_tables.metrics import DETECTION_IOU, PRIMARY, f1, match, pair_tables, positions

MOVES = (0.0, 0.01, 0.02)
Line = tuple[float, float]


def _placed(truth: GroundTruth, found: Sequence[Table]) -> dict[int, tuple[list[Line], float]]:
    """Lines of each paired prediction in the frame of its true table, and the overlap."""
    result = {}
    for i, j, overlap in pair_tables(truth.tables, found):
        frame = from_quad(truth.tables[i].outline, uses_reference=True)
        result[i] = positions(found[j].boundaries, frame), overlap
    return result


def errors(true: Sequence[Line], found: Sequence[Line]) -> Counter[str]:
    """Why lines of one table are wrong, by one-to-one matching at growing distance.

    displaced: pairs up within 5% of the table width but not within 2%
    duplicate: left over, although within 2% of a true line that has its partner
    additional and missing: everything else
    """
    hits = len(match(true, found, PRIMARY))
    # Matching at 5% never has fewer pairs than at 2%.
    displaced = len(match(true, found, 0.05)) - hits
    near = sum(any(max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= PRIMARY for a in true) for b in found)
    spare = len(found) - hits - displaced
    duplicate = min(spare, max(0, near - hits))
    return Counter(
        {
            "true": len(true),
            "found": len(found),
            "hits": hits,
            "displaced": displaced,
            "duplicate": duplicate,
            "additional": spare - duplicate,
            "missing": len(true) - hits - displaced,
        }
    )


def page_oracle(truth: GroundTruth, plain: Prediction, voted_: Prediction) -> dict[str, Any]:
    """Upper limits for one page. Precision of an oracle subset is 1: it takes only true hits."""
    lines = sum(len(t.boundaries) for t in truth.tables)
    a, b = _placed(truth, plain.tables), _placed(truth, voted_.tables)
    result: dict[str, Any] = {"lines": lines, "tables": len(truth.tables)}
    result["same number of tables"] = len(plain.tables) == len(voted_.tables)
    count_right = len(truth.tables) in (len(plain.tables), len(voted_.tables))
    outlines = all(
        max(p[i][1] if i in p else 0.0 for p in (a, b)) >= DETECTION_IOU
        for i in range(len(truth.tables))
    )
    for name, sides in (("M0+", (a,)), ("M2-5", (b,)), ("both", (a, b))):
        for move in MOVES:
            hits = complete = 0
            for i, table in enumerate(truth.tables):
                frame = from_quad(table.outline, uses_reference=True)
                true = positions(table.boundaries, frame)
                pool = sorted((x for s in sides if i in s for x in s[i][0]), key=sum)
                got = len(match(true, pool, PRIMARY + move))
                hits += got
                complete += got == len(true)
            result[f"hits {name} +{move:.0%}"] = hits
            result[f"F1 {name} +{move:.0%}"] = f1(hits, hits, lines)
            if name == "both":
                # Every true line is there, one method has the right number of tables, and one of
                # them drew an outline that counts as detected for every table.
                whole = complete == len(truth.tables) and count_right and outlines
                result[f"structure {name} +{move:.0%}"] = float(whole)
    for name, placed, guess in (("M0+", a, plain), ("M2-5", b, voted_)):
        total: Counter[str] = Counter()
        for i, table in enumerate(truth.tables):
            frame = from_quad(table.outline, uses_reference=True)
            total += errors(positions(table.boundaries, frame), placed[i][0] if i in placed else [])
        paired = sum(len(p[0]) for p in placed.values())
        total["in tables without partner"] = sum(len(t.boundaries) for t in guess.tables) - paired
        result[f"errors {name}"] = dict(total)
    return result


def _page(job: tuple) -> dict[str, Any]:
    i, plain, matches = job
    w = world()
    guess, _ = voted(w.layouts[i], matches, index_for(M1Params()), sources())
    return page_oracle(w.truths[i], plain, guess)


def main(out: Path = RUNS) -> None:
    w = world()
    plus, near = load_pickle(out / "plus.pkl")["rows"], load_pickle(out / "near.pkl")["rows"]
    names = settings(w.records)["M0+"]
    jobs = []
    for i, r in enumerate(w.records):
        own = r.fold or 0
        jobs.append((i, plus[i][names[own, own]][0], near[i][own]))
    rows = pooled(_page, jobs, 16)
    save_pickle(out / "oracle.pkl", rows)
    mean = {k: round(float(np.mean([r[k] for r in rows])), 4) for k in rows[0] if k[:2] == "F1"}
    print(json.dumps(mean, indent=1))


if __name__ == "__main__":
    main()
