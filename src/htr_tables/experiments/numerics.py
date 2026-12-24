"""How easily the last digits of a map change the tables of M6b. Local, no GPU, nothing trained.

precision   a sample of pages through the network on this computer in several ways, against the
            stored maps from the GPU
tremble     all outer pages, read again after noise as large as the difference from GPU to CPU,
            with and without two ways to calm the reading

The stored maps came from the GPU in half precision and were rounded to 8 bits. Full precision on
the GPU was not measured (experiment 0024). Output: ignored `runs/1.5.4`.
"""

import argparse
import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.contracts import Prediction
from htr_tables.experiments import retrieval_study as m1
from htr_tables.experiments.common import image_files, save_pickle
from htr_tables.experiments.neural_study import list_rows
from htr_tables.experiments.partition_study import FOLDS_RUN, RUNS, line_settings
from htr_tables.experiments.retrieval_study import pooled, world
from htr_tables.experiments.validation_study import PILOT, networks
from htr_tables.metrics import PageScore, score_page
from htr_tables.separators import heat_tables, page_array

SHARE = 0.0077  # of the pixels that differ between GPU and CPU, by one step of 255
DRAWS = 3
KNOWN = (87, 1146)  # the two pages of experiment 0018


def shaken(heat: np.ndarray, seed: tuple[int, ...]) -> np.ndarray:
    rng = np.random.default_rng(seed)
    step = rng.choice((-1, 0, 1), heat.shape, p=(SHARE / 2, 1 - SHARE, SHARE / 2))
    return (heat.astype(np.int16) + step).clip(0, 255).astype(np.uint8)


def _read_page(job: tuple[int, int, np.ndarray]) -> dict[str, list[tuple[tuple, PageScore]]]:
    i, held, stored = job
    truth, layout, line = world().truths[i], world().layouts[i], line_settings(held)

    def tables(heat: np.ndarray) -> tuple[tuple, list]:
        found = heat_tables(heat.astype(np.float32) / 255, layout, *line)
        return tuple(len(t.boundaries) for t in found), found

    def smooth(heat: np.ndarray) -> tuple[tuple, list]:
        blurred = [cv2.GaussianBlur(h.astype(np.float32), (0, 0), 0.7) for h in heat]
        return tables(np.stack(blurred))

    def vote(heat: np.ndarray) -> tuple[tuple, list]:
        answers = [tables(heat), *(tables(shaken(heat, (99, i, k))) for k in (1, 2))]
        most = Counter(a[0] for a in answers).most_common(1)[0][0]
        return next(a for a in answers if a[0] == most)

    result = {}
    for name, way, draws in (
        ("as is", tables, DRAWS),
        ("smooth", smooth, DRAWS),
        ("vote", vote, 1),
    ):
        rows = []
        for heat in [stored, *(shaken(stored, (k, i)) for k in range(draws))]:
            shape, found = way(heat)
            page = Prediction(truth.page_id, *layout.size, "M6b", "R", tuple(found))
            rows.append((shape, score_page(truth, page)))
        result[name] = rows
    return result


def tremble() -> None:
    done: dict[int, dict] = {}
    rows, records = list_rows(), world().records
    for held, (_, _, file) in networks(PILOT, FOLDS_RUN).items():
        data = np.load(file)
        heats = dict(zip(data["pages"].tolist(), data["heats"], strict=True))
        use = [i for i, r in enumerate(records) if r.fold == held]
        jobs = [(i, held, heats[rows[records[i].page_id]]) for i in use]
        done |= dict(zip(use, pooled(_read_page, jobs, 4), strict=True))
    save_pickle(RUNS / "tremble.pkl", done)


def _as_half(net: Any) -> Any:  # noqa: ANN401
    """The network with weights, inputs and outputs of its convolutions rounded to half precision.

    An imitation of what the GPU does. Real half precision takes minutes a page on this CPU.
    """
    import copy

    import torch

    def short(value: torch.Tensor) -> torch.Tensor:
        return value.half().float()

    other = copy.deepcopy(net)
    for part in other.modules():
        if isinstance(part, (torch.nn.Conv2d, torch.nn.ConvTranspose2d)):
            for weight in part.parameters():
                weight.data = short(weight.data)
            part.register_forward_pre_hook(lambda _, seen: tuple(short(x) for x in seen))
            part.register_forward_hook(lambda _, __, out: short(out))
    return other


def precision(each: int = 6) -> None:
    """Bits of the CPU against itself, in half precision, and against the GPU."""
    import torch

    from htr_tables.rulings import read_grey
    from htr_tables.segmenter import M6Params, network

    rows, w, files, report = list_rows(), world(), image_files(), {}
    for held, (_, params, file) in networks(PILOT, FOLDS_RUN).items():
        data = np.load(file)
        at = {p: k for k, p in enumerate(data["pages"].tolist())}
        held_pages = [i for i, r in enumerate(w.records) if r.fold == held]
        use = [i for i in KNOWN if w.records[i].fold == held]
        use += held_pages[:: len(held_pages) // each][:each]
        gpu = data["heats"][[at[rows[w.records[i].page_id]] for i in use]].astype(int)
        net = network(M6Params(**params))
        net.load_state_dict(torch.load(file.with_name("best.pt"), "cpu", weights_only=True))
        net.eval()
        rounded = _as_half(net)
        pages = [torch.from_numpy(page_array(read_grey(files[w.records[i].page_id]))) for i in use]
        for n, i in enumerate(use):
            batch = pages[n][None].float() / 255
            pair = torch.stack([pages[n], pages[(n + 1) % len(use)]]).float() / 255
            with torch.no_grad():
                torch.set_num_threads(4)
                full = net(batch).sigmoid()[0].numpy()
                again = net(batch).sigmoid()[0].numpy()
                other = net(pair).sigmoid()[0].numpy()
                torch.set_num_threads(1)
                alone = net(batch).sigmoid()[0].numpy()
                torch.set_num_threads(4)
                half = rounded(batch).sigmoid()[0].numpy()
            maps = {"full": full, "half, imitated": half}
            eight = {k: np.round(v * 255).astype(int) for k, v in maps.items()}
            entry: dict = {
                "page": i, "fold": held,
                "same bits: run twice": bool((full == again).all()),
                "same bits: 1 and 4 threads": bool((full == alone).all()),
                "same bits: alone and in a batch of two": bool((full == other).all()),
                "largest: 1 and 4 threads": float(np.abs(full - alone).max()),
                "largest: batch of two": float(np.abs(full - other).max()),
                "largest: half and full": float(np.abs(full - half).max()),
                "median: half and full": float(np.median(np.abs(full - half))),
            }  # fmt: skip
            for a, b in (("full", "gpu"), ("half, imitated", "gpu"),
                         ("half, imitated", "full")):  # fmt: skip
                second = gpu[n] if b == "gpu" else eight[b]
                gap = np.abs(eight[a] - second)
                entry[f"8 bits, {a} and {b}: share that differs, largest"] = [
                    float((gap > 0).mean()), int(gap.max())]  # fmt: skip
            line, shapes = line_settings(held), {}
            seen = {"gpu, 8 bits": gpu[n] / 255, "cpu, 8 bits": eight["full"] / 255,
                    "cpu, no rounding": full, "cpu half, 8 bits": eight[
                        "half, imitated"] / 255, "cpu half, no rounding": half}  # fmt: skip
            for name, heat in seen.items():
                found = heat_tables(heat.astype(np.float32), w.layouts[i], *line)
                shapes[name] = [len(t.boundaries) for t in found]
            report[i] = {**entry, "lines per table": shapes}
        print(held, len(use))
    (RUNS / "precision.json").write_text(json.dumps(report, indent=1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("step", choices=("precision", "tremble"))
    args, m1.WORKERS, start = parser.parse_args(), 4, time.perf_counter()
    {"precision": precision, "tremble": tremble}[args.step]()
    print(f"{args.step}: {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    Path(RUNS).mkdir(parents=True, exist_ok=True)
    main()
