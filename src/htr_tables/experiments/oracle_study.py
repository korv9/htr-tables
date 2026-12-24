"""Diagnostic of Sprint 1.2: automatic against true table outlines. ORACLE code.

This is the only module that hands annotated outlines of a query page to a method. The automatic
path (`rulings`, `baselines`) must never import it, and a test checks that. Every run made with a
true outline is stored under setting O-box.

Conditions, all with the same query pages, pools and signatures:

automatic            query outline from M0+
true box             query outline from the annotation
true box to choose   reference chosen with the true outline, columns placed in the automatic one
true box to place    reference chosen with the automatic outline, columns placed in the true one
joint search         post-hoc: reference and frame chosen together, see `search`
automatic references query and reference outlines both from M0+
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from htr_tables.baselines import RIDGE
from htr_tables.benchmark import read_manifest, truths
from htr_tables.contracts import (
    Boundary,
    GroundTruth,
    Prediction,
    Setting,
    Table,
    read_predictions,
    to_dict,
)
from htr_tables.dataset import ROOT
from htr_tables.experiments.baseline_study import RUNS
from htr_tables.experiments.common import image_files, in_parallel
from htr_tables.experiments.nearest_reference import (
    Reference,
    align,
    nearest,
    reference,
    search,
    signature,
    transfer,
)
from htr_tables.geometry import iou
from htr_tables.rulings import WIDTH, find_masks, read_grey, shrink, summarise
from htr_tables.splits import FOLDS, PageRecord, check_references, reference_pool

OUTER_REASONS = ("", "empty_outer_column", "runs_past_table", "dark_inside")
CONDITIONS = {
    "automatic": "R",
    "automatic references": "R",
    "true box": "O-box",
    "true box to choose": "O-box",
    "true box to place": "O-box",
}


@dataclass(frozen=True)
class Seen:
    """Signatures and layouts of one page, for automatic and for true outlines."""

    true: tuple[Reference, ...]
    automatic: tuple[np.ndarray, ...]  # signatures of the M0+ tables
    detected: tuple[Reference, ...]  # true columns, seen from the M0+ outline


def _look(job: tuple[Path, GroundTruth, Prediction]) -> Seen:
    path, truth, guess = job
    image = read_grey(path)
    evidence = summarise(find_masks(shrink(image), (image.shape[1], image.shape[0]), RIDGE))
    detected = []
    for table in truth.tables:
        partner = _partner(table, guess.tables)
        outline = guess.tables[partner].outline if partner is not None else None
        detected.append(reference(truth.page_id, evidence, table, outline))
    return Seen(
        tuple(reference(truth.page_id, evidence, t) for t in truth.tables),
        tuple(signature(evidence, t.outline) for t in guess.tables),
        tuple(detected),
    )


def _partner(table: Table, others: Sequence[Table]) -> int | None:
    """The other table with the largest overlap, if it is at least half."""
    shares = [iou(table.outline, o.outline) for o in others]
    best = int(np.argmax(shares)) if shares else None
    return best if best is not None and shares[best] >= 0.5 else None


def _columns(
    condition: str,
    truth: GroundTruth,
    guess: Prediction,
    seen: Seen,
    pools: dict[str, list[Reference]],
    aligned: bool,
) -> tuple[list[Table], list[str]]:
    """Tables of one page under one condition, and the reference pages they came from."""
    kind = "detected" if condition == "automatic references" else "true"
    place_true = condition in ("true box", "true box to place")
    choose_true = condition in ("true box", "true box to choose")
    targets = truth.tables if place_true else guess.tables
    others = guess.tables if place_true else truth.tables
    tables, used = [], []
    for i, target in enumerate(targets):
        own = seen.true[i].signature if place_true else seen.automatic[i]
        chooser = own
        partner = _partner(target, others)
        if choose_true != place_true and partner is not None:
            chooser = seen.true[partner].signature if choose_true else seen.automatic[partner]
        found = nearest(chooser, pools[kind])
        sides = align(own, found) if aligned else (0.0, 1.0)
        tables.append(transfer(found, target.outline, sides, uses_reference=place_true))
        used.append(found.page_id)
    return tables, used


def lines_in_true_box(truth: GroundTruth, lines: Sequence[dict]) -> list[Table]:
    """M0+ lines that lie inside each true outline; the sides are the annotated ones."""
    scale = truth.width / WIDTH
    tables = []
    for table in truth.tables:
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = table.outline
        top, bottom = (y0 + y1) / 2, (y2 + y3) / 2
        margin = 0.015 * (x1 - x0)
        inner = []
        for line in lines:
            if line["reason"] not in OUTER_REASONS:
                continue
            a, b = (
                line["position"] * scale + line["slope"] * (y - truth.height / 2)
                for y in (top, bottom)
            )
            if (x0 + x3) / 2 + margin < (a + b) / 2 < (x1 + x2) / 2 - margin:
                inner.append(Boundary((a, top), (b, bottom)))
        tables.append(Table(table.outline, tuple(inner)))
    return tables


def main() -> None:
    records = [r for r in read_manifest() if r.split == "train"]
    images = image_files()
    pages = truths(ROOT, records)
    guesses = {p.page_id: p for p in read_predictions(RUNS / "M0+-oof.jsonl")[0]}
    texts = (RUNS / "M0+-oof.diagnosis.jsonl").read_text(encoding="utf-8").splitlines()
    lines = {d["page_id"]: d["lines"] for d in map(json.loads, texts)}
    looks = in_parallel(_look, [(images[t.page_id], t, guesses[t.page_id]) for t in pages])
    seen = {t.page_id: s for t, s in zip(pages, looks, strict=True)}
    runs: dict[str, list[Prediction]] = {}

    def add(
        name: str,
        setting: Setting,
        truth: GroundTruth,
        tables: Sequence[Table],
        used: Sequence[str] = (),
    ) -> None:
        runs.setdefault(name, []).append(
            Prediction(
                truth.page_id,
                truth.width,
                truth.height,
                name,
                setting,
                tuple(tables),
                decision="direct" if tables else "failed",
                reason="" if tables else "extraction_failed",
                references=tuple(used),
                uses_reference=setting == "O-box",
            )
        )

    pools: dict[int, list[PageRecord]] = {}
    for fold in range(FOLDS):  # the pool is the same for every page of a held-out fold
        first = next(r for r in records if r.fold == fold)
        pools[fold] = reference_pool(first, records, fold)
    layouts = {
        fold: {
            "true": [x for p in pool for x in seen[p.page_id].true],
            "detected": [x for p in pool for x in seen[p.page_id].detected],
        }
        for fold, pool in pools.items()
    }
    stacks = {k: np.stack([x.signature for x in v["true"]]) for k, v in layouts.items()}
    for r, truth in zip(records, pages, strict=True):
        assert r.fold is not None
        guess = guesses[r.page_id]
        for condition, setting in CONDITIONS.items():
            for aligned in (False, True):
                tables, used = _columns(
                    condition, truth, guess, seen[r.page_id], layouts[r.fold], aligned
                )
                check_references(used, reference_pool(r, records, r.fold))
                name = f"nearest, {condition}{', aligned' if aligned else ''}"
                add(name, "O-box" if setting == "O-box" else "R", truth, tables, used)
        for name, place_true in (
            ("joint search, automatic", False),
            ("joint search, true box", True),
        ):
            outlines = [t.outline for t in (truth.tables if place_true else guess.tables)]
            own = seen[r.page_id]
            queries = [x.signature for x in own.true] if place_true else own.automatic
            tables, used = [], []
            for outline, query in zip(outlines, queries, strict=True):
                row, sides = search(query, stacks[r.fold])
                found = layouts[r.fold]["true"][row]
                tables.append(transfer(found, outline, sides, uses_reference=place_true))
                used.append(found.page_id)
            check_references(used, reference_pool(r, records, r.fold))
            add(name, "O-box" if place_true else "R", truth, tables, used)
        inside = lines_in_true_box(truth, lines[r.page_id])
        add("M0+ lines in true box", "O-box", truth, inside)
    for name, predictions in runs.items():
        text = "\n".join(json.dumps(to_dict(p)) for p in predictions) + "\n"
        (RUNS / f"{name}.jsonl").write_text(text, encoding="utf-8")
        print(name, len(predictions))


if __name__ == "__main__":
    main()
