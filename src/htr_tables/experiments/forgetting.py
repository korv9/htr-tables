"""Sprint 1.5.12: what a reader trained on dates forgets of running text. This computer only.

read ARM [SHARES]  by the published reader and weights on the way to the arm; into runs/1.5.12/
results      benchmark/forgetting-v1.json, totals only
figures      docs/figures/forgetting.png

Trained weights are streamed from the private volume into memory and never kept here.
"""

import hashlib
import io
import sys
import time
from collections import defaultdict
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables import dates, outside, readers
from htr_tables.experiments import cloud_data, outside_gallery, tuning_study
from htr_tables.files import read, write_bytes_whole, write_whole
from htr_tables.outside import Item
from htr_tables.registry import root

RUNS, OUT = Path("runs/1.5.12"), Path("benchmark/forgetting-v1.json")
NEAR = "A0002409"  # 1887 to 1892, nearest the registers
SEED = 20261224


def _drawn(items: list[Item], most: int) -> list[Item]:
    kept = [i for i in items if i.text.strip()]
    return sorted(kept, key=lambda i: hashlib.sha256(f"{SEED}{i.id}".encode()).digest())[:most]


@lru_cache(1)
def lines() -> tuple[Item, ...]:
    by: dict[str, list[Item]] = defaultdict(list)
    for item in outside.evaluation(root("ra-ood-lines")):
        by[item.source].append(item)
    found = [i for s in sorted(by) for i in _drawn(by[s], 40 if s == NEAR else 5)]
    found += _drawn(list(outside_gallery.court(root("finnish-court-500"), 20)), 50)
    return (*found, *_drawn(list(outside.ransom(root("ra-alvsborgs-losen"))), 20))


def _state(volume: str, name: str, known: str = "") -> Any:  # noqa: ANN401
    import torch

    data = cloud_data.ModalStore(volume).get(name)
    if known and hashlib.sha256(data).hexdigest() != known:
        raise ValueError(f"{name}: not the file that was approved")
    return torch.load(io.BytesIO(data), map_location="cpu", weights_only=True)


def _published(longest: int = readers.LONGEST) -> readers.TrOCR:
    """`fin` with its small files from here and its weights straight into memory."""
    reader, weights = readers.READERS["fin"], "pytorch_model.bin"
    folder = readers.folder_of("fin")
    store = cloud_data.ModalStore("models")
    for file, known in reader.files.items():
        if file != weights and not (folder / file).exists():
            data = store.get(f"readers/{folder.name}/{file}")
            if hashlib.sha256(data).hexdigest() != known:
                raise ValueError(f"{file}: not the file that was approved")
            write_bytes_whole(folder / file, data)
    state = _state("models", f"readers/{folder.name}/{weights}", reader.files[weights])
    return readers.TrOCR("fin", state=state, longest=longest)


def read_lines(arm: str, shares: Sequence[float] = (tuning_study.HALF, 1.0)) -> None:
    """The published reader, then the given shares of the way to `arm`, in rising order."""
    import torch

    shown = lines()
    print(len(shown), "lines", flush=True)
    reader = _published()
    _read(reader, "published", shown)
    if arm == "published":
        return
    trained = _state("experiments", tuning_study.weights_of(arm))
    with torch.no_grad():
        at = 0.0
        for share in shares:
            for n, v in reader.model.state_dict().items():  # in place: memory is short
                if v.is_floating_point():
                    v.lerp_(trained[n].to(v), (share - at) / (1 - at))
            at, name = share, {0.5: f"{arm}, half", 1.0: arm}.get(share, f"{arm}, {share}")
            _read(reader, name, shown)


def _read(reader: readers.TrOCR, arm: str, shown: tuple[Item, ...]) -> None:
    target, answers, begun = RUNS / f"{arm.replace(', ', '-')}.json", {}, time.perf_counter()
    if target.exists():
        return
    order = sorted(range(len(shown)), key=lambda k: len(shown[k].text))  # alike in length
    for at in range(0, len(order), 10):
        part = [shown[k] for k in order[at : at + 10]]
        images = []
        for item in part:
            image = cv2.imdecode(np.frombuffer(item.picture, np.uint8), cv2.IMREAD_COLOR)
            assert image is not None
            images.append(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        for item, r in zip(part, reader.read(images), strict=True):
            answers[item.id] = [r.text, r.confidence]
        print(arm, at + len(part), f"{time.perf_counter() - begun:.0f} s", flush=True)
    write_whole(target, answers)


def _counts(truth: str, said: str) -> list[int]:
    """Edits and letters, edits and words, wrong and all digits."""
    truth, said = " ".join(truth.split()), " ".join(said.split())
    pairs = dates.align(truth, said)
    known = dict.fromkeys((truth + " " + said).split())
    codes = {w: chr(0xE000 + k) for k, w in enumerate(known)}
    words = ["".join(codes[w] for w in t.split()) for t in (truth, said)]
    wrong = sum(a.isdigit() and a != b for a, b in pairs)
    digits = sum(c.isdigit() for c in truth)
    edits = sum(a != b for a, b in pairs)
    return [edits, len(truth), sum(dates.edits(*words)), len(words[0]), wrong, digits]


def results() -> dict[str, Any]:
    shown = lines()
    found = sorted(RUNS.glob("*.json"))
    files = {f.stem.replace("-half", ", half"): read(f) for f in found}
    counts = {arm: np.array([_counts(i.text, a[i.id][0]) for i in shown])
              for arm, a in files.items()}  # fmt: skip
    kinds = {"1887 to 1892": [i.source == NEAR for i in shown],
             "other Riksarkivet volumes": [i.dataset == "ra-ood-lines" and i.source != NEAR
                                           for i in shown],
             "Finnish Court Records": [i.dataset == "finnish-court-500" for i in shown],
             "Älvsborgs lösen": [i.dataset == "ra-alvsborgs-losen" for i in shown]}  # fmt: skip
    judged = ~np.array(kinds["Älvsborgs lösen"])
    groups = np.array([f"{i.dataset} {i.source}" for i in shown])
    names = sorted(set(groups[judged]))
    picks = np.random.default_rng(SEED).integers(0, len(names), (10_000, len(names)))
    made: dict[str, Any] = {"lines": len(shown), "groups": len(names), "readers": {}, "rise": {}}

    def rates(c: np.ndarray) -> dict[str, float]:
        s, middle = c.sum(0), float(np.median(c[:, 0] / c[:, 1]))
        return {"letter error rate": s[0] / s[1], "word error rate": s[2] / s[3],
                "digits wrong": s[4] / max(s[5], 1), "digits": int(s[5]),
                "lines": len(c), "median of lines": middle}  # fmt: skip

    for arm, c in counts.items():
        sure = np.array([files[arm][i.id][1] for i in shown])
        made["readers"][arm] = {
            "together": rates(c[judged]), "mean confidence": float(sure[judged].mean()),
            **{k: rates(c[np.array(v)]) for k, v in kinds.items()}}  # fmt: skip
        if arm != "published":
            both = np.stack([np.stack([x[groups == g][:, :2].sum(0) for g in names])
                             for x in (c, counts["published"])])  # fmt: skip
            drawn = both[:, picks].sum(2)
            gap = drawn[0, :, 0] / drawn[0, :, 1] - drawn[1, :, 0] / drawn[1, :, 1]
            now = both.sum(1)
            made["rise"][arm] = [100 * float(v) for v in (
                now[0, 0] / now[0, 1] - now[1, 0] / now[1, 1],
                *np.quantile(gap, [0.025, 0.975]))]  # fmt: skip
    write_whole(OUT, made)
    return made


def figures() -> None:
    import matplotlib.pyplot as plt

    from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY
    from htr_tables.experiments.partition_report import finish, plain

    found = read(OUT)["readers"]
    kinds = {"1887 to 1892": "Riksarkivet\n1887–1892",
             "other Riksarkivet volumes": "Riksarkivet\n1654–1899",
             "Finnish Court Records": "Finnish courts\n1850s–1870s",
             "Älvsborgs lösen": "Älvsborgs lösen\n(described only)"}  # fmt: skip
    arms = {"published": (GREY, "published"), "decoder, half": (BLUE, "half-way"),
            "decoder": ("#eb6834", "trained on dates")}  # fmt: skip
    fig, a = plt.subplots(figsize=(8.5, 3.6), dpi=130)
    for j, (arm, (colour, label)) in enumerate(arms.items()):
        for k, kind in enumerate(kinds):
            v = 100 * found[arm][kind]["letter error rate"]
            a.bar(k + 0.27 * (j - 1), v, 0.25, color=colour, label=label if k == 0 else None)
            a.text(k + 0.27 * (j - 1), v + 0.6, f"{v:.1f}", ha="center", fontsize=8)
    lines_ = [found["published"][k]["lines"] for k in kinds]
    a.set_xticks(range(4), [f"{t}\n{n} lines" for t, n in zip(kinds.values(), lines_, strict=True)],
                 fontsize=9)  # fmt: skip
    a.set_title("Running text: letters wrong, % (lower is better)", loc="left", fontsize=10)
    a.legend(frameon=False, fontsize=9, loc="upper left")
    plain(a)
    a.grid(axis="x", visible=False)
    finish(fig, FIGURES / "forgetting.png")


if __name__ == "__main__":
    if sys.argv[1] == "figures":
        figures()
    elif sys.argv[1] == "read":
        read_lines(sys.argv[2], *([tuple(map(float, sys.argv[3:]))] if sys.argv[3:] else []))
    else:
        import json

        print(json.dumps(results(), indent=1, ensure_ascii=False))
