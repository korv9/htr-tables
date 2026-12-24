"""Sprint 1.5.19: occupational titles into HISCO codes by OccCANINE, with and without errors.

lines      Swedish lines that name an occupation, read by `fin`; into runs/1.5.19/
codes      every string of every condition coded by OccCANINE
results    benchmark/occupations-v1.json
figures    docs/figures/occupations.png

This computer only. `HTR_OCCCANINE` is a folder with `histocc` from the makers' repository at
`CODE`, `strikes.xlsx` and, in `site`, pandas, openpyxl and unidecode. Weights are kept in memory.
"""

import hashlib
import io
import json
import os
import re
import sys
import types
import urllib.request
from collections import Counter, defaultdict
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables import dates, outside
from htr_tables.experiments import forgetting, outside_gallery
from htr_tables.experiments.text_study import bare
from htr_tables.files import file_hash, read, write_whole
from htr_tables.outside import Item
from htr_tables.registry import root

RUNS, OUT = Path("runs/1.5.19"), Path("benchmark/occupations-v1.json")
CODE = "c29b7f82e183f5d8a335360a1484b5844245cfc2"
REPO = "Christianvedel/OccCANINE_s2s_mix"
REVISION = "cdfe235658783664ee60524e0b1383071bf99bfc"
WEIGHTS = "c3a98440a94eed29b3a8b8dd50a72de1e946935f7e137789c7d85b65d4e29a3c"
STRIKES = "2f2724755b7627517005fc74acfba03a6a2d7cb490b3591590b8ab03a964c454"
LEVELS, DRAWS, SEED = (0.025, 0.05, 0.1, 0.2, 0.3), 3, 20261224
KINDS = ("random", "as read")
NEAR = 1 / 3
MOST = 300  # lines read
LETTERS = "abcdefghijklmnopqrstuvwxyzåäö"


# --- material ------------------------------------------------------------------------------------


@lru_cache(1)
def strikes() -> dict[str, Counter[str]]:
    """Title, then its codes and how often each was given."""
    import pandas as pd

    file = Path(os.environ["HTR_OCCCANINE"]) / "strikes.xlsx"
    if file_hash(file) != STRIKES:
        raise ValueError("not the table that was approved")
    table = pd.read_excel(file)
    made: dict[str, Counter[str]] = defaultdict(Counter)
    for title, code in zip(table["profession"], table["hisco"], strict=True):
        if isinstance(title, str) and bare(title) and code == code and code > 0:
            made[bare(title)][f"{int(code):05d}"] += 1
    return dict(made)


@lru_cache(1)
def known_words() -> Counter[str]:
    """Single words marked as occupations in the training part of SWENER-1800."""
    import duckdb

    folder = root("swener-1800") / "data"
    rows = duckdb.connect().execute(
        "select text, entity_types, entity_start_chars, entity_end_chars from read_parquet(?)",
        [(folder / "train-00000-of-00001.parquet").as_posix()]).fetchall()  # fmt: skip
    found = Counter(bare(text[a:b]) for text, kinds, starts, ends in rows
                    for k, a, b in zip(kinds, starts, ends, strict=True) if k == "OCC")  # fmt: skip
    return Counter({w: n for w, n in found.items()
                    if n > 1 and len(w) > 3 and w.isalpha()})  # fmt: skip


@lru_cache(1)
def lines() -> tuple[Item, ...]:
    """Lines with a known occupation, drawn by hash, at most twenty of a volume or court."""
    found: dict[str, list[Item]] = defaultdict(list)
    for items in (outside.evaluation(root("ra-ood-lines")),
                  outside_gallery.court(root("finnish-court-500"), 120)):  # fmt: skip
        for i in items:
            if set(bare(i.text).split()) & known_words().keys():
                found[i.source].append(i)
    drawn = [i for s in sorted(found) for i in forgetting._drawn(found[s], 20)]
    return tuple(forgetting._drawn(drawn, MOST))


def read_lines() -> None:
    shown = lines()
    print(
        len(shown), "lines from", len({i.source for i in shown}), "volumes and courts", flush=True
    )
    reader, answers = forgetting._published(), {}
    order = sorted(range(len(shown)), key=lambda k: len(shown[k].text))
    for at in range(0, len(order), 10):
        part = [shown[k] for k in order[at : at + 10]]
        images = []
        for item in part:
            image = cv2.imdecode(np.frombuffer(item.picture, np.uint8), cv2.IMREAD_COLOR)
            assert image is not None
            images.append(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        for item, r in zip(part, reader.read(images), strict=True):
            answers[item.id] = {"truth": item.text, "said": r.text, "sure": r.confidence,
                                "source": f"{item.dataset} {item.source}"}  # fmt: skip
        print(at + len(part), flush=True)
    write_whole(RUNS / "lines.json", answers)


def pieces(truth: str, said: str) -> list[tuple[str, str]]:
    """Each occupation in a line and the letters of the reading that stand at its place."""
    a, b = " ".join(truth.casefold().split()), " ".join(said.casefold().split())
    pairs, at, made = dates.align(a, b), 0, []
    place = []  # for each letter of the truth, where in the pairs
    for k, (x, _) in enumerate(pairs):
        if x:
            place.append(k)
    for word in re.finditer(r"\w+", a):
        at = word.start()
        if word[0] in known_words():
            first, last = place[at], place[word.end() - 1]
            made.append((word[0], "".join(y for _, y in pairs[first : last + 1]).strip()))
    return made


@lru_cache(1)
def real() -> list[tuple[str, str, str]]:
    """Source, true title and title as read."""
    return [(r["source"], t, s) for r in read(RUNS / "lines.json").values()
            for t, s in pieces(r["truth"], r["said"])]  # fmt: skip


# --- errors --------------------------------------------------------------------------------------


@lru_cache(1)
def errors() -> dict[str, list[str]]:
    """What stood in the reading where a letter was read wrong. `+`: letters that were added."""
    made: dict[str, list[str]] = defaultdict(list)
    for r in read(RUNS / "lines.json").values():
        for x, y in dates.align(bare(r["truth"]), bare(r["said"])):
            if x != y:
                made[x or "+"].append(y)
                if x:
                    made["any"].append(y)
    return dict(made)


def spoiled(text: str, share: float, kind: str, rng: np.random.Generator) -> str:
    """Each letter is wrong with the given chance. A result that is empty stays as it was."""
    seen, made = errors(), []
    added = len(seen["+"]) / (len(seen["+"]) + len(seen["any"]))
    for c in text:
        if rng.random() >= share:
            made.append(c)
        elif kind == "random":
            made.append(str(rng.choice([*LETTERS, "", c + str(rng.choice([*LETTERS]))])))
        elif rng.random() < added:
            made.append(c + str(rng.choice(seen["+"])))
        else:
            made.append(str(rng.choice(seen.get(c, seen["any"]))))
    return "".join(made).strip() or text


def near(text: str, known: Sequence[str]) -> str:
    """The nearest title, if near enough."""

    def far(w: str) -> int:
        return sum(x != y for x, y in dates.align(w, text))

    some = [w for w in known if abs(len(w) - len(text)) <= NEAR * max(len(text), 1)]
    if not some:
        return text
    best = min(some, key=lambda w: (far(w), w))
    return best if far(best) <= NEAR * len(text) else text


@lru_cache(1)
def conditions() -> dict[str, list[str]]:
    """Strings of every condition, in the order of `strikes()` or `real()`."""
    titles, pairs = list(strikes()), real()
    made = {"A": titles, "real A": [t for _, t, _ in pairs], "real B": [s for _, _, s in pairs]}
    made["real C"] = [near(s, sorted(known_words())) for s in made["real B"]]
    size = np.array([[sum(x != y for x, y in dates.align(t, s)), len(t)] for _, t, s in pairs])
    share = size[:, 0].sum() / size[:, 1].sum()
    for draw in range(DRAWS):
        rng = np.random.default_rng(SEED + draw)
        made[f"real D {draw}"] = [spoiled(t, share, "as read", rng) for t in made["real A"]]
        for kind in KINDS:
            for level in LEVELS:
                said = [spoiled(t, level, kind, rng) for t in titles]
                name = f"{kind} {level} {draw}"
                made[f"D {name}"] = said
                if level == 0.1:
                    made[f"C {name}"] = [near(s, titles) for s in said]
                    made[f"C- {name}"] = [near(s, [w for w in titles if w != t])
                                          for s, t in zip(said, titles, strict=True)]  # fmt: skip
    return made


# --- codes ---------------------------------------------------------------------------------------


def _model() -> Any:  # noqa: ANN401
    """The makers' program with the pretrained parts it would fetch first left out: their weights
    are replaced by those of OccCANINE anyway."""
    import torch
    import transformers

    sys.modules.setdefault("seaborn", types.ModuleType("seaborn"))  # for their plots
    empty = transformers.CanineModel(transformers.CanineConfig())
    setattr(transformers.CanineModel, "from_pretrained", lambda *_, **__: empty)  # noqa: B010
    words = transformers.CanineTokenizer()
    setattr(transformers.CanineTokenizer, "from_pretrained", lambda *_, **__: words)  # noqa: B010
    import histocc

    url = f"https://huggingface.co/{REPO}/resolve/{REVISION}/"
    with urllib.request.urlopen(url + "pytorch_model.bin", timeout=60) as source:
        data = source.read()
    if hashlib.sha256(data).hexdigest() != WEIGHTS:
        raise ValueError("not the weights that were approved")
    with urllib.request.urlopen(url + "config.json", timeout=60) as source:
        config = json.load(source)
    made = histocc.OccCANINE(skip_load=True, model_type="mix", verbose=False, batch_size=64)
    from histocc.model_assets import Seq2SeqMixerOccCANINE_hub

    net = Seq2SeqMixerOccCANINE_hub(config)
    net.load_state_dict(torch.load(io.BytesIO(data), map_location="cpu", weights_only=True))
    made.model = net.eval()
    return made


def codes() -> None:
    wanted, model = conditions(), _model()
    for how, some in (("flat", list(wanted)), ("greedy", ["A", "real A", "real B"])):
        texts = sorted({t for name in some for t in wanted[name]})
        print(how, len(texts), "strings", flush=True)
        found: dict[str, Any] = {}
        for k in range(0, len(texts), 512):
            part = texts[k : k + 512]
            table = model.predict(part, lang="se", prediction_type=how)
            for t, code in zip(part, table["hisco_1"], strict=True):
                found[t] = str(code).zfill(5) if code == code and code is not None else ""
            print(k + len(part), flush=True)
        write_whole(RUNS / f"codes-{how}.json", found)
    write_whole(RUNS / "conditions.json", wanted)


# --- results -------------------------------------------------------------------------------------


def _drawn(values: np.ndarray, weights: np.ndarray) -> list[float]:
    """Weighted mean in per cent, with its interval over rows."""
    picks = np.random.default_rng(0).integers(0, len(values), (10_000, len(values)))
    many = (values * weights)[picks].sum(1) / weights[picks].sum(1)
    return [100 * float(v) for v in ((values * weights).sum() / weights.sum(),
                                     *np.quantile(many, [0.025, 0.975]))]  # fmt: skip


def results() -> None:
    wanted, truth = read(RUNS / "conditions.json"), strikes()
    said = {how: read(RUNS / f"codes-{how}.json") for how in ("flat", "greedy")}
    weights = np.array([sum(c.values()) for c in truth.values()], float)

    def right(name: str, digits: int = 5, how: str = "flat") -> np.ndarray:
        """For each title the share of its strikes that have the code given to the string."""
        return np.array([sum(n for c, n in codes.items()
                             if c[:digits] == said[how][s][:digits]) / sum(codes.values())
                         for s, codes in zip(wanted[name], truth.values(), strict=True)]
        )  # fmt: skip

    def mean(start: str, digits: int = 5) -> np.ndarray:
        return np.mean([right(f"{start} {d}", digits) for d in range(DRAWS)], 0)

    report: dict[str, Any] = {
        "titles": len(truth), "strikes": int(weights.sum()),
        "correct text": {how: {str(d): _drawn(right("A", d, how), weights) for d in (5, 3, 1)}
                         for how in said},
        "simulated": {k: {str(x): {
            "5 digits": _drawn(mean(f"D {k} {x}"), weights),
            "1 digit": _drawn(mean(f"D {k} {x}", 1), weights),
            "lost": _drawn(right("A") - mean(f"D {k} {x}"), weights)} for x in LEVELS}
            for k in KINDS},
        "lists at 10%": {k: {n: _drawn(mean(f"{c} {k} 0.1") - mean(f"D {k} 0.1"), weights)
                             for n, c in (("whole list", "C"), ("without the true title", "C-"))}
                         for k in KINDS}}  # fmt: skip
    pairs = real()
    groups = np.array([g for g, _, _ in pairs])
    names = sorted(set(groups))
    picks = np.random.default_rng(0).integers(0, len(names), (10_000, len(names)))

    def kept(name: str, digits: int, how: str = "flat") -> np.ndarray:
        return np.array([said[how][a][:digits] == said[how][b][:digits]
                         for a, b in zip(wanted["real A"], wanted[name], strict=True)],
                        float)  # fmt: skip

    def grouped(v: np.ndarray) -> list[float]:
        s = np.array([[v[groups == g].sum(), (groups == g).sum()] for g in names])
        many = s[picks].sum(1)
        return [100 * float(x) for x in (
            v.mean(), *np.quantile(many[:, 0] / many[:, 1], [0.025, 0.975]))]  # fmt: skip

    size = np.array([[sum(x != y for x, y in dates.align(t, s)), len(t)] for _, t, s in pairs])
    drawn = {n: np.mean([kept(f"real D {d}", n) for d in range(DRAWS)], 0) for n in (5, 1)}
    report["real readings"] = {
        "titles": len(pairs), "different": len(set(wanted["real A"])), "groups": len(names),
        "letter error rate": 100 * float(size[:, 0].sum() / size[:, 1].sum()),
        "read without error": 100 * float((size[:, 0] == 0).mean()),
        "same code, 5 digits": {"B as read": grouped(kept("real B", 5)),
                                "B, slower decoder": grouped(kept("real B", 5, "greedy")),
                                "C with list": grouped(kept("real C", 5)),
                                "D simulated": grouped(drawn[5])},
        "same code, 1 digit": {"B as read": grouped(kept("real B", 1)),
                               "D simulated": grouped(drawn[1])},
        "C minus B": grouped(kept("real C", 5) - kept("real B", 5)),
        "B minus D": grouped(kept("real B", 5) - drawn[5]),
        "same code when read wrong": 100 * float(kept("real B", 5)[size[:, 0] > 0].mean()),
    }  # fmt: skip
    write_whole(OUT, report)
    print(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    for extra in ("", "site"):
        sys.path.append(str(Path(os.environ["HTR_OCCCANINE"]) / extra))
    {"lines": read_lines, "codes": codes, "results": results}[sys.argv[1]]()
