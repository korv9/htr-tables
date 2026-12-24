"""Pilot of M6: from heat maps to columns. Output goes to the ignored folder `runs/1.5.2`.

score EXPERIMENT   every listed setting on the inner fold and the outer fold, for both networks
select             the choice on the inner fold; prints nothing about the outer one
isolate EXPERIMENT 20 outer pages again from the image alone, on this computer, annotations closed
swap EXPERIMENT    control: every page judged with the maps of another page
targets EXPERIMENT soft and binary targets, and training without augmentation, on the inner fold
"""

import argparse
import json
import time
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.baselines import Diagnosis, Line
from htr_tables.consensus import neighbours
from htr_tables.contracts import Prediction
from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments import routing_study as m3
from htr_tables.experiments.common import (
    close_annotations,
    criterion,
    image_files,
    load_pickle,
    save_pickle,
)
from htr_tables.experiments.consensus_study import sources
from htr_tables.experiments.fusion_study import TEN
from htr_tables.experiments.learned_study import RUNS, page_jobs
from htr_tables.experiments.neural import HELD, INNER
from htr_tables.experiments.retrieval_study import index_for, pooled, world
from htr_tables.fusion import Graph, M4Params, best_path, build, trust
from htr_tables.joint_retrieval import transfer
from htr_tables.layouts import Layout
from htr_tables.metrics import PageScore, score_page
from htr_tables.separators import (
    LINE,
    bands_of,
    heat_graph,
    heat_tables,
    partners_of,
    place,
    side_shares,
    upright_lines,
)  # fmt: skip

TRUST = M4Params(low=0.45, high=0.65)  # how far references are believed, as in M4c
NETWORKS = {"scratch": "M6a", "resnet18": "M6b"}


def alone() -> dict[str, tuple[float, float]]:
    """Price of a line, and weight of what the maps say about sides."""
    return {
        f"price {p}, sides {s:g}": (p, s) for p in (0.3, 0.4, 0.5, 0.6) for s in (1.0, 2.0, 4.0)
    }


def joined() -> dict[str, tuple[float, M4Params]]:
    """Share of the votes in the value of a line, and the path.

    References vote for lines only. Where tables begin and end is left to the network: on drawn
    maps without any error, references that were allowed to vote on that broke right answers.
    """
    base = M4Params(voters=10, low=2.0, high=3.0, learned=4.0, count="free")
    return {
        f"votes {v}, price {p}, sides {n:g}": (v, replace(base, price=p, neighbours=n))
        for v in (0.2, 0.4) for p in (0.35, 0.5) for n in (1.0, 2.0, 4.0)
    }  # fmt: skip


def read_heats(folder: Path) -> dict[str, dict[int, np.ndarray]]:
    """Maps by network and row of the image list."""
    found = {}
    for file in (folder / "files").glob("*/heats.npz"):
        job = json.loads((folder / "jobs" / f"{file.parent.name}.json").read_text("utf-8"))
        data = np.load(file)
        name = NETWORKS[job["job"]["args"]["params"]["encoder"]]
        found[name] = dict(zip(data["pages"].tolist(), data["heats"], strict=True))
    return found


def list_rows() -> dict[str, int]:
    """Row in the image list for each page."""
    from pathlib import PurePosixPath

    from htr_tables.experiments.cloud_data import allowlist

    return {PurePosixPath(r["path"]).stem: k for k, r in enumerate(allowlist("finnish-images"))}


def heat_and_references(
    heats: np.ndarray, layout: Layout, placed: Sequence, score: float, answers: dict
) -> Graph:
    """The candidates of M4 with the network in place of the rulings, its lines included."""
    own = heat_graph(heats, layout)
    # `build` takes lines with support of at least 0.4 as candidates. All of these are.
    lines = [Line(p, s, max(v, 0.4), 0.0, 0.0, True, "")
             for p, s, v in upright_lines(heats[LINE], layout.size)]  # fmt: skip
    diagnosis = Diagnosis(lines=lines)
    graph = build(layout, diagnosis, (), placed, score, bands_of(heats[LINE]), answers, 0.006)
    # M0+ has no vote here. The network takes its place, for the sides of the tables.
    graph.roles[0] = side_shares(heats, graph.x, layout)
    # Support as the network alone sees it. A candidate beside one of its lines gets nothing from
    # that line; the weakest lines that count have a fifth of the height.
    graph.ruled[:] = 0
    at = [int(np.abs(graph.x - x).argmin()) for x in own.x]
    graph.ruled[at] = own.ruled
    # Tables end and begin at lines of the network, whatever the references put between them.
    gaps = tuple((at[a], at[b]) for a, b in own.gaps[0])
    return replace(graph, gaps=(gaps, *graph.gaps[1:]))


def _page(job: tuple) -> dict[str, Any]:
    (i, plus, near, gains, names, _), maps = job
    w, who, index = world(), sources(), index_for(m1.M1Params())
    query, truth = w.layouts[i], w.truths[i]
    plain, _ = plus[names[HELD]]
    guess, _ = m3.voted(query, near[HELD], index, who)
    base = m3.decide(plain, guess, gains[HELD])
    answers = {"M0+": plain.tables, "M2-5": guess.tables, "M3": base.tables}
    matches = neighbours(near[HELD], who, TEN)
    placed = [transfer(m, index.references[m.row], query) for m in matches]
    score = float(np.mean([m.score for m in matches[:5]])) if matches else 0.0
    result: dict[str, Any] = {"page": i}
    for name, heat in maps.items():
        heat = heat.astype(np.float32) / 255
        found: dict[str, Prediction] = {}
        for label, (price, sides) in alone().items():
            tables = heat_tables(heat, query, price, sides)
            found[f"{name}, {label}"] = Prediction(
                truth.page_id, query.size[0], query.size[1], name, "R", tuple(tables)
            )
        graph = heat_and_references(heat, query, placed, score, answers)
        for label, (share, params) in joined().items():
            t = share * trust(score, TRUST)
            votes = graph.roles[1:11].sum((0, 2)) / max(1, len(graph.roles[1:11]))
            value = (1 - t) * graph.ruled + t * np.minimum(1, votes)
            valued = replace(graph, learned=value)
            tables = place(best_path(valued, params)[0], valued, heat, query)
            fused = replace(base, tables=tuple(tables)) if tables else base  # M3, if nothing
            found[f"{name}+R, {label}"] = replace(fused, method=f"{name}+R")
        known: dict[tuple, PageScore] = {}
        for p in found.values():
            if p.tables not in known:
                known[p.tables] = score_page(truth, p)
        result[name] = {
            "scores": {k: known[p.tables] for k, p in found.items()}, "predictions": found,
            "candidates": len(graph.x), "label": partners_of(truth, graph, query),
        }  # fmt: skip
    return result


def score(out: Path, folder: Path) -> None:
    heats, rows = read_heats(folder), list_rows()
    jobs = [
        (job, {n: h[rows[r.page_id]] for n, h in heats.items()})
        for job, r in zip(page_jobs(), world().records, strict=True)
        if r.fold in (HELD, INNER)
    ]
    save_pickle(out / "pilot.pkl", pooled(_page, jobs, 4))


def select(out: Path) -> None:
    """Settings from the inner fold alone."""
    pages: Any = load_pickle(out / "pilot.pkl")
    records, chosen = world().records, {}
    inner = [p for p in pages if records[p["page"]].fold == INNER]
    printed = np.array([records[p["page"]].material == "printed" for p in inner])
    for network in NETWORKS.values():
        for way in ("", "+R"):
            names = [n for n in inner[0][network]["scores"] if n.startswith(f"{network}{way},")]
            value = {
                n: criterion(np.array([p[network]["scores"][n].f1() for p in inner]), printed)
                for n in names
            }
            best = max(names, key=value.__getitem__)
            chosen[f"{network}{way}"] = {"setting": best, "inner score": value[best], "all": value}
    top = max(("M6b", "M6b+R"), key=lambda n: chosen[n]["inner score"])
    (out / "pilot-selection.json").write_text(
        json.dumps({"judged": top, "chosen": chosen}, indent=1), encoding="utf-8"
    )


def _chosen(network: str) -> tuple[str, float, float]:
    name = json.loads((RUNS / "pilot-selection.json").read_text("utf-8"))["chosen"][network][
        "setting"
    ]
    return (name, *alone()[name.removeprefix(f"{network}, ")])


def _runs(folder: Path) -> list[tuple[dict[str, Any], Path]]:
    files = sorted((folder / "files").glob("*/heats.npz"))
    return [
        (json.loads((folder / "jobs" / f"{f.parent.name}.json").read_text("utf-8")), f)
        for f in files
    ]


def isolate(out: Path, folder: Path, pages: int = 20) -> None:
    """The method as it would be used: an image in, tables out. Compared with the pilot."""
    import torch

    from htr_tables.experiments.retrieval_study import layout_of
    from htr_tables.rulings import read_grey
    from htr_tables.segmenter import M6Params, network
    from htr_tables.separators import page_array

    name, price, sides = _chosen("M6b")
    before: Any = load_pickle(out / "pilot.pkl")
    stored = {p["page"]: p["M6b"]["predictions"][name] for p in before}
    held = [i for i, r in enumerate(world().records) if r.fold == HELD]
    held = held[:: len(held) // pages][:pages]
    files, records = image_files(), world().records
    params, heats = next(
        (job["job"]["args"]["params"], file) for job, file in _runs(folder)
        if job["job"]["args"]["params"]["encoder"] == "resnet18"
    )  # fmt: skip
    net = network(M6Params(**params))
    net.load_state_dict(torch.load(heats.with_name("best.pt"), "cpu", weights_only=True))
    net.eval()
    blocked = close_annotations()
    spent, same, far = {"network": 0.0, "lines": 0.0, "picture": 0.0}, 0, 0.0
    for i in held:
        file = files[records[i].page_id]
        a = time.perf_counter()
        image = torch.from_numpy(page_array(read_grey(file)))[None].float() / 255
        b = time.perf_counter()
        with torch.no_grad():
            heat = (net(image).sigmoid() * 255).round().numpy()[0].astype(np.float32) / 255
        c = time.perf_counter()
        tables = heat_tables(heat, layout_of(file, "unnamed"), price, sides)
        spent["picture"] += b - a
        spent["network"] += c - b
        spent["lines"] += time.perf_counter() - c
        old = stored[i].tables
        if [len(t.boundaries) for t in tables] == [len(t.boundaries) for t in old]:
            same += 1
            for t, u in zip(tables, old, strict=True):
                for x, y in zip(t.boundaries, u.boundaries, strict=True):
                    far = max(far, abs(x.top[0] - y.top[0]), abs(x.bottom[0] - y.bottom[0]))
    report = {
        "pages": len(held), "same number of tables and lines": same,
        "largest difference in pixels where equal": round(far, 2),
        "attempts to open an annotation": len(blocked),
        "seconds per page on this computer": {k: round(v / len(held), 3) for k, v in spent.items()},
    }  # fmt: skip
    (out / "pilot-isolation.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


def _alone_page(job: tuple) -> tuple[bool, float, bool]:
    i, heat, price, sides = job
    w = world()
    truth, layout = w.truths[i], w.layouts[i]
    tables = heat_tables(heat.astype(np.float32) / 255, layout, price, sides)
    found = Prediction(truth.page_id, layout.size[0], layout.size[1], "M6", "R", tuple(tables))
    s = score_page(truth, found)
    return w.records[i].material == "printed", s.f1(), s.structure_right


def _means(rows: list[tuple[bool, float, bool]]) -> dict[str, dict[str, float]]:
    return {
        m: {"F1": round(float(np.mean([r[1] for r in rows if r[0] == p])), 4),
            "structure": round(float(np.mean([r[2] for r in rows if r[0] == p])), 4)}
        for m, p in (("printed", True), ("hand-drawn", False))
    }  # fmt: skip


def swap(out: Path, folder: Path) -> None:
    _, price, sides = _chosen("M6b")
    heats, rows = read_heats(folder)["M6b"], list_rows()
    records = world().records
    held = [i for i, r in enumerate(records) if r.fold == HELD]
    held.sort(key=lambda i: records[i].material)  # a page gets maps of its own kind of material
    maps = [heats[rows[records[i].page_id]] for i in held]
    half = 30
    jobs = [(i, maps[(k + half) % len(maps)], price, sides) for k, i in enumerate(held)]
    report = _means(pooled(_alone_page, jobs, 8))
    (out / "pilot-swap.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


def targets(out: Path, folder: Path) -> None:
    _, price, sides = _chosen("M6a")
    rows, records, report = list_rows(), world().records, {}
    for job, file in _runs(folder):
        params, data = job["job"]["args"]["params"], np.load(file)
        heats = dict(zip(data["pages"].tolist(), data["heats"], strict=True))
        jobs = [(i, heats[rows[r.page_id]], price, sides)
                for i, r in enumerate(records) if r.fold == INNER]  # fmt: skip
        label = "binary" if params.get("target") else "soft"
        label += "" if params.get("augment", True) else ", no augmentation"
        report[label] = _means(pooled(_alone_page, jobs, 8)) | {
            "line F1": round(job["value"]["best"], 4),
            "last loss": job["value"]["curve"][-1]["loss"],
        }  # fmt: skip
    (out / "targets.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


EXTRAS = {"isolate": isolate, "swap": swap, "targets": targets}


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=("score", "select", *EXTRAS))
    parser.add_argument("experiment", nargs="?", help="folder in runs/cloud")
    parser.add_argument("--workers", type=int, default=1, help="processes; about 400 MB each")
    args = parser.parse_args()
    m1.WORKERS = args.workers
    start = time.perf_counter()
    if args.command == "select":
        select(RUNS)
    else:
        work = {"score": score, **EXTRAS}[args.command]
        work(RUNS, Path("runs/cloud") / args.experiment)
    print(f"{args.command}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
