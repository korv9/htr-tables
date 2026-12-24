"""Sprint 1.5.10.1: what is wrong with a wrong answer: the reader, the picture or the label?

study      benchmark/dates-quality-v1.json, from pictures, stored answers and a reading by eye
figures    docs/figures/dates_quality*.png, cells of DARE only (CC BY 4.0)
gallery    runs/gallery-dates/errors.html, Swedish and Finnish. Must stay on this computer
"""

import html
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from htr_tables import dates
from htr_tables.cell_layout import Look, flags, look, print_of
from htr_tables.date_norm import normalise
from htr_tables.experiments.cell_report import BLUE, FIGURES, GREY
from htr_tables.experiments.date_results import KINDS, finnish, interval, judge, swedish
from htr_tables.experiments.date_study import READERS, SHARE, cells, of, order, picture
from htr_tables.experiments.date_views import CREDIT, GALLERY, given
from htr_tables.experiments.partition_report import finish, plain
from htr_tables.files import read, write_whole

OUT = Path("benchmark/dates-quality-v1.json")
AUDIT = Path("benchmark/dates-audit-v1.json")
FLAGS = ("blank", "shifted", "writing above", "crossed")
# Precision on flagged evaluation cells outside the 120, looked at once: right of looked at.
LOOKED = {"blank": [3, 3], "shifted": [19, 20], "writing above": [18, 20], "crossed": [14, 20]}
CAUSES = {
    "recognition": "signs read wrongly",
    "layout": "signs from another place in the picture",
    "reading order": "right signs in another order",
    "normalisation": "read as written, not understood",
    "crop": "part of the date is not in the picture",
    "annotation": "label differs from what the eye reads",
    "notation": "month as a word in a place for digits, ditto mark, year of four digits",
    "illegible": "the eye cannot read it either",
    "ambiguous": "the eye is not sure",
}


@lru_cache(1)
def looks() -> tuple[Look, ...]:
    return tuple(look(picture(k)) for k in range(len(cells())))


def flagged(k: int) -> tuple[str, ...]:
    return tuple(f for f in flags(looks()[k], SHARE[cells()[k].kind]) if f in FLAGS)


def eye() -> dict[str, list[str]]:
    found: dict[str, list[str]] = read(AUDIT)["cells"]
    return found


def causes(k: int, text: str) -> list[str]:
    """Why an answer is wrong; several may hold. The last four need an eye on the cell."""
    c, seen = cells()[k], eye().get(cells()[k].id)
    v, found = judge(c, text), []
    written, marks = seen or ("", "")
    have, want = dates.digits(text), dates.digits(c.label)
    if v.exact:
        found.append("normalisation")
    elif sorted(have) == sorted(want) and c.kind == "birth":
        found.append("reading order" if have else "recognition")
    elif sum(v.edits):
        found.append("recognition")
    if "writing above" in flagged(k) and len(have) > len(want):
        found.append("layout")
    if {"blank", "shifted"} & set(flagged(k)) or any(m in marks for m in "MEC"):
        found = [f for f in found if f != "recognition"] + ["crop"]
    if c.kind == "birth" and any(x.isalpha() for x in text) and normalise(text, "month day"):
        found.append("notation")
    if seen and "?" not in written and written != c.label and not set(marks) & set("AC"):
        found.append("annotation")
    if "I" in marks:
        found.append("illegible")
    if "A" in marks:
        found.append("ambiguous")
    return found


def study() -> None:
    report: dict[str, Any] = {"flags": {}, "date right by flag": {}, "causes": {}}
    for role in ("development", "evaluation"):
        got = Counter(f for k in of(role) for f in flagged(k))
        for kind in ("birth", "death"):
            some = [k for k in of(role) if cells()[k].kind == kind]
            report["flags"][f"{role}, {kind}"] = {
                "cells": len(some),
                **{f: sum(f in flagged(k) for k in some) for f in FLAGS}}  # fmt: skip
        report["flags"][role] = {"cells": len(of(role)), **got}
    report["precision, looked at"] = LOOKED
    which, seen = of("evaluation"), eye()
    marks = Counter(m for _, s in seen.values() for m in s)
    label = {c.id: c.label for c in cells()}
    clear = {i: v for i, (v, s) in seen.items() if "?" not in v and not set(s) & set("ACI")}
    report["by eye"] = {
        "cells": len(seen), "marks": marks,
        "part not in the picture": sum(bool(set(s) & set("MEC")) for _, s in seen.values()),
        "clear": len(clear), "clear, label differs": sum(v != label[i] for i, v in clear.items()),
        "recall of flags": {f: [sum(f in flagged(k) for k in which
                                    if m in seen.get(cells()[k].id, ["", ""])[1]), marks[m]]
                            for f, m in zip(FLAGS, "EMTS", strict=True)},
    }  # fmt: skip
    for r in READERS:
        s = swedish(r)
        right = s.flag("date")
        row = {}
        for f in (*FLAGS, "none"):
            use = np.array([f in flagged(k) if f != "none" else not flagged(k) for k in which])
            names = [g for g, u in zip(s.groups, use, strict=True) if u]
            row[f] = [int(use.sum()), *interval(right[use], names)]
        report["date right by flag"][r] = row
        wrong = [n for n, v in enumerate(s.verdicts) if not v.date]
        every = Counter(c for n in wrong for c in causes(which[n], s.texts[n]))
        looked = [n for n in wrong if cells()[which[n]].id in seen]
        part = Counter(c for n in looked for c in causes(which[n], s.texts[n]))
        report["causes"][r] = {"wrong": len(wrong), "by program": every, "wrong and seen by eye":
                               len(looked), "of those": part}  # fmt: skip
    prints = np.array([print_of(picture(k)) for k in range(len(cells()))], np.uint64)
    near = sum(int((np.bitwise_count(prints[k + 1 :] ^ prints[k]) <= 3).sum())
               for k in range(len(prints)))  # fmt: skip
    report["near copies, 3 of 64 bits"] = near
    write_whole(OUT, report)
    print({k: report[k] for k in ("flags", "by eye", "date right by flag", "causes")})


def draw_flags(path: Path) -> None:
    """The first four of each flag by hash, and four without any."""
    names = (*FLAGS, "none")
    figure, axes = plt.subplots(len(names), 5, figsize=(9.5, 8.6))
    for row, name in zip(axes, names, strict=True):
        some = [k for k in of("evaluation") if (name in flagged(k) if name != "none"
                                                else not flagged(k))]  # fmt: skip
        for ax in row:
            ax.axis("off")
        for ax, k in zip(row, sorted(some, key=lambda k: order(cells()[k].id)), strict=False):
            n = of("evaluation").index(k)
            ax.imshow(picture(k))
            ax.set_title(f"{cells()[k].label}\nfin: {swedish('fin').texts[n] or '(nothing)'}",
                         loc="left", fontsize=8)  # fmt: skip
        row[0].text(-0.12, 0.5, f"{name}\n(n = {len(some)})", transform=row[0].transAxes,
                    ha="right", va="center", fontsize=10)  # fmt: skip
    figure.supxlabel(f"First by hash. Above each: label and answer. {CREDIT}", fontsize=8,
                     color=GREY)  # fmt: skip
    finish(figure, path)


def draw_groups(path: Path) -> None:
    d = read(OUT)
    figure, axes = plt.subplots(1, 2, figsize=(11.5, 3.3))
    row = d["date right by flag"]["fin"]
    names = [n for n in ("none", *FLAGS) if row[n][0] >= 5]
    for y, name in enumerate(names):
        _, v, low, high = row[name]
        axes[0].plot([100 * low, 100 * high], [y, y], color=BLUE, lw=2)
        axes[0].plot(100 * v, y, "o", color=BLUE, ms=8)
        axes[0].text(100 * v, y - 0.2, f"{100 * v:.0f}", ha="center", fontsize=9)
    axes[0].set_yticks(range(len(names)), [f"{n} (n = {row[n][0]})" for n in names], fontsize=9)
    axes[0].set_ylim(len(names) - 0.5, -0.6)
    axes[0].set_xlim(0, 100)
    axes[0].set_title("fin, Swedish date right by flag, % (95%)", loc="left", fontsize=10)
    c = d["causes"]["fin"]
    found = sorted(c["of those"].items(), key=lambda x: x[1])
    axes[1].barh([k for k, _ in found], [v for _, v in found], 0.6, color=BLUE)
    for y, (_, v) in enumerate(found):
        axes[1].text(v + 0.2, y, str(v), va="center", fontsize=9)
    axes[1].set_title(f"Causes in {c['wrong and seen by eye']} wrong answers of fin seen by eye,"
                      " cells", loc="left", fontsize=10)  # fmt: skip
    for ax in axes:
        plain(ax)
    finish(figure, path)


def figures() -> None:
    draw_flags(FIGURES / "dates_quality_flags.png")
    draw_groups(FIGURES / "dates_quality.png")


def gallery(each: int = 12) -> None:
    from htr_tables.experiments import reading
    from htr_tables.experiments import reading_study as old

    (GALLERY / "img").mkdir(parents=True, exist_ok=True)
    head = ("cell", "input", "truth", "raw answer", "as a date", "cause", "sure", "picture")
    page = [
        "<!doctype html><meta charset='utf-8'><title>Errors</title><style>body{font:15px "
        "system-ui;margin:2rem}img{max-height:110px;max-width:420px}td{padding:4px 12px}"
        "</style><h1>Wrong dates, by cause</h1><p><b>Restricted. Must stay here.</b>"
        " Reader: fin. Causes are guesses by program, some checked by eye.</p>"
    ]
    top = "<table><tr>" + "".join(f"<th>{h}" for h in head) + "</tr>"

    def line(name: str, shown: list[np.ndarray], *texts: str) -> str:
        made = []
        for n, m in enumerate(shown):
            cv2.imwrite(str(GALLERY / f"img/{name}-{n}.jpg"), m[:, :, ::-1])
            made.append(f'<td><img loading="lazy" src="img/{name}-{n}.jpg">')
        return "<tr>" + "".join(made) + "".join(f"<td>{html.escape(t)}" for t in texts) + "</tr>"

    which, s = of("evaluation"), swedish("fin")
    wrong = sorted((n for n, v in enumerate(s.verdicts) if not v.date),
                   key=lambda n: order(cells()[which[n]].id))  # fmt: skip
    for cause, meaning in CAUSES.items():
        some = [n for n in wrong if cause in causes(which[n], s.texts[n])]
        page += [f"<h2>Swedish, {cause}: {meaning} ({len(some)})</h2>", top]
        for n in some[:each]:
            k, a = which[n], looks()[which[n]]
            page.append(line(f"er-{n}", [picture(k), given(k)], cells()[k].label, s.texts[n],
                             str(normalise(s.texts[n], cells()[k].layout)),
                             ", ".join(causes(k, s.texts[n])), f"{s.confidence[n]:.2f}",
                             f"flags {flagged(k)}, ink {a.writing:.3f}, contrast {a.contrast:.0f}, "
                             f"sharpness {a.sharpness:.3f}"))  # fmt: skip
        page.append("</table>")
    f = finnish("fin")
    rows = [k for k in old.of("evaluation") if dates.date_of(old.targets()[k].text)]
    mixed = sorted((n for n, v in enumerate(f.verdicts) if not v.date),
                   key=lambda n: order(old.targets()[rows[n]].id))  # fmt: skip
    _, recipe = old.chosen("fin")
    for kind, meaning in KINDS.items():
        some = [n for n in mixed if f.verdicts[n].kind == kind]
        if some:
            page += [f"<h2>Finnish, {meaning} ({len(some)})</h2>", top]
        for n in some[:each]:
            t = old.targets()[rows[n]]
            (made,) = reading._pictures("", recipe, (t.page, [t.polygon]))
            a = look(made)
            page.append(line(f"ef-{n}", [made, cv2.resize(made, (1024, 192))], t.text, f.texts[n],
                             str(normalise(f.texts[n], "day month year")), kind,
                             f"{f.confidence[n]:.2f}", f"ink {a.writing:.3f}, contrast "
                             f"{a.contrast:.0f}, sharpness {a.sharpness:.3f}"))  # fmt: skip
        page.append("</table>" if some else "")
    (GALLERY / "errors.html").write_text("\n".join(page), encoding="utf-8")


if __name__ == "__main__":
    {"study": study, "figures": figures, "gallery": gallery}[sys.argv[1]]()
