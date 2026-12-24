"""A local page that shows real documents beside what the methods made of them.

    python -m htr_tables.experiments.gallery        writes runs/gallery/index.html

RESTRICTED. It shows Finnish pages and ARDIS pictures, which may not be redistributed. It is
written to an ignored folder and must stay there. Nothing is computed anew except the ward ledger:
other answers are stored results of earlier sprints. Examples are drawn by rank or by a fixed seed,
not by eye. The sealed test set is not opened, and no register value is shown.
"""

import argparse
import csv
import html
import shutil
from collections.abc import Callable, Sequence
from pathlib import Path

import cv2
import numpy as np

from htr_tables.contracts import Table
from htr_tables.registry import load, ready, root

OUT = Path("runs/gallery")
GREEN, BLUE, RED, ORANGE = (23, 138, 0), (224, 125, 37), (71, 70, 236), (48, 114, 244)  # BGR
WIDE = 1500
STYLE = """
body{font:15px/1.5 system-ui,sans-serif;margin:0 auto;max-width:1500px;padding:24px;color:#1f2328;
background:#fff} nav a{margin-right:14px} h2{margin-top:48px;border-top:1px solid #d8dce0;
padding-top:16px} figure{margin:16px 0} img{max-width:100%;border:1px solid #d8dce0}
figcaption{color:#4a525a;max-width:90ch} .cells{display:flex;flex-wrap:wrap;gap:12px}
.cell{border:1px solid #d8dce0;padding:8px;width:250px} .cell img{max-height:110px;border:0}
dl{display:grid;grid-template-columns:auto 1fr;gap:0 10px;margin:6px 0 0;font-size:13px}
dt{color:#4a525a} dd{margin:0;overflow-wrap:anywhere} .warn{background:#fff4e5;padding:10px 14px;
border-left:4px solid #b54708} table{border-collapse:collapse} td,th{border:1px solid #d8dce0;
padding:4px 8px;text-align:left;vertical-align:top}
"""


def tag(name: str, text: str) -> str:
    return f"<{name}>{html.escape(text)}</{name}>"


class Page:
    """Collects sections, and writes the pictures they use."""

    def __init__(self, out: Path) -> None:
        self.out = out
        self.parts: list[str] = []
        self.names: list[str] = []
        (out / "img").mkdir(parents=True, exist_ok=True)
        self.count = 0

    def section(self, name: str, text: str) -> None:
        self.names.append(name)
        self.parts.append(f'<h2 id="s{len(self.names)}">{html.escape(name)}</h2>{tag("p", text)}')

    def save(self, image: np.ndarray, width: int = WIDE) -> str:
        self.count += 1
        if image.shape[1] > width:
            size = (width, round(image.shape[0] * width / image.shape[1]))
            image = cv2.resize(image, size, interpolation=cv2.INTER_AREA)
        name = f"img/{self.count:03d}.jpg"
        done, data = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 88])
        if not done:
            raise ValueError("a picture could not be written")
        (self.out / name).write_bytes(data.tobytes())
        return name

    def figure(self, image: np.ndarray, caption: str) -> None:
        self.parts.append(f'<figure><img src="{self.save(image)}" alt="{html.escape(caption)}">'
                          f"{tag('figcaption', caption)}</figure>")  # fmt: skip

    def cells(self, title: str, cells: Sequence[tuple[np.ndarray, dict[str, str]]]) -> None:
        made = []
        for image, facts in cells:
            rows = "".join(tag("dt", k) + tag("dd", v) for k, v in facts.items())
            made.append(f'<div class="cell"><img src="{self.save(image, 480)}" '
                        f'alt="Cell"><dl>{rows}</dl></div>')  # fmt: skip
        self.parts.append(f"{tag('h3', title)}<div class='cells'>{''.join(made)}</div>")

    def write(self) -> Path:
        links = "".join(f'<a href="#s{k}">{html.escape(n)}</a>'
                        for k, n in enumerate(self.names, 1))  # fmt: skip
        text = (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Research gallery'
                f"</title><style>{STYLE}</style><h1>Research gallery</h1><p class='warn'><b>Local "
                "only.</b> Shows pages and pictures that may not be redistributed. Do not publish, "
                f"send or upload this folder.</p><nav>{links}</nav>{''.join(self.parts)}"
                "</html>")  # fmt: skip
        target = self.out / "index.html"
        target.write_text(text, encoding="utf-8", newline="\n")
        return target


def outline(
    image: np.ndarray, tables: Sequence[Table], colour: tuple[int, int, int], w: int
) -> None:
    for table in tables:
        ring = np.array(table.outline).round().astype(np.int32)
        cv2.polylines(image, [ring], True, colour, w, cv2.LINE_AA)
        for b in table.boundaries:
            ends = np.array([b.top, b.bottom]).round().astype(np.int32)
            cv2.line(image, ends[0].tolist(), ends[1].tolist(), colour, w, cv2.LINE_AA)


def around(image: np.ndarray, polygon: np.ndarray, share: float = 0.35) -> np.ndarray:
    """The cell in its surroundings, outlined."""
    (x0, y0), (x1, y1) = polygon.min(0), polygon.max(0)
    side, tall = share * (x1 - x0), share * (y1 - y0)
    a, b = max(0, int(x0 - side)), max(0, int(y0 - tall))
    part = image[b : int(y1 + tall), a : int(x1 + side)].copy()
    ring = (polygon - [a, b]).round().astype(np.int32)
    cv2.polylines(part, [ring], True, BLUE, 2, cv2.LINE_AA)
    return part


def picture(path: Path) -> np.ndarray:
    image = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("a picture cannot be decoded")
    return image


# --- sections ------------------------------------------------------------------------------------


def datasets(page: Page) -> None:
    page.section("Datasets", "What each dataset is for, and what kind of truth it has. They are "
                 "never pooled into one evaluation.")  # fmt: skip
    rows = "".join(
        "<tr>" + "".join(tag("td", d[k]) for k in ("title", "role", "ground_truth", "publication"))
        + tag("td", ready(n, root(n))[0]) + "</tr>"
        for n, d in load().items())  # fmt: skip
    page.parts.append("<table><tr><th>Dataset</th><th>Role</th><th>Truth</th><th>Publication</th>"
                      f"<th>On this computer</th></tr>{rows}</table>")  # fmt: skip


def finnish_pages(page: Page) -> None:
    from htr_tables.benchmark import read_manifest
    from htr_tables.contracts import Prediction
    from htr_tables.experiments.cell_study import annotated, columns
    from htr_tables.experiments.common import image_files
    from htr_tables.metrics import score_page

    page.section("Finnish pages: table reconstruction", "Green: annotated by people. Blue: M6b-P4, "
                 "out of fold. Training split; the pages at 5, 50 and 95% of all pages of their "
                 "kind, by boundary F1.")  # fmt: skip
    records = [r for r in read_manifest() if r.split == "train"]
    truths, found, files = annotated(), columns()["P4"], image_files(root("finnish-migration"))
    f1 = [score_page(t, Prediction(t.page_id, t.width, t.height, "M6b-P4", "R", f)).f1()
          for t, f in zip(truths, found, strict=True)]  # fmt: skip
    for material in ("printed", "hand-drawn"):
        ranked = sorted((i for i, r in enumerate(records) if r.material == material),
                        key=lambda i: (f1[i], records[i].page_id))  # fmt: skip
        for share in (0.05, 0.5, 0.95):
            i = ranked[int(share * (len(ranked) - 1))]
            image = picture(files[records[i].page_id])
            wide = max(3, image.shape[1] // 500)
            if share == 0.5:
                page.figure(image, f"{records[i].page_id}, {material}. The original.")
            shown = image.copy()
            outline(shown, truths[i].tables, GREEN, 2 * wide)
            outline(shown, found[i], BLUE, wide)
            page.figure(shown, f"{records[i].page_id}, {material}, {share:.0%} by F1: "
                        f"{f1[i]:.2f}. Measured against annotations by people.")  # fmt: skip


def finnish_cells(page: Page, each: int = 12) -> None:
    from htr_tables.experiments import reading_results as results
    from htr_tables.experiments.common import image_files

    page.section("Finnish dates: read cells", "Stored answers of three published readers "
                 "(Sprint 1.5.7), evaluation folds 2 and 3. The outline is the automatic cell. "
                 "Drawn with a fixed seed.")  # fmt: skip
    files = image_files(root("finnish-migration"))
    ours = {r: results.reads(r, "D") for r in ("fin", "lion", "ctc")}
    fin = ours["fin"]
    unsure = np.array(["?" in t.text for t in fin.rows])
    there = np.array([v.polygon is not None for v in fin.links])
    groups = {
        "Right: text, person and variable": fin.right & fin.placed & ~unsure,
        "Failure of the reader: right cell, wrong text": ~fin.right & fin.placed & (fin.iou > 0.75),
        "Failure of the grid: right text, wrong person or variable": fin.right
        & ~fin.placed
        & there,
        "Failure of the grid: poor crop": there & (fin.iou < 0.5),
        "Ambiguous: the annotator could not read a sign": unsure & there,
    }
    rng = np.random.default_rng(158)
    for title, use in groups.items():
        chosen, made = np.flatnonzero(use), []
        for k in rng.permutation(chosen)[:each]:
            t, link = fin.rows[k], fin.links[k]
            polygon = np.array(link.polygon, float).reshape(4, 2)
            facts = {"annotated": t.text} | {n: r.text[k] for n, r in ours.items()}
            facts |= {"sure (fin)": f"{fin.confidence[k]:.2f}", "overlap": f"{link.iou:.2f}",
                      "from": t.id, "status": "annotated by people"}  # fmt: skip
            made.append((around(picture(files[t.id.split(":")[0]]), polygon), facts))
        page.cells(f"{title} ({len(chosen):,} of {len(use):,})", made)


def ward_ledger(page: Page, folio: int = 5, each: int = 10) -> None:
    from htr_tables import ledger
    from htr_tables.fields import from_page
    from htr_tables.profiles import WARD_LEDGER

    data = load()["rotemansarkivet"]
    page.section("Ward ledger 07393", f"{data['citation']} Outlines are ours. Lines found by "
                 "ledger-v3, which was made for this form. Nothing has been read, and no person "
                 "has checked the cells.")  # fmt: skip
    pdf = root("rotemansarkivet") / "rotemansarkivet-78-79.pdf"
    image = ledger.decode(ledger.embedded_images(pdf)[folio])
    page.figure(image, f"Folio {folio}, the original. 41 columns over two openings.")
    seen = ledger.read_page(image, f"07393-f{folio:03d}", "SE_SSA_0032-H07393")
    shown = image[:, :1150].copy()
    for cell in seen.cells:
        ring = np.array(cell.polygon).round().astype(np.int32)
        doubt = (cell.confidence or 0) < 0.8
        cv2.polylines(shown, [ring], True, RED if doubt else BLUE, 1, cv2.LINE_AA)
    page.figure(shown, "Columns 1 to 7. Red: lines in doubt. Consistent lines can still be wrong.")
    records = [r for r in from_page(seen, WARD_LEDGER, "07393", folio, first=1)
               if r.field in ("birth_year", "birth_month", "birth_day")]  # fmt: skip
    groups: dict[str, Callable[[tuple[str, ...]], bool]] = {
        "Birth dates, no flag": lambda f: not f,
        "Possibly two persons on the row": lambda f: "possible_second_entry" in f,
        "Struck through": lambda f: "struck_through" in f,
        "Writing crosses the edge": lambda f: "cut_writing" in f,
    }
    for title, fits in groups.items():
        chosen = [r for r in records if fits(r.flags)]
        step = max(1, len(chosen) // each)
        page.cells(f"{title} ({len(chosen)} of {len(records)} on this folio)", [
            (around(image, np.array(r.polygon)),
             {"row, column": f"{r.row}, {r.column}", "field": r.field or "", "flags":
              ", ".join(r.flags) or "none", "geometry": f"{r.geometry_confidence}",
              "reading": "none made", "status": r.verification_status})
            for r in chosen[::step][:each]])  # fmt: skip


def tax_return(page: Page) -> None:
    from htr_tables import ledger

    page.section("Tax return for 1870", load()["mantalsuppgift-1870"]["citation"] + " Another "
                 "archive series, dated 1869. Not a part of the ledger and not linked to any "
                 "register.")  # fmt: skip
    pdf = root("mantalsuppgift-1870") / "rotemansarkivet-78-79-en-sida.pdf"
    page.figure(ledger.decode(ledger.embedded_images(pdf)[0]), "A free layout, 300 per inch.")


def ardis(page: Page, count: int = 24) -> None:
    page.section("ARDIS: years", "Kusetogullari et al. 2019, doi.org/10.1007/s00521-019-04163-3. "
                 "For research only. Drawn with a fixed seed. Pictures are ready-cut years from "
                 "1891 to 1978: compare their size and background with the ledger.")  # fmt: skip
    folder = root("ardis")
    with (folder / "manifest.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    chosen = np.random.default_rng(158).permutation(len(rows))[:count]
    page.cells(f"{count} of {len(rows):,}", [
        (picture(folder / rows[k]["path"]), {"label": rows[k]["year"], "reading": "not shown",
                                             "status": "label of the makers"})
        for k in chosen])  # fmt: skip


SECTIONS: dict[str, tuple[str | None, Callable[[Page], None]]] = {
    "datasets": (None, datasets),
    "finnish-pages": ("finnish-migration", finnish_pages),
    "finnish-cells": ("finnish-migration", finnish_cells),
    "ledger": ("rotemansarkivet", ward_ledger),
    "tax-return": ("mantalsuppgift-1870", tax_return),
    "ardis": ("ardis", ardis),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("sections", nargs="*", choices=[[], *SECTIONS], help="default: all")
    args = parser.parse_args()
    shutil.rmtree(OUT / "img", ignore_errors=True)  # only what this program wrote
    page = Page(OUT)
    for name in args.sections or SECTIONS:
        needs, make = SECTIONS[name]
        if needs and ready(needs, root(needs))[0] != "ready":
            page.section(name, f"Left out: the dataset {needs} is not on this computer.")
            continue
        try:
            make(page)
        except FileNotFoundError as error:
            page.parts.append(tag("p", f"Left out: a stored result is missing ({error.filename})"))
        print(name, "done", flush=True)
    print(page.write().as_posix(), page.count, "pictures")


if __name__ == "__main__":
    main()
