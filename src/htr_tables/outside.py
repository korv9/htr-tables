"""Read the datasets fetched by `acquire`, straight from their packed files. Nothing is unpacked.

Each reader yields `Item`s: a picture with what the source says is written there. What kind of
truth that is differs by source and is said in docs/datasets/acquisitions.md.
"""

import csv
import io
import json
import re
import struct
import tarfile
import xml.etree.ElementTree as ET
import zipfile
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

DITTO = '"'


@dataclass(frozen=True)
class Item:
    dataset: str
    id: str
    source: str  # the volume, as far as it is known
    period: str
    text: str
    picture: bytes  # as stored, or a PNG made of a part of a page


def volume_of(file: str) -> tuple[str, str]:
    """`1887-1892_A0002409_eval_lines_1.parquet` is volume A0002409 from 1887-1892."""
    found = re.fullmatch(r"(\d{4}(?:-\d{4})?)_(\w+?)_eval_lines_\d+\.parquet", file)
    if not found:
        raise ValueError(f"unexpected file name: {file}")
    return found[2], found[1]


def parquet(dataset: str, path: Path, source: str, period: str) -> Iterator[Item]:
    import duckdb

    con = duckdb.connect()
    con.execute("set memory_limit = '1GB'")
    rows = con.execute("select image.bytes, transcription from read_parquet(?)", [path.as_posix()])
    number = 0
    while part := rows.fetchmany(200):
        for picture, text in part:
            yield Item(dataset, f"{path.stem}:{number}", source, period, text or "", picture)
            number += 1


def evaluation(folder: Path) -> Iterator[Item]:
    for path in sorted(folder.glob("*.parquet")):
        yield from parquet("ra-ood-lines", path, *volume_of(path.name))


def ransom(folder: Path) -> Iterator[Item]:
    # The file does not say which volume a line is from, and gives no year. The tax was for the
    # ransoms of 1571 and 1613.
    path = folder / "alvsborgs_losen_lines_1.parquet"
    yield from parquet("ra-alvsborgs-losen", path, "not stated", "1571 or 1613 onwards")


def pieces(data: bytes) -> Iterator[tuple[str, bytes]]:
    """The whole files in a piece cut out of a ZIP archive. The cut ones at both ends are left."""
    at = data.find(b"PK\x03\x04")
    while at >= 0 and at + 30 <= len(data) and data[at : at + 4] == b"PK\x03\x04":
        flags, how = struct.unpack_from("<HH", data, at + 6)
        crc, packed, whole, named, extra = struct.unpack_from("<IIIHH", data, at + 14)
        start = at + 30 + named + extra
        if start > len(data):
            return
        name = data[at + 30 : at + 30 + named].decode("utf-8")
        more, k = data[at + 30 + named : start], 0
        while k + 4 <= len(more):  # sizes of 64 bits
            tag, size = struct.unpack_from("<HH", more, k)
            if tag == 1 and packed == 0xFFFFFFFF:
                whole, packed = struct.unpack_from("<QQ", more, k + 4)
            k += 4 + size
        if flags & 8:
            raise ValueError("a ZIP written as a stream cannot be read in pieces")
        body = data[start : start + packed]
        if len(body) < packed:
            return
        made = zlib.decompress(body, -15) if how == 8 else body
        if len(made) != whole or zlib.crc32(made) != crc:
            raise ValueError(f"damaged: {name}")
        yield name, made
        at = start + packed


def dare_labels(archive: Path) -> dict[tuple[str, str], tuple[str, str]]:
    """(folder of the cells, page): (date, "train" or "test"). A page has one cell per folder."""
    found: dict[tuple[str, str], tuple[str, str]] = {}
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            fits = re.search(r"swedish-records-\w+-dates/labels/(train|test)/(\S+)\.csv$", name)
            if fits:
                rows = csv.reader(io.StringIO(z.read(name).decode("utf-8")))
                next(rows)
                found |= {(fits[2], page): (date, fits[1]) for page, date in rows}
    return found


def dare(folder: Path, labels: Path) -> Iterator[Item]:
    """Training cells only. `,-,-,` means an empty cell; a ditto mark stands for "as above"."""
    known = dare_labels(labels)
    for path in sorted(folder.glob("*.zippart")):
        for name, picture in pieces(path.read_bytes()):
            if not name.endswith(".jpg"):
                continue
            kind, page = name.split("/")[-2:]
            date, part = known.get((kind, page), ("", "unlabelled"))
            if part == "train":
                yield Item("dare-swedish", f"{kind}/{page}", page.split("_")[0], "1918-1920",
                           date, picture)  # fmt: skip


def polygon(points: str) -> np.ndarray:
    return np.array([[float(v) for v in p.split(",")] for p in points.split()], float)


def lines_of(xml: bytes) -> tuple[str, list[tuple[str, str, str, np.ndarray]]]:
    """Name of the picture and its lines: id, kind of region, text and outline."""
    tree = ET.fromstring(xml)
    space = {"p": tree.tag[1:].split("}")[0]}
    page = tree.find("p:Page", space)
    if page is None:
        raise ValueError("no page")
    made = []
    for region in page.iter(f"{{{space['p']}}}TextRegion"):
        kind = re.search(r"type:\s*([\w-]+)", region.get("custom", ""))
        for line in region.findall("p:TextLine", space):
            text = line.find("p:TextEquiv/p:Unicode", space)
            outline = line.find("p:Coords", space)
            if outline is not None and outline.get("points"):
                made.append((line.get("id", ""), kind[1] if kind else region.get("type", ""),
                             (text.text or "") if text is not None else "",
                             polygon(outline.get("points", ""))))  # fmt: skip
    return page.get("imageFilename", ""), made


def cut(image: np.ndarray, outline: np.ndarray, margin: int = 6) -> bytes:
    """The box around a line, as PNG. Neighbouring lines are not masked."""
    height, width = image.shape[:2]
    x0, y0 = np.maximum(outline.min(0) - margin, 0).astype(int)
    x1, y1 = np.minimum(outline.max(0) + margin, [width, height]).astype(int)
    if x1 <= x0 or y1 <= y0:
        raise ValueError("a line outside its page")
    return cv2.imencode(".png", image[y0:y1, x0:x1], [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tobytes()


def birth_index(folder: Path) -> list[dict[str, str]]:
    """The index of the training part of SHIBR. It is written in Latin-1."""
    with zipfile.ZipFile(folder / "Train/train/index-train.csv.zip") as z:
        text = z.read("index-train.csv").decode("latin-1")
    return list(csv.DictReader(io.StringIO(text)))


def birth_pages(folder: Path) -> list[Path]:
    chosen = json.loads((folder / "selection.json").read_text(encoding="utf-8"))["files"]
    return [folder / name for name in chosen]


def unpacked(path: Path) -> bytes:
    """Kaggle sends each file as a ZIP with that file alone, under the name of the file."""
    data = path.read_bytes()
    if not data.startswith(b"PK\x03\x04"):
        return data
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        (name,) = z.namelist()
        return z.read(name)


def members(archive: Path) -> Iterator[tuple[str, bytes]]:
    """The files of a packed archive in their order, read once."""
    with tarfile.open(archive, "r|gz") as tar:
        for member in tar:
            if member.isfile() and (file := tar.extractfile(member)):
                yield member.name, file.read()
