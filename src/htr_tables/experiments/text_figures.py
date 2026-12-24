"""Figures of Sprints 1.5.18 to 1.5.21: words read, mended, searched for and coded.

readers, search, codes    docs/figures/text_readers.png, spotting.png, occupations.png: numbers only
ledger                    docs/figures/ledger_text.jpg, an open scan with its credit
gallery                   runs/1.5.18/gallery*.png: cells and readings, for this computer only
"""

import hashlib
import sys
from typing import Any

import cv2
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from htr_tables.crops import cut
from htr_tables.experiments import (
    cloud_data,
    ledger_text,
    occupation_study,
    spotting,
    text_study,
)
from htr_tables.experiments import reading_study as study
from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY, ORANGE
from htr_tables.experiments.partition_report import finish, plain
from htr_tables.experiments.text_study import bare
from htr_tables.files import read
from htr_tables.registry import load

GREEN = "#1baf7a"
NAMES = {"development": "38 volumes,\nall kinds", "name": "Names", "village": "Villages",
         "parish": "Parishes", "marital status": "Marital status",
         "occupation": "Occupations"}  # fmt: skip


def readers() -> None:
    d = read(text_study.OUT)
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.5, 4.3))
    looks = {"fin": (BLUE, "fin"), "lion": (GREEN, "Swedish Lion"),
             "tab": (ORANGE, "tablecell-htr"), "ctc": (GREY, "PyLaia")}  # fmt: skip
    kinds = list(NAMES)
    for r, (colour, label) in looks.items():
        x = [100 * d["readers"][r][k]["letter error rate"] for k in kinds]
        left.scatter(x, range(len(kinds)), color=colour, s=60, label=label, zorder=3)
    left.set_xlim(0, 60)
    left.set_title("Letters read wrong, %", loc="left", fontsize=11)
    left.legend(frameon=False, fontsize=9, loc="center right")
    for y, k in enumerate(kinds):
        row = d["lists"].get(k)
        if row is None:
            right.scatter(100 * d["readers"]["fin"][k]["whole cells right"], y, color=GREY, s=60)
            continue
        a, b = 100 * row["right as read"], 100 * row["careful"]["right"]
        right.plot([a, b], [y, y], color="#c9c8c2", lw=3, zorder=1)
        right.scatter(a, y, color=GREY, s=60, zorder=3, label="as read" if not y else None)
        right.scatter(b, y, color=BLUE, s=60, zorder=4,
                      label="with a list, careful" if not y else None)  # fmt: skip
        right.text(101, y, f"{100 * row['true text on the list']:.0f}%", va="center", fontsize=9)
    right.text(101, -0.62, "on the list", fontsize=9)
    right.set_xlim(0, 100)
    right.set_title("Whole cells right, %, reader `fin`", loc="left", fontsize=11)
    right.legend(frameon=False, fontsize=9, loc="lower left")
    for ax in (left, right):
        ax.set_yticks(range(len(kinds)), [NAMES[k] for k in kinds] if ax is left else [])
        ax.set_ylim(len(kinds) - 0.5, -0.8)
        plain(ax)
    finish(fig, FIGURES / "text_readers.png")


def search() -> None:
    d = read(spotting.OUT)["kinds"]
    fig, (left, right) = plt.subplots(1, 2, figsize=(10.5, 3.6))
    looks = (("S", GREEN, "string among readings"), ("T", BLUE, "reading among readings"),
             ("E fin", ORANGE, "picture among pictures"))  # fmt: skip
    for y, k in enumerate(spotting.KINDS):
        for name, colour, label in looks:
            _, v, low, high = d[k][f"mAP {name}"]
            left.plot([low, high], [y, y], color=colour, lw=2, alpha=0.5)
            left.scatter(v, y, color=colour, s=60, zorder=3, label=None if y else label)
        one = d[k]["one reading for many"]["T"]
        n = one["judged cells"]
        a, b = (100 * one[w] / n for w in ("right by the reader alone", "of them right"))
        right.plot([a, b], [y, y], color="#c9c8c2", lw=3, zorder=1)
        right.scatter(a, y, color=GREY, s=60, zorder=3, label=None if y else "the reader alone")
        right.scatter(b, y, color=BLUE, s=60, zorder=4,
                      label=None if y else "a person reads each word once")  # fmt: skip
        right.text(101, y, f"{one['read by a person']} read,\n{n} judged", va="center", fontsize=8)
    left.set_xlim(60, 100)
    left.set_title("Finding the same word again, mAP in %", loc="left", fontsize=11)
    right.set_xlim(40, 100)
    right.set_title("Cells with the right text, %", loc="left", fontsize=11)
    for ax in (left, right):
        ax.set_yticks(range(4), [NAMES[k] for k in spotting.KINDS] if ax is left else [])
        ax.set_ylim(4.1, -0.6)
        ax.legend(frameon=False, fontsize=8, loc="lower left", ncols=3 if ax is left else 2,
                  columnspacing=0.8, handletextpad=0.1)  # fmt: skip
        plain(ax)
    finish(fig, FIGURES / "spotting.png")


def codes() -> None:
    d = read(occupation_study.OUT)
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    levels = [0.0, *occupation_study.LEVELS]
    start = d["correct text"]["flat"]
    for digits, key, style in (("5", "5 digits", "o-"), ("1", "1 digit", "o--")):
        for kind, colour in (("as read", BLUE), ("random", ORANGE)):
            v = np.array([start[digits], *(d["simulated"][kind][str(x)][key]
                                           for x in occupation_study.LEVELS)])  # fmt: skip
            x = 100 * np.array(levels)
            ax.plot(
                x,
                v[:, 0],
                style,
                color=colour,
                lw=2,
                ms=5,
                label=f"{key}, errors {'as `fin` makes them' if kind == 'as read' else kind}",
            )
            if digits == "5":
                ax.fill_between(x, v[:, 1], v[:, 2], color=colour, alpha=0.1, lw=0)
    ax.set_ylim(0, 100)
    ax.set_xlabel("letters wrong in the title, % (simulated)", fontsize=9)
    ax.set_title("Strikes that get the right HISCO code, %", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    plain(ax)
    finish(fig, FIGURES / "occupations.png")


def gallery(each: int = 5) -> None:
    """For each kind: cells `fin` read right and wrong, drawn by hash. Restricted pictures."""
    known, said = text_study.targets(), text_study.answers()
    _, recipe = study.chosen("fin")
    font = ImageFont.truetype("DejaVuSans.ttf" if sys.platform != "win32" else "arial.ttf", 15)
    pages: dict[Any, np.ndarray] = {}
    tiles = []
    for kind in NAMES:
        for good in (True, False):
            some = [k for k, t in enumerate(known) if t.kind == kind
                    and (bare(t.text) == bare(said["fin"][k][0])) == good]  # fmt: skip
            some.sort(key=lambda k: hashlib.sha256(repr(known[k].place).encode()).digest())
            for k in some[:each]:
                t = known[k]
                if (t.dataset, t.page) not in pages:
                    path = cloud_data.allowlist(t.dataset)[t.page]["path"]
                    image = cv2.imread(str(cloud_data.SOURCE[t.dataset] / path))
                    assert image is not None
                    pages[t.dataset, t.page] = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
                crop = cut(pages[t.dataset, t.page], np.array(t.polygon).reshape(4, 2), recipe)
                assert crop is not None
                tile = Image.new("RGB", (1180, 74), "white")
                shown = Image.fromarray(crop)
                shown.thumbnail((400, 70))
                tile.paste(shown, (170, 2))
                pen = ImageDraw.Draw(tile)
                pen.text((4, 24), f"{kind}\n{'right' if good else 'WRONG'}", "black", font)
                pen.text((580, 2), "true  " + t.text, "black", font)
                for n, r in enumerate(("fin", "lion", "tab")):
                    pen.text((580, 20 + 17 * n), f"{r}  {said[r][k][0]}  {said[r][k][1]:.2f}",
                             "#444444", font)  # fmt: skip
                tiles.append(np.array(tile))
    half = len(tiles) // 2
    for n, part in enumerate((tiles[:half], tiles[half:]), 1):
        Image.fromarray(np.vstack(part)).save(text_study.RUNS / f"gallery{n}.png")


def ledger(most: int = 14) -> None:
    """The first strips with writing, in the order drawn by hash: nobody chose them."""
    eye, by = read(ledger_text.EYE)["strips"], {s.id: s for s in ledger_text.strips()}
    said = {r: read(ledger_text.RUNS / f"{r}.json") for r in ledger_text.READERS}
    font, tiles = ImageFont.truetype("arial.ttf", 19), []
    for k in [k for k, v in eye.items() if ledger_text.known(v)][:most]:
        tile = Image.new("RGB", (1500, 84), "white")
        shown = Image.fromarray(by[k].picture)
        shown = shown.resize(
            (760, round(shown.height * 760 / shown.width)), Image.Resampling.BICUBIC
        )
        tile.paste(shown, (0, 4))
        pen = ImageDraw.Draw(tile)
        true = ledger_text.known(eye[k])
        for n, (name, text) in enumerate((("eye", true), *((r, said[r][k][0]) for r in said))):
            good = bare(text) == bare(true) and n > 0
            pen.text((775, 1 + 20 * n), name, "#777777", font)
            pen.text((825, 1 + 20 * n), text or "(nothing)",
                     "#0b7a4b" if good else "black", font)  # fmt: skip
        tiles.append(np.array(tile))
    foot = Image.new("RGB", (1500, 30), "white")
    credit = load()["rotemansarkivet"]["citation"] + " Cut and enlarged. Green: as read by eye"
    ImageDraw.Draw(foot).text((0, 4), credit, "#777777", font)
    Image.fromarray(np.vstack([*tiles, np.array(foot)])).save(
        FIGURES / "ledger_text.jpg", quality=82)  # fmt: skip


if __name__ == "__main__":
    {"readers": readers, "search": search, "codes": codes, "gallery": gallery, "ledger": ledger}[
        sys.argv[1]
    ]()
