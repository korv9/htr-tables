"""Impact-aware review: does it pay to check first what research would notice?

develop    choose between forms of each signal, on development records only
results    benchmark/impact-review-v1.json, by the rules of protocol IR-1
"""

import json
import os
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Hashable, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache, partial
from typing import Any

import numpy as np

from htr_tables import dates, impact
from htr_tables.bootstrap import DRAWS, _times
from htr_tables.date_norm import label_of
from htr_tables.experiments import impact_data
from htr_tables.experiments.impact_data import FINNISH, HERE
from htr_tables.files import write_whole
from htr_tables.impact import UNREADABLE, Value

OUT = HERE / "benchmark" / "impact-review-v1.json"
BUDGETS = (0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0)
MAIN = 0.1
LAST = 1920  # of the Swedish death registers, 1918 to 1920
SEED = 20261224
POOL = {"register": ("fin", "lion", "ctc"), "swedish": ("fin", "lion", "tab")}
NAMES = {
    "B0": "random", "B1": "lowest confidence", "B1+": "confidence, no date first",
    "B2": "text uncertainty", "B3": "disagreement of readers", "B4": "geometry",
    "B5": "semantic uncertainty", "B6": "semantic and geometric", "B7": "learned risk",
    "B8": "oracle",
}  # fmt: skip


# --- records -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Record:
    """What is known of one cell. Fields up to `trust` may be used for ranking."""

    id: str
    group: str
    page: str
    kind: str  # what the column holds: birth, moved or death
    last: int
    layout: str
    reads: Mapping[str, tuple[str, float, float]]  # text, confidence, least sure letter
    cell: bool  # the chain found a cell
    trust: float  # that the cell is linked rightly, Sprint 1.5.5
    odd: bool  # few other pages of its volume have the same numbers of columns
    # From here on: annotation.
    text: str
    truth: Value
    variable: bool
    person: bool

    @property
    def said(self) -> Value | str:
        return self.value("fin")

    def value(self, reader: str) -> Value | str:
        return impact.meaning(self.reads[reader][0], self.layout, self.last)

    @property
    def misplaced(self) -> bool:
        return not (self.cell and self.variable and self.person)


def wanted(kind: str) -> str:
    """The part of a date that research asks of this column."""
    return "year" if kind == "birth" else "month"


def part(value: Hashable, kind: str) -> Hashable:
    """`UNREADABLE` also if that part is not there: the database would hold nothing."""
    if not isinstance(value, Value):
        return value
    found = getattr(value, wanted(kind))
    return UNREADABLE if found is None else found


def _kinds(rows: Mapping[str, Any]) -> dict[str, str]:
    """Birth or move, for each annotated column. A person who uses a register knows this from the
    heading; here it is told from the annotated years, for all strategies alike."""
    years: dict[str, list[int]] = defaultdict(list)
    first: dict[str, int] = {}
    for r in rows.values():
        start, last = impact.years_of(r["page"])
        first[r["column"]] = start
        v = impact.meaning(r["text"], FINNISH, last)
        years[r["column"]] += [v.year] if isinstance(v, Value) and v.year else []
    made = {}
    for c, start in first.items():
        y = np.array(years[c] or [start])
        wide = np.subtract(*np.percentile(y, [90, 10])) > 5
        made[c] = "birth" if len(y) and (wide or np.median(y) < start - 5) else "moved"
    return made


def like_others(page: Mapping[str, Any]) -> float:
    """Share of the other pages of the volume on which as many columns were found in each table.
    One half if there is no other page. All from predictions."""
    others = page["others"]
    return sum(c == page["found"] for c in others) / len(others) if others else 0.5


@lru_cache(4)
def register(role: str, configuration: str = "D") -> tuple[Record, ...]:
    """Finnish records with one full truth. `D` is the automatic chain."""
    data = impact_data.stored()
    rows, pages = data["finnish"], data["pages"]
    kinds, made = _kinds(rows), []
    for name, r in rows.items():
        if r["role"] != role or configuration not in r["at"]:
            continue
        last, kind, at = impact.years_of(r["page"])[1], kinds[r["column"]], r["at"][configuration]
        truth = "" if "?" in r["text"] else impact.meaning(r["text"], FINNISH, last)
        if not isinstance(truth, Value) or part(truth, kind) == UNREADABLE:
            continue
        page = pages[str(r["i"])]
        odd = like_others(page) < 0.5
        made.append(Record(
            name, r["group"], r["page"], kind, last, FINNISH,
            {n: (v[0], v[1], v[2]) for n, v in at["reads"].items()}, at["polygon"] is not None,
            r.get("trust", 0.0), odd, r["text"], truth, at["variable"], at["person"]))  # fmt: skip
    return tuple(made)


@lru_cache(2)
def swedish(role: str) -> tuple[Record, ...]:
    made = []
    for name, r in impact_data.stored()["dare"].items():
        truth = impact.valued(label_of(r["text"]), LAST)
        if r["role"] != role or not isinstance(truth, Value):
            continue
        if part(truth, r["kind"]) == UNREADABLE:  # a ditto mark stands for the month
            continue
        made.append(Record(
            name, r["group"], name, r["kind"], LAST, r["layout"],
            {n: (v[0], v[1], v[2]) for n, v in r["reads"].items()}, True, 1.0, False,
            r["text"], truth, True, True))  # fmt: skip
    return tuple(made)


SETS: dict[str, Callable[[str], tuple[Record, ...]]] = {"register": register, "swedish": swedish}


# --- what is wrong -------------------------------------------------------------------------------


def misread(r: Record) -> bool:
    """The part that research asks for is not what stands in the source."""
    return part(r.said, r.kind) != part(r.truth, r.kind)


def consequential(rows: Sequence[Record]) -> np.ndarray:
    """The main error: the database holds no value or a wrong one for this person and variable."""
    return np.array([r.misplaced or misread(r) for r in rows])


def silent(rows: Sequence[Record]) -> np.ndarray:
    """A value was delivered, so nothing shows that it may be wrong. The others show themselves."""
    return np.array([part(r.said, r.kind) != UNREADABLE for r in rows])


def with_cell(rows: Sequence[Record]) -> np.ndarray:
    """A reviewer who looks at cells cannot see that one is missing."""
    return np.array([r.cell for r in rows])


def date_wrong(r: Record) -> bool:
    """Any written part of the date is wrong."""
    v = r.said
    if not isinstance(v, Value):
        return True
    return any(t is not None and t != getattr(v, n)
               for n, t in (("day", r.truth.day), ("month", r.truth.month),
                            ("year", r.truth.year)))  # fmt: skip


def edits(r: Record) -> tuple[int, int]:
    """Letters wrong and letters written, separators as one space. For DARE the nearest way of
    writing the label counts, since how it is written was not recorded."""
    said = dates.numbers(r.reads["fin"][0]).casefold()
    if r.layout == FINNISH:
        ways = [dates.numbers(r.text).casefold()]
    else:
        from htr_tables.date_norm import written

        ways = [dates.numbers(w).casefold() for w in written(label_of(r.text), r.layout)]
    best = min(ways, key=lambda w: sum(dates.edits(w, said)))
    return sum(dates.edits(best, said)), len(best)


# --- signals -------------------------------------------------------------------------------------


def _doubt(confidence: float) -> float:
    return float(np.log(1.0005 - confidence))


def _chance(x: np.ndarray, right: np.ndarray, new: np.ndarray) -> np.ndarray:
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    return np.asarray(model.fit(x, right).predict_proba(new)[:, 1])


@dataclass(frozen=True)
class Beliefs:
    """Chances for new records, learned from other records with annotation."""

    readers: dict[str, np.ndarray]  # that the text of each reader gives the right value
    weights: list[float]
    placed: np.ndarray


def beliefs(name: str, old: Sequence[Record], new: Sequence[Record]) -> Beliefs:
    readers, weights = {}, []
    for n in POOL[name]:
        use = [r for r in old if part(r.value(n), r.kind) != UNREADABLE]
        right = np.array([part(r.value(n), r.kind) == part(r.truth, r.kind) for r in use])
        p = _chance(np.array([[_doubt(r.reads[n][1])] for r in use]), right,
                    np.array([[_doubt(r.reads[n][1])] for r in new]))  # fmt: skip
        dead = np.array([part(r.value(n), r.kind) == UNREADABLE for r in new])
        readers[n] = np.where(dead, 0.0, p)
        weights.append(float(right.sum() / len(old)))
    placed = np.ones(len(new))
    if name == "register":
        have = [r for r in old if r.cell]
        placed = _chance(np.array([[r.trust, r.odd] for r in have], float),
                         np.array([not r.misplaced for r in have]),
                         np.array([[r.trust, r.odd] for r in new], float))  # fmt: skip
        placed = np.where([r.cell for r in new], placed, 0.0)
    return Beliefs(readers, weights, placed)


def pool(name: str, r: Record, k: int, b: Beliefs, even: bool = False) -> list[tuple[str, float]]:
    texts = [(r.reads[n][0], 1.0 if even else float(b.readers[n][k])) for n in POOL[name]]
    return impact.pooled(texts, [1.0] * len(texts) if even else b.weights)


def meanings(r: Record) -> Callable[[str], Hashable]:
    """Text to the part that research asks for."""
    return lambda text: part(impact.meaning(text, r.layout, r.last), r.kind)


FORMS = {
    "text": ("entropy", "entropy, even votes", "support", "support, even votes"),
    "semantic": ("entropy", "entropy, even votes", "support", "support, even votes", "variation",
                 "margin", "divergence"),
}  # fmt: skip


def uncertainty(
    name: str, rows: Sequence[Record], b: Beliefs, what: str, form: str
) -> np.ndarray:  # fmt: skip
    """High: not sure. `support` is one less the chance of the value that is delivered."""
    kind, _, votes = form.partition(", ")
    made = []
    for k, r in enumerate(rows):
        g = meanings(r) if what == "semantic" else impact.literal
        p = impact.grouped(pool(name, r, k, b, bool(votes)), g)
        if kind == "entropy":
            made.append(impact.entropy(p))
        elif kind == "support":
            mine = g(r.reads["fin"][0])
            made.append(1.0 if mine in (UNREADABLE, "") else 1 - p.get(mine, 0.0))
        elif kind == "variation":
            made.append(impact.variation(p))
        elif kind == "margin":
            made.append(-impact.margin(p))
        else:
            each = [impact.grouped([(r.reads[n][0], float(b.readers[n][k]))], g)
                    for n in POOL[name]]  # fmt: skip
            made.append(impact.divergence(each, b.weights))
    return np.array(made)


def features(name: str, rows: Sequence[Record], b: Beliefs) -> np.ndarray:
    """All that is known without annotation, for the learned risk."""
    made = [[_doubt(r.reads["fin"][1]), _doubt(r.reads["fin"][2]),
             part(r.said, r.kind) == UNREADABLE,
             *(part(r.value(n), r.kind) == part(r.said, r.kind) for n in POOL[name][1:]),
             *(_doubt(r.reads[n][1]) for n in POOL[name][1:]),
             r.trust, r.odd, not r.cell, r.kind == "birth"] for r in rows]  # fmt: skip
    return np.array(made, float)


# Forms chosen on development records (`develop`), frozen in protocol IR-1.
CHOSEN = {"text": "support", "semantic": "support, even votes"}


def risks(name: str, old: Sequence[Record], new: Sequence[Record]) -> dict[str, np.ndarray]:
    """Priority of every strategy. Uses annotation of `old` only."""
    b = beliefs(name, old, new)
    doubt = np.array([_doubt(r.reads["fin"][1]) for r in new])
    nothing = np.array([part(r.said, r.kind) == UNREADABLE for r in new])
    semantic = uncertainty(name, new, b, "semantic", CHOSEN["semantic"])
    support = uncertainty(name, new, b, "semantic", "support")
    own = beliefs(name, old, old)
    made = {
        "B1": doubt,
        "B1+": np.where(nothing, 1e3, doubt),
        "B2": uncertainty(name, new, b, "text", CHOSEN["text"]),
        "B3": np.array([sum(impact.literal(r.reads[n][0]) != impact.literal(r.reads["fin"][0])
                            for n in POOL[name][1:]) for r in new], float),
        "B5": semantic,
        "B7": 1 - _chance(features(name, old, own), ~consequential(old), features(name, new, b)),
    }  # fmt: skip
    if name == "register":
        made["B4"] = 1 - b.placed
        made["B6"] = 1 - (1 - support) * b.placed
    return dict(sorted(made.items()))


def order(name: str, rows: Sequence[Record], priority: np.ndarray) -> np.ndarray:
    return impact.ranked(priority, np.array([_doubt(r.reads["fin"][1]) for r in rows]))


def folds(rows: Sequence[Record], parts: int = 5) -> list[np.ndarray]:
    from sklearn.model_selection import GroupKFold

    split = GroupKFold(parts).split(rows, groups=[r.group for r in rows])
    return [new for _, new in split]


def auroc(value: np.ndarray, wrong: np.ndarray) -> float:
    from sklearn.metrics import roc_auc_score

    return float(roc_auc_score(wrong, value))


def develop() -> None:
    """Every form, each record scored by beliefs learned without its source group."""
    for name, of in SETS.items():
        rows = of("development")
        wrong, read = consequential(rows), np.array([misread(r) for r in rows])
        print(name, len(rows), "records", len({r.group for r in rows}), "groups;",
              "kinds", dict(Counter(r.kind for r in rows)), "consequential", wrong.mean().round(3),
              "misread", read.mean().round(3),
              "date wrong", np.mean([date_wrong(r) for r in rows]).round(3),
              "misplaced", np.mean([r.misplaced for r in rows]).round(3))  # fmt: skip
        found: dict[str, np.ndarray] = defaultdict(partial(np.zeros, len(rows)))
        for new in folds(rows):
            here = [rows[k] for k in new]
            old = [r for k, r in enumerate(rows) if k not in set(new.tolist())]
            b = beliefs(name, old, here)
            for what, forms in FORMS.items():
                for form in forms:
                    found[f"{what}: {form}"][new] = uncertainty(name, here, b, what, form)
            for n, v in risks(name, old, here).items():
                found[f"{n} {NAMES[n]}"][new] = v
        for title, use in (("all", np.ones(len(rows), bool)), ("silent", silent(rows))):
            some = [r for r, u in zip(rows, use, strict=True) if u]
            print(" ", title, len(some), "records", int(wrong[use].sum()), "consequential")
            for n, v in found.items():
                o, w = order(name, some, v[use]), wrong[use]
                print(f"    {n:36s} AUROC misread {auroc(v[use], read[use]):.3f} consequential "
                      f"{auroc(v[use], w):.3f} found at 10, 20%", *(
                          round(impact.found(o, w, impact.budget(q, len(some))).sum()
                                / w.sum(), 3) for q in (0.1, 0.2)),
                      "risk area", round(impact.area_under_risk(o, w), 3))  # fmt: skip


# --- comparing strategies ------------------------------------------------------------------------


def between(statistic: Callable[[np.ndarray], np.ndarray], groups: Sequence[str]) -> list[float]:
    """A statistic of group weights and its 95% interval over drawn groups. `statistic` takes one
    row of weights for each draw, a weight for each record."""
    names, at = np.unique(np.asarray(groups, str), return_inverse=True)
    many = np.concatenate([statistic(_times(len(names), 0, DRAWS)[k : k + 500][:, at])
                           for k in range(0, DRAWS, 500)])  # fmt: skip
    one = float(statistic(np.ones((1, len(at))))[0])
    return [round(v, 4) for v in (one, *np.nanpercentile(many, [2.5, 97.5]).tolist())]


def _ratio(top: np.ndarray, below: np.ndarray) -> Callable[[np.ndarray], np.ndarray]:
    def made(w: np.ndarray) -> np.ndarray:
        under = w @ below
        return np.asarray((w @ top) / np.where(under == 0, np.nan, under))

    return made


def drawn_auroc(
    value: np.ndarray, wrong: np.ndarray, less: np.ndarray | None, groups: Sequence[str],
    draws: int = 2000,
) -> list[float]:  # fmt: skip
    """AUROC, or its gain over `less`, with an interval over groups."""
    names, at = np.unique(np.asarray(groups, str), return_inverse=True)
    w = np.vstack([np.ones((1, len(at))), _times(len(names), 0, draws)[:, at]])
    many = _aurocs(value, wrong, w) - (0 if less is None else _aurocs(less, wrong, w))
    return [round(float(v), 4) for v in (many[0], *np.nanpercentile(many[1:], [2.5, 97.5]))]


def _aurocs(value: np.ndarray, wrong: np.ndarray, w: np.ndarray) -> np.ndarray:
    """AUROC for each row of weights. Ties count one half."""
    order = np.argsort(value, kind="stable")
    starts = np.flatnonzero(np.r_[True, np.diff(value[order]) != 0])
    bad = np.add.reduceat(w[:, order] * wrong[order], starts, axis=1)
    good = np.add.reduceat(w[:, order] * ~wrong[order], starts, axis=1)
    below = good.cumsum(1) - good / 2
    pairs = bad.sum(1) * good.sum(1)
    return np.asarray((bad * below).sum(1) / np.where(pairs == 0, np.nan, pairs))


def compared(
    name: str, only: Callable[[Sequence[Record]], np.ndarray] | None = None
) -> dict[str, Any]:
    """Every strategy at every budget on the same records, or on some of them."""
    old, rows = SETS[name]("development"), SETS[name]("evaluation")
    made = risks(name, old, rows)
    if only:
        use = only(rows)
        rows = tuple(r for r, u in zip(rows, use, strict=True) if u)
        made = {n: v[use] for n, v in made.items()}
    wrong, groups, n = consequential(rows), [r.group for r in rows], len(rows)
    made["B8"] = wrong.astype(float)
    orders = {s: order(name, rows, v) for s, v in made.items()}
    letters = np.array([edits(r) for r in rows], float)
    date = np.array([date_wrong(r) for r in rows])
    place = np.array([r.misplaced for r in rows])
    read = np.array([misread(r) for r in rows])
    report: dict[str, Any] = {
        "records": n, "groups": len(set(groups)), "consequential": int(wrong.sum()),
        "share": round(float(wrong.mean()), 4), "misread": int(read.sum()),
        "misplaced": int(place.sum()), "date wrong": int(date.sum()),
        "CER": round(float(letters[:, 0].sum() / letters[:, 1].sum()), 4),
        "strategies": {}}  # fmt: skip
    hit = {}
    for s, o in orders.items():
        row: dict[str, Any] = {"risk area": round(impact.area_under_risk(o, wrong), 4),
                               "budgets": {}}  # fmt: skip
        if s != "B8":
            row["AUROC"] = drawn_auroc(made[s], wrong, None, groups)
        for q in BUDGETS:
            b = impact.budget(q, n)
            seen = np.zeros(n, bool)
            seen[o[:b]] = True
            hit[s, q] = seen & wrong
            row["budgets"][str(q)] = {
                "checked": b, "found": int(hit[s, q].sum()),
                "share found": between(_ratio(hit[s, q].astype(float), wrong.astype(float)),
                                       groups) if 0 < q < 1 else float(q),
                "precision": round(float(wrong[seen].mean()), 4) if b else None,
                "CER left": round(float(letters[~seen, 0].sum() / letters[:, 1].sum()), 4),
                "date errors left": int((date & ~seen).sum()),
                "misreadings left": int((read & ~seen).sum()),
                "misplaced left": int((place & ~seen).sum()),
                "consequential left": int((wrong & ~seen).sum())}  # fmt: skip
        report["strategies"][s] = row
    rng = np.random.default_rng(SEED)
    even = np.array([wrong[rng.permutation(n)].cumsum() for _ in range(1000)])
    report["strategies"]["B0"] = {"risk area": round(float(wrong.mean()), 4), "budgets": {
        str(q): {"checked": (b := impact.budget(q, n)),
                 "found": round(float(even[:, b - 1].mean()), 1) if b else 0,
                 "share found": [round(float(v), 4) for v in (
                     even[:, b - 1].mean() / wrong.sum(),
                     *np.percentile(even[:, b - 1] / wrong.sum(), [2.5, 97.5]))] if b else 0.0,
                 "consequential left": round(float(wrong.sum() - even[:, b - 1].mean()), 1)
                 if b else int(wrong.sum())} for q in BUDGETS}}  # fmt: skip
    pairs = [("B6", "B1"), ("B6", "B1+"), ("B6", "B5"), ("B6", "B4"), ("B7", "B6"), ("B5", "B1"),
             ("B5", "B1+"), ("B5", "B2"), ("B5", "B3"), ("B7", "B1"), ("B1+", "B1"),
             ("B4", "B1")]  # fmt: skip
    report["differences"] = {f"{a} - {b}": {str(q): between(_ratio(
        hit[a, q].astype(float) - hit[b, q], wrong.astype(float)), groups)
        for q in (0.05, 0.1, 0.2, 0.3)}
        for a, b in pairs if a in orders and b in orders}  # fmt: skip
    # Checks needed to find as many errors as 20% random checking does.
    goal = 0.2 * wrong.sum()
    report["checks for a fifth of the errors"] = {
        s: int(np.searchsorted(wrong[o].cumsum(), goal) + 1)
        for s, o in orders.items()}  # fmt: skip
    right_text = ~read
    if place.any():
        report["confidence on right texts, misplaced or not"] = drawn_auroc(
            made["B1"][right_text], place[right_text], None,
            [g for g, u in zip(groups, right_text, strict=True) if u])  # fmt: skip
    report["imperfect checking"] = _imperfect(orders, wrong, n)
    sure = np.array([r.reads["fin"][1] for r in rows]) >= 0.95
    report["confidence at least 0.95"] = {
        "records": int(sure.sum()), "consequential": int((wrong & sure).sum()),
        "misplaced though read rightly": int((sure & place & ~read).sum())}  # fmt: skip
    return report


def _imperfect(orders: Mapping[str, np.ndarray], wrong: np.ndarray, n: int) -> dict[str, Any]:
    """Expected errors left when checkers miss some and spoil some."""
    made: dict[str, Any] = {}
    for repaired in (1.0, 0.95, 0.9, 0.7):
        for spoiled in (0.0, 0.01, 0.05):
            row = {}
            for s, o in orders.items():
                first = o[: impact.budget(MAIN, n)]
                row[s] = round(float(wrong.sum() - repaired * wrong[first].sum()
                                     + spoiled * (~wrong[first]).sum()), 1)  # fmt: skip
            made[f"repaired {repaired}, spoiled {spoiled}"] = row
    return made


# --- one reader and its 20 likeliest texts -------------------------------------------------------


def within_reader(name: str) -> dict[str, Any]:
    """Entropy over texts against entropy over meanings, for errors of the likeliest text."""
    top = impact_data.beside()
    rows = [r for r in SETS[name]("evaluation") if r.id in top]
    groups = [r.group for r in rows]
    report: dict[str, Any] = {"records": len(rows), "groups": len(set(groups)), "levels": {}}
    lists = [[(t, p) for t, p in top[r.id]["texts"]] for r in rows]
    report["chance held by the 20 texts, mean"] = round(
        float(np.mean([sum(p for _, p in v) for v in lists])), 4)  # fmt: skip

    def decade(value: Hashable) -> Hashable:
        return value // 10 if isinstance(value, int) else value

    levels: dict[str, Callable[[Record], Callable[[Hashable], Hashable]]] = {
        "date": lambda r: lambda v: v, "value": lambda r: lambda v: part(v, r.kind),
        "decade": lambda r: lambda v: decade(part(v, r.kind))}  # fmt: skip
    text = np.array([impact.entropy(impact.grouped(v, impact.literal)) for v in lists])
    first = np.array([v[0][1] for v in lists])
    sure = np.array([top[r.id]["greedy"]["confidence"] for r in rows])
    merged = 0
    for level, of in levels.items():
        use = np.array([level != "decade" or r.kind == "birth" for r in rows])
        entropy, support, wrong, among = [], [], [], []
        for r, v in zip(rows, lists, strict=True):
            to = of(r)

            def g(t: str, r: Record = r, to: Callable[[Hashable], Hashable] = to) -> Hashable:
                return to(impact.meaning(t, r.layout, r.last))

            p, mine = impact.grouped(v, g), g(v[0][0])
            entropy.append(impact.entropy(p))
            held_by = sum(c for _, c in v)  # 0 if every text is below the six places kept
            only = [(t, c / held_by if held_by else 1 / len(v)) for t, c in v]
            among.append([impact.entropy(impact.grouped(only, f)) for f in (impact.literal, g)])
            support.append(1.0 if mine == UNREADABLE else 1 - p[mine])
            truth = to(r.truth)
            if level == "date" and isinstance(mine, Value):  # parts that are not written pass
                wrong.append(any(getattr(truth, n) not in (None, getattr(mine, n))
                                 for n in ("day", "month", "year")))  # fmt: skip
            else:
                wrong.append(mine != truth)
            if level == "date":
                merged += len(p) < len(v)
        h, s, w = np.array(entropy)[use], np.array(support)[use], np.array(wrong)[use]
        some = [g for g, u in zip(groups, use, strict=True) if u]
        signals = {"text entropy": text[use], "semantic entropy": h, "semantic support": s,
                   "first text": 1 - first[use], "confidence": -sure[use]}  # fmt: skip
        read = s < 1  # the first text is a date
        report["levels"][level] = {
            "records": int(use.sum()), "wrong": int(w.sum()),
            "AUROC": {n: drawn_auroc(v, w, None, some) for n, v in signals.items()},
            "over text entropy": {n: drawn_auroc(v, w, text[use], some)
                                  for n, v in signals.items() if n != "text entropy"},
            "post hoc, chances among the 20 texts only": {
                "text entropy": drawn_auroc(np.array(among)[use, 0], w, None, some),
                "semantic entropy": drawn_auroc(np.array(among)[use, 1], w, None, some),
                "semantic over text entropy": drawn_auroc(
                    np.array(among)[use, 1], w, np.array(among)[use, 0], some),
                "where the first text is a date": drawn_auroc(
                    np.array(among)[use, 1][read], w[read], np.array(among)[use, 0][read],
                    [g for g, u in zip(some, read, strict=True) if u])},
            "support over confidence": drawn_auroc(s, w, -sure[use], some),
            "only where the first text is a date": {
                "records": int(read.sum()), "wrong": int(w[read].sum()),
                "AUROC": {n: round(auroc(v[read], w[read]), 4) for n, v in signals.items()},
                "semantic over text entropy": drawn_auroc(
                    h[read], w[read], text[use][read],
                    [g for g, u in zip(some, read, strict=True) if u])},
            "entropy, mean": {"text": round(float(text[use].mean()), 3),
                              "semantic": round(float(h.mean()), 3)}}  # fmt: skip
    report["lists where texts share a meaning"] = merged
    return report


# --- questions of research -----------------------------------------------------------------------


@dataclass(frozen=True)
class Question:
    set: str
    kind: str
    text: str
    counted: Callable[[Hashable], float] | None = None  # 1 if a value belongs to the count
    steps: Callable[[Hashable], int] | None = None  # place in a distribution
    size: int = 0


def _years(first: int, last: int) -> Callable[[Hashable], float]:
    return lambda v: float(isinstance(v, int) and first <= v <= last)


def _months(*wanted: int) -> Callable[[Hashable], float]:
    return lambda v: float(v in wanted)


def _decade(v: Hashable) -> int:
    assert isinstance(v, int)
    return min(max((v - 1750) // 10, 0), 19)


def _month(v: Hashable) -> int:
    assert isinstance(v, int)
    return v - 1


QUESTIONS = {
    "Q1": Question("register", "birth", "born 1870 to 1879", _years(1870, 1879)),
    "Q2": Question("register", "birth", "born 1840 to 1849", _years(1840, 1849)),
    "Q3": Question("register", "birth", "mean year of birth"),
    "Q4": Question("register", "birth", "births by decade", None, _decade, 20),
    "Q5": Question("register", "moved", "moved October to December", _months(10, 11, 12)),
    "Q6": Question("register", "moved", "moves by month", None, _month, 12),
    "Q7": Question("swedish", "birth", "born 1879 to 1898", _years(1879, 1898)),
    "Q8": Question("swedish", "birth", "mean year of birth"),
    "Q9": Question("swedish", "death", "died in October and November", _months(10, 11)),
    "Q10": Question("swedish", "death", "deaths by month", None, _month, 12),
}  # fmt: skip
AIMED = tuple(q for q, v in QUESTIONS.items() if v.counted)


def held(r: Record) -> Hashable:
    """What the database has under this variable. A wrong person does no harm to a total."""
    return part(r.said, r.kind) if r.cell and r.variable else UNREADABLE


def off(q: Question, now: Sequence[Hashable], truth: Sequence[Hashable],
        w: np.ndarray) -> np.ndarray:  # fmt: skip
    """How far the answer is from the reference, for each row of weights: a share of the records
    for counts, years for means, total variation for distributions."""
    has = np.array([v != UNREADABLE for v in now], float)
    if q.counted:
        d = np.array([q.counted(a) - q.counted(b) for a, b in zip(now, truth, strict=True)])
        return np.asarray(np.abs(w @ d) / w.sum(1))
    if q.steps:
        have, want = np.zeros((len(now), q.size)), np.zeros((len(now), q.size))
        for k, (x, y) in enumerate(zip(now, truth, strict=True)):
            if x != UNREADABLE:
                have[k, q.steps(x)] = 1
            want[k, q.steps(y)] = 1
        have, want = w @ have, w @ want
        have = have / np.maximum(have.sum(1, keepdims=True), 1)
        return np.asarray(np.abs(have - want / want.sum(1, keepdims=True)).sum(1) / 2)
    then = np.array([v if isinstance(v, int) else 0 for v in now], float)
    real = np.array([float(v) for v in truth])  # type: ignore[arg-type]
    return np.asarray(np.abs((w @ then) / np.maximum(w @ has, 1) - (w @ real) / w.sum(1)))


def signed(q: Question, now: Sequence[Hashable], truth: Sequence[Hashable]) -> float:
    if q.counted:
        return sum(map(q.counted, now)) - sum(map(q.counted, truth))
    x = [v for v in now if isinstance(v, int)]
    return float(np.mean(x) - np.mean(truth))  # type: ignore[arg-type]


def aimed(name: str, rows: Sequence[Record], b: Beliefs, q: Question) -> np.ndarray:
    """Expected change of a count if this record is checked."""
    assert q.counted is not None
    counted = q.counted
    by: dict[str, Counter[Hashable]] = defaultdict(Counter)
    whole: Counter[Hashable] = Counter()
    for r in rows:
        v = part(r.said, r.kind)
        if v != UNREADABLE:
            by[r.group][v] += 1
            whole[v] += 1
    made = []
    for k, r in enumerate(rows):
        near = by[r.group] if sum(by[r.group].values()) >= 5 else whole
        prior = {v: n / sum(near.values()) for v, n in near.items()}
        p = impact.grouped(pool(name, r, k, b), meanings(r))

        def loss(said: Hashable, y: Hashable) -> float:
            return abs(counted(said) - counted(y))

        stands = part(r.said, r.kind) if r.cell else UNREADABLE
        right = impact.expected_loss(p, stands, loss, prior)
        # Under a wrong variable nothing is counted, whatever was read.
        away = impact.expected_loss(p, UNREADABLE, loss, prior)
        made.append(b.placed[k] * right + (1 - b.placed[k]) * away)
    return np.array(made)


ASKED = ("B1", "B1+", "B5", "B6", "B7")


def answered() -> dict[str, Any]:
    """Every question under every strategy, with the same budget within one kind of column."""
    report: dict[str, Any] = {}
    kept: dict[tuple[str, str, float], np.ndarray] = {}
    for name, of in SETS.items():
        old, every = of("development"), of("evaluation")
        whole, faith = risks(name, old, every), beliefs(name, old, every)
        for kind in dict.fromkeys(r.kind for r in every):
            use = np.array([r.kind == kind for r in every])
            rows = [r for r, u in zip(every, use, strict=True) if u]
            b = Beliefs({n: v[use] for n, v in faith.readers.items()}, faith.weights,
                        faith.placed[use])  # fmt: skip
            here = {s: v[use] for s, v in whole.items() if s in ASKED}
            here |= {} if name == "register" else {"B6": here["B5"]}
            asked = {n: q for n, q in QUESTIONS.items() if (q.set, q.kind) == (name, kind)}
            here |= {f"aimed at {n}": aimed(name, rows, b, q)
                     for n, q in asked.items() if q.counted}  # fmt: skip
            orders = {s: order(name, rows, v) for s, v in here.items()}
            truth, now = [part(r.truth, kind) for r in rows], [held(r) for r in rows]
            letters = np.array([edits(r) for r in rows], float)
            names, at = np.unique([r.group for r in rows], return_inverse=True)
            times = _times(len(names), 0, 2000)[:, at].astype(float)
            weights = np.vstack([np.ones((1, len(rows))), times])
            for n, q in asked.items():
                before = off(q, now, truth, weights)
                row: dict[str, Any] = {
                    "question": q.text, "records": len(rows), "groups": len(names),
                    "reference": _answer(q, truth), "without review": _answer(q, now),
                    "off without review": _three(before), "budgets": {}}  # fmt: skip
                if q.steps:
                    row["distances without review"] = _distances(
                        row["without review"], row["reference"])  # fmt: skip
                if q.counted:
                    pairs = [(q.counted(a), q.counted(t)) for a, t in zip(now, truth, strict=True)]
                    row["wrongly counted"] = sum(a > t for a, t in pairs)
                    row["wrongly left out"] = sum(a < t for a, t in pairs)
                for share in (0.05, 0.1, 0.2, 0.3):
                    taken = impact.budget(share, len(rows))
                    cell = {}
                    for s, o in orders.items():
                        seen = np.zeros(len(rows), bool)
                        seen[o[:taken]] = True
                        after = [t if u else a for a, t, u in zip(now, truth, seen, strict=True)]
                        left = off(q, after, truth, weights)
                        kept[n, s, share] = left
                        cell[s] = {"off": _three(left), "answer": _answer(q, after),
                                   "letters left": round(float(letters[~seen, 0].sum()
                                                               / letters[:, 0].sum()), 4),
                                   "less than B6 by": None}  # fmt: skip
                    for s in cell:
                        if q.steps:
                            cell[s] |= _distances(cell[s]["answer"], row["reference"])
                        cell[s]["less than B6 by"] = _three(
                            kept[n, "B6", share] - kept[n, s, share]
                        )
                    rng = np.random.default_rng(SEED)
                    errors = []
                    for _ in range(300):
                        seen = np.zeros(len(rows), bool)
                        seen[rng.permutation(len(rows))[:taken]] = True
                        after = [t if u else a for a, t, u in zip(now, truth, seen, strict=True)]
                        errors.append(off(q, after, truth, weights[:1])[0])
                    cell["B0"] = {"off": [round(float(v), 5) for v in (
                        np.mean(errors), *np.percentile(errors, [2.5, 97.5]))]}  # fmt: skip
                    row["budgets"][str(share)] = cell
                if n in ("Q1", "Q2", "Q3", "Q5", "Q7", "Q8", "Q9"):
                    row["estimated"] = _estimated(q, now, truth, here["B6"], orders["B6"])
                kept[n, "none", 0.0] = before
                report[n] = row
    # Rule Q: mean of the relative errors of the aimed counts, by group draws of each set.
    rule = {}
    for share in (0.05, 0.1, 0.2):

        def relative(s: str, n: str, share: float = share) -> np.ndarray:
            base = kept[n, "none", 0.0]
            return np.asarray(kept[n, s, share] / np.where(base == 0, np.nan, base))

        gain = np.array([relative("B6", n) - relative(f"aimed at {n}", n) for n in AIMED])
        rule[str(share)] = _three(np.nanmean(gain, 0), 4)
    report["aimed against B6, mean over aimed questions, share of the first error"] = rule
    report["on other questions of the same column"] = {
        f"{n} by aiming at {a}": {str(share): _three(kept[n, "B6", share]
                                                     - kept[n, f"aimed at {a}", share])
                                  for share in (0.1, 0.2)}
        for n, q in QUESTIONS.items() for a in AIMED
        if a != n and (QUESTIONS[a].set, QUESTIONS[a].kind) == (q.set, q.kind)}  # fmt: skip
    return report


def _distances(answer: Sequence[int], truth: Sequence[int]) -> dict[str, float]:
    """Of two distributions: in steps, decades or months, and in nats."""
    a, b = np.array(answer, float), np.array(truth, float)
    shares: list[impact.Distribution] = [dict(enumerate((x / x.sum()).tolist())) for x in (a, b)]
    return {"Wasserstein": round(impact.moved(a, b), 4),
            "Jensen-Shannon": round(impact.divergence(shares, [1, 1]), 5)}  # fmt: skip


def _three(v: np.ndarray, digits: int = 5) -> list[float]:
    """The first is the records as they are, the others are drawn."""
    return [round(float(x), digits) for x in (v[0], *np.nanpercentile(v[1:], [2.5, 97.5]))]


def _answer(q: Question, values: Sequence[Hashable]) -> Any:  # noqa: ANN401
    if q.counted:
        return int(sum(map(q.counted, values)))
    if q.steps:
        there = [q.steps(v) for v in values if v != UNREADABLE]
        return np.bincount(there, minlength=q.size).tolist()
    return round(float(np.mean([v for v in values if isinstance(v, int)])), 3)


def _estimated(q: Question, now: Sequence[Hashable], truth: Sequence[Hashable], risk: np.ndarray,
               first: np.ndarray) -> dict[str, Any]:  # fmt: skip
    """Root mean square error of the answer as a share of the records, or in years: repairing the
    riskiest, against correcting the total from a random sample."""
    if q.counted:
        said, real = np.array(list(map(q.counted, now))), np.array(list(map(q.counted, truth)))
    else:
        there = [v for v in now if isinstance(v, int)]
        said = np.array([v if isinstance(v, int) else np.mean(there) for v in now], float)
        real = np.array(truth, float)
    made, rng, n = {}, np.random.default_rng(SEED), len(said)
    for share in (0.05, 0.1, 0.2):
        taken = impact.budget(share, n)
        seen = np.zeros(n, bool)
        seen[first[:taken]] = True
        row = {"repair by B6": abs(float(np.where(seen, real, said).mean() - real.mean()))}
        even = np.zeros(n) + taken / n
        pushed = impact.chances(np.maximum(risk, 0), taken)
        for title, p in (("even chances", even), ("chances by risk", pushed)):
            got = [impact.corrected_mean(said, real, rng.random(n) < p, p) for _ in range(1000)]
            row[title] = float(np.sqrt(np.mean((np.array(got) - real.mean()) ** 2)))
            row[f"{title}, bias"] = float(np.mean(got) - real.mean())
        spoiled = []
        for _ in range(1000):
            seen = np.zeros(n, bool)
            seen[rng.permutation(n)[:taken]] = True
            spoiled.append(np.where(seen, real, said).mean() - real.mean())
        row["repair at random"] = float(np.sqrt(np.mean(np.square(spoiled))))
        made[str(share)] = {k: round(v, 5) for k, v in row.items()}
    return made


# --- causes that many records share --------------------------------------------------------------

COSTS = (1, 5, 10, 20, 40)


def causes() -> dict[str, Any]:
    """What repairing the columns of whole pages does, with the cells that were really read."""
    rows, pages = register("evaluation"), impact_data.stored()["pages"]
    other = {r.id: r for r in register("evaluation", "C")}
    number = {n: str(v["i"]) for n, v in impact_data.stored()["finnish"].items()}
    here: dict[str, list[int]] = defaultdict(list)
    for k, r in enumerate(rows):
        here[number[r.id]].append(k)
    names = sorted(here)
    before = consequential(rows)
    after = consequential([other[r.id] for r in rows])
    fixed = np.array([(before & ~after)[here[p]].sum() for p in names])
    broken = np.array([(~before & after)[here[p]].sum() for p in names])
    trust = np.array([np.mean([rows[k].trust for k in here[p]]) for p in names])
    alike = np.array([like_others(pages[p]) for p in names])
    size = np.array([len(here[p]) for p in names])
    shifted = np.array([sum(before[k] and rows[k].cell and not rows[k].variable
                            for k in here[p]) for p in names])  # fmt: skip
    cells = {n: np.array([pages[p][n] for p in names])
             for n in ("cells", "right before", "right after", "broken", "edits")}  # fmt: skip
    rank = {"alike and trust": np.lexsort((trust, alike)), "trust": np.argsort(trust),
            "oracle": np.argsort(-(fixed - broken), kind="stable")}  # fmt: skip
    many = np.sort(shifted)[::-1].cumsum()
    report: dict[str, Any] = {
        "pages": len(names), "records": len(rows), "consequential": int(before.sum()),
        "under a wrong variable": int(shifted.sum()),
        "pages that hold 80% of those": int(np.searchsorted(many, 0.8 * many[-1]) + 1),
        "pages with one": int((shifted > 0).sum()),
        "all pages repaired": {"fixed": int(fixed.sum()), "broken": int(broken.sum()),
                               "cells right before, all fields": int(cells["right before"].sum()),
                               "after": int(cells["right after"].sum()),
                               "broken, all fields": int(cells["broken"].sum()),
                               "cells": int(cells["cells"].sum())},
        "lines to change on a page that gains": np.percentile(
            cells["edits"][(fixed - broken) > 0], [25, 50, 75]).tolist(),
        "by rank": {}}  # fmt: skip
    for n, o in rank.items():
        report["by rank"][n] = {str(m): {
            "fixed": int(fixed[o[:m]].sum()), "broken": int(broken[o[:m]].sum()),
            "cells of all fields won": int((cells["right after"] - cells["right before"])[
                o[:m]].sum()), "pages that gain": int(((fixed - broken)[o[:m]] > 0).sum()),
            "records on them": int(size[o[:m]].sum())} for m in (5, 10, 20, 30, 40)}  # fmt: skip
    rng = np.random.default_rng(SEED)
    lots = np.array([(fixed - broken)[rng.permutation(len(names))].cumsum() for _ in range(2000)])
    report["by rank"]["random"] = {str(m): round(float(lots[:, m - 1].mean()), 1)
                                   for m in (5, 10, 20, 30, 40)}  # fmt: skip
    # Against checking cells by B6, at equal cost.
    first = order("register", rows, risks("register", register("development"), rows)["B6"])
    net = (fixed - broken)[rank["alike and trust"]]
    groups = [rows[here[p][0]].group for p in names]
    report["at equal cost"] = {}
    for m in (10, 20, 30):
        chosen = rank["alike and trust"][:m]
        per_record = np.zeros(len(rows))
        for p in chosen:
            per_record[here[names[p]]] = ((before & ~after).astype(float)
                                          - (~before & after))[here[names[p]]]  # fmt: skip
        row: dict[str, Any] = {"net": int(net[:m].sum())}
        cumulated = before[first].cumsum()
        row["cells B6 needs for as many"] = int(np.searchsorted(cumulated, net[:m].sum()) + 1)
        row["break-even cost of a page, cells"] = round(row["cells B6 needs for as many"] / m, 1)
        for c in COSTS:
            seen = np.zeros(len(rows), bool)
            seen[first[: m * c]] = True
            gain = per_record - (seen & before)
            row[f"page = {c} cells"] = between(partial(np.dot, b=gain),
                                               [r.group for r in rows])  # fmt: skip
        report["at equal cost"][str(m)] = row
    # Flagged pages first, then cells. A page costs what is stated, the total is 10% of the records.
    total, plans = impact.budget(MAIN, len(rows)), {}
    for c in COSTS:
        for m in (0, 5, 10, 20):
            if m * c > total:
                continue
            state = before.copy()
            for p in rank["alike and trust"][:m]:
                state[here[names[p]]] = after[here[names[p]]]
            state[first[: total - m * c]] = False
            plans[f"{m} pages at {c}, then cells"] = int(before.sum() - state.sum())
    report["errors repaired by plans of 10%"] = plans
    assert len(groups) == len(names)
    return report


def letters_and_meaning() -> dict[str, Any]:
    """H6: do wrong letters tell of wrong values, and does repairing the one repair the other?"""
    from scipy.stats import spearmanr  # type: ignore[import-untyped]

    report: dict[str, Any] = {}
    for name, of in SETS.items():
        rows = [r for r in of("evaluation") if r.cell]
        both = np.array([edits(r) for r in rows], float)
        bad, read, groups = both[:, 0] > 0, np.array([misread(r) for r in rows]), [
            r.group for r in rows]  # fmt: skip
        place, quiet = np.array([r.misplaced for r in rows]), silent(rows)
        wide = Counter(groups)
        some = [g for g, n in wide.items() if n >= 10]
        at = np.array(groups)
        cer = [both[at == g, 0].sum() / both[at == g, 1].sum() for g in some]
        value = [read[at == g].mean() for g in some]
        whole = [(read | place)[at == g].mean() for g in some]
        report[name] = {
            "records with a cell": len(rows), "letters wrong": int(bad.sum()),
            "letters wrong, value right": int((bad & ~read).sum()),
            "one letter wrong": int((both[:, 0] == 1).sum()),
            "one letter wrong, value wrong": int(((both[:, 0] == 1) & read).sum()),
            "text exact, misplaced": int((~bad & place).sum()), "text exact": int((~bad).sum()),
            "AUROC of letters wrong for a wrong value": drawn_auroc(both[:, 0], read, None, groups),
            "the same where a value was given": drawn_auroc(
                both[quiet, 0], read[quiet], None, at[quiet].tolist()),
            "groups with 10 records": len(some),
            "rank correlation over groups, CER and wrong values": round(
                float(spearmanr(cer, value).statistic), 3),
            "rank correlation over groups, CER and consequential": round(
                float(spearmanr(cer, whole).statistic), 3)}  # fmt: skip
    asked = json.loads(OUT.read_bytes())["questions"]
    gone = {}
    for n in QUESTIONS:
        first = asked[n]["off without review"][0]
        gone[n] = {b: {"letters repaired": round(1 - v["letters left"], 3),
                       "error of the answer repaired": round(1 - v["off"][0] / first, 3)}
                   for b in ("0.1", "0.2") if (v := asked[n]["budgets"][b]["B6"])}  # fmt: skip
    report["repaired by B6"] = gone
    report["questions that differ by 10 points"] = {
        b: sum(abs(v[b]["letters repaired"] - v[b]["error of the answer repaired"]) >= 0.1
               for v in gone.values()) for b in ("0.1", "0.2")}  # fmt: skip
    return report


def swedish_causes() -> dict[str, Any]:
    """Wrong Swedish values by the flags and causes of Sprint 1.5.10.1."""
    from htr_tables.experiments import date_quality, date_study

    os.chdir(impact_data.source())
    at = {date_study.cells()[k].id: k for k in date_study.of("evaluation")}
    rows = swedish("evaluation")
    flag = np.array([bool(date_quality.flagged(at[r.id])) for r in rows])
    wrong = consequential(rows)
    why = Counter(c for r, w in zip(rows, wrong, strict=True) if w
                  for c in date_quality.causes(at[r.id], r.reads["fin"][0]))  # fmt: skip
    return {
        "cells": len(rows),
        "flagged": int(flag.sum()),
        "wrong": int(wrong.sum()),
        "wrong and flagged": int((wrong & flag).sum()),
        "causes, several may hold": dict(why),
    }


def forms() -> dict[str, Any]:
    """Every form of the signals, the ones that were not chosen too."""
    report = {}
    for name, of in SETS.items():
        rows = of("evaluation")
        faith, wrong = beliefs(name, of("development"), rows), consequential(rows)
        groups = [r.group for r in rows]
        report[name] = {f"{what}: {form}": drawn_auroc(
            uncertainty(name, rows, faith, what, form), wrong, None, groups)
            for what, some in FORMS.items() for form in some}  # fmt: skip
    return report


PARTS: dict[str, Callable[[], Any]] = {
    "register": lambda: compared("register"),
    "register, silent": lambda: compared("register", silent),
    "register, with a cell (post hoc)": lambda: compared("register", with_cell),
    "swedish": lambda: compared("swedish"),
    "swedish, causes (post hoc)": swedish_causes,
    "all forms": forms,
    "questions": answered,
    "causes": causes,
    "letters and meaning": letters_and_meaning,
    "within one reader": lambda: {n: within_reader(n) for n in SETS},
}


def results(*names: str) -> None:
    """Write the named parts, or all, and keep the others."""
    done = json.loads(OUT.read_bytes()) if OUT.exists() else {}
    for n in names or PARTS:
        done[n] = PARTS[n]()
    write_whole(OUT, {n: done[n] for n in PARTS if n in done})


if __name__ == "__main__":
    {"develop": develop, "results": results}[sys.argv[1]](*sys.argv[2:])
