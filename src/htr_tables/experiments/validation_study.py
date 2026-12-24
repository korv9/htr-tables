"""M6b on five folds (Sprint 1.5.3). Output goes to the ignored folder `runs/1.5.3`.

score EXPERIMENT   every listed setting on the inner and the outer fold of each network
select             the setting of each fold, from its inner fold alone; stores the answers
repeat EXPERIMENT  outer pages again from the image alone, annotations closed; every coordinate
mild EXPERIMENT    weaker augmentation against the older trainings, on inner fold 4 only
"""

import argparse
import json
import os
import time
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.contracts import Prediction, Table
from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments import worker
from htr_tables.experiments.common import (
    close_annotations,
    criterion,
    image_files,
    load_pickle,
    quiet_worker,
    save_pickle,
    write_predictions,
)
from htr_tables.experiments.neural import INNER
from htr_tables.experiments.neural_study import NETWORKS, _runs, alone, list_rows
from htr_tables.experiments.retrieval_study import layout_of, pooled, world
from htr_tables.metrics import PageScore, score_page
from htr_tables.separators import heat_tables

RUNS = Path("runs/1.5.3")
PILOT = "pilot-modal-gpu-48a737e8"  # fold 3, trained in Sprint 1.5.2


def folds_of(job: dict[str, Any], pages: dict[int, int]) -> tuple[int, int]:
    """Outer and inner fold of a network, from the pages that it was given."""
    args = job["job"]["args"]
    seen, inner = ({pages[k] for k in args[part]} for part in ("train", "check"))
    held = set(range(5)) - seen - inner
    if len(held) != 1 or len(inner) != 1 or seen & inner:
        raise ValueError("the folds of this network are mixed")
    return held.pop(), inner.pop()


def networks(*experiments: str) -> dict[int, tuple[int, dict[str, Any], Path]]:
    """The M6b of each outer fold: inner fold, parameters and file of maps."""
    rows, found = list_rows(), {}
    pages = {rows[r.page_id]: r.fold for r in world().records if r.fold is not None}
    for name in experiments:
        for job, file in _runs(worker.HERE / name):
            params = job["job"]["args"]["params"]
            if params["encoder"] != "resnet18":
                continue
            held, inner = folds_of(job, pages)
            if held in found:
                raise ValueError(f"two networks for fold {held}")
            found[held] = inner, params, file
    return found


def _score(job: tuple[int, np.ndarray]) -> dict[str, tuple[Prediction, PageScore]]:
    i, heat = job
    w = world()
    truth, layout, heat = w.truths[i], w.layouts[i], heat.astype(np.float32) / 255
    result = {}
    for label, (price, sides) in alone().items():
        found = Prediction(truth.page_id, layout.size[0], layout.size[1], "M6b", "R",
                           tuple(heat_tables(heat, layout, price, sides)))  # fmt: skip
        result[label] = found, score_page(truth, found)
    return result


def score(out: Path, experiments: Sequence[str]) -> None:
    rows, records = list_rows(), world().records
    for held, (inner, _, file) in networks(*experiments).items():
        data = np.load(file)
        heats = dict(zip(data["pages"].tolist(), data["heats"], strict=True))
        use = [i for i, r in enumerate(records) if r.fold in (held, inner)]
        done = pooled(_score, [(i, heats[rows[records[i].page_id]]) for i in use], 8)
        save_pickle(
            out / f"fold-{held}.pkl", {"inner": inner, "pages": dict(zip(use, done, strict=True))}
        )


def select(out: Path) -> None:
    records, chosen, answers = world().records, {}, []
    for file in sorted(out.glob("fold-?.pkl")):
        held, stored = int(file.stem[-1]), load_pickle(file)
        pages, inner = stored["pages"], stored["inner"]
        use = [i for i in pages if records[i].fold == inner]
        printed = np.array([records[i].material == "printed" for i in use])
        value = {n: criterion(np.array([pages[i][n][1].f1() for i in use]), printed)
                 for n in alone()}  # fmt: skip
        best = max(value, key=value.__getitem__)
        chosen[held] = {"inner fold": inner, "setting": best, "inner score": value[best],
                        "all": value}  # fmt: skip
        answers += [pages[i][best][0] for i in pages if records[i].fold == held]
    (out / "selection.json").write_text(json.dumps(chosen, indent=1), encoding="utf-8")
    write_predictions(answers, out, "M6b-oof")
    print({k: v["setting"] for k, v in chosen.items()})


# --- from the image alone ------------------------------------------------------------------------

_net: Any = None


def _open(params: dict[str, Any], weights: Path) -> None:
    global _net
    import torch

    from htr_tables.segmenter import M6Params, network

    quiet_worker()
    torch.set_num_threads(2)
    net = network(M6Params(**params))
    net.load_state_dict(torch.load(weights, "cpu", weights_only=True))
    _net = net.eval(), close_annotations()


def _again(job: tuple[Path, float, float]) -> tuple[np.ndarray, list[Table], int, float]:
    import torch

    from htr_tables.rulings import read_grey
    from htr_tables.separators import page_array

    file, price, sides = job
    start = time.perf_counter()
    image = torch.from_numpy(page_array(read_grey(file)))[None].float() / 255
    with torch.no_grad():
        heat = (_net[0](image).sigmoid() * 255).round().numpy()[0]
    tables = heat_tables(heat.astype(np.float32) / 255, layout_of(file, "unnamed"), price, sides)
    return heat.astype(np.uint8), tables, len(_net[1]), time.perf_counter() - start


def repeat(out: Path, experiments: Sequence[str], pages: int, workers: int) -> None:
    """Compares all four coordinates of every line, the scores and the maps themselves."""
    files, rows, w = image_files(), list_rows(), world()
    chosen = json.loads((out / "selection.json").read_text("utf-8"))
    target = out / "repeat.json"
    report = json.loads(target.read_text("utf-8")) if target.exists() else {}
    for held, (_, params, file) in networks(*experiments).items():
        setting = chosen[str(held)]["setting"]
        price, sides = alone()[setting]
        stored, data = load_pickle(out / f"fold-{held}.pkl")["pages"], np.load(file)
        heats = dict(zip(data["pages"].tolist(), data["heats"], strict=True))
        held_pages = [i for i, r in enumerate(w.records) if r.fold == held]
        use = held_pages[:: max(1, len(held_pages) // pages)][:pages]
        with ProcessPoolExecutor(
            workers, initializer=_open, initargs=(params, file.with_name("best.pt"))
        ) as pool:
            work = [(files[w.records[i].page_id], price, sides) for i in use]
            done = list(pool.map(_again, work))
        same, far_x, far_y, share, moved, off, opened, seconds = 0, [], [], [], [], [], 0, []
        for i, (heat, tables, blocked, spent) in zip(use, done, strict=True):
            old, before = stored[i][setting]
            opened += blocked
            seconds.append(spent)
            off.append(np.abs(heat.astype(int) - heats[rows[w.records[i].page_id]]))
            truth = w.truths[i]
            new = score_page(truth, Prediction(truth.page_id, truth.width, truth.height, "M6b",
                                               "R", tuple(tables)))  # fmt: skip
            moved.append(abs(new.f1() - before.f1()))
            if [len(t.boundaries) for t in tables] != [len(t.boundaries) for t in old.tables]:
                continue
            same += 1
            for t, u in zip(tables, old.tables, strict=True):
                a, b = (np.array([(*x.top, *x.bottom) for x in z.boundaries]) for z in (t, u))
                far_x.append(np.abs(a - b)[:, (0, 2)].ravel())
                far_y.append(np.abs(a - b)[:, (1, 3)].ravel())
                share.append(far_x[-1] / (b[-1, 0] - b[0, 0]))
        x, y, s = (np.concatenate(v) for v in (far_x, far_y, share))
        report[str(held)] = {
            "pages": len(use), "same number of tables and lines": same, "lines": len(x) // 2,
            "x, pixels: median, 99%, largest": np.percentile(x, [50, 99, 100]).round(3).tolist(),
            "y, pixels: median, 99%, largest": np.percentile(y, [50, 99, 100]).round(3).tolist(),
            "x, share of table width, largest": float(s.max().round(6)),
            "pages with another F1": int(np.sum(np.array(moved) > 1e-9)),
            "maps, 0 to 255: mean and largest difference": [
                round(float(np.mean([o.mean() for o in off])), 4), int(max(o.max() for o in off))],
            "attempts to open an annotation": opened,
            "seconds per page, two cores": round(float(np.median(seconds)), 2),
        }  # fmt: skip
        target.write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(held, json.dumps(report[str(held)], indent=1))


def mild(out: Path, experiment: str) -> None:
    """Experiment 0019. Reads no outer page: only fold 4, which stopped all of these networks."""
    rows, records, report = list_rows(), world().records, {}
    use = [i for i, r in enumerate(records) if r.fold == INNER]
    printed = np.array([records[i].material == "printed" for i in use])
    for name in (PILOT, "targets-modal-gpu-873279b8", experiment):
        for job, file in _runs(worker.HERE / name):
            value = job["value"]
            q = value["params"]
            if q["target"] != "soft":
                continue
            data = np.load(file)
            heats = dict(zip(data["pages"].tolist(), data["heats"], strict=True))
            pages = pooled(_score, [(i, heats[rows[records[i].page_id]]) for i in use], 8)
            network = NETWORKS[q["encoder"]]
            settings = {"setting of the pilot": "price 0.3, sides 2" if network == "M6b"
                        else "price 0.4, sides 4"}  # fmt: skip
            f1 = {n: np.array([p[n][1].f1() for p in pages]) for n in alone()}
            settings["best of 12"] = max(f1, key=lambda n: criterion(f1[n], printed))
            kind = {True: "old", False: "none"}.get(q["augment"], q["augment"])
            entry: dict[str, Any] = {"line F1": round(value["best"], 4),
                                     "last loss": value["curve"][-1]["loss"],
                                     "best epoch": value["best epoch"]}  # fmt: skip
            for label, n in settings.items():
                right = np.array([p[n][1].structure_right for p in pages])
                entry[label] = {
                    "setting": n, "averaged F1": round(criterion(f1[n], printed), 4),
                    "F1, printed": round(float(f1[n][printed].mean()), 4),
                    "F1, hand-drawn": round(float(f1[n][~printed].mean()), 4),
                    "structure, printed": round(float(right[printed].mean()), 4),
                    "structure, hand-drawn": round(float(right[~printed].mean()), 4),
                }  # fmt: skip
            report[f"{network}, {q['epochs']} epochs, {kind}"] = entry
    (out / "mild.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=("score", "select", "repeat", "mild"))
    parser.add_argument("experiments", nargs="*", help="folders in runs/cloud")
    parser.add_argument("--workers", type=int, default=5, help="processes; about 500 MB each")
    parser.add_argument("--pages", type=int, default=250, help="outer pages to repeat")
    args = parser.parse_args()
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    m1.WORKERS = args.workers
    RUNS.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    if args.command == "select":
        select(RUNS)
    elif args.command == "mild":
        mild(RUNS, args.experiments[0])
    elif args.command == "score":
        score(RUNS, args.experiments)
    else:
        repeat(RUNS, args.experiments, args.pages, args.workers)
    print(f"{args.command}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
