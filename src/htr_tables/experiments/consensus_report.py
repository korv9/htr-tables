"""Numbers and aggregate figures of Sprint 1.4 from the stored runs. Contains no page images.

Forms, true patterns and the best method per page are used here to judge, never to predict.
"""

import json
import math
import pickle
from collections import Counter
from collections.abc import Callable, Sequence
from itertools import combinations
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from htr_tables.benchmark import read_manifest, truths
from htr_tables.bootstrap import compare
from htr_tables.consensus import Ballot, agree
from htr_tables.contracts import GroundTruth, Prediction, read_predictions
from htr_tables.dataset import ROOT
from htr_tables.experiments.baseline_report import (
    AQUA,
    BLUE,
    FIGURES,
    MATERIALS,
    ORANGE,
    Report,
    auroc,
    rounded,
    spearman,
)
from htr_tables.experiments.baseline_study import RUNS as BASE
from htr_tables.experiments.common import image_files
from htr_tables.experiments.consensus_study import (
    RUNS,
    configurations,
    load_grid,
    load_neighbours,
    own_neighbours,
    sources,
)
from htr_tables.experiments.quality import MUTED, style
from htr_tables.experiments.retrieval_report import MEASURES as BASIC
from htr_tables.experiments.retrieval_report import Study, _patterns, signals, stored
from htr_tables.experiments.retrieval_study import RUNS as M1RUNS
from htr_tables.experiments.retrieval_study import forms, index_for, own_pool, pooled, world
from htr_tables.joint_retrieval import M1Params, Retrieval, retrieve
from htr_tables.metrics import score_page
from htr_tables.rulings import read_grey, shrink
from htr_tables.splits import FOLDS

OUT = Path("benchmark/results-1.4.json")
F1, STRUCTURE = "boundary F1 @2%", "structure right"
M0, ONE, TWO, FIVE = "M0+-oof", "M1-oof", "M2-oof", "5 equal"
METHODS = {M0: "M0+", ONE: "M1", TWO: "M2"}
MEASURES = {
    "boundary F1 @1%": lambda s: s.f1(0.01),
    "boundary F1 @3%": lambda s: s.f1(0.03),
    **BASIC,
    "missing boundaries": lambda s: float(s.missing),
    "additional boundaries": lambda s: float(s.additional),
}
COHORTS = ("known", "rare", "absent", "conflicting annotations", "no catalogued form")
Rows = Sequence[int]


class Consensus(Study):
    def __init__(self) -> None:
        # The controls of `Study` are not needed here, and scoring them takes most of the time.
        Report.__init__(self, world().records, world().truths)
        for name, folder in ((M0, BASE), (ONE, M1RUNS), (TWO, RUNS)):
            self.load(name, folder)
        self.found: list[Retrieval] = stored(ONE)
        grid = load_grid()
        names = ["M1 again", *configurations()]
        for k, name in enumerate(names):
            self.scores[name] = [page[k][0] for page in grid["own"]]
        self.votes: dict[str, list[Ballot | None]] = {
            name: [page[k][1] for page in grid["own"]] for k, name in enumerate(names)
        }
        with (RUNS / "M2-oof.ballots.pkl").open("rb") as file:
            self.votes[TWO] = pickle.load(file)
        if [s.f1() for s in self.scores["M1 again"]] != [s.f1() for s in self.scores[ONE]]:
            raise ValueError("one neighbour must give M1")
        self.form, self.true = forms(), _patterns(self)
        self.groups = [r.group_id for r in self.records]
        self.near = own_neighbours()
        self.cohort = self._cohorts()

    def _cohorts(self) -> dict[str, list[int]]:
        """Definitions written down in experiment 0007 before the run."""
        names = np.array([f or "" for f in self.form])
        found: dict[str, list[int]] = {k: [] for k in COHORTS}
        for i in self.rows("printed"):
            if not self.form[i]:
                found["no catalogued form"].append(i)
                continue
            rows = np.flatnonzero(own_pool(i) & (names == self.form[i]))
            kind = "known" if len(rows) > 20 else "rare" if len(rows) else "absent"
            found[kind].append(i)
            if len(rows) >= 5:
                top = Counter(self.true[j] for j in rows).most_common(1)[0][1]
                if top < 0.7 * len(rows):
                    found["conflicting annotations"].append(i)
        return found

    def difference_on(self, a: str, b: str, value: Callable, rows: Rows) -> dict:
        x, y = (self.values(n, value)[list(rows)] for n in (a, b))
        c = compare(x.tolist(), y.tolist(), [self.groups[i] for i in rows])
        few = "too few groups"
        return rounded(
            {"difference": c.difference, "low": c.low, "high": c.high, "pages": c.pages,
             "groups": c.groups, "verdict": c.verdict if c.groups >= 30 else few}
        )  # fmt: skip

    def all_differences(self, a: str, b: str, keep: Callable[[int], bool] = lambda i: True) -> dict:
        return {
            m: {
                k: self.difference_on(a, b, v, [i for i in self.rows(m) if keep(i)])
                for k, v in MEASURES.items()
            }
            for m in MATERIALS
        }

    def means(self, name: str, rows: Rows) -> dict:
        return rounded({k: self.values(name, v)[list(rows)].mean() for k, v in MEASURES.items()})


def settings(r: Consensus) -> dict:
    """Every listed setting on its own, for ablations. Nothing is chosen from this table."""
    result = {}
    for name in configurations():
        result[name] = {
            m: r.means(name, r.rows(m))
            | {
                f"{k}, minus M1": r.difference_on(name, ONE, MEASURES[k], r.rows(m))
                for k in (F1, STRUCTURE)
            }
            for m in MATERIALS
        }
    return result


def by_cohort(r: Consensus) -> dict:
    result = {}
    for name, rows in r.cohort.items():
        result[name] = {
            "pages": len(rows),
            "groups": len({r.groups[i] for i in rows}),
            "forms": len({r.form[i] for i in rows}),
            **{label: r.means(n, rows) for n, label in METHODS.items()},
            "five equal votes": r.means(FIVE, rows),
            **{
                f"{label} minus M1, {k}": r.difference_on(n, ONE, MEASURES[k], rows)
                for n, label in ((TWO, "M2"), (FIVE, "five equal votes"))
                for k in (F1, STRUCTURE)
            },
        }
    return result


def changes(r: Consensus, name: str) -> dict:
    """Where does the consensus repair M1, and where does it break a right answer?"""
    new, old = (r.values(n, MEASURES[STRUCTURE]) > 0 for n in (name, ONE))
    f, g = (r.values(n, MEASURES[F1]) for n in (name, ONE))
    result: dict[str, Any] = {}
    for m in MATERIALS:
        rows = np.array(r.rows(m))
        broken = [i for i in rows.tolist() if old[i] and not new[i]]
        repaired = [i for i in rows.tolist() if new[i] and not old[i]]
        result[m] = {
            "M1 wrong, repaired": len(repaired),
            "M1 right, broken": len(broken),
            "both right": int((old & new)[rows].sum()),
            "both wrong": int((~old & ~new)[rows].sum()),
            "F1 higher": int((f > g + 1e-9)[rows].sum()),
            "F1 lower": int((f < g - 1e-9)[rows].sum()),
            "F1 lower by more than 0.05": int((f < g - 0.05)[rows].sum()),
            "why broken": dict(Counter(_why(r, name, i) for i in broken)),
            "why repaired": dict(Counter(_why(r, name, i, repaired=True) for i in repaired)),
        }
    return result


def _why(r: Consensus, name: str, i: int, repaired: bool = False) -> str:
    b, right = r.votes[name][i], r.true[i]
    if b is None:
        return "no answer"
    other = b.patterns[0] if repaired else b.patterns[b.rows.index(b.representative[0])]
    if other == right:
        return "same pattern, other positions"
    if len(other) != len(right):
        return "number of tables"
    worst = max(abs(x - y) for x, y in zip(other, right, strict=True))
    return "one or two boundaries" if worst <= 2 else "three or more boundaries"


def wrong_reference(r: Consensus) -> dict:
    """Is the consensus less hurt when the nearest reference has the wrong form?"""
    result = {}
    have = [i for i in (*r.cohort["known"], *r.cohort["rare"]) if r.near[i]]
    split = {True: [], False: []}  # type: dict[bool, list[int]]
    for i in have:
        split[r.form[r.near[i][0].row] == r.form[i]].append(i)
    for right, rows in split.items():
        result["nearest has the right form" if right else "nearest has another form"] = {
            "pages": len(rows),
            **{METHODS.get(n, n): r.means(n, rows) for n in (M0, ONE, TWO, FIVE)},
            "five equal votes minus M1, structure": r.difference_on(
                FIVE, ONE, MEASURES[STRUCTURE], rows
            ),
        }
    return result


def agreement(r: Consensus) -> dict:
    """Quality by how united five equal votes are."""
    result: dict[str, Any] = {}
    share = np.array([b.share if b else 0.0 for b in r.votes[FIVE]])
    for m in MATERIALS:
        result[m] = [
            {
                "votes for the winner": k,
                "pages": len(rows),
                **{
                    f"{label}, {short}": r.values(n, MEASURES[key])[rows].mean()
                    for n, label in ((M0, "M0+"), (ONE, "M1"), (FIVE, "five votes"))
                    for key, short in ((F1, "F1"), (STRUCTURE, "structure"))
                },
            }
            for k in range(1, 6)
            if (rows := [i for i in r.rows(m) if round(share[i] * 5) == k])
        ]
    return rounded(result)


def _effective(labels: Sequence[str]) -> float:
    """Kish: 5 labels that differ count as 5, five equal ones as 1."""
    n = np.array(list(Counter(labels).values()), float)
    return float(n.sum() ** 2 / (n**2).sum())


def diversity(r: Consensus) -> dict:
    who = sources()
    result: dict[str, Any] = {}
    right = r.values(FIVE, MEASURES[STRUCTURE])
    f1 = r.values(FIVE, MEASURES[F1])
    for m in MATERIALS:
        rows = [i for i in r.rows(m) if r.votes[FIVE][i]]
        ballots = {i: b for i in rows if (b := r.votes[FIVE][i])}
        groups = {i: [who[j][1] for j in b.rows] for i, b in ballots.items()}
        volumes = {i: [who[j][0] for j in b.rows] for i, b in ballots.items()}
        spread = np.array([_effective(groups[i]) for i in rows])
        one_group = [i for i in rows if len(set(groups[i])) < 5]
        flips = {}
        for limit in ("volume", "group"):
            other = r.votes[f"5 one per {limit}"]
            use = [i for i in rows if (b := other[i]) and _winner(b) != _winner(ballots[i])]
            new = r.values(f"5 one per {limit}", MEASURES[STRUCTURE])
            flips[limit] = {
                "pages where the winning pattern changes": len(use),
                "becomes right": int(sum(new[i] > right[i] for i in use)),
                "becomes wrong": int(sum(new[i] < right[i] for i in use)),
            }
        blocks = []
        for i in rows:
            b = ballots[i]
            win = [g for g, p in zip(groups[i], b.patterns, strict=True) if p == _winner(b)]
            others = set(b.patterns) - {_winner(b)}
            if others and len(win) >= 2 and len(set(win)) == 1:
                blocks.append(i)
        result[m] = {
            "pages": len(rows),
            "distinct source groups among five, mean": np.mean([len(set(groups[i])) for i in rows]),
            "distinct volumes among five, mean": np.mean([len(set(volumes[i])) for i in rows]),
            "effective number of source groups, mean": spread.mean(),
            "pages with two or more from one group": len(one_group) / len(rows),
            "rank correlation of effective number with structure right": spearman(
                spread, right[rows]
            ),
            "rank correlation of effective number with F1": spearman(spread, f1[rows]),
            "by distinct source groups": [
                {"groups": k, "pages": len(use), "F1": f1[use].mean(),
                 "structure right": right[use].mean(),
                 "M1 structure right": r.values(ONE, MEASURES[STRUCTURE])[use].mean()}
                for k in range(1, 6)
                if (use := [i for i in rows if len(set(groups[i])) == k])
            ],
            "won by votes from a single group against another pattern": len(blocks),
            "– of which another pattern among the five was the right one": sum(
                r.true[i] != _winner(ballots[i]) and r.true[i] in ballots[i].patterns
                for i in blocks
            ),
            "limits": flips,
            **{
                f"one per {s} minus unrestricted, {n} neighbours, {k}": r.difference_on(
                    f"{n} one per {s}", f"{n} equal", MEASURES[k], r.rows(m)
                )
                for s in ("volume", "group") for n in (3, 5, 7) for k in (F1, STRUCTURE)
            },
        }  # fmt: skip
    # How alike are two pages of one form, in one volume or in different source groups?
    pairs: dict[str, list[bool]] = {"same volume": [], "same group, other volume": [], "other": []}
    members: dict[str, list[int]] = {}
    for i, name in enumerate(r.form):
        if name:
            members.setdefault(name, []).append(i)
    for rows in members.values():
        for one, two in combinations(rows, 2):
            x, y = r.records[one], r.records[two]
            kind = (
                "same volume"
                if x.document_id == y.document_id
                else "same group, other volume"
                if x.group_id == y.group_id
                else "other"
            )
            pairs[kind].append(r.true[one] == r.true[two])  # fmt: skip
    result["pairs of pages with the same form and the same pattern"] = {
        k: {"pairs": len(v), "share": float(np.mean(v))} for k, v in pairs.items() if v
    }
    return rounded(result)


def _winner(b: Ballot) -> tuple[int, ...]:
    return b.patterns[b.rows.index(b.representative[0])]


def ambiguity(r: Consensus) -> dict:
    """How do pages differ from the commonest annotation of their form? Uses form and truth.

    A page of the same form with the commonest pattern is placed on the page, and the annotated
    boundaries are compared with it. `Visible` means a ruling with support above 0.4 within 1% of
    the image width. This describes what differs, not who is right.
    """
    w, index = world(), index_for(M1Params())
    members: dict[str, list[int]] = {}
    for i, name in enumerate(r.form):
        if name:
            members.setdefault(name, []).append(i)
    members = {k: v for k, v in members.items() if len(v) >= 5}
    kinds: dict[int, str] = {}
    lines: Counter[str] = Counter()
    patterns: dict[str, list[int]] = {}
    for name, rows in members.items():
        counts = Counter(r.true[i] for i in rows)
        usual = counts.most_common(1)[0][0]
        patterns[name] = sorted(counts.values(), reverse=True)
        for i in rows:
            if r.true[i] == usual:
                kinds[i] = "commonest pattern"
                continue
            mask = np.zeros(len(w.records), bool)
            mask[[j for j in rows if r.true[j] == usual and r.groups[j] != r.groups[i]]] = True
            best = retrieve(index, w.layouts[i], mask).best if mask.any() else None
            if best is None:
                kinds[i] = "could not be compared"
                continue
            reference = w.references[best.row]
            owner = np.repeat(range(best.tables), [len(t.lines) for t in reference.tables])
            scale, centre = np.array(best.places).T[:, owner]
            usual_x = centre + scale * (reference.lines - 0.5)
            own_x = w.references[i].lines
            missing = [x for x in usual_x if not len(own_x) or np.abs(own_x - x).min() > 0.012]
            extra = [x for x in own_x if np.abs(usual_x - x).min() > 0.012]
            strong = w.layouts[i].x[w.layouts[i].support > 0.4]

            def visible(x: float, strong: np.ndarray = strong) -> bool:
                return bool(len(strong) and np.abs(strong - x).min() <= 0.01)

            for label, places in (("not annotated here", missing), ("only annotated here", extra)):
                for x in places:
                    lines[f"{label}, ruling {'visible' if visible(x) else 'not visible'}"] += 1
            if len(usual) != len(r.true[i]):
                same = len(missing) + len(extra) <= 0.1 * len(own_x) + 1
                kinds[i] = ("same lines, other number of tables" if same
                            else "other lines and other number of tables")  # fmt: skip
            elif not missing and not extra:
                kinds[i] = "a doubled boundary more or less"
            elif len(missing) + len(extra) > 4:
                kinds[i] = "many boundaries differ"
            elif all(map(visible, missing)) and all(map(visible, extra)):
                kinds[i] = "a visible ruling annotated on one page and not on the other"
            elif not any(map(visible, missing)) and not extra:
                kinds[i] = "a ruling of the form is not visible here, and not annotated"
            else:
                kinds[i] = "mixed"
    rows_of: dict[str, list[int]] = {}
    for i, kind in kinds.items():
        rows_of.setdefault(kind, []).append(i)
    odd = [i for i, k in kinds.items() if k != "commonest pattern"]
    entropies = [-sum(n / sum(v) * math.log2(n / sum(v)) for n in v) for v in patterns.values()]
    result = {
        "forms with at least 5 pages": len(members),
        "pages": len(kinds),
        "with the commonest pattern": len(rows_of["commonest pattern"]) / len(kinds),
        "forms with more than one pattern": sum(len(v) > 1 for v in patterns.values()),
        "forms where the commonest pattern has under 70%": sum(
            v[0] < 0.7 * sum(v) for v in patterns.values()
        ),
        "patterns seen once in their form, share of pages": sum(
            sum(n == 1 for n in v) for v in patterns.values()
        ) / len(kinds),
        "entropy of patterns per form in bits, median": float(np.median(entropies)),
        "how the others differ": {
            k: {
                "pages": len(v),
                **{f"{METHODS.get(n, n)}, {s}": r.values(n, MEASURES[key])[v].mean()
                   for n in (ONE, TWO, FIVE)
                   for key, s in ((F1, "F1"), (STRUCTURE, "structure right"))},
            }
            for k, v in sorted(rows_of.items(), key=lambda kv: -len(kv[1]))
        },
        "boundaries that differ": dict(lines),
        "pages without the commonest pattern, five votes minus M1, structure": r.difference_on(
            FIVE, ONE, MEASURES[STRUCTURE], odd
        ),
        "pages with the commonest pattern, five votes minus M1, structure": r.difference_on(
            FIVE, ONE, MEASURES[STRUCTURE], rows_of["commonest pattern"]
        ),
    }  # fmt: skip
    # Does the vote represent the spread? The true pattern is somewhere among the five.
    held = {
        m: {
            f"true pattern among the first {k}": np.mean(
                [r.true[i] in (b.patterns[:k] if (b := r.votes["10 equal"][i]) else ())
                 for i in r.rows(m)]
            )
            for k in (1, 3, 5, 10)
        }
        for m in MATERIALS
    }  # fmt: skip
    with (RUNS / "ambiguity.pkl").open("wb") as file:
        pickle.dump(kinds, file)
    return rounded(result | {"coverage of the true pattern": held})


def selectors(r: Consensus) -> dict:
    """ORACLE diagnostic: somebody who knows the answer picks the best finished prediction."""
    sets = {"M0+ and M1": (M0, ONE), "M0+ and M2": (M0, TWO), "M0+, M1 and M2": (M0, ONE, TWO)}
    result: dict[str, Any] = {}
    f1 = {n: r.values(n, MEASURES[F1]) for n in METHODS}
    right = {n: r.values(n, MEASURES[STRUCTURE]) > 0 for n in METHODS}
    for m in (*MATERIALS, "all"):
        rows = list(range(len(r.records))) if m == "all" else r.rows(m)
        best = max(METHODS, key=lambda n: f1[n][rows].mean())
        most = max(METHODS, key=lambda n: right[n][rows].mean())
        found: dict[str, Any] = {
            "strongest fixed method, F1": METHODS[best],
            "strongest fixed F1": f1[best][rows].mean(),
            "strongest fixed method, structure": METHODS[most],
            "strongest fixed structure": right[most][rows].mean(),
        }
        for label, names in sets.items():
            pick = np.max([f1[n][rows] for n in names], axis=0)
            some = np.any([right[n][rows] for n in names], axis=0)
            # What a selector that maximises F1 gives in structure, and the other way round.
            order = np.argmax([f1[n][rows] for n in names], axis=0)
            by_f1 = np.array([right[n][rows] for n in names])[order, np.arange(len(rows))]
            found[label] = {
                "F1": pick.mean(),
                "structure right": some.mean(),
                "structure when choosing by F1": by_f1.mean(),
                "F1 gain over the strongest": pick.mean() - f1[best][rows].mean(),
                "structure gain over the strongest": some.mean() - right[most][rows].mean(),
            }
            if m != "all":
                who = [r.groups[i] for i in rows]
                c = compare(pick.tolist(), f1[best][rows].tolist(), who)
                found[label]["F1 gain, interval"] = [c.low, c.high]
        low = {n: f1[n][rows] < 0.8 for n in METHODS}
        wrong = {n: ~right[n][rows] for n in METHODS}
        top = np.max([f1[n][rows] for n in METHODS], axis=0)
        found["M0+ strictly best"] = np.mean(
            f1[M0][rows] > np.maximum(f1[ONE][rows], f1[TWO][rows]) + 1e-9
        )
        found["M1 strictly best"] = np.mean(
            f1[ONE][rows] > np.maximum(f1[M0][rows], f1[TWO][rows]) + 1e-9
        )
        found["M2 strictly best"] = np.mean(
            f1[TWO][rows] > np.maximum(f1[M0][rows], f1[ONE][rows]) + 1e-9
        )
        gap = np.abs(f1[TWO][rows] - f1[M0][rows])
        found["M0+ and M2 within 0.02"] = np.mean(gap <= 0.02)
        found["M0+ and M2 more than 0.1 apart"] = np.mean(gap > 0.1)
        found["share of the total gap on pages more than 0.1 apart"] = (
            gap[gap > 0.1].sum() / gap.sum()
        )
        found["all F1 below 0.8"] = np.mean(top < 0.8)
        found["no structure right"] = np.mean(np.all(list(wrong.values()), axis=0))
        found["F1 below 0.8, M1 and M2 together"] = np.mean(low[ONE] & low[TWO])
        found["F1 below 0.8, M1 but not M2"] = np.mean(low[ONE] & ~low[TWO])
        found["F1 below 0.8, M2 but not M1"] = np.mean(low[TWO] & ~low[ONE])
        found["F1 below 0.8, M2 but not M0+"] = np.mean(low[TWO] & ~low[M0])
        found["F1 below 0.8, M0+ but not M2"] = np.mean(low[M0] & ~low[TWO])
        result[m] = rounded(found)
    return result


def _look(job: tuple[Path, str]) -> tuple[float, ...]:
    """Cheap image measures that need no ruling search."""
    path, _ = job
    image = read_grey(path)
    grey = shrink(image, 600)
    low, high = np.percentile(grey, [5, 95])
    return float(high - low), float(grey.std()), float(image.shape[1]), image.shape[1] / len(image)


def alike(a: Prediction, b: Prediction) -> float:
    """F1 between two predictions: how much two methods agree on a page."""
    if not a.tables or not b.tables:
        return 0.0
    return score_page(GroundTruth(a.page_id, a.width, a.height, a.tables), b).f1()


def features(r: Consensus) -> dict[str, np.ndarray]:
    """Candidates for the router of Sprint 1.5. Everything here is known without annotation."""
    result = signals(r)
    w = world()
    guess = {n: {p.page_id: p for p in read_predictions(folder / f"{n}.jsonl")[0]}
             for n, folder in ((M0, BASE), (ONE, M1RUNS), (TWO, RUNS))}  # fmt: skip
    images = image_files()
    seen = pooled(_look, [(images[p.page_id], p.page_id) for p in w.records], 16)
    who = sources()
    rows = []
    for i, page in enumerate(w.records):
        scores = [m.score for m in r.near[i][:5]] or [0.0]
        vote, sharp = r.votes[FIVE][i], r.votes["5 sharp"][i]
        layout = w.layouts[i]
        a, b, c = (guess[n][page.page_id] for n in (M0, ONE, TWO))
        rows.append(
            {
                "second score": scores[min(1, len(scores) - 1)],
                "mean score of five": float(np.mean(scores)),
                "spread of five scores": float(np.std(scores)),
                "share of equal votes": vote.share if vote else 0.0,
                "share of sharp votes": sharp.share if sharp else 0.0,
                "share for the number of tables": vote.table_share if vote else 0.0,
                "entropy of the vote": vote.entropy if vote else 1.0,
                "structural hypotheses among five": vote.groups if vote else 5,
                "source groups among five": len({who[j][1] for j in vote.rows}) if vote else 0,
                "agreement of M0+ and M1": alike(a, b),
                "agreement of M0+ and M2": alike(a, c),
                "agreement of M1 and M2": alike(b, c),
                "difference in columns, M0+ and M2": abs(
                    sum(len(t.boundaries) for t in a.tables)
                    - sum(len(t.boundaries) for t in c.tables)
                ),
                "different number of tables, M0+ and M2": float(len(a.tables) != len(c.tables)),
                "clear rulings": int((layout.support > 0.5).sum()),
                "share of rulings that are faint": float((layout.support < 0.4).mean())
                if len(layout.support)
                else 1.0,
                "slant": abs(layout.slant[1]),
                "contrast": seen[i][0],
                "spread of grey values": seen[i][1],
                "image width in pixels": seen[i][2],
                "proportions of the image": seen[i][3],
            }
        )
    return result | {k: np.array([row[k] for row in rows], float) for k in rows[0]}


def usefulness(r: Consensus, seen: dict[str, np.ndarray]) -> dict:
    """One signal at a time, on development data. Guides the design of M3; no result by itself."""
    f1 = {n: r.values(n, MEASURES[F1]) for n in METHODS}
    right = r.values(TWO, MEASURES[STRUCTURE]) > 0
    result: dict[str, Any] = {}
    for name, v in seen.items():
        result[name] = {}
        for m in (*MATERIALS, "all"):
            rows = np.arange(len(v)) if m == "all" else np.array(r.rows(m))
            gain = f1[TWO] - f1[M0]
            change = f1[TWO] - f1[ONE]
            differ, moved = (rows[np.abs(d[rows]) > 1e-9] for d in (gain, change))
            result[name][m] = {
                "AUROC, M2 better than M0+": auroc(v[differ], gain[differ] > 0),
                "rank correlation with F1 of M2 minus M0+": spearman(v[rows], gain[rows]),
                "AUROC, M2 better than M1": auroc(v[moved], change[moved] > 0),
                "AUROC, F1 of M2 below 0.8": auroc(v[rows], f1[TWO][rows] < 0.8),
                "AUROC, structure of M2 right": auroc(v[rows], right[rows])
                if right[rows].any()
                else 0.5,
            }
    return rounded(result)


def shift(r: Consensus) -> dict:
    """A router is trained on pages that saw three folds of references and used on pages that saw
    four. How much do its main inputs move because of that?"""
    own = [m[0].score if m else 0.0 for m in r.near]
    fold = np.array([p.fold for p in r.records])
    moved = []
    for h in range(FOLDS):
        near = load_neighbours(h)
        use = np.flatnonzero(fold != h)
        moved.append([(near[i][0].score if near[i] else 0.0) - own[i] for i in use])
    flat = np.concatenate(moved)
    return rounded(
        {
            "mean change of the best score with one fold fewer": float(flat.mean()),
            "share of pages where it changes by more than 0.02": float((abs(flat) > 0.02).mean()),
            "standard deviation of the score between pages": float(np.std(own)),
        }
    )


def average_precision(signal: np.ndarray, bad: np.ndarray) -> float:
    """Area under precision and recall, with equal signals entering together."""
    order = np.argsort(-signal, kind="stable")
    s, y = signal[order], bad[order]
    last = np.r_[np.flatnonzero(np.diff(s)), len(s) - 1]
    hits = np.cumsum(y)[last]
    recall, precision = hits / y.sum(), hits / (last + 1)
    return float((np.diff(np.r_[0.0, recall]) * precision).sum())


def false_alarms(signal: np.ndarray, bad: np.ndarray, recall: float) -> float:
    """Share of the good pages flagged when this share of the bad ones is found."""
    found = np.sort(signal[bad])[::-1]
    threshold = found[min(len(found), math.ceil(recall * len(found) - 1e-9)) - 1]
    return float((signal[~bad] >= threshold).mean())


def unknown(r: Consensus, seen: dict[str, np.ndarray]) -> dict:
    """Are forms without a reference noticed? Intervals resample whole forms."""
    removed: dict[int, Retrieval] = stored("form removed")
    w, index, who = world(), index_for(M1Params()), sources()
    present = [*r.cohort["known"], *r.cohort["rare"]]
    absent = r.cohort["absent"]
    chosen = {"low score": -seen["retrieval score"], "low mean score of five":
              -seen["mean score of five"], "entropy of the vote": seen["entropy of the vote"],
              "high residual": seen["residual of the alignment"], "unexplained rulings":
              seen["unexplained rulings"], "small margin to the second":
              -seen["margin to the second reference"], "M0+ and M1 disagree":
              -seen["agreement of M0+ and M1"]}  # fmt: skip
    hidden: dict[str, list[float]] = {k: [] for k in chosen if "M0+" not in k}
    for i in present:
        found = removed[i]
        near, best = found.matches if found.best else (), found.best
        scores = [m.score for m in near[:5]] or [0.0]
        ballot = agree(index, w.layouts[i], near, who, configurations()[FIVE])[1]
        for k, v in (
            ("low score", -scores[0]),
            ("low mean score of five", -float(np.mean(scores))),
            ("entropy of the vote", ballot.entropy if ballot else 1.0),
            ("high residual", best.residual if best else 0.02),
            ("unexplained rulings", best.unexplained if best else 1.0),
            ("small margin to the second", scores[min(1, len(scores) - 1)] - scores[0]),
        ):
            hidden[k].append(v)
    rng = np.random.default_rng(0)

    def judge(signal: np.ndarray, bad: np.ndarray, cluster: Sequence[str]) -> dict:
        names, where = np.unique(np.array(cluster), return_inverse=True)
        members = [np.flatnonzero(where == k) for k in range(len(names))]
        draws = []
        for _ in range(1000):
            rows = np.concatenate([members[k] for k in rng.integers(len(names), size=len(names))])
            if 0 < bad[rows].sum() < len(rows):
                draws.append(auroc(signal[rows], bad[rows]))
        return {
            "AUROC": auroc(signal, bad),
            "low": float(np.percentile(draws, 2.5)),
            "high": float(np.percentile(draws, 97.5)),
            "PR AUC": average_precision(signal, bad),
            "PR AUC of chance": float(bad.mean()),
            **{f"false alarms at recall {q:.0%}": false_alarms(signal, bad, q)
               for q in (0.8, 0.9, 0.95)},
        }  # fmt: skip

    form = [str(f) for f in r.form]
    natural = [*absent, *present]
    truth = np.r_[np.ones(len(absent)), np.zeros(len(present))] > 0
    both = np.r_[np.ones(len(present)), np.zeros(len(present))] > 0
    # Related forms: the page has a form that is taken out, and a neighbour often fits.
    result: dict[str, Any] = {
        "absent pages": len(absent),
        "absent forms": len({form[i] for i in absent}),
        "absent source groups": len({r.groups[i] for i in absent}),
        "pages by absent form": dict(Counter(form[i] for i in absent).most_common()),
        "present pages": len(present),
        "present forms": len({form[i] for i in present}),
        "naturally absent form": {
            k: judge(v[natural], truth, [form[i] for i in natural]) for k, v in chosen.items()
        },
        "form taken out": {
            k: judge(np.r_[v, chosen[k][present]], both, [form[i] for i in present] * 2)
            for k, v in hidden.items()
        },
    }
    # Does a low score also come from pages that are not unknown?
    names = np.array([f or "" for f in r.form])
    usual = {
        f: Counter(r.true[i] for i in np.flatnonzero(names == f)).most_common(1)[0][0]
        for f in set(names) - {""}
    }
    score, bend = seen["retrieval score"], seen["change of scale"]
    kinds = {
        "absent form": absent,
        "known or rare form, annotated as usual": [
            i for i in present if r.true[i] == usual[form[i]] and bend[i] <= 0.1
        ],
        "known or rare form, scale changed by more than 10%": [
            i for i in present if r.true[i] == usual[form[i]] and bend[i] > 0.1
        ],
        "known or rare form, annotated otherwise": [
            i for i in present if r.true[i] != usual[form[i]]
        ],
    }
    result["score by kind of page"] = {
        k: {
            "pages": len(v),
            "score, quartiles": np.percentile(score[v], [25, 50, 75]).round(3).tolist(),
            "entropy of the vote, mean": seen["entropy of the vote"][v].mean(),
            "F1 of M0+": r.values(M0, MEASURES[F1])[v].mean(),
            "F1 of M2": r.values(TWO, MEASURES[F1])[v].mean(),
        }
        for k, v in kinds.items()
        if v
    }
    hidden_score = -np.array(hidden["low score"])
    result["score by kind of page"]["form taken out"] = {
        "pages": len(present),
        "score, quartiles": np.percentile(hidden_score, [25, 50, 75]).round(3).tolist(),
        "entropy of the vote, mean": float(np.mean(hidden["entropy of the vote"])),
    }
    r.curves = {  # type: ignore[attr-defined]
        "absent form": (chosen["low score"][natural], truth),
        "form taken out": (np.r_[hidden["low score"], chosen["low score"][present]], both),
    }
    return rounded(result)


def development() -> dict:
    records = [r for r in read_manifest() if r.split == "dev"]
    study = Report(records, truths(ROOT, records))
    study.load("M0+-dev", BASE)
    study.load("M1-dev", M1RUNS)
    for name in ("M2-dev", "M2a-dev"):
        study.load(name, RUNS)
    return {
        "methods": {n: study.table(n) for n in study.scores},
        **{
            f"{a} minus {b}": {
                m: {k: study.difference(f"{a}-dev", f"{b}-dev", v, study.rows(m))
                    for k, v in BASIC.items()}
                for m in MATERIALS
            }
            for a, b in (("M2", "M1"), ("M2a", "M1"), ("M2", "M0+"))
        },
    }  # fmt: skip


def build() -> tuple[dict, Consensus]:
    r = Consensus()
    seen = features(r)
    late = {i for i, p in enumerate(r.records) if (p.fold or 0) >= 3}
    result: dict[str, Any] = {
        "selection": json.loads((RUNS / "selection.json").read_text(encoding="utf-8")),
        "out of fold": {n: r.table(n) for n in (M0, ONE, TWO)},
        "differences": {
            "M2 minus M1": r.all_differences(TWO, ONE),
            "M2 minus M0+": r.all_differences(TWO, M0),
            **{
                f"{k} equal votes minus M1": r.all_differences(f"{k} equal", ONE)
                for k in (3, 5, 7, 10)
            },
            "M2 minus M1, folds 3-4": r.all_differences(TWO, ONE, lambda i: i in late),
            **{
                f"{a} minus {b}": r.all_differences(a, b)
                for a, b in (
                    ("5 score", FIVE), ("5 sharp", FIVE), ("5 medoid", FIVE), ("5 median", FIVE),
                    ("5 halves", FIVE), ("5 pattern at once", FIVE), ("5 tight 0.02", FIVE),
                    ("7 equal", FIVE), ("3 equal", FIVE),
                )
            },
        },
        "every listed setting": settings(r),
        "cohorts": by_cohort(r),
        "changes against M1": {"M2": changes(r, TWO), "five equal votes": changes(r, FIVE)},
        "wrong reference": wrong_reference(r),
        "agreement of five votes": agreement(r),
        "source diversity": diversity(r),
        "ambiguity of annotated patterns": ambiguity(r),
        "oracle selectors": selectors(r),
        "features": usefulness(r, seen),
        "router inputs with fewer references": shift(r),
        "unknown forms": unknown(r, seen),
    }  # fmt: skip
    if (RUNS / "timing.json").exists():
        result["timing"] = json.loads((RUNS / "timing.json").read_text(encoding="utf-8"))
    if (RUNS / "M2-dev.jsonl").exists():
        result["development split"] = development()
    return result, r


def _save(figure: plt.Figure, name: str, out: Path) -> None:
    figure.savefig(out / name, dpi=130)
    plt.close(figure)


def figures(result: dict, r: Consensus, out: Path = FIGURES) -> None:
    colours = {"M0+": ORANGE, "M1": "#8a94a0", "M2": BLUE}
    keys = (F1, STRUCTURE, "column counts right", "table count right")
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.8), layout="constrained", sharey=True)
    for axis, m in zip(axes, MATERIALS, strict=True):
        for k, (n, label) in enumerate(METHODS.items()):
            values = [result["out of fold"][n][m][key] for key in keys]
            at = np.arange(len(keys)) + (k - 1) * 0.27
            drawn = axis.bar(at, values, 0.25, color=colours[label], label=label)
            axis.bar_label(drawn, [f"{v:.2f}" for v in values], fontsize=8, padding=2)
        axis.set_xticks(range(len(keys)), keys, fontsize=9)
        axis.set_ylim(0, 1.05)
        style(axis, m, "")
    axes[0].legend(frameon=False, ncols=3, loc="upper right", bbox_to_anchor=(1, 1.13))
    _save(figure, "m2_comparison.png", out)

    panels = ((MATERIALS[0], STRUCTURE), (MATERIALS[0], F1), (MATERIALS[1], F1))
    series = (("equal", "equal votes", BLUE), ("sharp", "weighted by similarity", ORANGE),
              ("one per group", "equal, one per source group", AQUA))  # fmt: skip
    figure, axes = plt.subplots(1, 3, figsize=(12, 3.7), layout="constrained")
    for axis, (m, key) in zip(axes, panels, strict=True):
        axis.axhline(0, color=MUTED, lw=1)
        for move, (form, label, colour) in zip((-0.3, 0, 0.3), series, strict=True):
            have = [k for k in (3, 5, 7, 10) if f"{k} {form}" in configurations()]
            points = [result["every listed setting"][f"{k} {form}"][m][f"{key}, minus M1"]
                      for k in have]  # fmt: skip
            middle = np.array([p["difference"] for p in points])
            ends = np.array([[p["low"], p["high"]] for p in points]).T
            axis.errorbar(np.array(have) + move, middle, np.abs(ends - middle), fmt="o", ms=7,
                          color=colour, lw=1.5, label=label)  # fmt: skip
        axis.set_xticks((3, 5, 7, 10))
        style(axis, f"{m}: {key}, minus M1", "References that vote. Bars: 95% interval")
    axes[2].legend(frameon=False, fontsize=8, loc="upper right")
    axes[2].set_ylim(-0.025, 0.035)
    _save(figure, "m2_neighbours.png", out)

    figure, axes = plt.subplots(1, 2, figsize=(10, 3.6), layout="constrained", sharey=True)
    for axis, m in zip(axes, MATERIALS, strict=True):
        points = result["agreement of five votes"][m]
        x = [p["votes for the winner"] for p in points]
        for key, label, colour in (
            ("five votes, F1", "M2 (five votes), F1", BLUE),
            ("M0+, F1", "M0+, F1", ORANGE),
            ("five votes, structure", "M2 (five votes), structure right", AQUA),
        ):
            axis.plot(x, [p[key] for p in points], color=colour, lw=2, marker="o", ms=7,
                      mec="white", label=label)  # fmt: skip
        axis.set_xticks(x, [f"{p['votes for the winner']} of 5\n{p['pages']}" for p in points])
        axis.set_ylim(0, 1)
        style(axis, m, "Votes for the winning pattern, and number of pages")
    axes[1].legend(frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(0, 0.35))
    _save(figure, "m2_agreement.png", out)

    figure, axes = plt.subplots(1, 2, figsize=(10, 3.5), layout="constrained", sharey=True)
    for axis, m in zip(axes, MATERIALS, strict=True):
        points = result["source diversity"][m]["by distinct source groups"]
        x = [p["groups"] for p in points]
        for key, colour in (("F1", BLUE), ("structure right", AQUA)):
            axis.plot(x, [p[key] for p in points], color=colour, lw=2, marker="o", ms=7,
                      mec="white", label=key)  # fmt: skip
        axis.set_xticks(x, [f"{p['groups']}\n{p['pages']}" for p in points])
        axis.set_ylim(0, 1)
        style(axis, m, "Distinct source groups among the five, and number of pages")
    axes[0].legend(frameon=False, fontsize=9, loc="center left", bbox_to_anchor=(0, 0.6))
    _save(figure, "m2_diversity.png", out)

    figure, axes = plt.subplots(1, 2, figsize=(11, 3.6), layout="constrained")
    table = result["oracle selectors"]
    labels = ["M0+", "M1", "M2", "oracle: M0+ or M1", "oracle: all three"]
    for axis, key, short in zip(axes, (F1, STRUCTURE), ("F1", "structure right"), strict=True):
        for move, m, colour in ((-0.19, MATERIALS[0], BLUE), (0.19, MATERIALS[1], ORANGE)):
            values = [result["out of fold"][n][m][key] for n in METHODS]
            values += [table[m][k][short] for k in ("M0+ and M1", "M0+, M1 and M2")]
            drawn = axis.barh(np.arange(5) + move, values, 0.36, color=colour, label=m)
            axis.bar_label(drawn, [f"{v:.3f}" for v in values], padding=3, fontsize=8)
        axis.set_yticks(range(5), labels)
        axis.invert_yaxis()
        axis.set_xlim(0, 1.1)
        style(axis, key, "Mean over pages")
    axes[1].legend(frameon=False, loc="lower right", fontsize=9)
    _save(figure, "m2_potential.png", out)

    figure, axes = plt.subplots(1, 2, figsize=(9.5, 4), layout="constrained")
    for (label, (signal, bad)), colour in zip(r.curves.items(), (BLUE, ORANGE), strict=True):  # type: ignore[attr-defined]
        cuts = np.unique(signal)[::-1]
        recall = np.array([(signal[bad] >= c).mean() for c in cuts])
        alarms = np.array([(signal[~bad] >= c).mean() for c in cuts])
        precision = np.array([bad[signal >= c].mean() for c in cuts])
        axes[0].plot(np.r_[0, alarms], np.r_[0, recall], color=colour, lw=2, label=label)
        axes[1].plot(recall, precision, color=colour, lw=2, label=label)
        axes[1].axhline(bad.mean(), color=colour, lw=1, ls=":")
    axes[0].plot([0, 1], [0, 1], color=MUTED, lw=1, ls=":")
    axes[0].set_ylabel("Unknown forms found", color=MUTED)
    axes[1].set_ylabel("Share of flagged pages that are unknown", color=MUTED)
    axes[1].set_ylim(0, 1.02)
    style(axes[0], "Low retrieval score as an alarm", "Known forms flagged by mistake")
    style(axes[1], "Dotted: chance", "Unknown forms found")
    axes[0].legend(frameon=False, loc="lower right", fontsize=9)
    _save(figure, "m2_unknown_forms.png", out)

    kinds = result["ambiguity of annotated patterns"]["how the others differ"]
    names = [k for k in kinds if k != "commonest pattern"][::-1]
    figure, axis = plt.subplots(figsize=(10, 3.4), layout="constrained")
    drawn = axis.barh(names, [kinds[k]["pages"] for k in names], color=BLUE, height=0.65)
    axis.bar_label(drawn, padding=3, fontsize=9)
    axis.xaxis.grid(False)
    style(axis, "How printed pages differ from the commonest annotation of their form", "Pages")
    _save(figure, "m2_disagreements.png", out)


def main() -> None:
    result, r = build()
    OUT.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    figures(result, r)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
