"""Sprint 1.5.20: names and occupations of ledger 07393 by published readers. This computer only.

sheets          strips drawn by hash, numbered, to read by eye before any reader has seen them
read READER     the drawn strips; weights are streamed into memory
whole READER    every strip of the column
results         benchmark/ledger-text-v1.json, against the readings by eye
records         runs/1.5.20/persons.jsonl: name, occupation, relation and date of birth of each row
figures         docs/figures/ledger_text.jpg

The scan is CC BY; readings are shown as unverified. Nothing here uses the register.
"""

import hashlib
import json
import re
import sys
import time
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables import readers
from htr_tables.experiments import cloud_data, forgetting, ledger_dates
from htr_tables.experiments.ledger_dates import Strip, _box, folios
from htr_tables.experiments.text_study import bare, edits, words
from htr_tables.files import read, write_whole

RUNS, SEEN = Path("runs/1.5.20"), 60
EYE, OUT = Path("benchmark/ledger-names-by-eye-v1.json"), Path("benchmark/ledger-text-v1.json")
READERS = ("fin", "lion", "tab")
# Written before the name of a person who belongs to the one above.
RELATIONS = ("hustru", "son", "dotter", "barn", "moder", "fader", "syster", "broder", "enka",
             "änka", "piga", "dottern", "hustrun",
             "fosterson", "fosterdotter", "styfson", "styfdotter", "mamsell", "fru")  # fmt: skip


@lru_cache(1)
def strips() -> tuple[Strip, ...]:
    """Column 1 of each row, cut as the dates are."""
    made = []
    for folio, (image, page) in enumerate(folios(), 1):
        for c in sorted((c for c in page.cells if c.col == 0), key=lambda c: c.row):
            x0, y0, x1, y1 = (round(v) for v in _box(c, c))
            x1 = min(x1 + 20, image.shape[1])
            made.append(Strip(folio, c.row + 1, tuple(sorted(c.flags)), image[y0:y1, x0:x1],
                              (x0, y0, x1, y1)))  # fmt: skip
    return tuple(made)


def drawn(most: int = SEEN) -> list[int]:
    """By a hash of the place, so nobody picks."""
    names = [f"name {s.id}" for s in strips()]
    return sorted(range(len(names)), key=lambda k: hashlib.sha256(names[k].encode()).digest())[
        :most
    ]


def inked(s: Strip) -> bool:
    """Something is written: dark strokes over more than one part of the strip. Lines above and
    below reach into it, so only its middle counts."""
    grey = cv2.cvtColor(s.picture, cv2.COLOR_RGB2GRAY)[12:-12, 12:-40]
    dark = grey < np.median(grey) - 45
    return float((dark.sum(0) > 2).mean()) > 0.06  # a ruling is one or two high


def sheets() -> None:
    RUNS.mkdir(parents=True, exist_ok=True)
    tiles = []
    for n, k in enumerate(drawn(), 1):
        shown = strips()[k].picture
        high = round(shown.shape[0] * 1160 / shown.shape[1])
        tile = np.full((high + 8, 1220, 3), 255, np.uint8)
        tile[4 : high + 4, 56:1216] = cv2.resize(shown, (1160, high), interpolation=cv2.INTER_CUBIC)
        cv2.putText(tile, str(n), (4, 50), 0, 1.0, (200, 0, 0), 2)
        tiles.append(tile)
    for part in range(0, SEEN, 12):
        cv2.imwrite(str(RUNS / f"sheet{part // 12 + 1}.png"),
                    np.vstack(tiles[part : part + 12])[:, :, ::-1])  # fmt: skip
    print(len(strips()), "strips")


def _reader(name: str) -> readers.TrOCR:
    if name == "fin":
        return forgetting._published(readers.LONG)
    folder, files = readers.folder_of(name), readers.READERS[name].files
    store, large = cloud_data.ModalStore("models"), "model.safetensors"
    for file in files:
        if file != large and not (folder / file).exists():
            (folder / file).parent.mkdir(parents=True, exist_ok=True)
            (folder / file).write_bytes(store.get(f"readers/{folder.name}/{file}"))
    from safetensors.torch import load

    data = store.get(f"readers/{folder.name}/{large}")
    if hashlib.sha256(data).hexdigest() != files[large]:
        raise ValueError(f"{name}: not the file that was approved")
    return readers.TrOCR(name, state=load(data), longest=readers.LONG)


def read_strips(name: str, every: bool = False) -> None:
    reader, begun, found = _reader(name), time.perf_counter(), {}
    shown = [strips()[k] for k in (range(len(strips())) if every else drawn())]
    for at in range(0, len(shown), 9):
        part = shown[at : at + 9]
        for s, r in zip(part, reader.read([s.picture for s in part]), strict=True):
            found[s.id] = [r.text, r.confidence]
        print(name, at + len(part), f"{time.perf_counter() - begun:.0f} s", flush=True)
    write_whole(RUNS / f"{name}{'-all' if every else ''}.json", found)


# --- persons -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Person:
    """What the words of column 1 say by their order: `Surname, Given names, occupation`, or
    `Relation: Given names`. A guess by rule from an unverified reading."""

    surname: str = ""
    given: str = ""
    occupation: str = ""
    relation: str = ""


def person(text: str) -> Person:
    plain = " ".join(text.split()).strip(" ,.-")
    first = re.match(r"(\w+)\s*[:.]?\s*(.*)", plain)
    if first and first[1].casefold() in RELATIONS:
        given, _, rest = first[2].partition(",")
        return Person("", given.strip(), rest.strip(" ,.-"), first[1].casefold())
    parts = [p.strip(" .-") for p in plain.split(",") if p.strip(" .-")]
    if len(parts) < 2:
        return Person(given="".join(parts))
    small = next((k for k, p in enumerate(parts) if k and p[:1].islower()), len(parts))
    return Person(parts[0], " ".join(parts[1:small]), ", ".join(parts[small:]))


FIELDS = ("relation", "names", "occupation")


def known(row: dict[str, Any]) -> str:
    return " ".join(row[f] for f in FIELDS if row[f])


def results() -> None:
    eye = read(EYE)["strips"]
    whole = {k: v for k, v in eye.items() if known(v) and "?" not in known(v)}
    empty = [k for k, v in eye.items() if not known(v)]
    report: dict[str, Any] = {
        "strips": len(eye), "read whole by eye": len(whole), "blank": len(empty),
        "struck through": sum(v["struck"] for v in whole.values()), "readers": {}}  # fmt: skip
    for name in READERS:
        said = {k: v[0] for k, v in read(RUNS / f"{name}.json").items()}
        assert said.keys() == eye.keys()
        made: dict[str, Any] = {"blank strips with text": sum(bool(bare(said[k])) for k in empty)}
        for part, struck in (("all", None), ("clean", False), ("struck through", True)):
            some = [k for k, v in whole.items() if struck is None or v["struck"] == struck]
            wrong = np.array([[edits(bare(known(eye[k])), bare(said[k])), len(bare(known(eye[k])))]
                              for k in some])  # fmt: skip
            kinds: dict[str, list[bool]] = {f: [] for f in FIELDS}
            persons = 0
            for k in some:
                sizes = [len(eye[k][f].split()) for f in FIELDS]
                marks = [ok for _, _, ok in words(known(eye[k]), said[k])]
                assert len(marks) == sum(sizes), k
                for f, at, n in zip(FIELDS, np.cumsum([0, *sizes]), sizes, strict=False):
                    kinds[f] += marks[at : at + n]
                p = person(said[k])
                persons += [bare(x) for x in (p.relation, f"{p.surname} {p.given}",
                    p.occupation)] == [bare(eye[k][f]) for f in FIELDS]  # fmt: skip
            low, high = np.quantile(
                (lambda w: w[..., 0].sum(1) / w[..., 1].sum(1))(
                    wrong[np.random.default_rng(0).integers(0, len(some), (10_000, len(some)))]),
                [0.025, 0.975])  # fmt: skip
            made[part] = {
                "strips": len(some),
                "letter error rate": [float(wrong[:, 0].sum() / wrong[:, 1].sum()), low, high],
                "whole strips right": int((wrong[:, 0] == 0).sum()),
                "persons with every field right": persons,
                "words right": {f: [len(o), sum(o)] for f, o in kinds.items() if o}}  # fmt: skip
        report["readers"][name] = made
    write_whole(OUT, report)
    print(json.dumps(report, indent=1, ensure_ascii=False))


def records(reader: str) -> None:
    """One line per row with writing. Values, source and doubt stay apart."""
    said = read(RUNS / f"{reader}-all.json")
    dates = {}
    for file in sorted((ledger_dates.RUNS / "htrflow").glob("*.records.jsonl")):
        for line in file.read_text("utf-8").splitlines():
            r = json.loads(line)
            dates[f"{r['page_id']}-r{r['row']:02d}"] = r
    lines = []
    for s in strips():
        born = dates.get(s.id, {})
        if not born.get("raw_text"):
            continue  # no date of birth: a blank row, or one that waits for a person
        text, sure = said[s.id]
        lines.append(json.dumps({
            "id": s.id, "document": "SE/SSA/0032, ledger 07393", "folio": s.folio, "row": s.row,
            "text": text, "person": asdict(person(text)), "text confidence": round(sure, 4),
            "text polygon": s.box, "birth": born.get("raw_text"),
            "birth confidence": born.get("confidence"), "flags": s.flags,
            "models": {"text": f"{reader}@{readers.READERS[reader].revision[:8]}",
                       "date": born.get("reader")},
            "status": "unverified"}, ensure_ascii=False))  # fmt: skip
    (RUNS / "persons.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(len(lines), "persons")


if __name__ == "__main__":
    if sys.argv[1] in ("read", "whole"):
        for each in sys.argv[2:]:
            read_strips(each, sys.argv[1] == "whole")
    elif sys.argv[1] == "records":
        records(sys.argv[2])
    else:
        {"sheets": sheets, "results": results}[sys.argv[1]]()
