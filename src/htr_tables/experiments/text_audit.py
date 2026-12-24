"""What do the transcribed cells hold? Counts only, no model. Writes `benchmark/text-1.5.6.json`.

Three parts of the Finnish release have text: training pages, development pages and the extra
volumes of Pielavesi. The sealed test pages are not opened. No text is written out, only counts.
"""

import hashlib
import json
import re
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.benchmark import read_manifest
from htr_tables.experiments.common import at_once, quiet_worker
from htr_tables.page2013 import read_page

DATA = Path("data/finnish-migration")
PARTS = {"training": "training-set", "development": "development-set", "Pielavesi": "pielavesi"}
DITTO = re.compile(r'(?:["”“,.\s]+|d[:.]?o\.?|ditt?o\.?|d\.?)', re.IGNORECASE)
DAY = re.compile(r"(\d{1,2})\.?\s?/\s?(\d{1,2})(?!\d)")
CLASSES = ("date", "number", "words", "words and digits", "ditto mark", "dash", "unreadable")
# Which variable a column holds in the ruled part of the three volumes, read from their headings.
VARIABLES = {
    "mko6": {0: "village", 1: "number", 2: "number", 3: "name", 4: "date", 5: "parish",
             6: "number", 7: "number", 8: "date"},
    "mko7": {0: "month", 1: "number", 2: "name", 3: "number", 4: "number", 5: "date", 6: "parish",
             8: "marital status", 9: "occupation", 10: "date", 11: "parish", 12: "number",
             13: "remark"},
    "mko44-45": {0: "month", 1: "number", 2: "number", 3: "name", 4: "number", 5: "number",
                 6: "date", 7: "parish", 9: "marital status", 10: "occupation", 11: "parish",
                 12: "number", 13: "remark"},
}  # fmt: skip


def plain(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def kind_of(text: str) -> str:
    s = plain(text)
    if DITTO.fullmatch(s):
        return "ditto mark"
    if not s.strip("-–— ."):
        return "dash"
    if not s.strip("? ."):
        return "unreadable"
    letters, digits = any(c.isalpha() for c in s), any(c.isdigit() for c in s)
    if DAY.search(s) and not letters:
        return "date"
    if letters:
        return "words and digits" if digits else "words"
    return "number"


def date_shape(text: str) -> str:
    """Day and month alone, or with what kind of year."""
    s = plain(text)
    m = DAY.search(s)
    if not m:
        return "other"
    rest = (s[: m.start()] + " " + s[m.end() :]).strip(" .:_-")
    if not rest:
        return "day and month"
    if '"' in rest:
        return "day, month and ditto mark"
    return {4: "with year of four digits", 2: "with year of two digits"}.get(
        len(re.sub(r"[^\d?]", "", rest)), "other")  # fmt: skip


def possible(text: str) -> bool:
    m = DAY.search(plain(text))
    return m is None or (1 <= int(m[1]) <= 31 and 1 <= int(m[2]) <= 12)


def _page(job: tuple[Path, Path | None]) -> list[dict[str, Any]]:
    """Transcribed cells of one page. The crop is hashed to find copies and is not kept."""
    file, image = job
    grey = None
    if image is not None:
        grey = cv2.imdecode(np.fromfile(image, np.uint8), cv2.IMREAD_GRAYSCALE)
    page, found = read_page(file), []
    for t, table in enumerate(page.tables):
        columns = len({c.col for c in table.cells})
        for c in table.cells:
            if not c.text or not c.text.strip():
                continue
            shape = np.array(c.polygon, float)
            low, high = np.maximum(shape.min(0), 0).astype(int), shape.max(0).astype(int)
            crop = grey[low[1] : high[1], low[0] : high[0]] if grey is not None else np.zeros(0)
            found.append({
                "page": file.stem, "table": t, "columns": columns, "col": c.col, "row": c.row,
                "text": c.text, "place": tuple(shape.ravel().tolist()),
                "size": (high - low).tolist(),
                "crop": hashlib.sha256(np.ascontiguousarray(crop).tobytes()).hexdigest()
                if crop.size else ""})  # fmt: skip
    return found


def cells(part: str) -> tuple[list[dict[str, Any]], int]:
    images = {p.stem: p for p in (DATA / "images").rglob("*.jpg")}
    # The folder of the test split is never listed here.
    files = sorted((DATA / "annotations" / PARTS[part]).rglob("*.xml"))
    if part != "Pielavesi":
        split = {"training": "train", "development": "dev"}[part]
        known = {r.page_id for r in read_manifest() if r.split == split}
        files = [f for f in files if f.stem in known]
    with ProcessPoolExecutor(at_once(8), initializer=quiet_worker) as pool:
        done = list(pool.map(_page, [(f, images.get(f.stem)) for f in files], chunksize=4))
    return [c for page in done for c in page], len(files)


def describe(rows: Sequence[dict[str, Any]], pages: int) -> dict[str, Any]:
    text = [r["text"] for r in rows]
    kinds = [kind_of(t) for t in text]
    same = Counter(plain(t) for t in text)
    dates = [t for t, k in zip(text, kinds, strict=True) if k == "date"]
    crops = Counter(r["crop"] for r in rows if r["crop"])
    places = Counter((r["page"], r["place"]) for r in rows)
    per_page = Counter(r["page"] for r in rows)
    clean = [t for t, k in zip(text, kinds, strict=True)
             if "?" not in t and k in CLASSES[:4]]  # fmt: skip
    return {
        "pages": pages,
        "pages with text": len(per_page),
        "volumes with text": len({r["page"].rsplit("_", 1)[0] for r in rows}),
        "cells with text": len(text),
        "characters": sum(len(plain(t)) for t in text),
        "words": sum(len(plain(t).split(" ")) for t in text),
        "different characters": len(set("".join(map(plain, text)))),
        "different strings": len(same),
        "strings seen once": sum(n == 1 for n in same.values()),
        "share of the 100 most common strings": round(
            sum(n for _, n in same.most_common(100)) / len(text), 4),
        "content": {k: kinds.count(k) for k in CLASSES},
        "cells with ?": sum("?" in t for t in text),
        "cells with a ditto mark": sum('"' in t for t in text),
        "cells of several lines": sum("\n" in t.strip() for t in text),
        "cells with a letter": sum(any(c.isalpha() for c in t) for t in text),
        "cells with å, ä or ö": sum(bool(re.search("[åäöÅÄÖ]", t)) for t in text),
        "dates": dict(Counter(date_shape(t) for t in dates).most_common()),
        "dates that cannot be, read as day/month": sum(not possible(t) for t in dates),
        "same place twice": sum(n - 1 for n in places.values()),
        "same pixels twice": sum(n - 1 for n in crops.values()),
        "readable and not a mark": len(clean),
        "median characters of those": float(np.median([len(plain(t)) for t in clean])),
        "median size, pixels": np.median([r["size"] for r in rows], axis=0).tolist(),
        "most cells on one page": max(per_page.values()),
    }  # fmt: skip


def main() -> None:
    result: dict[str, Any] = {}
    records = {r.page_id: r for r in read_manifest()}
    for part in PARTS:
        rows, pages = cells(part)
        entry = result[part] = describe(rows, pages)
        if part == "Pielavesi":
            ruled = []
            for r in rows:
                volume = r["page"].rsplit("_", 1)[0].split("_")[-1]
                form = 14 if volume != "mko6" else 8
                if r["columns"] >= form and "\n" not in r["text"].strip():
                    ruled.append((VARIABLES[volume].get(r["col"], "other"), r["text"]))
            entry["in the ruled parts, by variable"] = {
                v: {"cells": sum(a == v for a, _ in ruled),
                    "readable and not a mark": sum(
                        a == v and "?" not in t and kind_of(t) in CLASSES[:4] for a, t in ruled),
                    "different strings": len({plain(t) for a, t in ruled if a == v})}
                for v in sorted({a for a, _ in ruled})}  # fmt: skip
            continue
        who = [records[r["page"]] for r in rows]
        entry["material"] = dict(Counter(w.material for w in who))
        entry["source groups"] = len({w.group_id for w in who})
        if part == "training":
            entry["fold"] = {str(k): v for k, v in sorted(Counter(w.fold for w in who).items())}
            tables = Counter((r["page"], r["table"]) for r in rows)
            entry["tables with text"] = len(tables)
            entry["columns with text"] = len({(r["page"], r["table"], r["col"]) for r in rows})
            largest = Counter(w.group_id for w in who).most_common(10)
            entry["share of the ten largest groups"] = round(sum(n for _, n in largest)
                                                             / len(rows), 4)  # fmt: skip
    text = json.dumps(result, indent=1, ensure_ascii=False) + "\n"
    Path("benchmark/text-1.5.6.json").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
