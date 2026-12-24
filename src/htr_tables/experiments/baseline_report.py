"""Numbers and aggregate figures of Sprint 1.2 from the stored runs. Contains no page images."""

import json
import statistics
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from htr_tables import catalogue
from htr_tables.benchmark import read_manifest, truths
from htr_tables.bootstrap import compare
from htr_tables.contracts import Boundary, GroundTruth, Prediction, read_predictions
from htr_tables.dataset import ROOT
from htr_tables.experiments.baseline_study import RUNS, configurations, load_grid
from htr_tables.experiments.quality import INK, MUTED, style
from htr_tables.metrics import PageScore, evaluate, summarise
from htr_tables.rulings import WIDTH
from htr_tables.splits import PageRecord

OUT = Path("benchmark/results-1.2.json")
FIGURES = Path("docs/figures")
MATERIALS = ("printed", "hand-drawn")
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
ABLATIONS = {
    "raw lines: adaptive threshold instead of two-sided ridges": "image: adaptive threshold",
    "with background flattening": "image: background flattened",
    "without slant": "no slant",
    "without guided second search": "no guided search",
    "without least-squares fit": "no refit",
    "without joining broken rulings": "no joining of broken rulings",
    "without twin suppression": "no twin suppression",
    "without margin rule": "no margin rule",
    "without paper-edge rule": "no paper-edge rule",
    "without closing open columns": "no closing of open columns",
    "without relative support": "no relative support",
    "always two tables if possible": "always two tables if possible",
    "with crossings required (0.2)": "crossings required 0.2",
    "with crossings required (0.5)": "crossings required 0.5",
}


def at_height(line: Boundary, y: float) -> float:
    (x0, y0), (x1, y1) = line.top, line.bottom
    return x0 + (x1 - x0) * (y - y0) / (y1 - y0)


def failures(truth: GroundTruth, guess: Prediction, lines: Sequence[dict]) -> set[str]:
    """Categories inferred from geometry. They say what is wrong, not why."""
    if not guess.tables:
        return {"failed localisation"}
    found = set()
    if len(guess.tables) > len(truth.tables):
        found.add("tables split wrongly")
    if len(guess.tables) < len(truth.tables):
        found.add("tables merged wrongly")
    if not truth.tables:
        return found
    y = truth.height / 2
    true = [
        (at_height(b, y), t, i, len(t.boundaries))
        for t in truth.tables
        for i, b in enumerate(t.boundaries)
    ]
    span = np.median([t.boundaries[-1].top[0] - t.boundaries[0].top[0] for t in truth.tables])
    near = 0.02 * float(span)
    guessed = sorted(at_height(b, y) for t in guess.tables for b in t.boundaries)
    left, right = true[0][0], true[-1][0]
    if guessed[0] < left - near or guessed[-1] > right + near:
        found.add("extra outer border")
    if guessed[0] > left + near or guessed[-1] < right - near:
        found.add("missing outer border")
    if (
        min(t.outline[0][1] for t in guess.tables)
        < min(t.outline[0][1] for t in truth.tables) - 0.03 * truth.height
    ):
        found.add("header inside table")
    free = list(guessed)
    for x, _, i, n in true:
        hits = [g for g in free if abs(g - x) <= near]
        if hits:
            free.remove(min(hits, key=lambda g: abs(g - x)))
        elif 0 < i < n - 1:
            found.add("missing internal column")
            scale = truth.width / WIDTH
            weak = [
                line
                for line in lines
                if line["reason"] == "weak_support" and abs(line["position"] * scale - x) <= near
            ]
            if weak:
                found.add("fragmented or faint ruling")
    for g in free:
        if left - near <= g <= right + near:
            close = min(abs(g - x) for x, *_ in true) <= 2.5 * near
            found.add("duplicate column line" if close else "stray line inside table")
    slopes = [
        (b.bottom[0] - b.top[0]) / (b.bottom[1] - b.top[1])
        for t in truth.tables
        for b in t.boundaries
    ]
    if abs(float(np.median(slopes))) > 0.02 or max(slopes) - min(slopes) > 0.05:
        found.add("severe skew or curvature")
    return found


def signals(guess: Prediction, diagnosis: dict) -> dict[str, float]:
    """Candidate features for later sprints, all from the image."""
    lines = diagnosis["lines"]
    kept = [line for line in lines if line["accepted"]]
    support = [line["support"] for line in kept] or [0.0]
    return {
        "accepted lines": len(kept),
        "share of candidates accepted": len(kept) / max(1, len(lines)),
        "mean support of accepted": float(np.mean(support)),
        "lowest support of accepted": min(support),
        "near misses (support above 0.3, rejected)": sum(
            line["support"] > 0.3 and not line["accepted"] for line in lines
        ),
        "agreement of the two halves": diagnosis["agreement"]
        if diagnosis["agreement"] is not None
        else 0.0,
        "spread of slant": float(np.std([line["slope"] for line in kept])) if kept else 0.0,
        "mean contacts": float(np.mean([line["contacts"] for line in kept])) if kept else 0.0,
        "tables found": len(guess.tables),
        "table width / page width": (
            (guess.tables[-1].outline[1][0] - guess.tables[0].outline[0][0]) / guess.width
            if guess.tables
            else 0.0
        ),
    }


def _ranks(values: np.ndarray) -> np.ndarray:
    """Ranks with ties averaged."""
    _, where, count = np.unique(values, return_inverse=True, return_counts=True)
    last = np.cumsum(count)
    return (last - (count - 1) / 2)[where]


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return 0.0
    return float(np.corrcoef(_ranks(a), _ranks(b))[0, 1])


def auroc(signal: np.ndarray, bad: np.ndarray) -> float:
    ranks = _ranks(signal)
    n, m = int(bad.sum()), int((~bad).sum())
    return float((ranks[bad].sum() - n * (n + 1) / 2) / (n * m)) if n and m else float("nan")


def rounded(value: Any) -> Any:  # noqa: ANN401
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    return round(value, 4) if isinstance(value, float) else value


class Report:
    def __init__(self, records: Sequence[PageRecord], pages: Sequence[GroundTruth]) -> None:
        self.records, self.pages = records, pages
        self.scores: dict[str, Sequence[PageScore]] = {}
        self.outer: dict[str, Prediction] = {}  # M0+ predictions by page

    def load(self, name: str, folder: Path = RUNS) -> list[Prediction]:
        predictions, invalid = read_predictions(folder / f"{name}.jsonl")
        self.scores[name] = evaluate(self.pages, predictions, invalid).scores
        return predictions

    def rows(self, material: str, keep: Callable[[PageRecord], bool] = lambda r: True) -> list[int]:
        return [i for i, r in enumerate(self.records) if r.material == material and keep(r)]

    def table(self, name: str, keep: Callable[[PageRecord], bool] = lambda r: True) -> dict:
        s = self.scores[name]
        return {m: rounded(summarise([s[i] for i in self.rows(m, keep)])) for m in MATERIALS}

    def difference(
        self,
        ours: str | Sequence[PageScore],
        theirs: str | Sequence[PageScore],
        value: Callable[[PageScore], float],
        rows: Sequence[int],
    ) -> dict:
        a, b = (self.scores[x] if isinstance(x, str) else x for x in (ours, theirs))
        c = compare(
            [value(a[i]) for i in rows],
            [value(b[i]) for i in rows],
            [self.records[i].group_id for i in rows],
        )
        return rounded(
            {
                "difference": c.difference,
                "low": c.low,
                "high": c.high,
                "pages": c.pages,
                "groups": c.groups,
                "effective groups": c.effective_groups,
                "verdict": c.verdict,
            }
        )


VALUES: dict[str, Callable[[PageScore], float]] = {
    "boundary F1 @2%": lambda s: s.f1(),
    "structure right": lambda s: float(s.structure_right),
    "column counts right": lambda s: float(s.columns_right),
    "table IoU": lambda s: float(np.mean(s.overlaps)) if s.overlaps else 0.0,
}


def development(records: Sequence[PageRecord]) -> dict:
    dev = [r for r in records if r.split == "dev"]
    report = Report(dev, truths(ROOT, dev))
    for name in ("M0-dev", "M0+-dev"):
        report.load(name)
    return {
        "methods": {n: report.table(n) for n in ("M0-dev", "M0+-dev")},
        "M0+ minus M0": {
            m: {
                v: report.difference("M0+-dev", "M0-dev", f, report.rows(m))
                for v, f in VALUES.items()
            }
            for m in MATERIALS
        },
    }


def build() -> tuple[dict, Report]:
    records = read_manifest()
    train = [r for r in records if r.split == "train"]
    report = Report(train, truths(ROOT, train))
    report.load("M0-oof")
    guesses = report.load("M0+-oof")
    texts = (RUNS / "M0+-oof.diagnosis.jsonl").read_text(encoding="utf-8").splitlines()
    seen = {d["page_id"]: d for d in map(json.loads, texts)}
    guess_of = report.outer = {p.page_id: p for p in guesses}
    both = ("M0-oof", "M0+-oof")
    result: dict[str, Any] = {
        "selection": json.loads((RUNS / "selection.json").read_text(encoding="utf-8")),
        "out of fold": {n: report.table(n) for n in both},
        "folds seen while designing (0-2)": {
            n: report.table(n, lambda r: r.fold in (0, 1, 2)) for n in both
        },
        "folds 3-4": {n: report.table(n, lambda r: r.fold in (3, 4)) for n in both},
        "M0+ minus M0": {
            m: {
                v: report.difference(both[1], both[0], f, report.rows(m)) for v, f in VALUES.items()
            }
            for m in MATERIALS
        },
    }

    # Failure categories
    categories: dict[str, dict[str, float]] = {}
    tags = []
    for truth in report.pages:
        lines = seen[truth.page_id]["lines"]
        tags.append(failures(truth, guess_of[truth.page_id], lines))
    names = sorted({t for tag in tags for t in tag})
    f1_plus = np.array([s.f1() for s in report.scores["M0+-oof"]])
    for name in names:
        has = np.array([name in t for t in tags])
        categories[name] = {}
        for m in MATERIALS:
            rows = report.rows(m)
            categories[name][m] = float(has[rows].mean())
            categories[name][f"{m}, mean F1 with it"] = (
                float(f1_plus[rows][has[rows]].mean()) if has[rows].any() else float("nan")
            )
    result["failure categories, share of pages"] = rounded(categories)

    # Signals against page quality
    table = [signals(guess_of[t.page_id], seen[t.page_id]) for t in report.pages]
    bad = f1_plus < 0.8
    result["signals"] = {}
    for name in table[0]:
        values = np.array([float(row[name]) for row in table])
        result["signals"][name] = {
            m: rounded(
                {
                    "spearman with F1": spearman(values[report.rows(m)], f1_plus[report.rows(m)]),
                    "AUROC for F1 below 0.8": auroc(values[report.rows(m)], bad[report.rows(m)]),
                }
            )
            for m in MATERIALS
        }

    # Ablations: every row is a stored configuration, scored on all training pages
    grid, names_plus = load_grid(RUNS)["M0+"], list(configurations("M0+"))
    design = grid[names_plus.index("design")]
    result["design on all training pages"] = {
        m: rounded(summarise([design[i] for i in report.rows(m)])) for m in MATERIALS
    }
    result["ablations, difference from the design"] = {
        label: {
            m: {
                v: report.difference(grid[names_plus.index(name)], design, f, report.rows(m))
                for v, f in VALUES.items()
            }
            for m in MATERIALS
        }
        for label, name in ABLATIONS.items()
    }

    # Automatic against true outlines
    stored = [
        *sorted(p.stem for p in RUNS.glob("nearest*.jsonl")),
        *sorted(p.stem for p in RUNS.glob("joint*.jsonl")),
        "M0+ lines in true box",
    ]
    for name in stored:
        report.load(name)
    result["outline study"] = {n: report.table(n) for n in stored}
    pairs = {
        "nearest: true box minus automatic": ("nearest, true box", "nearest, automatic"),
        "nearest, aligned: true box minus automatic": (
            "nearest, true box, aligned",
            "nearest, automatic, aligned",
        ),
        "aligned: choosing in the true box": (
            "nearest, true box to choose, aligned",
            "nearest, automatic, aligned",
        ),
        "aligned: placing in the true box": (
            "nearest, true box to place, aligned",
            "nearest, automatic, aligned",
        ),
        "aligned: automatic outlines of references": (
            "nearest, automatic references, aligned",
            "nearest, automatic, aligned",
        ),
        "joint search: true box minus automatic": (
            "joint search, true box",
            "joint search, automatic",
        ),
        "joint search minus M0+, both automatic": ("joint search, automatic", "M0+-oof"),
        "alignment, automatic": ("nearest, automatic, aligned", "nearest, automatic"),
        "M0+: true box minus automatic": ("M0+ lines in true box", "M0+-oof"),
        "nearest, aligned, automatic minus M0+": ("nearest, automatic, aligned", "M0+-oof"),
    }
    result["outline differences"] = {
        label: {
            m: report.difference(a, b, VALUES["boundary F1 @2%"], report.rows(m)) for m in MATERIALS
        }
        for label, (a, b) in pairs.items()
    }
    loss: dict[str, dict[str, Any]] = {}
    for label in (
        "nearest: true box minus automatic",
        "nearest, aligned: true box minus automatic",
        "joint search: true box minus automatic",
    ):
        a, b = (np.array([s.f1() for s in report.scores[x]]) for x in pairs[label])
        right = np.array([s.table_count_right for s in report.scores["M0+-oof"]])
        loss[label] = {}
        for m in MATERIALS:
            places = np.array(report.rows(m))
            d = (a - b)[places]
            loss[label][m] = {
                "quantiles 5, 25, 50, 75, 95": [
                    round(float(q), 3) for q in np.percentile(d, [5, 25, 50, 75, 95])
                ],
                "share losing 0.3 or more": round(float((d >= 0.3).mean()), 3),
                "share within 0.05": round(float((np.abs(d) <= 0.05).mean()), 3),
                "mean, table count right": round(float(d[right[places]].mean()), 3),
                "mean, table count wrong": round(float(d[~right[places]].mean()), 3),
                "table count right": report.difference(
                    pairs[label][0],
                    pairs[label][1],
                    VALUES["boundary F1 @2%"],
                    [int(i) for i in places if right[i]],
                ),
            }
    result["outline loss"] = loss
    result["joint search minus M0+, structure right, post-hoc"] = {
        m: report.difference(
            "joint search, automatic", "M0+-oof", VALUES["structure right"], report.rows(m)
        )
        for m in MATERIALS
    }
    for name in ("timing", "resolution"):
        if (RUNS / f"{name}.json").exists():
            result[name] = json.loads((RUNS / f"{name}.json").read_text(encoding="utf-8"))
    result["table count by printed form"] = count_by_form(report, guess_of)
    if (RUNS / "M0+-dev.jsonl").exists():
        result["development split"] = development(records)
    return result, report


def count_by_form(report: Report, guess_of: dict[str, Prediction]) -> dict[str, Any]:
    """Is the number of tables a property of the form? Forms are used for this analysis only."""
    form_of = catalogue.forms(catalogue.fetch(ROOT))
    forms: dict[str, list[tuple[int, bool]]] = {}
    for r, truth in zip(report.records, report.pages, strict=True):
        form = form_of.get(r.page_id) or form_of.get(r.document_id)
        if r.material == "printed" and form:
            n = len(truth.tables)
            forms.setdefault(str(form), []).append((n, len(guess_of[r.page_id].tables) != n))
    usual = {f: statistics.mode(n for n, _ in pages) for f, pages in forms.items()}
    wrong = {f: sum(bad for _, bad in pages) for f, pages in forms.items()}
    return {
        "pages": sum(map(len, forms.values())),
        "forms": len(forms),
        "pages with another count than usual for the form": sum(
            n != usual[f] for f, pages in forms.items() for n, _ in pages
        ),
        "M0+ wrong": sum(wrong.values()),
        "M0+ wrong on forms with one table": sum(wrong[f] for f in forms if usual[f] == 1),
        "pages of forms with one table": sum(len(forms[f]) for f in forms if usual[f] == 1),
    }


def figures(result: dict, report: Report, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    names = {"M0-oof": ("M0", ORANGE), "M0+-oof": ("M0+", BLUE)}

    figure, axes = plt.subplots(1, 3, figsize=(10, 3.2), layout="constrained")
    kinds = ("boundary F1 @2%", "table count right", "column counts right")
    for axis, kind in zip(axes, kinds, strict=True):
        for i, (run, (label, colour)) in enumerate(names.items()):
            values = [result["out of fold"][run][m][kind] for m in MATERIALS]
            places = np.arange(2) + (i - 0.5) * 0.36
            axis.bar(places, values, 0.34, color=colour, label=label)
            for x, v in zip(places, values, strict=True):
                axis.text(x, v + 0.015, f"{v:.2f}", ha="center", color=INK, fontsize=9)
        axis.set_xticks(range(2), MATERIALS)
        axis.set_ylim(0, 1)
        style(axis, kind[0].upper() + kind[1:], "")
    axes[0].legend(frameon=False, loc="upper right", ncols=2)
    figure.savefig(out / "baseline_comparison.png", dpi=130)
    plt.close(figure)

    figure, axes = plt.subplots(1, 2, figsize=(10, 3.4), layout="constrained", sharey=True)
    plus = report.scores["M0+-oof"]
    for axis, m in zip(axes, MATERIALS, strict=True):
        rows = report.rows(m)
        f = np.array([plus[i].f1() for i in rows])
        edges = np.linspace(0, 1, 11)
        right = np.array([plus[i].structure_right for i in rows])
        axis.hist(
            [f[~right], f[right]],
            bins=edges.tolist(),
            stacked=True,
            color=[BLUE, AQUA],
            edgecolor="white",
            lw=1,
            label=["structure wrong", "structure right"],
        )
        style(axis, f"M0+, {m}, {len(rows)} pages", "Boundary F1 at 2%")
    axes[0].set_ylabel("Pages", color=MUTED)
    axes[0].legend(frameon=False, loc="upper left")
    figure.savefig(out / "baseline_f1_structure.png", dpi=130)
    plt.close(figure)

    figure, axes = plt.subplots(1, 2, figsize=(10, 3.4), layout="constrained", sharey=True)
    for axis, m in zip(axes, MATERIALS, strict=True):
        rows = report.rows(m)
        for i, kind in enumerate(("missing", "additional")):
            counts = np.minimum([getattr(plus[j], kind) for j in rows], 10)
            share = np.bincount(counts, minlength=11) / len(rows)
            axis.bar(
                np.arange(11) + (i - 0.5) * 0.4,
                100 * share,
                0.38,
                color=(ORANGE, BLUE)[i],
                label=f"{kind} boundaries",
            )
        axis.set_xticks(range(11), [*map(str, range(10)), "10+"])
        style(axis, f"M0+, {m}", "Boundaries per page")
    axes[0].set_ylabel("Share of pages, %", color=MUTED)
    axes[1].legend(frameon=False)
    figure.savefig(out / "baseline_extra_missing.png", dpi=130)
    plt.close(figure)

    figure, axes = plt.subplots(1, 2, figsize=(10, 3.4), layout="constrained", sharey=True)
    for axis, side in zip(axes, (0, 1), strict=True):
        for m, colour in zip(MATERIALS, (BLUE, ORANGE), strict=True):
            moves = _side_errors(report, m, side)
            axis.hist(
                np.clip(moves, -10, 10),
                bins=np.linspace(-10, 10, 41),
                histtype="step",
                color=colour,
                lw=2,
                density=True,
                label=m,
            )
        axis.axvline(0, color="#cccccc", lw=1)
        style(
            axis,
            ("Left", "Right")[side] + " side of the page's tables, M0+",
            "Too narrow  ←  % of image width  →  too wide",
        )
    axes[0].set_ylabel("Density", color=MUTED)
    axes[0].legend(frameon=False)
    figure.savefig(out / "localisation_error.png", dpi=130)
    plt.close(figure)

    figure, axes = plt.subplots(1, 2, figsize=(10, 3.4), layout="constrained", sharey=True)
    a = np.array([s.f1() for s in report.scores["nearest, true box, aligned"]])
    b = np.array([s.f1() for s in report.scores["nearest, automatic, aligned"]])
    for axis, m in zip(axes, MATERIALS, strict=True):
        d = (a - b)[report.rows(m)]
        axis.hist(d, bins=np.linspace(-1, 1, 41), color=BLUE, edgecolor="white", lw=1)
        axis.axvline(d.mean(), color=INK, lw=1)
        axis.annotate(
            f"mean {d.mean():+.2f}",
            (d.mean(), 0.93),
            xycoords=("data", "axes fraction"),
            xytext=(5, 0),
            textcoords="offset points",
            color=INK,
        )
        style(
            axis,
            f"Copied nearest layout, {m}",
            "Boundary F1, true outline minus automatic (oracle)",
        )
    axes[0].set_ylabel("Pages", color=MUTED)
    figure.savefig(out / "outline_loss.png", dpi=130)
    plt.close(figure)

    limits = [0, 0.5, 1, 2, 4, 8, 100]
    figure, axis = plt.subplots(figsize=(8, 3.4), layout="constrained")
    worst = np.maximum(*(np.abs(_side_errors(report, "printed", s)) for s in (0, 1)))
    group = np.clip(np.digitize(worst, limits) - 1, 0, 5)
    curves = (
        ("M0+-oof", "M0+ lines", BLUE),
        ("nearest, automatic, aligned", "nearest layout", ORANGE),
        ("joint search, automatic", "nearest layout, joint search (post-hoc)", AQUA),
    )
    for run, label, colour in curves:
        f = np.array([report.scores[run][i].f1() for i in _with_tables(report, "printed")])
        axis.plot(
            range(6),
            [f[group == g].mean() for g in range(6)],
            color=colour,
            lw=2,
            marker="o",
            ms=8,
            mec="white",
            label=label,
        )
    counts = np.bincount(group, minlength=6)
    names_ = ["< 0.5", "0.5–1", "1–2", "2–4", "4–8", "> 8"]
    axis.set_xticks(range(6), [f"{n}\n{c} pages" for n, c in zip(names_, counts, strict=True)])
    axis.set_ylim(0, 1)
    axis.set_ylabel("Mean boundary F1", color=MUTED)
    axis.legend(frameon=False, loc="lower left")
    style(
        axis,
        "Printed pages: worse outer sides, worse columns",
        "Larger error of the two outer sides, % of image width",
    )
    figure.savefig(out / "outline_error_and_f1.png", dpi=130)
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(7, 3.2), layout="constrained")
    for run, (label, colour) in names.items():
        times = [1000 * (s.seconds or 0) for s in report.scores[run]]
        axis.hist(
            np.clip(times, 0, 400),
            bins=np.linspace(0, 400, 41).tolist(),
            histtype="step",
            lw=2,
            color=colour,
            label=label,
        )
    axis.set_ylabel("Pages", color=MUTED)
    axis.legend(frameon=False)
    style(
        axis, "Time per page, three processes at once", "Milliseconds, reading the image included"
    )
    figure.savefig(out / "baseline_time.png", dpi=130)
    plt.close(figure)


def _with_tables(report: Report, material: str) -> list[int]:
    """Pages where both the annotation and M0+ have a table."""
    plus = report.scores["M0+-oof"]
    return [i for i in report.rows(material) if plus[i].tables_true and plus[i].tables_found]


def _closed_at_paper(report: Report) -> dict[str, float]:
    """Of the outer sides more than 1% too wide: share that M0+ put at the paper edge itself."""
    texts = (RUNS / "M0+-oof.diagnosis.jsonl").read_text(encoding="utf-8").splitlines()
    lines = {d["page_id"]: d["lines"] for d in map(json.loads, texts)}
    result = {}
    for m in MATERIALS:
        closed = wide = 0
        for side in (0, 1):
            errors = _side_errors(report, m, side)
            for i, error in zip(_with_tables(report, m), errors, strict=True):
                if error <= 1:
                    continue
                truth = report.pages[i]
                outer = report.outer[truth.page_id].tables[-side].external[side]
                x = at_height(outer, truth.height / 2) * WIDTH / truth.width
                seen = [abs(v["position"] - x) for v in lines[truth.page_id] if v["accepted"]]
                wide += 1
                closed += min(seen, default=99.0) > 3
        result[m] = round(closed / wide, 3)
    return result


def _side_errors(report: Report, material: str, side: int) -> list[float]:
    """Signed error of the outermost side in % of the image width; positive is too wide."""
    moves = []
    for i in _with_tables(report, material):
        truth = report.pages[i]
        guess = report.outer[truth.page_id]
        t, g = ((x.tables[-side].external[side]) for x in (truth, guess))
        y = truth.height / 2
        moves.append(100 * (at_height(g, y) - at_height(t, y)) * (1 if side else -1) / truth.width)
    return moves


def main() -> None:
    result, report = build()
    sides = {}
    for m in MATERIALS:
        for side, name in ((0, "left"), (1, "right")):
            e = np.array(_side_errors(report, m, side))
            sides[f"{m}, {name}"] = rounded(
                {
                    "median, % of image width": float(np.median(e)),
                    "within 1%": float((np.abs(e) <= 1).mean()),
                    "too wide": float((e > 1).mean()),
                    "too narrow": float((e < -1).mean()),
                }
            )
    result["outer sides of M0+"] = sides
    result["too wide sides that M0+ put at the paper edge"] = _closed_at_paper(report)
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    figures(result, report, FIGURES)
    print(f"wrote {OUT.as_posix()}")


if __name__ == "__main__":
    main()
