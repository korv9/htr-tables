"""Sprint 1.5.18: names, titles, occupations and places in cells, by four published readers.

prepare    the list of pages for the cloud and the cells to read
results    benchmark/text-v1.json, totals only
figures    docs/figures/text*.png, totals; pictures only in runs/1.5.18/

Truth never leaves this computer with the pictures.
"""

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import Any

import numpy as np

from htr_tables import dates
from htr_tables.benchmark import read_manifest
from htr_tables.experiments import cloud_data, reading, worker
from htr_tables.experiments import reading_study as study
from htr_tables.experiments.date_layout import pair
from htr_tables.experiments.text_audit import DATA, PARTS, VARIABLES, _page, kind_of, plain
from htr_tables.files import file_hash, read, write_whole

RUNS, OUT = Path("runs/1.5.18"), Path("benchmark/text-v1.json")
EXTRA = "finnish-images-extra"
READERS = ("fin", "lion", "ctc", "tab")
VARIABLE = ("name", "parish", "village", "marital status", "occupation")
MARKS = " .,:;-–—\"'”“"
# First words of name cells that say what a person is, whole or as the clerks shortened them.
TITLES = re.compile(
    r"(piika|pigan?|pg|renki|renkipoika|drg|drgn|dg|dr|dreng(en)?|dräng(en)?|poika|pojke|pka|pk|"
    r"tytär|tytärp|tyttö|tyt|tr|trtr|ttr|son|sn|snt|dotter|inh|inhyses|bn|bonden?|bde|landbo?|"
    r"waim|waimo|vaimo?|hu|hustru?|leski|enka|enk|ent|fd|"
    r"torp\w*|trp\w*|talo\w*|tal|talp|lois\w*|loinen|lampuo\w*|lamp\w*|lmp|mäkit\w*|"
    r"itsellinen|itsell\w*|its|löysä|lösp|lösk|lös|työm\w*|tm|arb\w*|asevelvolli\w*|"
    r"palv\w*|spl\w*|spld|utr|handl\w*|kaup\w*|neiti|mademoiselle|fröken|mamsell|"
    r"suutari\w*|leipuri|karvari|nahkuri|pehtori|färgaren?|farmaceut|insinöri)",
    re.IGNORECASE)  # fmt: skip


@dataclass(frozen=True)
class Target:
    dataset: str
    page: int  # row in the list of that dataset
    polygon: tuple[float, ...]
    text: str
    kind: str  # variable of the column, or `development`
    volume: str
    group: str

    @property
    def place(self) -> tuple[Any, ...]:
        return (self.dataset, self.page, *self.polygon)


def bare(text: str) -> str:
    return " ".join(w for t in plain(text).casefold().split() if (w := t.strip(MARKS)))


def readable(text: str) -> bool:
    return "\n" not in text.strip() and "?" not in text and any(c.isalpha() for c in text)


def prepare() -> None:
    base, rows = cloud_data.SOURCE[EXTRA], []
    for f in sorted((base / "additional-data-pielavesi").rglob("*.jpg")):
        rows.append((f.relative_to(base).as_posix(), f.stat().st_size, file_hash(f)))
    with cloud_data.ALLOWED[EXTRA].open("w", encoding="utf-8", newline="") as out:
        table = csv.writer(out, lineterminator="\n")
        table.writerow(("path", "bytes", "sha256"))
        table.writerows(rows)
    known = read(cloud_data.SUMMARY)
    known[EXTRA] = {"version": cloud_data.dataset_version(cloud_data._rows(EXTRA)),
                    "files": len(rows), "bytes": sum(r[1] for r in rows),
                    "sha256 of the list": file_hash(cloud_data.ALLOWED[EXTRA])}  # fmt: skip
    write_whole(cloud_data.SUMMARY, known)
    made = targets()
    print(len(rows), "pages;", Counter(t.kind for t in made))


@lru_cache(1)
def targets() -> tuple[Target, ...]:
    """Never opens the folder of the test split."""
    where = {d: {PurePosixPath(r["path"]).stem: k for k, r in enumerate(cloud_data.allowlist(d))}
             for d in (reading.IMAGES, EXTRA)}  # fmt: skip
    records, made = {r.page_id: r for r in read_manifest() if r.split == "dev"}, []
    parts: tuple[str, ...] = ("development", "Pielavesi")
    for part in parts:
        for file in sorted((DATA / "annotations" / PARTS[part]).rglob("*.xml")):
            if part == "development" and file.stem not in records:
                continue
            volume = file.stem.rsplit("_", 1)[0]
            for c in _page((file, None)):
                if not readable(c["text"]) or not bare(c["text"]):
                    continue
                if part == "development":
                    kind, group, data = part, records[file.stem].group_id, reading.IMAGES
                else:
                    form = volume.split("_")[-1]
                    if c["row"] == 0 or c["columns"] < (8 if form == "mko6" else 14):
                        continue  # printed heading, or another table
                    kind = VARIABLES[form].get(c["col"], "other")
                    if kind not in VARIABLE or not kind_of(c["text"]).startswith("words"):
                        continue
                    group, data = "pielavesi", EXTRA
                if file.stem in where[data]:
                    shape = tuple(round(float(v), 1) for v in c["place"])
                    made.append(Target(data, where[data][file.stem], shape, plain(c["text"]),
                                       kind, volume, group))  # fmt: skip
    return tuple(made)


def plan_of(name: str) -> tuple[worker.Job, ...]:
    """`text-read-long` reads again with `lion`, which was cut off after 32 letters at first."""
    jobs = []
    for reader in READERS if name == "text-read" else ("lion",):
        variant, recipe = study.chosen("fin" if reader == "tab" else reader)
        variant = "long" if reader == "lion" else variant
        for data in (reading.IMAGES, EXTRA):
            places = [(t.page, t.polygon) for t in targets() if t.dataset == data]
            label = cloud_data.dataset_version(cloud_data.allowlist(data))
            jobs.append(worker.Job("read-cells", {
                "reader": reader, "variant": variant, "recipe": asdict(recipe), "dataset": data,
                "images": label, "pages": next(reading.split(places, 10**6))}))  # fmt: skip
    return tuple(jobs)


# --- scoring -------------------------------------------------------------------------------------


@lru_cache(1)
def answers() -> dict[str, list[list[Any]]]:
    """Text and confidence of every target, by reader."""
    found: dict[str, dict[Any, Any]] = defaultdict(dict)
    for file in sorted(Path("runs/cloud").glob("text-read-*/jobs/*.json")):
        row = read(file)
        args = row["job"]["args"]
        if args["reader"] == "lion" and args["variant"] != "long":
            continue
        places = [(args["dataset"], k, *p) for k, ps in args["pages"] for p in ps]
        found[args["reader"]] |= dict(zip(places, row["value"]["cells"], strict=True))
    return {r: [found[r][t.place] or ["", 0.0, 0.0] for t in targets()]
            for r in READERS if r in found}  # fmt: skip


def words(truth: str, said: str) -> list[tuple[str, str, bool]]:
    """Each true word, its kind, and whether it is read at its place."""
    raw = [w.strip(MARKS) for w in plain(truth).split() if w.strip(MARKS)]
    a, b = [w.casefold() for w in raw], bare(said).split()
    right = {k for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
             for k in range(m.a, m.a + m.size)}  # fmt: skip
    title = len(raw) > 1 and bool(TITLES.fullmatch(raw[0]))
    return [(w, "title" if k == 0 and title else "name or place" if w[0].isupper() else "other",
             k in right) for k, w in enumerate(raw)]  # fmt: skip


def rate_gap(a: np.ndarray, b: np.ndarray, groups: Sequence[str]) -> list[float]:
    """Difference of two letter error rates in points, with its interval over groups."""
    names = sorted(set(groups))
    g = np.array(groups)
    sums = [np.stack([x[g == n].sum(0) for n in names]) for x in (a, b)]
    picks = np.random.default_rng(0).integers(0, len(names), (10_000, len(names)))
    drawn = [s[picks].sum(1) for s in sums]
    gap = 100 * (drawn[0][:, 0] / drawn[0][:, 1] - drawn[1][:, 0] / drawn[1][:, 1])
    now = [s.sum(0) for s in sums]
    point = 100 * (now[0][0] / now[0][1] - now[1][0] / now[1][1])
    return [float(point), *map(float, np.quantile(gap, [0.025, 0.975]))]


def edits(truth: str, said: str) -> int:
    return sum(x != y for x, y in dates.align(truth, said))


def letters(which: Sequence[int], texts: Sequence[str]) -> np.ndarray:
    """Edits and letters of each cell."""
    known = targets()
    truth = [bare(known[k].text) for k in which]
    return np.array([[edits(t, bare(texts[k])), len(t)]
                     for k, t in zip(which, truth, strict=True)])  # fmt: skip


def whole(which: Sequence[int], texts: Sequence[str]) -> np.ndarray:
    return np.array([bare(targets()[k].text) == bare(texts[k]) for k in which])


# --- lists of words ------------------------------------------------------------------------------


@lru_cache(64)
def _table(others: tuple[str, ...]) -> tuple[np.ndarray, np.ndarray]:
    size = np.array([len(o) for o in others])
    letters = np.zeros((len(others), int(size.max(initial=0))), np.int32)
    for row, o in zip(letters, others, strict=True):
        row[: len(o)] = [ord(c) for c in o]
    return letters, size


def edits_to(text: str, others: Sequence[str]) -> np.ndarray:
    """`edits` from one text to each of many, at once."""
    letters, size = _table(tuple(others))
    steps = np.arange(letters.shape[1] + 1)
    line = np.tile(steps, (len(others), 1))
    for c in text:
        new = line + 1
        new[:, 1:] = np.minimum(new[:, 1:], line[:, :-1] + (letters != ord(c)))
        line = np.minimum.accumulate(new - steps, 1) + steps  # letters added
    return line[np.arange(len(others)), size]


def nearest(text: str, known: Counter[str]) -> tuple[str, float]:
    """The nearest entry, the more common if several, and the distance by the length."""
    order = sorted(known, key=lambda w: (-known[w], w))
    far = edits_to(text, order)
    return order[int(far.argmin())], int(far.min()) / max(len(text), 1)


def mended(which: Sequence[int], got: Sequence[Sequence[Any]]) -> dict[str, list[str]]:
    """Readings after `nearest` and `careful`. The list never holds words of the own volume."""
    known = targets()
    lists, found = {}, {}
    for k in which:
        t = known[k]
        key = (t.volume, t.kind)
        if key not in lists:
            lists[key] = Counter(bare(u.text) for u in known if u.volume != t.volume
                                 and (u.kind == t.kind or t.kind == "development"))  # fmt: skip
        found[k] = nearest(bare(got[k][0]), lists[key])
    listed = {k: bare(known[k].text) in lists[known[k].volume, known[k].kind] for k in which}

    def careful(k: int, limit: float) -> str:
        word, far = found[k]
        return word if far <= 1 / 3 and got[k][1] < limit else bare(got[k][0])

    limits = (0.0, 0.5, 0.7, 0.8, 0.9, 0.95, 1.01)
    chosen = {}
    for volume in sorted({known[k].volume for k in which}):
        others = [k for k in which if known[k].volume != volume]
        chosen[volume] = max(limits, key=lambda x: (sum(
            careful(k, x) == bare(known[k].text) for k in others), -x))  # fmt: skip
    return {"nearest": [found[k][0] for k in which],
            "careful": [careful(k, chosen[known[k].volume]) for k in which],
            "on the list": ["yes" if listed[k] else "no" for k in which],
            "limits": [str(v) for v in chosen.values()]}  # fmt: skip


def results() -> None:
    known, got = targets(), answers()
    texts = {r: [a[0] for a in v] for r, v in got.items()}
    kinds = {k: [i for i, t in enumerate(known) if t.kind == k]
             for k in ("development", *VARIABLE)}  # fmt: skip
    report: dict[str, Any] = {"cells": {k: len(v) for k, v in kinds.items()}, "readers": {}}
    dev = kinds["development"]
    groups = [known[k].group for k in dev]
    report["development groups"] = len(set(groups))
    for r, said in texts.items():
        rows = {}
        for kind, which in kinds.items():
            c, right = letters(which, said), whole(which, said)
            parts = [w for k in which for w in words(known[k].text, said[k])]
            nordic = np.array([bool(re.search("[åäö]", known[k].text.lower())) for k in which])
            rows[kind] = {
                "letter error rate": float(c[:, 0].sum() / c[:, 1].sum()),
                "whole cells right": float(right.mean()),
                "right with å, ä, ö": float(right[nordic].mean()),
                "right without": float(right[~nordic].mean()),
                "words right": {n: [len(s), float(np.mean(s))]
                                for n in ("title", "name or place", "other")
                                if (s := [ok for _, w, ok in parts if w == n])}}  # fmt: skip
        report["readers"][r] = rows
    general = min((r for r in texts if r != "tab"),
                  key=lambda r: report["readers"][r]["development"]["letter error rate"]
                  )  # fmt: skip
    report["best general reader"] = general
    base = letters(dev, texts[general])
    report["letter error rate, minus the best general reader"] = {
        r: rate_gap(letters(dev, said), base, groups)
        for r, said in texts.items() if r != general}  # fmt: skip
    best = min(texts, key=lambda r: report["readers"][r]["development"]["letter error rate"])
    report["lists"] = {"reader": best}
    for kind, which in kinds.items():
        if len({known[k].volume for k in which}) < 2:  # no other volume to take words from
            continue
        made = mended(which, got[best])
        truth = [bare(known[k].text) for k in which]
        before, on = whole(which, texts[best]), np.array(made["on the list"]) == "yes"
        listing: dict[str, Any] = {
            "true text on the list": float(on.mean()), "right as read": float(before.mean()),
                "limits": sorted(set(made["limits"]))}  # fmt: skip
        for way in ("nearest", "careful"):
            after = np.array([a == b for a, b in zip(truth, made[way], strict=True)])
            names = [known[k].group if kind == "development" else known[k].volume for k in which]
            listing[way] = {**pair(after, before, names), "right": float(after.mean()),
                         "broken, not on the list": int((before & ~after & ~on).sum())}  # fmt: skip
        report["lists"][kind] = listing
    write_whole(OUT, report)
    print(json.dumps(report, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    {"prepare": prepare, "results": results}[sys.argv[1]]()
