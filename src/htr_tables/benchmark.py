"""Build the benchmark manifest, and measure how the metric and the statistics behave.

    python -m htr_tables.benchmark build    # writes benchmark/v1/pages.csv and audit.json
    python -m htr_tables.benchmark check    # the same, compared with the files instead
    python -m htr_tables.benchmark study    # writes benchmark/v1/study.json
    python -m htr_tables.benchmark freeze   # writes benchmark/v1/freeze.json, once

The study scores altered copies of TRAINING annotations. These are properties of the metric, not
results of a method. Test pages contribute names only.
"""

import argparse
import collections
import csv
import datetime
import hashlib
import io
import json
import statistics
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from itertools import repeat
from pathlib import Path
from typing import Any

import numpy as np

try:
    from PIL import Image
except ModuleNotFoundError as exc:
    if exc.name != "PIL":
        raise
    raise ModuleNotFoundError("Install htr-tables[research] to use benchmark") from exc

from htr_tables import bootstrap, catalogue, metrics
from htr_tables.contracts import Boundary, GroundTruth, Prediction, Table
from htr_tables.dataset import KNOWN_EMPTY, KNOWN_MISSING, ROOT, SPLITS, annotation_files
from htr_tables.geometry import from_quad
from htr_tables.metrics import TOLERANCES, positions, score_page, summarise
from htr_tables.page2013 import read_page
from htr_tables.splits import (
    FOLDS,
    SAME_PLACE,
    SEED,
    PageRecord,
    assign_folds,
    cohorts,
    document_of,
    reference_pool,
    source_groups,
)
from htr_tables.truth import ground_truth

OUT = Path("benchmark/v1")
OFFICIAL = ("train", "dev", "test")
WORKERS = 3
FROZEN = ("docs/experiments/protocol-v1.md", "docs/evaluation.md", "benchmark/v1/pages.csv")
FROZEN_CODE = ("contracts", "geometry", "truth", "metrics", "bootstrap", "splits")


def page_records(root: Path) -> tuple[list[PageRecord], list[tuple[str, str]]]:
    twins = catalogue.rephotographed(catalogue.fetch(root))
    found = [
        (stem, split, "printed" if "printed" in str(path.parent) else "hand-drawn")
        for split in OFFICIAL
        for stem, path in annotation_files(root, split).items()
        if stem not in KNOWN_MISSING | KNOWN_EMPTY
    ]
    groups = source_groups([document_of(stem) for stem, _, _ in found], twins)
    group_of = {d.document_id: g.group_id for g in groups for d in g.documents}
    training = {
        stem: (group_of[document_of(stem).document_id], material)
        for stem, split, material in found
        if split == "train"
    }
    fold_of = assign_folds(training)
    records = []
    for stem, split, material in found:
        document = document_of(stem).document_id
        group = group_of[document]
        fold = fold_of[group] if split == "train" else None
        records.append(PageRecord(stem, split, material, document, group, fold))
    return records, twins


def manifest(records: Sequence[PageRecord], members: dict[str, list[str]]) -> str:
    """CSV text: one line per page, with the test cohorts it belongs to."""
    sets = {name: set(pages) for name, pages in members.items() if name != "all"}
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["page_id", "split", "material", "document_id", "group_id", "fold", "cohorts"])
    for r in records:
        own = " ".join(name for name, pages in sets.items() if r.page_id in pages)
        fold = "" if r.fold is None else r.fold
        writer.writerow([r.page_id, r.split, r.material, r.document_id, r.group_id, fold, own])
    return out.getvalue()


def read_manifest(path: Path = OUT / "pages.csv") -> list[PageRecord]:
    with path.open(encoding="utf-8", newline="") as handle:
        return [
            PageRecord(
                r["page_id"],
                r["split"],
                r["material"],
                r["document_id"],
                r["group_id"],
                int(r["fold"]) if r["fold"] else None,
            )
            for r in csv.DictReader(handle)
        ]


def spread(records: Sequence[PageRecord]) -> dict[str, Any]:
    sizes = collections.Counter(r.group_id for r in records)
    pages = len(records)
    return {
        "pages": pages,
        "printed": sum(r.material == "printed" for r in records),
        "hand-drawn": sum(r.material == "hand-drawn" for r in records),
        "volumes": len({r.document_id for r in records}),
        "parishes": len({document_of(r.page_id).parish for r in records}),
        "groups": len(sizes),
        "effective groups": round(pages**2 / sum(n * n for n in sizes.values()), 1),
        "largest group": max(sizes.values()),
    }


def audit(
    records: list[PageRecord],
    twins: list[tuple[str, str]],
    members: dict[str, list[str]],
    form_of: dict[str, str],
) -> dict[str, Any]:
    by_id = {r.page_id: r for r in records}
    train = [r for r in records if r.split == "train"]
    result: dict[str, Any] = {
        "rephotographed pairs in the catalogue": len(twins),
        "of these across two parishes": sum(
            a.split("_muuttaneet_")[0] != b.split("_muuttaneet_")[0] for a, b in twins
        ),
        "all official pages": spread(records),
        "splits": {s: spread([r for r in records if r.split == s]) for s in OFFICIAL},
        "folds": {},
        "cohorts": {name: spread([by_id[p] for p in pages]) for name, pages in members.items()},
    }
    for name in ("all", "no_training_volume", "no_training_or_dev_volume"):
        for material in ("printed", "hand-drawn"):
            part = [by_id[p] for p in members[name] if by_id[p].material == material]
            result["cohorts"][f"{name}, {material}"] = spread(part)

    def form(record: PageRecord) -> str | None:
        return form_of.get(record.document_id) if record.material == "printed" else None

    for fold in range(FOLDS):
        queries = [r for r in train if r.fold == fold]
        pool = [r for r in train if r.fold != fold]
        if {q.group_id for q in queries} & {p.group_id for p in pool}:
            raise ValueError("a source group is on both sides of a fold")
        known = collections.Counter(form(p) for p in pool)
        named = [f for q in queries if (f := form(q))]
        result["folds"][str(fold)] = spread(queries) | {
            "reference pages": len(pool),
            "printed reference pages": sum(p.material == "printed" for p in pool),
            "queries with one catalogued form": len(named),
            "of these, form absent from the pool": sum(not known[f] for f in named),
            "of these, 1 to 4 reference pages": sum(1 <= known[f] <= 4 for f in named),
        }
    counts = collections.Counter(f for r in train if (f := form(r)))
    result["forms in training"] = {
        "pages with one catalogued form": sum(counts.values()),
        "forms": len(counts),
        "forms with one page": sum(n == 1 for n in counts.values()),
        "forms with fewer than 5 pages": sum(n < 5 for n in counts.values()),
        "forms found in one source group only": sum(
            len({r.group_id for r in train if form(r) == f}) == 1 for f in counts
        ),
    }
    pools = [len(reference_pool(r, train)) for r in records if r.split == "test"]
    result["reference pages per test query"] = [min(pools), max(pools)]
    return result


def truths(root: Path, records: Sequence[PageRecord]) -> list[GroundTruth]:
    """Ground truth of training or development pages. Refuses test pages."""
    if any(r.split == "test" for r in records):
        raise ValueError("the test split is sealed")
    images = {p.stem: p for p in (root / "images").rglob("*.jpg")}
    files = {s: annotation_files(root, s) for s in SPLITS if s != "test"}
    result = []
    for r in records:
        with Image.open(images[r.page_id]) as image:  # reads the header only
            size = image.size
        result.append(ground_truth(r.page_id, read_page(files[r.split][r.page_id]), size))
    return result


def digest(pages: Sequence[GroundTruth]) -> str:
    """Hash of tables and boundaries, rounded to 0.01 pixel so that platforms agree."""
    lines = [
        [t.page_id, t.width, t.height]
        + [
            [[round(v, 2) + 0.0 for v in (*b.top, *b.bottom)] for b in table.boundaries]
            for table in t.tables
        ]
        for t in pages
    ]
    return hashlib.sha256(json.dumps(lines).encode()).hexdigest()


# --- Study: what do the metric and the interval do with known inputs? -------------------------


def _between(table: Table, share: float) -> Boundary:
    a, b, c, d = table.outline
    return Boundary(
        (a[0] + share * (b[0] - a[0]), a[1] + share * (b[1] - a[1])),
        (d[0] + share * (c[0] - d[0]), d[1] + share * (c[1] - d[1])),
    )


def _upright(table: Table) -> Table:
    """Every boundary vertical through its middle."""

    def turn(line: Boundary) -> Boundary:
        x = (line.top[0] + line.bottom[0]) / 2
        return Boundary((x, line.top[1]), (x, line.bottom[1]))

    left, right = map(turn, table.external)
    outline = (left.top, right.top, right.bottom, left.bottom)
    return Table(outline, tuple(map(turn, table.internal)))


def _score(
    pages: Sequence[GroundTruth], change: Callable[[Table, np.random.Generator], Table]
) -> dict[str, float]:
    rng = np.random.default_rng(0)
    scores = []
    for t in pages:
        tables = tuple(change(table, rng) for table in t.tables)
        scores.append(score_page(t, Prediction(t.page_id, t.width, t.height, "probe", "R", tables)))
    kept: tuple[str, ...] = ("boundary F1 @1%", "boundary F1 @2%", "boundary F1 @3%")
    kept += ("column counts right", "structure right")
    return {k: round(v, 3) for k, v in summarise(scores).items() if k in kept}


def probes() -> dict[str, Callable[[Table, np.random.Generator], Table]]:
    """Known changes to true tables. The outline is always the true one."""

    def extra(number: int) -> Callable[[Table, np.random.Generator], Table]:
        return lambda t, rng: Table(
            t.outline, t.internal + tuple(_between(t, s) for s in rng.random(number))
        )

    def grid(number: int) -> Callable[[Table, np.random.Generator], Table]:
        return lambda t, _: Table(
            t.outline, tuple(_between(t, i / number) for i in range(1, number))
        )

    def jitter(share: float) -> Callable[[Table, np.random.Generator], Table]:
        def change(t: Table, rng: np.random.Generator) -> Table:
            width = t.outline[1][0] - t.outline[0][0]
            moves = rng.normal(0, share * width, len(t.internal))
            lines = (
                Boundary((b.top[0] + m, b.top[1]), (b.bottom[0] + m, b.bottom[1]))
                for b, m in zip(t.internal, moves.tolist(), strict=True)
            )
            return Table(t.outline, tuple(lines))

        return change

    return {
        "truth": lambda t, _: t,
        "truth, every line upright": lambda t, _: _upright(t),
        "truth + 1 random line per table": extra(1),
        "truth + 2 random lines per table": extra(2),
        "truth + 5 random lines per table": extra(5),
        "truth + 10 random lines per table": extra(10),
        "truth + 40 random lines per table": extra(40),
        "outline only": lambda t, _: Table(t.outline),
        "even columns, right number": lambda t, _: grid(len(t.columns))(t, _),
        "even grid of 25 columns": grid(25),
        "even grid of 50 columns": grid(50),
        "even grid of 100 columns": grid(100),
        "inner lines moved, sd 0.5% of width": jitter(0.005),
        "inner lines moved, sd 1% of width": jitter(0.01),
        "inner lines moved, sd 2% of width": jitter(0.02),
    }


def _probe(name: str, pages: Sequence[GroundTruth]) -> dict[str, float]:
    return _score(pages, probes()[name])


def metric_study(pages: Sequence[GroundTruth]) -> dict[str, Any]:
    slants, widths = [], []
    for table in (t for p in pages for t in p.tables):
        left, right = table.external
        width = (right.top[0] + right.bottom[0] - left.top[0] - left.bottom[0]) / 2
        slants += [abs(b.top[0] - b.bottom[0]) / width for b in table.boundaries]
        frame = from_quad(table.outline, uses_reference=True)
        middle = [sum(p) / 2 for p in positions(table.boundaries, frame)]
        widths += np.diff(middle).tolist()
    names = list(probes())
    light = [replace(p, tables=tuple(replace(t, cells=()) for t in p.tables)) for p in pages]
    with ProcessPoolExecutor(WORKERS) as pool:
        scores = dict(zip(names, pool.map(_probe, names, repeat(light)), strict=True))
    return {
        "pages": len(pages),
        "pages without a data table": sum(not p.tables for p in pages),
        "tables": sum(len(p.tables) for p in pages),
        "boundaries": sum(len(t.boundaries) for p in pages for t in p.tables),
        "share slanting more than": {f"{t:.0%}": _share(slants, t) for t in TOLERANCES},
        "share of columns narrower than": {
            f"{k * t:.0%}": round(1 - _share(widths, k * t), 3) for k in (1, 2) for t in TOLERANCES
        },
        "median column width": round(statistics.median(widths), 3),
        "probes": scores,
    }


def _share(values: Sequence[float], limit: float) -> float:
    return round(sum(v > limit for v in values) / len(values), 3)


def interval_study(
    cohort: Sequence[str], *, sd: float = 0.16, runs: int = 2000, draws: int = 2000
) -> dict[str, Any]:
    """Simulated coverage and power of the 95% interval for this set of page groups.

    `sd` is the spread of page differences in the planning probe. `rho` is the share of it that
    pages of one group have in common, which is unknown. "skewed" means that nine pages of ten
    hardly change and one changes a lot.
    """
    names, index = np.unique(np.asarray(cohort), return_inverse=True)
    counts = np.bincount(index).astype(float)
    rng = np.random.default_rng(0)
    times = rng.multinomial(len(names), np.full(len(names), 1 / len(names)), size=draws)
    weight = times @ counts
    result: dict[str, Any] = {"pages": len(index), "groups": len(names)}
    for shape in ("normal", "skewed"):
        for rho in (0.0, 0.3, 0.6):

            def noise(size: tuple[int, int], shape: str = shape) -> np.ndarray:
                if shape == "normal":
                    return rng.standard_normal(size)
                rare = rng.random(size) < 0.1
                values = np.where(rare, rng.normal(2, 1.5, size), rng.normal(0, 0.1, size))
                return (values - 0.2) / np.sqrt(0.1 * (4 + 2.25) + 0.9 * 0.01 - 0.04)

            shared = noise((len(names), runs))[index]
            values = sd * (rho**0.5 * shared + (1 - rho) ** 0.5 * noise((len(index), runs)))
            sums = np.zeros((len(names), runs))
            np.add.at(sums, index, values)
            means = (times @ sums) / weight[:, None]
            low, high = np.percentile(means, [2.5, 97.5], axis=0)
            error = values.mean(0)
            result[f"{shape}, rho {rho}"] = {
                "coverage": round(float(((low <= 0) & (high >= 0)).mean()), 3),
                "finds +0.03": round(float((low + 0.03 > 0).mean()), 2),
                "80% power at": round(float(np.quantile(-low, 0.8)), 3),
                "standard error": round(float(error.std()), 4),
            }
    return result


def study(root: Path, records: list[PageRecord], members: dict[str, list[str]]) -> dict[str, Any]:
    train = [r for r in records if r.split == "train"]
    pages = truths(root, train)
    by_id = {r.page_id: r for r in records}

    def groups(chosen: Sequence[PageRecord], material: str) -> list[str]:
        return [r.group_id for r in chosen if r.material == material]

    test = {name: [by_id[p] for p in ids] for name, ids in members.items()}
    sets = {
        "training folds, printed": groups(train, "printed"),
        "training folds, hand-drawn": groups(train, "hand-drawn"),
        "test, printed": groups(test["all"], "printed"),
        "test without training volume, printed": groups(test["no_training_volume"], "printed"),
        "test without training or development volume, printed": groups(
            test["no_training_or_dev_volume"], "printed"
        ),
        "test, unseen parish, all pages": [r.group_id for r in test["no_training_parish"]],
    }
    return {
        "note": "Properties of the metric and the interval. No method has been run.",
        "training truth sha256": digest(pages),
        "metric": metric_study(pages),
        "intervals": {name: interval_study(chosen) for name, chosen in sets.items()},
    }


def truth_digests(root: Path, records: Sequence[PageRecord]) -> dict[str, str]:
    return {s: digest(truths(root, [r for r in records if r.split == s])) for s in ("train", "dev")}


def settings() -> dict[str, Any]:
    """Values fixed by the protocol, as the code has them."""
    return {
        "tolerances": list(metrics.TOLERANCES),
        "primary tolerance": metrics.PRIMARY,
        "table detection IoU": metrics.DETECTION_IOU,
        "target difference": bootstrap.TARGET,
        "bootstrap draws": bootstrap.DRAWS,
        "folds": FOLDS,
        "fold seed": SEED,
        "places joined": [list(names) for names in SAME_PLACE],
    }


def file_hashes(names: Sequence[str]) -> dict[str, str]:
    return {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in names}


def freeze(root: Path, records: list[PageRecord], path: Path) -> None:
    """Record the state of the protocol. A frozen version is never written again."""
    if path.exists():
        raise SystemExit(f"{path} exists. A frozen protocol does not change; make a new version.")
    code = [f"src/htr_tables/{n}.py" for n in FROZEN_CODE]
    record = {
        "protocol": "v1",
        "date": datetime.date.today().isoformat(),
        "enforced sha256": file_hashes(FROZEN),
        "settings": settings(),
        "truth sha256": truth_digests(root, records),
        "code sha256 at the freeze, for information": file_hashes(code),
    }
    path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {path.as_posix()}")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=["build", "check", "study", "freeze"])
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    records, twins = page_records(args.root)
    members = cohorts(records, twins)
    if args.command == "freeze":
        freeze(args.root, records, args.out / "freeze.json")
        return
    if args.command == "study":
        files = {"study.json": study(args.root, records, members)}
        texts = {name: json.dumps(value, indent=1) + "\n" for name, value in files.items()}
    else:
        form_of = catalogue.forms(catalogue.fetch(args.root))
        report = audit(records, twins, members, form_of)
        texts = {
            "pages.csv": manifest(records, members),
            "audit.json": json.dumps(report, indent=1) + "\n",
        }
    for name, text in texts.items():
        path = args.out / name
        if args.command == "check":
            if path.read_text(encoding="utf-8") != text:
                raise SystemExit(f"{path} does not match what the data gives now")
            print(f"{path.as_posix()}: matches")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {path.as_posix()}")
    if args.command == "check":
        frozen = json.loads((args.out / "freeze.json").read_text(encoding="utf-8"))
        if truth_digests(args.root, records) != frozen["truth sha256"]:
            raise SystemExit("Ground truth differs from the frozen protocol")
        print("ground truth: matches the frozen protocol")


if __name__ == "__main__":
    main()
