"""What do M0+ and M2-5 get right together? ORACLE and post-hoc code of Sprint 1.5.1.

Uses the annotation of the page to be read, so nothing here is a method. Imported by nothing but
its test. Answers questions 1 to 7 of the sprint; counts only, no page is named.

pages     facts about every training page and every candidate line of its own-fold graph
report    the answers, in runs/1.5.1/oracle.json
"""

import json
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from htr_tables.baseline_report import auroc
from htr_tables.bootstrap import compare
from htr_tables.contracts import Boundary, GroundTruth, Prediction, Table
from htr_tables.fusion import Graph, draw, middle_of
from htr_tables.fusion_study import RUNS, chosen
from htr_tables.geometry import from_quad
from htr_tables.joint_retrieval import M1Params
from htr_tables.layouts import Layout
from htr_tables.metrics import PRIMARY, TOLERANCES, positions, score_page
from htr_tables.retrieval_study import _save, forms, index_for, pooled, world
from htr_tables.routing_oracle import page_oracle
from htr_tables.routing_study import RUNS as M3RUNS
from htr_tables.routing_study import _read, settings, sources, voted

VISIBLE, FAINT = 0.7, 0.3  # support relative to the page: clearly ruled, hardly ruled
MOST, FEW = 0.8, 0.2  # share of the references
BELIEVED = 0.6  # mean retrieval score
FEATURES = (
    "ruling", "longest piece", "ruling, relative", "references with a line here",
    "M0+ drew it", "M2-5 drew it", "both drew it", "distance to the next candidate",
    "distance, relative to the median column", "slope away from the page",
    "distance to the nearest reference line", "a side for most references",
)  # fmt: skip


def distances(truth: GroundTruth, graph: Graph, layout: Layout) -> list[np.ndarray]:
    """For each true table: from its lines (rows) to the candidates, as in the metric."""
    middle, width = middle_of(layout), layout.size[0]
    result = []
    for table in truth.tables:
        frame = from_quad(table.outline, uses_reference=True)
        top, bottom = table.outline[0][1], table.outline[3][1]
        lines = [
            Boundary(
                (x * width + s * (top - middle), top), (x * width + s * (bottom - middle), bottom)
            )
            for x, s in zip(graph.x.tolist(), graph.slope.tolist(), strict=True)
        ]
        a = np.array(positions(table.boundaries, frame))
        b = np.array(positions(lines, frame)).reshape(-1, 2)
        result.append(np.abs(a[:, None] - b[None]).max(2))
    return result


def partners(far: np.ndarray, pool: np.ndarray) -> list[int]:
    """Nearest candidate of the pool for each true line, or -1 beyond 2% of the table width."""
    away = np.where(pool, far, np.inf)
    return [int(row.argmin()) if len(row) and row.min() <= PRIMARY else -1 for row in away]


def inside(truth: GroundTruth, graph: Graph, layout: Layout) -> np.ndarray:
    """Candidates within a true table; the others say nothing about columns."""
    found = np.zeros(len(graph.x), bool)
    for table in truth.tables:
        x = [p[0] / layout.size[0] for p in table.outline]
        found |= (graph.x > min(x) - 0.01) & (graph.x < max(x) + 0.01)
    return found


def evidence(graph: Graph, layout: Layout) -> np.ndarray:
    """One row per candidate, in the order of FEATURES. No annotation is used."""
    n = len(graph.x)
    others = graph.roles[1:11]
    any_role = others.sum(0) / max(1, len(others))
    own = graph.roles[0].any(1)
    level = max(0.3, float(np.median(graph.ruled[own])) if own.any() else 0.3)
    five = np.isin(np.arange(n), [i for t in graph.answers["M2-5"] for i in t])
    gaps = np.r_[np.inf, np.diff(graph.x), np.inf]
    near = np.minimum(np.minimum(gaps[:-1], gaps[1:]), 1.0)
    widths = [graph.x[b] - graph.x[a] for k in graph.columns[:6] for a, b in k]
    voted_x = graph.x[others.any(2).any(0)] if len(others) else np.array([])
    away = np.abs(graph.x[:, None] - voted_x).min(1) if len(voted_x) else np.ones(n)
    usual = np.array([layout.slope(x) for x in graph.x])
    return np.stack(
        [graph.ruled, graph.longest, graph.ruled / level, any_role.sum(1), own, five, own & five,
         near, near / (float(np.median(widths)) if widths else 0.05),
         -np.abs(graph.slope - usual), -away, any_role[:, 0] + any_role[:, 2]], axis=1,
    )  # fmt: skip


def drawn_ceiling(
    truth: GroundTruth, graph: Graph, layout: Layout, answers: Sequence[Sequence[Table]],
    pool: np.ndarray, far: Sequence[np.ndarray],
) -> bool:  # fmt: skip
    """Is the page right when the true candidates of the pool are really drawn and scored?"""
    path = [sorted(set(partners(f, pool)) - {-1}) for f in far]
    if any(len(t) < 2 for t in path):
        return False
    return any(
        score_page(truth, Prediction(truth.page_id, *layout.size, "oracle", "R",
                                     tuple(draw(path, graph, layout, base)))).structure_right
        for base in answers
    )  # fmt: skip


def _page(job: tuple) -> dict[str, Any]:
    i, plain, matches, other, graph = job
    w, index, who = world(), index_for(M1Params()), sources()
    truth, layout = w.truths[i], w.layouts[i]
    guess, _ = voted(layout, matches, index, who)
    far = distances(truth, graph, layout)
    everything = np.ones(len(graph.x), bool)
    label = np.isin(np.arange(len(graph.x)), [k for f in far for k in partners(f, everything)])
    own = graph.roles[0].any(1)
    five = np.isin(np.arange(len(own)), [j for t in graph.answers["M2-5"] for j in t])
    # Chance: M2-5 gives the answer of a page with as many tables from another volume and form.
    width, height = layout.size
    strange = Prediction(truth.page_id, width, height, "M2", "R", _fit(other, width, height))
    both = page_oracle(truth, plain, guess)
    answers = [t for t in (plain.tables, guess.tables) if t]
    return {
        "label": label, "seen": graph.seen, "own": own, "five": five,
        "inside": inside(truth, graph, layout), "evidence": evidence(graph, layout),
        "score": graph.score,
        "ceiling": both["structure both +0%"],
        "ceiling, drawn": drawn_ceiling(truth, graph, layout, answers, own | five, far),
        "ceiling, all candidates": drawn_ceiling(
            truth, graph, layout, answers, everything, far
        ),
        "ceiling by chance": page_oracle(truth, plain, strange)["structure both +0%"],
        "M0+ alone": _alone(truth, plain), "M2-5 alone": _alone(truth, guess),
        "lines": sum(len(t.boundaries) for t in truth.tables),
        "hits": _hits(truth, plain, guess),
        "missed": _missed(truth, plain, guess, graph, layout, far),
    }  # fmt: skip


def _fit(guess: Prediction, width: int, height: int) -> tuple[Table, ...]:
    """Tables of one page on another, by page size."""
    a, b = width / guess.width, height / guess.height

    def move(p: tuple[float, float]) -> tuple[float, float]:
        return p[0] * a, p[1] * b

    found = []
    for t in guess.tables:
        p, q, r, s = t.outline
        lines = tuple(Boundary(move(v.top), move(v.bottom)) for v in t.internal)
        found.append(replace(t, outline=(move(p), move(q), move(r), move(s)), internal=lines))
    return tuple(found)


def _alone(truth: GroundTruth, one: Prediction) -> float:
    """Every true line is there and something may be too much: what removal alone could reach."""
    return float(page_oracle(truth, one, one)["structure both +0%"])


def _hits(truth: GroundTruth, plain: Prediction, guess: Prediction) -> dict[str, int]:
    """True lines by which answer has any line within 2% of the table width."""
    count: Counter[str] = Counter()
    for table in truth.tables:
        frame = from_quad(table.outline, uses_reference=True)
        found = [positions([b for t in p.tables for b in t.boundaries], frame)
                 for p in (plain, guess)]  # fmt: skip
        for a in positions(table.boundaries, frame):
            one, two = (
                any(max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= PRIMARY for b in f) for f in found
            )
            count[("neither", "only M0+", "only M2-5", "both")[one + 2 * two]] += 1
    return dict(count)


def _missed(
    truth: GroundTruth, plain: Prediction, guess: Prediction, graph: Graph, layout: Layout,
    far: Sequence[np.ndarray],
) -> list[tuple[float, float] | None]:  # fmt: skip
    """Ruling and votes of the nearest candidate, for true lines that neither answer has."""
    e, result = evidence(graph, layout), []
    for table, f in zip(truth.tables, far, strict=True):
        frame = from_quad(table.outline, uses_reference=True)
        there = positions(
            [b for p in (plain, guess) for t in p.tables for b in t.boundaries], frame
        )
        near = partners(f, np.ones(len(graph.x), bool))
        for a, k in zip(positions(table.boundaries, frame), near, strict=True):
            if any(max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= PRIMARY for b in there):
                continue
            result.append(None if k < 0 else (float(e[k, 2]), float(e[k, 3])))
    return result


def pages() -> list[dict[str, Any]]:
    w = world()
    plus, near = (_read(M3RUNS / f"{n}.pkl")["rows"] for n in ("plus", "near"))
    names, grid = settings(w.records)["M0+"], _read(RUNS / "grid.pkl")["rows"]
    form, index, who = forms(), index_for(M1Params()), sources()
    rng = np.random.default_rng(0)
    guesses = [
        voted(w.layouts[i], near[i][r.fold or 0], index, who)[0] for i, r in enumerate(w.records)
    ]
    jobs = []
    for i, r in enumerate(w.records):
        own = r.fold or 0
        others = [
            j for j, s in enumerate(w.records)
            if s.group_id != r.group_id and s.material == r.material
            and (form[j] != form[i] or not form[i])
            and len(guesses[j].tables) == len(guesses[i].tables)
        ]  # fmt: skip
        strange = guesses[int(rng.choice(others))] if others else guesses[i]
        jobs.append((i, plus[i][names[own, own]][0], near[i][own], strange, grid[i][own]["graph"]))
    return pooled(_page, jobs, 16)


# --- answers -------------------------------------------------------------------------------------


def ceiling(rows: Sequence[int], data: Sequence[dict], groups: Sequence[str]) -> dict:
    result: dict[str, Any] = {"pages": len(rows)}
    for k in ("ceiling", "ceiling, drawn", "ceiling, all candidates", "ceiling by chance",
              "M0+ alone", "M2-5 alone"):  # fmt: skip
        x = [float(data[i][k]) for i in rows]
        c = compare(x, [0.0] * len(x), [groups[i] for i in rows])
        result[k] = [round(v, 4) for v in (c.difference, c.low, c.high)]
    return result


def few_errors(rows: Sequence[int], scores: Sequence) -> dict:
    """If the last one, two, three wrong lines of a page were corrected, nothing else changed."""
    wrong = [scores[i] for i in rows if not scores[i].structure_right]
    ready = [s for s in wrong if s.table_count_right and s.tables_detected == s.tables_true]
    n = len(rows)
    share = 1 - len(wrong) / n
    wide = TOLERANCES.index(0.03)
    near = sum(s.hits[wide] == s.lines_true == s.lines_found for s in ready)
    result: dict[str, Any] = {"right now": round(share, 4), "wrong pages": len(wrong),
                              "wrong, but tables right": len(ready),
                              "with lines right to 3%": round(share + near / n, 4)}  # fmt: skip
    for k in (1, 2, 3, 5):
        more = sum(s.missing + s.additional <= k for s in ready)
        result[f"with {k} corrected"] = round(share + more / n, 4)
    result["of those with up to two"] = dict(
        Counter(
            f"{s.missing} missing, {s.additional} additional"
            for s in ready
            if s.missing + s.additional <= 2
        )
    )
    return result


def unusual(rows: Sequence[int], data: Sequence[dict], w: Any) -> dict:  # noqa: ANN401
    """Lines where the annotation and nearly all references disagree, by what the ink says."""
    count: Counter[str] = Counter()
    on: dict[str, set[int]] = defaultdict(set)
    used = 0
    for i in rows:
        d = data[i]
        if d["score"] < BELIEVED:
            continue
        used += 1
        votes = np.minimum(1, d["evidence"][:, FEATURES.index("references with a line here")])
        ink = d["evidence"][:, FEATURES.index("ruling, relative")]
        for j in np.flatnonzero(d["inside"]):
            seen = "ruled" if ink[j] >= VISIBLE else "not ruled" if ink[j] < FAINT else "faint"
            if d["label"][j] and votes[j] <= FEW:
                kind = f"annotated, not in references, {seen}"
            elif not d["label"][j] and votes[j] >= MOST:
                kind = f"in references, not annotated, {seen}"
            else:
                continue
            count[kind] += 1
            on[kind].add(i)
    # The same document, the same form: does the annotation change from page to page?
    form, by = forms(), defaultdict(list)
    for i in rows:
        if form[i]:
            by[w.records[i].document_id, form[i]].append(
                tuple(len(t.boundaries) for t in w.truths[i].tables)
            )
    several = [v for v in by.values() if len(v) > 1]
    return {
        "pages": len(rows), "pages with good references": used,
        "lines": dict(sorted(count.items())),
        "pages with such a line": {k: len(v) for k, v in sorted(on.items())},
        "same document and form, several pages": len(several),
        "of these, with more than one line count": sum(len(set(v)) > 1 for v in several),
    }  # fmt: skip


def report(data: Sequence[dict[str, Any]]) -> dict:
    from htr_tables.fusion_report import FIVE, M3, M4C, PLACES, Fusion

    r = Fusion()
    w, groups = world(), r.groups
    result: dict[str, Any] = {}
    form = np.array([f or "" for f in forms()])
    lines = np.array([d["lines"] for d in data])
    usual = {
        f: Counter(lines[form == f].tolist()).most_common(1)[0][0] for f in set(form) if f
    }  # the most common number of lines on pages of a form, in all folds: judging only
    for place in PLACES:
        rows = r.where[place].tolist()
        hits: Counter[str] = Counter()
        for i in rows:
            hits += Counter(data[i]["hits"])
        total = sum(hits.values())
        missed = [m for i in rows for m in data[i]["missed"]]
        own, five, label, within, seen, x = (
            np.concatenate([data[i][k] for i in rows])
            for k in ("own", "five", "label", "inside", "seen", "evidence")
        )
        parts = {"both": own & five, "only M0+": own & ~five, "only M2-5": five & ~own,
                 "neither": ~own & ~five}  # fmt: skip
        entry: dict[str, Any] = {
            "1 true lines found by": {k: [v, round(v / total, 4)] for k, v in sorted(hits.items())},
            "2 candidates": {
                k: {"candidates": int((v & within).sum()),
                    "true": round(float(label[v & within].mean()), 4)}
                for k, v in parts.items()
            },
            "3 true lines in neither answer": {
                "all": len(missed),
                "no candidate within 2%": sum(m is None for m in missed),
                "clear ruling": sum(m is not None and m[0] >= VISIBLE for m in missed),
                "no clear ruling, half the references": sum(
                    m is not None and m[0] < VISIBLE and m[1] >= 0.5 for m in missed
                ),
                "weak on both": sum(
                    m is not None and m[0] < VISIBLE and m[1] < 0.5 for m in missed
                ),
            },
            "4 AUROC, true against false": {
                f: {"all candidates": round(auroc(x[within, k], label[within]), 3),
                    "rulings only": round(auroc(x[within & seen, k], label[within & seen]), 3)}
                for k, f in enumerate(FEATURES)
            },
            "5 ceiling": ceiling(rows, data, groups),
            "6 few errors": {
                n: few_errors(rows, r.scores[k])
                for n, k in (("M2-5", FIVE), ("M3", M3), ("M4c", M4C))
            },
            "7 unusual or inconsistent": unusual(rows, data, w),
        }  # fmt: skip
        known = [i for i in rows if form[i] and (form == form[i]).sum() >= 5]
        same = [i for i in known if lines[i] == usual[form[i]]]
        rest = [i for i in known if lines[i] != usual[form[i]]]
        entry["5 ceiling by annotation"] = {
            k: ceiling(v, data, groups) | {n: r.means(m, v)["structure right"] for n, m in
                                          (("M2-5", FIVE), ("M3", M3), ("M4c", M4C))}
            for k, v in (("usual number of lines for the form", same), ("another number", rest))
            if v
        }  # fmt: skip
        a, b = (r.values(k, lambda s: float(s.structure_right)) > 0 for k in (M4C, FIVE))
        entry["why M4c breaks a right answer of M2-5"] = dict(
            Counter(
                "number of tables" if not s.table_count_right
                else f"{min(s.missing, 3)} missing, {min(s.additional, 3)} additional"
                for s in (r.scores[M4C][i] for i in rows if b[i] and not a[i])
            )
        )  # fmt: skip
        result[place] = entry
    result["setting of M4c"] = {str(k): chosen(RUNS, k) for k in range(5)}
    return result


def main() -> None:
    data = pages()
    _save(RUNS / "oracle.pkl", data)
    text = json.dumps(report(data), indent=1)
    (RUNS / "oracle.json").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
