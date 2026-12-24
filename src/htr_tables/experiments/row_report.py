"""Tables of Sprint 1.5.6, from the outputs of `row_study`. Writes `benchmark/results-1.5.6.json`.

Rules of acceptance: docs/experiments/extension-1.5.6.md. Definitions: docs/cell-evaluation.md.
"""

import argparse
import json
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.cell_metrics import paired
from htr_tables.cell_truth import FEW, row_count, row_lines, unused
from htr_tables.cells import Grid
from htr_tables.contracts import GroundTruth
from htr_tables.experiments import cell_study
from htr_tables.experiments.cell_report import CHECK, MARGINS, RATES, Cellwise, E, _contain
from htr_tables.experiments.cell_study import MAIN, Outcome, annotated
from htr_tables.experiments.common import at_once, load_pickle, quiet_worker
from htr_tables.experiments.neural import HELD
from htr_tables.experiments.row_study import RUNS, WORKERS, form_settings
from htr_tables.forms import FormParams
from htr_tables.splits import FOLDS

NEW = ("P4 + R4", "oracle columns + R4", "P4 + R4, by row F1", "P4 + R4, other start")
CONFIGURATIONS = (CHECK, E, MAIN, NEW[0], "oracle columns + R3", NEW[1], *NEW[2:])
TARGET = Path("benchmark/results-1.5.6.json")
CLOSE = 0.25  # a line is found if it lies within this share of the usual row height


__all__ = ["Outcome"]  # scores of 1.5.5 were stored by a script and look for it here


class Pilot(Cellwise):
    """The outcomes of 1.5.5 with those of R4 on fold 3. Other pages never count here."""

    def __init__(self, extra: dict[int, dict[str, Any]], names: Sequence[str]) -> None:
        super().__init__()
        for i, page in enumerate(self.pages):
            # Pages without a new answer get a stand-in; `use` leaves them out.
            self.pages[i] = page | dict.fromkeys(names, page[MAIN]) | extra.get(i, {})


def line_counts(job: tuple[GroundTruth, Sequence[Grid]]) -> np.ndarray:
    """Per page: lines found, annotated, given; their distance in rows; tables, right row count."""
    truth, found = job
    total = np.zeros(6)
    pairs = dict(paired(truth.tables, [g.table for g in found]))
    for t, table in enumerate(truth.tables):
        rest = unused(table)
        count = row_count(table)
        if count < FEW:
            continue
        a, b, c, d = table.outline
        middle = (a[0] + b[0] + c[0] + d[0]) / 4
        first, last = int(0 in rest), count - int(count - 1 in rest)
        real = np.array([v.at(middle) for v in row_lines(table)])[first : last + 1]
        usual = float(np.median(np.diff(real)))
        total[1] += len(real)
        total[4] += 1
        if t not in pairs:
            continue
        ours = np.array([v.at(middle) for v in found[pairs[t]].lines])
        if 0 in rest:
            ours = ours[ours > real[0] - usual / 2]
        if count - 1 in rest:
            ours = ours[ours < real[-1] + usual / 2]
        total[2] += len(ours)
        total[5] += len(ours) == len(real)
        if not len(ours):
            continue
        away = np.abs(real[:, None] - ours[None]) / usual
        near = away.argmin(1)
        hit = (away.argmin(0)[near] == np.arange(len(real))) & (away.min(1) <= CLOSE)
        total[0] += hit.sum()
        total[3] += away.min(1)[hit].sum()
    return total


def lines_of(c: Pilot, held: Sequence[int]) -> dict[str, Any]:
    old, new = load_pickle(cell_study.RUNS / "rows.pkl"), load_pickle(RUNS / "rows.pkl")
    result: dict[str, Any] = {}
    for name in (MAIN, *NEW):
        jobs = [(annotated()[i], {**old[i], **new[i]}[name]) for i in held]
        with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
            n = np.array(list(pool.map(line_counts, jobs, chunksize=8)))
        entry = {}
        for kind, m in (("printed", c.printed[held]), ("hand-drawn", ~c.printed[held])):
            hit, real, ours, away, tables, right = n[m].sum(0)
            entry[kind] = {
                "line precision": round(hit / ours, 4), "line recall": round(hit / real, 4),
                "line F1": round(2 * hit / (real + ours), 4),
                "displacement of found lines, rows": round(away / hit, 4),
                "lines missing": int(real - hit), "lines extra": int(ours - hit),
                "tables": int(tables), "tables with the right number of rows":
                round(right / tables, 4)}  # fmt: skip
        result[name] = entry
    return result


def rows(out: Path) -> dict[str, Any]:
    c = Pilot(load_pickle(out / "scores.pkl"), NEW)
    use = c.usable & (c.fold == HELD)
    held = np.flatnonzero(c.fold == HELD).tolist()
    result: dict[str, Any] = {
        "pages": {"printed": int((use & c.printed).sum()),
                  "hand-drawn": int((use & ~c.printed).sum()),
                  "source groups": len(np.unique(c.group[use]))},
        "selection": json.loads((out / "row-selection.json").read_text("utf-8")),
        "configurations": {n: {r: c.mean(n, r, use) for r in RATES} for n in CONFIGURATIONS},
        "cell-weighted": {n: {r: c.mean(n, r, use, micro=True)
                              for r in ("recovered at 0.75", "correct", "linked")}
                          for n in CONFIGURATIONS},
        "differences": {
            f"{a} - {b}": {r: c.gap(a, b, r, use) for r in RATES}
            for a, b in ((NEW[0], MAIN), (E, NEW[0]), (NEW[1], "oracle columns + R3"),
                         (NEW[2], MAIN), (NEW[3], MAIN), (NEW[0], NEW[3]))},
        "lines": lines_of(c, held),
    }  # fmt: skip
    conf, d = result["configurations"], result["differences"][f"{NEW[0]} - {MAIN}"]
    kinds = ("printed", "hand-drawn", "averaged")
    result["oracle gap closed"] = {
        r: {k: round((conf[NEW[0]][r][k][0] - conf[MAIN][r][k][0])
                     / (conf[E][r][k][0] - conf[MAIN][r][k][0]), 4) for k in kinds}
        for r in ("recovered at 0.75", "correct", "linked")}  # fmt: skip
    rules = {
        "1 correct +10 points": d["correct"]["averaged"][0] >= 0.10
        and d["correct"]["averaged"][1] > 0,
        "2 linked +5 points": d["linked"]["averaged"][0] >= 0.05
        and d["linked"]["averaged"][1] > 0,
        "3 no material falls": all(d[r][k][0] >= 0 for r in ("correct", "linked")
                                   for k in kinds[:2]),
        "4 wrong person at most +1 point": all(d["wrong person"][k][0] <= 0.01 for k in kinds[:2]),
        "5 a quarter of the gap in linked cells":
        result["oracle gap closed"]["linked"]["averaged"] >= 0.25,
    }  # fmt: skip
    return {**result, "rules": {k: bool(v) for k, v in rules.items()}}


def _twins(job: tuple[GroundTruth, list[Grid], list[Grid]]) -> np.ndarray:
    """Lines of R4 with no annotated line near: all, also in R3, inside a tall annotated row.
    Annotated lines that R4 missed: all, also missed by R3."""
    truth, mine, other = job
    total = np.zeros(5, int)
    others = dict(paired(truth.tables, [g.table for g in other]))
    for t, p in paired(truth.tables, [g.table for g in mine]):
        table = truth.tables[t]
        count, rest = row_count(table), unused(table)
        if count < FEW or t not in others:
            continue
        middle = sum(x for x, _ in table.outline) / 4
        real, ours, theirs = (np.array([v.at(middle) for v in lines]) for lines in (
            row_lines(table), mine[p].lines, other[others[t]].lines))  # fmt: skip
        usual = float(np.median(np.diff(real)))
        real = real[int(0 in rest) : count + 1 - int(count - 1 in rest)]
        for y in ours[(ours > real[0] - usual / 2) & (ours < real[-1] + usual / 2)]:
            if np.abs(real - y).min() > CLOSE * usual:
                j = int(np.searchsorted(real, y))
                tall = 0 < j < len(real) and real[j] - real[j - 1] > 1.5 * usual
                total[:3] += (1, np.abs(theirs - y).min() <= CLOSE * usual, tall)
        for y in real:
            if np.abs(ours - y).min() > CLOSE * usual:
                total[3:] += (1, np.abs(theirs - y).min() > CLOSE * usual)
    return total


def after(out: Path) -> dict[str, Any]:
    """Post-hoc, planned after the result was seen. No rule is judged by this."""
    ideal, new = load_pickle(out / "look.pkl"), load_pickle(out / "rows.pkl")
    old = load_pickle(cell_study.RUNS / "rows.pkl")
    names = tuple(next(iter(ideal.values())))
    c = Pilot(ideal, names)
    held, use = sorted(new), c.usable & (c.fold == HELD)
    rates = ("recovered at 0.75", "correct", "linked", "row number")
    result: dict[str, Any] = {
        "if places or counts were right (oracle)": {
            n: {r: c.mean(n, r, use) for r in rates} for n in names}}  # fmt: skip
    kinds = (("printed", c.printed[held]), ("hand-drawn", ~c.printed[held]))
    with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
        twins = np.array(list(pool.map(
            _twins, [(annotated()[i], new[i][NEW[0]], old[i][MAIN]) for i in held])))  # fmt: skip
        crops = {n: np.array(list(pool.map(
            _contain, [(annotated()[i], {**old[i], **new[i]}[n]) for i in held])), float)
            for n in (MAIN, NEW[0])}  # fmt: skip
    keys = ("extra lines of R4", "extra in R3 as well", "extra, inside a tall annotated row",
            "lines R4 missed", "missed by R3 as well")  # fmt: skip
    result["same mistakes"] = {
        k: dict(zip(keys, twins[m].sum(0).tolist(), strict=True)) for k, m in kinds}  # fmt: skip
    labels = ("right person and variable at 0.50",
              *(f"and 95% of the cell in a crop with margin {v:g}" for v in MARGINS))  # fmt: skip
    result["crops"] = {n: {
        k: dict(zip(labels, np.round(np.mean(v[m & (v[:, 0] > 0), 1:]
                                             / v[m & (v[:, 0] > 0), :1], axis=0), 4).tolist(),
                    strict=True)) for k, m in kinds} for n, v in crops.items()}  # fmt: skip
    return result


def forms(out: Path) -> dict[str, Any]:
    """Choice of the setting on the four other folds, then flags and repairs on each fold."""
    done = load_pickle(out / "forms.pkl")
    count = len(done)
    c = Pilot({}, ())
    share = {p: np.array([done[i]["tried"][p][2].placed[1] / max(1, done[i]["tried"][p][2].true)
                          for i in range(count)]) for p in form_settings()}  # fmt: skip
    chosen: dict[int, FormParams] = {}
    for held in range(FOLDS):
        seen = c.usable & (c.fold != held)
        chosen[held] = max(share, key=lambda p: round(float(np.mean(  # first listed wins a tie
            [share[p][seen & m].mean() for m in (c.printed, ~c.printed)])), 9))  # fmt: skip
    picked = [done[i]["tried"][chosen[int(c.fold[i])]] for i in range(count)]
    known = np.array([p[0] is not None for p in picked])
    flag = np.array([p[1] for p in picked])
    changed = np.array([p[1] and p[3] is not None and p[2] is not done[i]["base"]
                        for i, p in enumerate(picked)])  # fmt: skip
    wrong = np.array([done[i]["now"] != done[i]["true"] for i in range(count)])
    now_right = np.array([p[0] == done[i]["true"] for i, p in enumerate(picked)])
    name, base = "oracle rows + P4 repaired", "oracle rows + P4"
    extra = {i: {name: p[2], base: done[i]["base"]} for i, p in enumerate(picked)}
    c = Pilot(extra, (name, base))
    result: dict[str, Any] = {"chosen": {str(k): vars(v) for k, v in chosen.items()}}
    for kind, m in (("printed", c.printed), ("hand-drawn", ~c.printed)):
        result[kind] = {
            "pages": int(m.sum()),
            "form recognised": round(float(known[m].mean()), 4),
            "wrong number of columns": round(float(wrong[m].mean()), 4),
            "wrong where recognised": round(float(wrong[m & known].mean()), 4)
            if (m & known).any() else None,
            "flagged": int((flag & m).sum()),
            "flagged pages that are wrong": round(float(wrong[m & flag].mean()), 4)
            if (m & flag).any() else None,
            "wrong pages that are flagged": round(float(flag[m & wrong].mean()), 4),
            "flagged pages where the expected number is right":
            round(float(now_right[m & flag].mean()), 4) if (m & flag).any() else None,
            "changed": int((changed & m).sum()),
        }  # fmt: skip
    rates = ("recovered at 0.75", "correct", "linked", "wrong variable", "right column number")
    result["cells, annotated rows"] = {n: {r: c.mean(n, r, c.usable) for r in rates}
                                       for n in (base, name)}  # fmt: skip
    gap = {r: c.gap(name, base, r, c.usable) for r in rates}
    result["difference"] = gap
    p = result["printed"]
    result["rules"] = {
        "1 the flag is useful": bool((p["flagged pages that are wrong"] or 0) >= 0.6
                                     and p["wrong pages that are flagged"] >= 0.3),
        "2 the repair replaces P4": bool(
            gap["correct"]["averaged"][0] >= 0.01 and gap["correct"]["averaged"][1] > 0
            and min(gap["correct"][k][0] for k in ("printed", "hand-drawn")) >= 0)}  # fmt: skip
    return result


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("part", choices=["rows", "after", "forms"], nargs="+")
    parser.add_argument("--out", type=Path, default=RUNS)
    args = parser.parse_args(argv)
    text = json.loads(TARGET.read_text("utf-8")) if TARGET.exists() else {}
    for part in args.part:
        text[part] = {"rows": rows, "after": after, "forms": forms}[part](args.out)
        print(
            json.dumps(
                {
                    k: v
                    for k, v in text[part].items()
                    if k in ("chosen", "rules", "oracle gap closed", "same mistakes", "crops")
                }
            )
        )
    TARGET.write_text(json.dumps(text, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
