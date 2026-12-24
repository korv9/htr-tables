"""Pictures of Sprint 1.5.10: what the readers were given, what they answered, what was meant.

sheet      72 evaluation cells without labels or answers, to be read by eye (extension 1.5.10, D4)
figures    docs/figures/dates_*.png. Cells of DARE (CC BY 4.0), or drawn ones, and no others
gallery    runs/gallery-dates/index.html: Swedish, Finnish and ARDIS. Must stay on this computer
"""

import html
import json
import sys
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from htr_tables import date_norm
from htr_tables.crops import cut
from htr_tables.experiments.cell_report import FIGURES, GREY
from htr_tables.experiments.date_results import KINDS, OUT, finnish, swedish
from htr_tables.experiments.date_study import (
    CHOICE,
    CUTS,
    EYE,
    READERS,
    RUNS,
    boxes,
    cells,
    of,
    opened,
    order,
    picture,
)
from htr_tables.experiments.partition_report import finish, plain
from htr_tables.experiments.reading_figures import COLOUR, NAME, invented_cells
from htr_tables.files import read

GALLERY = Path("runs/gallery-dates")
CREDIT = "Cells: DARE, Dahl et al., doi.org/10.5281/zenodo.17589563, CC BY 4.0; scaled"
SETS = {"swedish": "Swedish, DARE", "finnish": "Finnish, folds 2 and 3"}
WRONG, RIGHT = 48, 24
INPUT = (1024, 192)  # width and height of what `fin` and `lion` see
EACH = 2  # examples of a kind


def hashed() -> list[int]:
    """Evaluation cells by the hash of their name, as places in the list of answers."""
    which = of("evaluation")
    return sorted(range(len(which)), key=lambda n: order(cells()[which[n]].id))


def chosen() -> list[int]:
    """Cells of the sheet in a mixed order. Which are wrong is not shown."""
    which, right = of("evaluation"), [v.date for v in swedish("fin").verdicts]
    picked = [n for n in hashed() if not right[n]][:WRONG]
    picked += [n for n in hashed() if right[n]][:RIGHT]
    return sorted(picked, key=lambda n: order("sheet" + cells()[which[n]].id))


def sheet() -> None:
    tiles = []
    for number, n in enumerate(chosen(), 1):
        made = cv2.resize(picture(of("evaluation")[n]), (300, 270), interpolation=cv2.INTER_AREA)
        tile = np.full((296, 306, 3), 255, np.uint8)
        tile[24:294, 3:303] = made
        cv2.putText(tile, str(number), (4, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (200, 0, 0), 2)
        tiles.append(tile)
    for part in range(3):
        rows = [np.hstack(tiles[k : k + 6]) for k in range(24 * part, 24 * part + 24, 6)]
        cv2.imwrite(str(RUNS / f"sheet{part + 1}.png"), np.vstack(rows)[:, :, ::-1])


def given(k: int) -> np.ndarray:
    """What `fin` and `lion` see of a cell: cut and stretched."""
    part, recipe = CUTS[read(CHOICE)["fin"]]
    made = cut(picture(k), np.array(boxes(k, part)[0]).reshape(4, 2), recipe)
    if made is None:
        raise ValueError("an empty box")
    return cv2.resize(made, INPUT, interpolation=cv2.INTER_LINEAR)


# --- public figures ------------------------------------------------------------------------------


def examples() -> dict[str, list[int]]:
    """By the rule of extension 1.5.10, part E, and two whose picture or label is at fault."""
    which = of("evaluation")
    right = np.array([[v.date for v in swedish(r).verdicts] for r in READERS])
    count, eye = right.sum(0), read(EYE)["cells"]
    found: dict[str, list[int]] = defaultdict(list)
    for n in hashed():
        c = cells()[which[n]]
        form = "date of birth" if c.kind == "birth" else "date of death"
        name = {0: "all wrong", 3: "all right"}.get(int(count[n]), "readers differ")
        if len(found[f"{form}, {name}"]) < EACH:
            found[f"{form}, {name}"].append(n)
        seen = eye.get(c.id, c.label)
        doubt = "part of the date is missing" if "?" in seen else "label and eye disagree"
        if seen != c.label and len(found[doubt]) < EACH and not any(n in f for f in found.values()):
            found[doubt].append(n)
    return dict(sorted(found.items()))


def draw_examples(path: Path) -> None:
    rows = [(name, n) for name, found in examples().items() for n in found]
    half = (len(rows) + 1) // 2
    figure, axes = plt.subplots(half, 6, figsize=(15, 1.32 * half),
                                width_ratios=(1, 2.7, 2.6) * 2)  # fmt: skip
    for ax in axes.ravel():
        ax.axis("off")
    for place, (name, n) in enumerate(rows):
        k = of("evaluation")[n]
        a, b, c = axes[place % half, 3 * (place // half) : 3 * (place // half) + 3]
        a.imshow(picture(k))
        b.imshow(given(k))
        b.set_title(name, loc="left", fontsize=9)
        c.text(0, 0.98, f"label   {cells()[k].label}", fontsize=10, va="top", family="monospace")
        for line, r in enumerate(READERS, 1):
            got, ok = swedish(r).texts[n], swedish(r).verdicts[n].date
            c.text(0, 0.98 - 0.25 * line, f"{r:<7} {got or '(nothing)'}  {'✓' if ok else '✗'}",
                   fontsize=10, va="top", family="DejaVu Sans Mono")  # fmt: skip
    for ax in axes[0, [0, 3]]:
        ax.set_title("cell", loc="left", fontsize=9)
    figure.supxlabel(f"{CREDIT}. Middle: the input of fin and lion.", fontsize=9, color=GREY)
    finish(figure, path)


def draw_datasets(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.6), width_ratios=(1, 1.35))
    for i, s in enumerate(SETS):
        for j, r in enumerate(READERS):
            v, low, high = (100 * x for x in d[s][r]["date"])
            y = i + 0.24 * (j - 1)
            axes[0].plot([low, high], [y, y], color=COLOUR[r], lw=2)
            axes[0].plot(v, y, "o", color=COLOUR[r], ms=8, label=NAME[r] if not i else None)
            axes[0].text(high + 1.5, y, f"{v:.0f}", va="center", fontsize=9)
    axes[0].set_yticks(range(2), list(SETS.values()))
    axes[0].set_title("Whole date right, % (95%)", loc="left", fontsize=10)
    forms = [(s, f) for s in SETS for f in d[s]["fin"]["by form"]]
    for i, (s, f) in enumerate(forms):
        for j, r in enumerate(READERS):
            _, v, low, high = d[s][r]["by form"][f]
            y = i + 0.24 * (j - 1)
            axes[1].plot([100 * low, 100 * high], [y, y], color=COLOUR[r], lw=2)
            axes[1].plot(100 * v, y, "o", color=COLOUR[r], ms=6)
    axes[1].set_yticks(range(len(forms)), [
        f"{s[:2].upper()}: {f} (n = {d[s]['fin']['by form'][f][0]:,})" for s, f in forms
    ], fontsize=8.5)  # fmt: skip
    axes[1].set_title("By what is written, % (95%)", loc="left", fontsize=10)
    for ax in axes:
        ax.set_xlim(0, 100)
        ax.invert_yaxis()
        plain(ax)
    axes[1].legend(
        *axes[0].get_legend_handles_labels(), frameon=False, fontsize=9, loc="upper left"
    )
    finish(figure, path)


def draw_confusion(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(9.5, 4.6), sharey=True)
    for ax, s in zip(axes, SETS, strict=True):
        n = np.array(d[s]["fin"]["confusion"], float)[:10]
        share = 100 * n / n.sum(1, keepdims=True)
        ax.imshow(share, cmap="Blues", vmin=0, vmax=20)
        for i in range(10):
            for j in range(11):
                if share[i, j] >= 0.5:
                    ax.text(j, i, f"{share[i, j]:.0f}", ha="center", va="center", fontsize=8,
                            color="white" if share[i, j] > 12 else "#191919")  # fmt: skip
        ax.set_xticks(range(11), [*"0123456789", "lost"], fontsize=8.5)
        ax.set_yticks(range(10), [*"0123456789"], fontsize=8.5)
        ax.set_title(SETS[s], loc="left", fontsize=10)
        ax.set_xlabel("read by fin, % of the digit written")
        for side in ax.spines.values():
            side.set_visible(False)
    axes[0].set_ylabel("written")
    finish(figure, path)


def draw_kinds(d: dict[str, Any], path: Path) -> None:
    kinds = [k for k in KINDS if k != "right"]
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.8), sharey=True)
    for ax, s in zip(axes, SETS, strict=True):
        for j, r in enumerate(READERS):
            row = d[s][r]
            share = [100 * row["kinds"][k] / row["cells"] for k in kinds]
            ax.barh(np.arange(len(kinds)) + 0.27 * (j - 1), share, 0.25, color=COLOUR[r], label=r)
        ax.set_yticks(range(len(kinds)), [KINDS[k] for k in kinds], fontsize=9)
        ax.set_title(f"{SETS[s]}: wrong dates, % of all cells", loc="left", fontsize=10)
        plain(ax)
    axes[0].invert_yaxis()
    axes[0].legend(frameon=False, fontsize=9)
    finish(figure, path)


def draw_trust(d: dict[str, Any], path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.6))
    for ax, s in zip(axes, SETS, strict=True):
        ax.plot([0.3, 1], [30, 100], color=GREY, lw=1, ls="--")
        ax.text(0.33, 38, "as sure as right", fontsize=8.5, color=GREY)
        for r in READERS:
            points = [(c, 100 * a) for n, c, a in d[s][r]["calibration"]["bins"].values() if n > 9]
            ax.plot(*zip(*points, strict=True), "o-", color=COLOUR[r], lw=2, ms=6, label=r)
        ax.set_xlim(0.3, 1)
        ax.set_ylim(0, 100)
        ax.set_xlabel("confidence of the reader (steps with ten cells or more)", fontsize=9)
        ax.set_title(f"{SETS[s]}: whole date right, %", loc="left", fontsize=10)
        plain(ax)
    axes[0].legend(frameon=False, fontsize=9)
    finish(figure, path)


def draw_two(path: Path) -> None:
    """The two tasks side by side. The Finnish pictures may not be shown, so that one is drawn."""
    first = [next(n for n in hashed() if cells()[of("evaluation")[n]].kind == k
                  and all(swedish(r).verdicts[n].date for r in READERS))
             for k in ("birth", "death")]  # fmt: skip
    image, corners = invented_cells()
    x0, y0 = corners.min(0).astype(int)
    x1, y1 = corners.max(0).astype(int)
    shown = [(picture(of("evaluation")[first[0]]), "Swedish: year | day/month"),
             (picture(of("evaluation")[first[1]]), "Swedish: month word | day"),
             (image[y0:y1, x0:x1], "Finnish: day/month year (drawn)")]  # fmt: skip
    figure, axes = plt.subplots(1, 3, figsize=(10, 2.7))
    for ax, (made, name) in zip(axes, shown, strict=True):
        ax.imshow(made)
        ax.set_title(name, loc="left", fontsize=10)
        ax.axis("off")
    figure.supxlabel(CREDIT, fontsize=8, color=GREY)
    finish(figure, path)


def figures() -> None:
    d = json.loads(OUT.read_text(encoding="utf-8"))
    draw_examples(FIGURES / "dates_examples.png")
    draw_two(FIGURES / "dates_two_kinds.png")
    for name, draw in (("datasets", draw_datasets), ("confusion", draw_confusion),
                       ("kinds", draw_kinds), ("trust", draw_trust)):  # fmt: skip
        draw(d, FIGURES / f"dates_{name}.png")


# --- local gallery -------------------------------------------------------------------------------


def _row(name: str, made: Sequence[np.ndarray], cellsof: Sequence[str]) -> str:
    shown = []
    for k, m in enumerate(made):
        file = f"img/{name}-{k}.jpg"
        cv2.imwrite(str(GALLERY / file), m[:, :, ::-1])
        shown.append(f'<td><img loading="lazy" src="{file}"></td>')
    return f"<tr>{''.join(shown)}{''.join(f'<td>{c}</td>' for c in cellsof)}</tr>"


def _answer(text: str, right: bool) -> str:
    return f"{'✓' if right else '✗'} {html.escape(text) or '<i>nothing</i>'}"


def gallery(each: int = 8) -> None:
    """The first of every kind of outcome of `fin`, by hash, with all three answers."""
    from htr_tables.experiments import reading
    from htr_tables.experiments import reading_study as old
    from htr_tables.experiments.date_ardis import LOCAL, sample
    from htr_tables.registry import root

    (GALLERY / "img").mkdir(parents=True, exist_ok=True)
    head = "".join(f"<th>{h}</th>" for h in ("cell", "input", "truth", *READERS))
    page = [
        "<!doctype html><meta charset='utf-8'><title>Dates</title><style>body{font:15px "
        "system-ui;margin:2rem}img{max-height:110px;max-width:420px}td{padding:4px 12px}"
        "</style><h1>Dates across datasets</h1><p><b>Restricted. Must stay on this computer."
        "</b> Swedish cells: DARE, CC BY 4.0. Finnish cells and ARDIS may not be shared.</p>"
    ]
    which = of("evaluation")
    for kind in KINDS:
        found = [n for n in hashed() if swedish("fin").verdicts[n].kind == kind][:each]
        page.append(f"<h2>Swedish: {KINDS[kind]}</h2><table><tr>{head}</tr>")
        for n in found:
            c, k = cells()[which[n]], which[n]
            truth = " or ".join(date_norm.written(c.truth, c.layout)[:2])
            page.append(_row(f"se-{n}", [picture(k), given(k)], [
                f"{c.label}<br><small>{html.escape(truth)}</small>",
                *(_answer(swedish(r).texts[n], swedish(r).verdicts[n].date)
                  for r in READERS)]))  # fmt: skip
        page.append("</table>")
    rows = [k for k in old.of("evaluation") if date_norm.date_of(old.targets()[k].text)]
    mixed = sorted(range(len(rows)), key=lambda n: order(old.targets()[rows[n]].id))
    _, recipe = old.chosen("fin")
    for kind in KINDS:
        found = [n for n in mixed if finnish("fin").verdicts[n].kind == kind][:each]
        if not found:
            continue
        page.append(f"<h2>Finnish: {KINDS[kind]}</h2><table><tr>{head}</tr>")
        for n in found:
            t = old.targets()[rows[n]]
            (made,) = reading._pictures("", recipe, (t.page, [t.polygon]))
            page.append(_row(f"fi-{n}", [made, cv2.resize(made, INPUT)], [
                html.escape(t.text),
                *(_answer(finnish(r).texts[n], finnish(r).verdicts[n].date)
                  for r in READERS)]))  # fmt: skip
        page.append("</table>")
    if LOCAL.exists():
        got = read(LOCAL)
        page.append("<h2>ARDIS years</h2><table><tr><th>cell<th>year<th>lion<th>ctc</tr>")
        for n, r in list(enumerate(sample()))[::9]:
            page.append(_row(f"ar-{n}", [opened(root("ardis") / r["path"])], [
                r["year"], *(html.escape(got[x]["texts"][n]) if x in got else "–"
                             for x in ("lion", "ctc"))]))  # fmt: skip
        page.append("</table>")
    (GALLERY / "index.html").write_text("\n".join(page), encoding="utf-8")
    print(GALLERY / "index.html", len(page), "parts")


if __name__ == "__main__":
    {"sheet": sheet, "figures": figures, "gallery": gallery}[sys.argv[1]]()
