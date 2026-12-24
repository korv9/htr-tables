"""Tables and figures of `docs/models`, written from the stored results. No number is typed here
except costs, which no result file holds in one place; each names the record it comes from.

write   put the generated parts into the documents and draw the figures
check   fail if a generated part differs from the stored results
"""

import argparse
import json
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

BENCH, DOCS, FIGURES = Path("benchmark"), Path("docs/models"), Path("docs/figures")
PRINTED, DRAWN = "printed", "hand-drawn"
F1, WHOLE = "boundary F1 @2%", "structure right"
COUNT, COLUMNS = "table count right", "column counts right"
METERED, HOUR = 1.6, 0.0473 + 0.008  # as in `cloud.py`: one core and 1 GiB, dollars per hour
UNKNOWN = "not measured"


@dataclass(frozen=True)
class Model:
    name: str
    card: str
    idea: str
    sprint: str
    commit: str
    status: str
    training: str  # dollars or time, with its record
    seconds: float | None  # per page on a processor, median
    cores: int = 1
    record: str = ""  # of the seconds
    label: str = "nested folds"


MODELS = (
    Model("M0", "m0", "Connected rulings are tables", "1.2", "8262ea1", "Superseded by M0+",
          "None", 0.046, 1, "0002"),
    Model("M0+", "m0-plus", "Slanted lines over 32 bands, with rules", "1.2", "8262ea1",
          "Baseline", "None", 0.063, 1, "0010"),
    Model("M1", "m1", "Copy the best annotated reference", "1.3", "1e97775",
          "Superseded by M2-5", "None", 0.182, 1, "0004"),
    Model("M2", "m2", "Let the best references vote", "1.4", "87108d2", "Superseded by M2-5",
          "None", None),
    Model("M2-5", "m2", "Five equal votes", "1.4", "87108d2", "Part of M3 and M6b-P4", "None",
          0.171, 1, "0010"),
    Model("M3", "m3", "Choose M0+ or M2-5 per page", "1.5", "7a2948e",
          "Best method without a network", "Under 1 s", 0.237, 1, "0010"),
    Model("M4a", "m4", "Union of lines", "1.5.1", "35d05e5", "Rejected", "None", None),
    Model("M4b", "m4", "Each line judged alone", "1.5.1", "35d05e5", "Rejected", "None", None),
    Model("M4c", "m4", "Best path through the lines", "1.5.1", "35d05e5",
          "Gate missed; its search is used by M6", "None", 0.26, 1, "0014"),
    Model("M5", "m5", "Learned values for the lines of M4", "1.5.2", "b30af5e", "Rejected",
          "Under 4 min, processor", None),
    Model("M6a", "m6a", "U-Net from scratch", "1.5.2", "b30af5e", "Pilot only",
          "About $0.35 per network", None, label="one fold"),
    Model("M6b", "m6b", "U-Net on a pretrained encoder", "1.5.3", "2f48893",
          "Network of the incumbent", "$0.32 per network", 1.6, 2, "0017"),
    Model("M6b-P1", "m6b-p1", "Rule for dividing tables", "1.5.4", "6fb8493", "Rejected",
          "None", 1.6, 2, "0021"),
    Model("M6b-P2", "m6b-p2", "Whole hypotheses, geometry", "1.5.4", "6fb8493",
          "Fallback without references", "None", 1.6, 2, "0021"),
    Model("M6b-P3", "m6b-p3", "P2 with votes of references", "1.5.4", "6fb8493",
          "Alternative, level with P4", "None", 1.77, 2, "0021"),
    Model("M6b-P4", "m6b-p4", "Regression: one table or two", "1.5.4", "6fb8493",
          "**Incumbent** (experimental)", "Under 1 s, processor", 1.77, 2, "0021"),
    Model("M6b-bands", "m6b-bands", "Second look in 8 to 64 bands", "1.5.4", "6fb8493",
          "Rejected", "None", 1.63, 2, "0023"),
)  # fmt: skip


@dataclass(frozen=True)
class CellPart:
    """A part that comes after the columns. Judged by cells, not by column lines."""

    name: str
    card: str
    idea: str
    status: str


ROWS = (
    CellPart("R0", "rows-rules", "Every clear ruling is a row line", "Reference"),
    CellPart("R1", "rows-rules", "Best chain of rulings with even spacing", "Rejected"),
    CellPart("R2", "rows-rules", "R1, and no writing across a row line",
             "Fallback without training data"),
    CellPart("R3", "rows-r3", "The same chain, evidence weighed by boosted trees",
             "**Baseline for rows**"),
)  # fmt: skip


def read(sprint: str) -> dict[str, Any]:
    result: dict[str, Any] = json.loads((BENCH / f"results-{sprint}.json").read_text("utf-8"))
    return result


def scores() -> dict[str, dict[str, Any]]:
    """Means per method and material, five outer folds. M6a has one fold and is kept apart."""
    result: dict[str, dict[str, Any]] = dict(read("1.5.4")["every method, all five folds"])
    first = read("1.2")["out of fold"]["M0-oof"]
    names = {"mean table IoU": "table IoU", "missing boundaries per page": "missing boundaries",
             "additional boundaries per page": "additional boundaries"}  # fmt: skip
    result["M0"] = {m: {names.get(k, k): v for k, v in first[m].items()} for m in (PRINTED, DRAWN)}
    return result


def shown(row: Mapping[str, Any], key: str, percent: bool = False) -> str:
    if row.get(key) is None:
        return "–"
    return f"{100 * row[key]:.1f}%" if percent else f"{row[key]:.3f}"


def both(row: Mapping[str, Any], key: str, percent: bool = False) -> str:
    return f"{shown(row[PRINTED], key, percent)} / {shown(row[DRAWN], key, percent)}"


def cost(m: Model) -> str:
    if m.seconds is None:
        return UNKNOWN
    return f"${METERED * m.seconds * m.cores * HOUR / 3.6:.3f}"


def table_of_methods() -> str:
    found = scores()
    lines = ["| Method | F1 at 0.5% | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | "
             "Column counts | Number of tables |", "|---|---|---|---|---|---|---|---|"]  # fmt: skip
    for m in MODELS:
        if m.name not in found:
            continue
        row = found[m.name]
        cells = [both(row, f"boundary F1 @{t}%") for t in ("0.5", "1", "2", "3")]
        cells += [both(row, k, True) for k in (WHOLE, COLUMNS, COUNT)]
        lines.append(f"| [{m.name}](cards/{m.card}.md) | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_errors() -> str:
    found = scores()
    lines = ["| Method | Table overlap | Missing lines per page | Extra lines per page | "
             "Pages with tables merged | Pages with tables split |",
             "|---|---|---|---|---|---|"]  # fmt: skip
    for m in MODELS:
        if m.name in found:
            row = found[m.name]
            cells = [both(row, k) for k in ("table IoU", "missing boundaries",
                                            "additional boundaries")]  # fmt: skip
            cells += [both(row, k, True) for k in ("merged", "split")]
            lines.append(f"| {m.name} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_costs() -> str:
    lines = ["| Method | Training | Seconds per page | Cores | Per 1,000 pages, estimated | "
             "Time from |", "|---|---|---:|---:|---:|---|"]  # fmt: skip
    for m in MODELS:
        time = UNKNOWN if m.seconds is None else f"{m.seconds:g}"
        lines.append(f"| {m.name} | {m.training} | {time} | {m.cores if m.seconds else '–'} | "
                     f"{cost(m)} | {m.record or '–'} |")  # fmt: skip
    return "\n".join(lines)


def registry() -> str:
    found = scores()
    lines = ["| Model | Idea | Sprint, commit | Evidence | F1, printed / hand-drawn | "
             "Whole pages | Status |", "|---|---|---|---|---|---|---|"]  # fmt: skip
    for m in MODELS:
        row = found.get(m.name) or pilot(m.name)
        cells = [f"[{m.name}](cards/{m.card}.md)", m.idea, f"{m.sprint}, {m.commit}", m.label,
                 both(row, F1), both(row, WHOLE, True), m.status]  # fmt: skip
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_rows(card: str = "") -> str:
    """Rows on the columns of M6b-P4, five outer folds, end to end."""
    found = read("1.5.5")["macro"]
    lines = ["| Rows | Idea | Row F1 at 0.50 | Row F1 at 0.75 | Correct cells | Linked cells | "
             "Status |", "|---|---|---|---|---|---|---|"]  # fmt: skip
    for r in ROWS:
        if card and r.card != card and r.name != "R2":
            continue
        row = {m: {k: v[m][0] for k, v in found[f"P4 + {r.name}"].items()}
               for m in (PRINTED, DRAWN)}  # fmt: skip
        cells = [f"[{r.name}]({'' if card else 'cards/'}{r.card}.md)", r.idea,
                 both(row, "rows F1 at 0.50"), both(row, "rows F1 at 0.75"),
                 both(row, "correct", True), both(row, "linked", True), r.status]  # fmt: skip
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_row_pilot(card: str = "") -> str:
    """R4 beside R3 on the one fold where R4 exists, on the columns of M6b-P4."""
    found = read("1.5.6")["rows"]["configurations"]
    lines = ["| Rows | Row F1 at 0.50 | Row F1 at 0.75 | Row number right | Correct cells | "
             "Linked cells | Wrong person |", "|---|---|---|---|---|---|---|"]  # fmt: skip
    folder = "" if card else "cards/"
    names = {"P4 + R3": f"[R3]({folder}rows-r3.md)", "P4 + R4": f"[R4]({folder}rows-r4.md)",
             "oracle rows + E: P4": "Annotated rows (`oracle`)"}  # fmt: skip
    for name, label in names.items():
        row = {m: {k: v[m][0] for k, v in found[name].items()} for m in (PRINTED, DRAWN)}
        cells = [label, both(row, "rows F1 at 0.50"), both(row, "rows F1 at 0.75"),
                 *(both(row, k, True) for k in ("row number", "correct", "linked",
                                                "wrong person"))]  # fmt: skip
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_trust() -> str:
    found = read("1.5.5")["trust"]
    lines = ["| Judge | Area under ROC curve | Average precision for wrong cells | "
             "Wrong cells found in the worst 10% | Accepted at a goal of 90% right | "
             "Really right among them |", "|---|---|---|---|---|---|"]  # fmt: skip
    for name in ("row lines", "rule", "logistic", "boosting"):
        flat = {}
        for m in (PRINTED, DRAWN):
            r = found[name][m]
            share, right = r["accepted at"]["90%"]
            flat[m] = {"auc": r["ROC AUC"][0], "ap": r["average precision for wrong"],
                       "worst": r["wrong cells found by reviewing"]["10%"], "share": share,
                       "right": right}  # fmt: skip
        cells = [name, both(flat, "auc"), both(flat, "ap"),
                 *(both(flat, k, True) for k in ("worst", "share", "right"))]  # fmt: skip
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_review() -> str:
    """Orders for checking dates, protocol IR-1."""
    found = json.loads(Path("benchmark/impact-review-v1.json").read_text("utf-8"))
    sets = {"register": "All", "register, silent": "Silent", "swedish": "Swedish"}
    lines = ["| Order | " + " | ".join(f"{t}, {q}%" for t in sets.values() for q in (10, 20))
             + " |", "|---|" + 6 * "---|"]  # fmt: skip
    for s, name in {"B1": "Confidence", "B1+": "Confidence with the rule", "B6": "B6",
                    "B7": "B7", "B8": "Oracle"}.items():  # fmt: skip
        cells = []
        for k in sets:
            row = found[k]["strategies"].get(s)
            for q in ("0.1", "0.2"):
                cells.append(f"{100 * row['budgets'][q]['share found'][0]:.1f}" if row else "–")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "Consequential errors found, %.\n\n" + "\n".join(lines)


def table_of_ledger() -> str:
    """v1 to v3 of the reader made for the ward ledger. Another kind of truth than all above."""
    found = json.loads(Path("benchmark/recovered-1.5.8.json").read_text("utf-8"))["ledger 07393"]
    lines = ["| Version | Folios read | Cells with consistent lines | Row lines, folios 10 and 13: "
             "mean error, over 4 pixels | Row lines, folios 11, 12 and 14: the same |",
             "|---|---|---|---|---|"]  # fmt: skip
    for name in ("v1", "v2", "v3"):
        v = found[name]
        errors = [f"{p['mean']:.1f} pixels, {p['over4']} of {p['n']}"
                  for p in (v["development"], v["evaluation"])]  # fmt: skip
        lines.append(f"| {name} | {v['folios']} of 15 | {v['verified']} of {v['cells']} | "
                     + " | ".join(errors) + " |")  # fmt: skip
    return "\n".join(lines)


TEXT = {"fin": ("read-fin", "TrOCR of the National Archives of Finland", "**Proposed reader**"),
        "lion": ("read-lion", "TrOCR of Riksarkivet, letter by letter", "Not chosen"),
        "ctc": ("read-ctc", "PP-OCRv6 medium, a small CTC model", "Not chosen")}  # fmt: skip


def table_of_readers(folder: str = "cards/") -> str:
    """Readers on the evaluation folds. Annotated cells and the automatic chain stand apart."""
    found, cost = (json.loads(Path(f"benchmark/reading-{n}.json").read_text("utf-8"))
                   for n in ("1.5.7", "cost-1.5.7"))  # fmt: skip

    def share(v: list[float]) -> str:
        return f"{100 * v[0]:.1f}% [{100 * v[1]:.1f}, {100 * v[2]:.1f}]"

    lines = ["| Reader | Idea | Digits right, annotated cells (`oracle`) | Date right, "
             "same cells | Digit error rate, same cells | Delivered, automatic chain | "
             "$ per 1,000 cells, L4 | Status |", "|---|---|---|---|---|---|---:|---|"]  # fmt: skip
    for name, (card, idea, status) in TEXT.items():
        one, chain = found["recognition"][name], found["segmentation"][name]["D"]
        price = cost["formal"][name]["$ per 1,000 cells, everything"]
        cells = [f"[{name}]({folder}{card}.md)", idea, share(one["digits, interval"]),
                 f"{100 * one['date']:.1f}%", f"{100 * one['DER']:.1f}%",
                 share(chain["delivered, of all"]), f"{price:.4f}", status]  # fmt: skip
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_dates(folder: str = "cards/") -> str:
    """Readers on whole dates of two datasets, side by side and never averaged."""
    found = json.loads(Path("benchmark/dates-1.5.10.json").read_text("utf-8"))

    def share(v: list[float]) -> str:
        return f"{100 * v[0]:.1f}% [{100 * v[1]:.1f}, {100 * v[2]:.1f}]"

    lines = ["| Reader | Swedish dates right (DARE) | Characters / digits wrong | "
             "Finnish dates right (folds 2 and 3, `oracle` cells) | Characters / digits wrong | "
             "$ per 1,000 Swedish cells, L4, loading left out |",
             "|---|---|---|---|---|---:|"]  # fmt: skip
    for name, (card, _, _) in TEXT.items():
        cells = [f"[{name}]({folder}{card}.md)"]
        for part in ("swedish", "finnish"):
            one = found[part][name]
            wrong = (one["character error rate"], one["digit error rate"])
            cells += [share(one["date"]), " / ".join(f"{100 * v:.1f}%" for v in wrong)]
        cells.append(f"{found['cost'][name]['dollars per 1,000 cells, loading left out']:.4f}")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_guided(folder: str = "cards/") -> str:
    """Readers that may write dates only, beside themselves as published."""
    found = json.loads(Path("benchmark/dates-layout-v1.json").read_text("utf-8"))

    def share(part: str, name: str) -> str:
        v = found[part]["ways"].get(name, {}).get("date")
        return f"{100 * v[0]:.1f}% [{100 * v[1]:.1f}, {100 * v[2]:.1f}]" if v else "not read"

    lines = ["| Reader | Swedish, as published | Swedish, guided | Finnish, as published | "
             "Finnish, guided |", "|---|---|---|---|---|"]  # fmt: skip
    for name in ("fin", "lion", "tab"):
        cells = [f"[{name}]({folder}read-{name}.md)"]
        cells += [share(part, f"{name}, {way}") for part in ("swedish", "finnish")
                  for way in ("plain", "lower, guided")]  # fmt: skip
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_tuned(folder: str = "cards/") -> str:
    """`fin` as published, trained on Finnish dates, and half-way between."""
    found = json.loads(Path("benchmark/tuning-v2.json").read_text("utf-8"))
    names = {"published": f"[fin]({folder}read-fin.md), as published",
             "decoder": f"[fin-dates]({folder}read-fin-dates.md), trained",
             "decoder, half": f"[fin-dates]({folder}read-fin-dates.md), half-way",
             "whole": f"[fin-dates]({folder}read-fin-dates.md), all weights trained"}  # fmt: skip
    lines = ["| Reader | Finnish, plain | Finnish, guided | Swedish, plain | Swedish, guided |",
             "|---|---|---|---|---|"]  # fmt: skip
    for arm, name in names.items():
        cells = [name]
        for part in ("finnish", "swedish"):
            for way in ("plain", "guided"):
                v = [100 * x for x in found[part]["arms"][f"{arm}, {way}"]["date"]]
                cells.append(f"{v[0]:.1f}% [{v[1]:.1f}, {v[2]:.1f}]")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def table_of_codes() -> str:
    """Strikes with the right HISCO code, on correct and on spoiled titles."""
    found = json.loads(Path("benchmark/occupations-v1.json").read_text("utf-8"))
    rows = [("correct text", {d: found["correct text"]["flat"][d[0]]
                              for d in ("5 digits", "1 digit")})]  # fmt: skip
    rows += [
        (f"{100 * float(k):g}% (simulated)", v) for k, v in found["simulated"]["as read"].items()
    ]
    lines = ["| Letters wrong | 5 digits right | 1 digit right |", "|---|---|---|"]
    for name, row in rows:
        cells = ["{:.1f}% [{:.1f}, {:.1f}]".format(*row[d]) for d in ("5 digits", "1 digit")]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def pilot(name: str) -> dict[str, Any]:
    result: dict[str, Any] = read("1.5.2")["means on fold 3"][name]
    return result


def results_of(card: str) -> str:
    """The numbers of one card: its own rows, and M6b or M0+ beside them."""
    own = [m for m in MODELS if m.card == card]
    if own[0].name == "M6a":
        names, found = ["M6a", "M6b"], {n: pilot(n) for n in ("M6a", "M6b")}
        where = "Pilot: outer fold 3 only, 171 printed and 79 hand-drawn pages, one seed"
    else:
        found = scores()
        rival = "M6b" if card.startswith("m6b-") else "M0+"
        names = [m.name for m in own] + ([rival] if rival not in [m.name for m in own] else [])
        where = "Five outer folds of the training split, 855 printed and 397 hand-drawn pages"
    lines = [f"{where}. Printed / hand-drawn.", "",
             "| | F1 at 1% | F1 at 2% | F1 at 3% | Whole pages | Number of tables |",
             "|---|---|---|---|---|---|"]  # fmt: skip
    for n in names:
        cells = [both(found[n], f"boundary F1 @{t}%") for t in (1, 2, 3)]
        cells += [both(found[n], WHOLE, True), both(found[n], COUNT, True)]
        lines.append(f"| {n} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def parts() -> dict[Path, dict[str, str]]:
    result = {
        DOCS / "model-registry.md": {"registry": registry(), "rows": table_of_rows(),
                                     "rows-pilot": table_of_row_pilot(),
                                     "readers": table_of_readers(),
                                     "dates": table_of_dates(),
                                     "guided": table_of_guided(),
                                     "tuned": table_of_tuned()},
        DOCS / "model-comparison.md": {"methods": table_of_methods(), "errors": table_of_errors(),
                                       "costs": table_of_costs()},
    }  # fmt: skip
    for card in dict.fromkeys(m.card for m in MODELS):
        result[DOCS / "cards" / f"{card}.md"] = {"results": results_of(card)}
    for card in dict.fromkeys(r.card for r in ROWS):
        result[DOCS / "cards" / f"{card}.md"] = {"results": table_of_rows(card)}
    result[DOCS / "cards" / "rows-r4.md"] = {"results": table_of_row_pilot("rows-r4")}
    for card, _, _ in TEXT.values():
        result[DOCS / "cards" / f"{card}.md"] = {
            "results": table_of_readers(""), "dates": table_of_dates("")}  # fmt: skip
    for name in ("fin", "lion", "tab"):
        card_ = DOCS / "cards" / f"read-{name}.md"
        result[card_] = {
            **result.get(card_, {}),
            "results" if name == "tab" else "guided": table_of_guided(""),
        }
    result[DOCS / "cards" / "read-fin-dates.md"] = {"results": table_of_tuned("")}
    result[DOCS / "cards" / "cell-trust.md"] = {"results": table_of_trust()}
    result[DOCS / "cards" / "occ-canine.md"] = {"results": table_of_codes()}
    result[DOCS / "cards" / "review-risk.md"] = {"results": table_of_review()}
    result[DOCS / "cards" / "ledger-v3.md"] = {"results": table_of_ledger()}
    return result


def filled(text: str, name: str, body: str) -> str:
    pattern = rf"(<!-- generated: {name} -->\n).*?(<!-- end -->)"
    new, count = re.subn(pattern, lambda m: f"{m[1]}{body}\n{m[2]}", text, flags=re.S)
    if count != 1:
        raise ValueError(f"expected one part named {name}, found {count}")
    return new


def stale() -> list[str]:
    errors = []
    for path, blocks in parts().items():
        text = path.read_text("utf-8")
        for name, body in blocks.items():
            if filled(text, name, body) != text:
                errors.append(f"{path.as_posix()}: '{name}' differs from benchmark/")
    return errors


def draw() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from htr_tables.experiments.baseline_report import BLUE, ORANGE
    from htr_tables.experiments.partition_report import finish, plain
    from htr_tables.experiments.quality import MUTED

    found = scores()
    order = ("M0", "M0+", "M1", "M2-5", "M3", "M4c", "M5", "M6b", "M6b-P4")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    for ax, key, title, by in zip(axes, (F1, WHOLE), ("Boundary F1 at 2%", "Whole pages right, %"),
                                  (1, 100), strict=True):  # fmt: skip
        for m, colour in ((PRINTED, BLUE), (DRAWN, ORANGE)):
            y = [by * found[n][m][key] for n in order]
            ax.plot(range(len(order)), y, "-o", color=colour, lw=2, ms=7, mec="white", label=m)
        ax.set_xticks(range(len(order)), order)
        ax.set_ylim(0, by)
        ax.set_title(title, loc="left", fontsize=10)
        plain(ax)
        ax.grid(axis="x", visible=False)
        ax.grid(axis="y", color="#e6e8eb", lw=0.8)
    axes[1].legend(frameon=False, fontsize=9, loc="upper left")
    finish(fig, FIGURES / "models_evolution.png")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=False)
    beside = {"M1": (-22, -12), "M2-5": (-32, 4), "M3": (-8, -15), "M4c": (7, 3), "M5": (7, -11),
              "M6b": (-28, 3)}  # fmt: skip
    for ax, m in zip(axes, (PRINTED, DRAWN), strict=True):
        for n in order:
            new = n.startswith("M6")
            x, y = found[n][m][F1], 100 * found[n][m][WHOLE]
            ax.plot(x, y, "o", color=BLUE if new else MUTED, ms=9, mec="white")
            if m == DRAWN and n in ("M3", "M4c", "M5", "M2-5"):
                continue  # on top of M0+ or M1
            text = {"M0+": "M0+, M3, M4c, M5", "M1": "M1, M2-5"}.get(n, n) if m == DRAWN else n
            near = beside.get(n, (6, 5)) if m == PRINTED or n == "M6b" else (6, 5)
            ax.annotate(text, (x, y), xytext=near, textcoords="offset points", fontsize=9)
        ax.set_xlim(0.45, 1.05)
        ax.set_ylim(-3, 75)
        ax.set_xlabel("Boundary F1 at 2%")
        ax.set_title(f"{m.capitalize()}: whole pages right, %", loc="left", fontsize=10)
        plain(ax)
    finish(fig, FIGURES / "models_f1_structure.png")

    fig, own = plt.subplots(figsize=(7, 3.6))
    places = {"M0": (8, -3), "M0+": (8, 4), "M2-5": (-32, -3), "M3": (-24, 6), "M4c": (8, -10),
              "M6b": (-30, -9), "M6b-P2": (-50, 3), "M6b-P4": (8, 2)}  # fmt: skip
    for spec in (s for s in MODELS if s.name in places and s.seconds):
        x = METERED * (spec.seconds or 0) * spec.cores * HOUR / 3.6
        whole = 50 * sum(found[spec.name][m][WHOLE] for m in (PRINTED, DRAWN))
        own.plot(
            x, whole, "o", color=BLUE if spec.name.startswith("M6") else MUTED, ms=9, mec="white"
        )
        own.annotate(spec.name, (x, whole), xytext=places[spec.name], textcoords="offset points",
                    fontsize=9)  # fmt: skip
    own.set_xscale("log")
    own.set_xlabel("Dollars per 1,000 pages on rented processors, estimated (log scale)")
    own.set_title("Whole pages right, %, mean of printed and hand-drawn", loc="left", fontsize=10)
    own.set_ylim(-3, 60)
    plain(own)
    finish(fig, FIGURES / "models_cost.png")


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("step", choices=("write", "check"))
    if parser.parse_args().step == "write":
        for path, blocks in parts().items():
            text = path.read_text("utf-8")
            for name, body in blocks.items():
                text = filled(text, name, body)
            path.write_text(text, encoding="utf-8", newline="\n")
        draw()
        return 0
    wrong = stale()
    print("\n".join(wrong) or "model_docs: PASS")
    return int(bool(wrong))


if __name__ == "__main__":
    sys.exit(main())
