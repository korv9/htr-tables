"""M3: choose, for every page, between the lines of M0+ and the consensus of five references.

Both answers are finished before the choice. The router sees what the image, the index and the two
methods say about themselves, never the annotation of the page, its material, its form or its
source. The consensus is always M2-5: five equal votes (docs/adr/0013-router.md).

`fit` needs scores of training pages. `gain` is the only thing used on a new page: above 0, M2-5
is copied, otherwise M0+. Ties go to M0+.
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    from sklearn.ensemble import (
        HistGradientBoostingRegressor,
        RandomForestClassifier,
        RandomForestRegressor,
    )
    from sklearn.linear_model import LogisticRegression, Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
except ModuleNotFoundError as exc:
    if exc.name != "sklearn":
        raise
    raise ModuleNotFoundError("Install htr-tables[research] to use routing") from exc

from htr_tables.baselines import Diagnosis
from htr_tables.consensus import Ballot
from htr_tables.contracts import GroundTruth, Prediction
from htr_tables.joint_retrieval import Match
from htr_tables.layouts import Layout
from htr_tables.metrics import score_page

SCORE, SPREAD, FIRST = "mean score of five", "spread of five scores", "best score"
RESIDUAL, MATCHED = "residual of the alignment", "share of reference boundaries matched"
UNEXPLAINED, ENTROPY = "unexplained rulings", "entropy of the vote"
SHARE, KINDS, SOURCES = "share of the winning vote", "structural patterns", "source groups"
AGREEMENT, SUPPORT = "agreement of M0+ and M2-5", "mean support of M0+ lines"
COLUMNS, TABLES = "difference in columns", "different number of tables"
HALVES, CLEAR, FAINT = "likeness of the two halves", "clear rulings", "share of faint rulings"
IMAGE = ("contrast", "spread of grey values", "image width in pixels", "proportions of the image")


@dataclass(frozen=True)
class Feature:
    """One line of the contract in docs/feature-contract.md; a test compares the two."""

    origin: str  # which step knows it
    group: str  # for ablations
    missing: float  # value when the step found nothing
    needs: str  # retrieval, M0+, both or image


FEATURES: dict[str, Feature] = {
    SCORE: Feature("M1 stage 2", "retrieval", 0.0, "retrieval"),
    RESIDUAL: Feature("M1 stage 2", "alignment", 0.02, "retrieval"),
    MATCHED: Feature("M1 stage 2", "alignment", 0.0, "retrieval"),
    ENTROPY: Feature("vote of M2-5", "vote", 1.0, "retrieval"),
    AGREEMENT: Feature("M0+ against M2-5", "agreement", 0.0, "both"),
    SUPPORT: Feature("accepted lines of M0+", "lines", 0.0, "M0+"),
    FIRST: Feature("M1 stage 2", "retrieval", 0.0, "retrieval"),
    SPREAD: Feature("M1 stage 2", "retrieval", 0.0, "retrieval"),
    UNEXPLAINED: Feature("M1 stage 2", "alignment", 1.0, "retrieval"),
    SHARE: Feature("vote of M2-5", "vote", 0.0, "retrieval"),
    KINDS: Feature("vote of M2-5", "vote", 5.0, "retrieval"),
    SOURCES: Feature("vote of M2-5", "vote", 0.0, "retrieval"),
    COLUMNS: Feature("M0+ against M2-5", "agreement", 0.0, "both"),
    TABLES: Feature("M0+ against M2-5", "agreement", 0.0, "both"),
    HALVES: Feature("M0+ on the opening", "lines", 0.0, "M0+"),
    CLEAR: Feature("candidate rulings", "lines", 0.0, "retrieval"),
    FAINT: Feature("candidate rulings", "lines", 1.0, "retrieval"),
    **{name: Feature("grey image", "image", 0.0, "image") for name in IMAGE},
}
CORE = (SCORE, RESIDUAL, MATCHED, ENTROPY, AGREEMENT, SUPPORT)
WIDE = tuple(n for n, f in FEATURES.items() if f.group != "image")
OF_LINES = (SUPPORT, HALVES, CLEAR, FAINT)  # what M0+ can know about itself
OF_VOTE = (SCORE, RESIDUAL, MATCHED, ENTROPY, UNEXPLAINED)  # what M2-5 can know about itself


def alike(a: Prediction, b: Prediction) -> float:
    """F1 between two predictions: how much two methods agree on a page."""
    if not a.tables or not b.tables:
        return 0.0
    return score_page(GroundTruth(a.page_id, a.width, a.height, a.tables), b).f1()


def describe(
    layout: Layout,
    diagnosis: Diagnosis,
    plain: Prediction,
    matches: Sequence[Match],
    ballot: Ballot | None,
    voted: Prediction,
    groups: Sequence[str] = (),
    look: Sequence[float] = (0.0,) * len(IMAGE),
) -> dict[str, float]:
    """All features of one page. `matches` are those of M1, best first; `groups` belong to the
    references, in the order of the index."""
    best, scores = (matches[0] if matches else None), [m.score for m in matches[:5]]
    good = [line.support for line in diagnosis.lines if line.accepted]
    found: dict[str, float] = {name: f.missing for name, f in FEATURES.items()}
    if best:
        found |= {
            SCORE: float(np.mean(scores)),
            FIRST: best.score,
            SPREAD: float(np.std(scores)),
            RESIDUAL: best.residual,
            MATCHED: len(best.pairs) / best.boundaries,
            UNEXPLAINED: best.unexplained,
        }
    if ballot:
        found |= {ENTROPY: ballot.entropy, SHARE: ballot.share, KINDS: float(ballot.groups)}
        found[SOURCES] = float(len({groups[r] for r in ballot.rows})) if len(groups) else 0.0
    if good:
        found[SUPPORT] = float(np.mean(good))
    if len(layout.support):
        found[CLEAR] = float((layout.support > 0.5).sum())
        found[FAINT] = float((layout.support < 0.4).mean())
    found[HALVES] = diagnosis.agreement or 0.0
    a, b = plain.tables, voted.tables
    found[AGREEMENT] = alike(plain, voted)
    found[COLUMNS] = float(abs(sum(map(_lines, a)) - sum(map(_lines, b))))
    found[TABLES] = float(len(a) != len(b))
    return found | dict(zip(IMAGE, look, strict=True))


def _lines(table: Any) -> int:  # noqa: ANN401
    return len(table.boundaries)


def matrix(rows: Sequence[Mapping[str, float]]) -> np.ndarray:
    """Columns in the order of the contract. An unknown or missing name is an error."""
    for row in rows:
        if row.keys() != FEATURES.keys():
            raise ValueError(f"features differ from the contract: {row.keys() ^ FEATURES.keys()}")
    values = np.array([[row[n] for n in FEATURES] for row in rows], float)
    if not np.isfinite(values).all():
        raise ValueError("a feature is not finite")
    return values


@dataclass(frozen=True)
class RouterParams:
    kind: str  # rule, logistic, ridge, quality, forest, forest gain, forest quality, boosting
    inputs: tuple[str, ...] = CORE
    strength: float = 0.1  # C (1 / alpha) of the logistic model, alpha of ridge
    weighted: bool = True  # logistic and forest: a page counts by the size of its difference
    bonus: float = 0.0  # added to the difference when only one structure is right
    margin: float = 0.0  # expected gain that M2-5 must exceed
    depth: int = 3
    leaf: int = 40


@dataclass(frozen=True)
class Outcome:
    """Scores of training pages, known afterwards. Never available for a new page."""

    f1: np.ndarray  # page; M0+, M2-5
    right: np.ndarray  # the same, 1 when the whole structure is right

    def gain(self, bonus: float = 0.0) -> np.ndarray:
        return (self.f1[:, 1] - self.f1[:, 0]) + bonus * (self.right[:, 1] - self.right[:, 0])


@dataclass(frozen=True)
class Router:
    params: RouterParams
    gain: Callable[[np.ndarray], np.ndarray]  # all features in, preference for M2-5 out
    quality: Callable[[np.ndarray], np.ndarray] | None = None  # expected F1 of M0+ and M2-5
    parts: Any = None  # fitted objects, for interpretation

    def choose(self, x: np.ndarray) -> np.ndarray:
        """1 where M2-5 is used, 0 where M0+ is."""
        return (self.gain(x) > 0).astype(int)


def columns(names: Sequence[str]) -> list[int]:
    order = list(FEATURES)
    return [order.index(n) for n in names]


def fit(params: RouterParams, x: np.ndarray, known: Outcome) -> Router:
    if len(x) != len(known.f1):
        raise ValueError("features and scores differ in length")
    return _KINDS[params.kind](params, x, known)


def best_limit(signal: np.ndarray, gain: np.ndarray) -> float:
    """Use M2-5 at or above this value: the limit with the highest total gain on these pages.

    Between two pages the limit lies in the middle. Of equal limits, the highest is taken, so
    that M0+ is kept unless there is a reason to leave it.
    """
    order = np.argsort(-signal, kind="stable")
    s, total = signal[order], np.cumsum(gain[order])
    last = np.flatnonzero(np.r_[s[:-1] > s[1:], True])  # equal signals enter together
    options = np.r_[0.0, total[last]]
    k = int(np.argmax(options > options.max() - 1e-12))
    if k == 0:
        return float(s[0]) + 1e-9
    here = last[k - 1]
    return float((s[here] + s[here + 1]) / 2) if here + 1 < len(s) else -np.inf


def _rule(p: RouterParams, x: np.ndarray, known: Outcome) -> Router:
    """One limit on the first input; with a second input, also an upper limit on that one."""
    gain, use = known.gain(p.bonus), columns(p.inputs)
    signal = x[:, use[0]]
    ceilings = np.unique(np.quantile(x[:, use[1]], np.linspace(0.5, 1, 11))) if use[1:] else [None]
    found = []
    for ceiling in ceilings:
        inside = np.ones(len(x), bool) if ceiling is None else x[:, use[1]] <= ceiling
        limit = best_limit(signal[inside], gain[inside])
        found.append((gain[inside & (signal >= limit)].sum(), limit, ceiling))
    _, limit, ceiling = max(found, key=lambda f: f[0])

    def prefer(new: np.ndarray) -> np.ndarray:
        # Exactly at the limit counts as above it.
        value = new[:, use[0]] - limit
        value = np.where(value >= 0, value + 1e-12, value)
        return value if ceiling is None else np.where(new[:, use[1]] <= ceiling, value, -1.0)

    return Router(p, prefer, parts={"limit": limit, "ceiling": ceiling})


def _logistic(p: RouterParams, x: np.ndarray, known: Outcome) -> Router:
    return _classifier(p, x, known, lambda: make_pipeline(
        StandardScaler(), LogisticRegression(alpha=1 / p.strength, max_iter=1000)))  # fmt: skip


def _forest(p: RouterParams, x: np.ndarray, known: Outcome) -> Router:
    return _classifier(p, x, known, lambda: RandomForestClassifier(
        300, max_depth=p.depth, min_samples_leaf=p.leaf, random_state=0, n_jobs=1))  # fmt: skip


def _classifier(p: RouterParams, x: np.ndarray, known: Outcome, make: Callable) -> Router:
    """Which method wins? Pages without a difference teach nothing and are left out."""
    gain, use = known.gain(p.bonus), columns(p.inputs)
    rows = np.abs(gain) > 1e-9
    won = gain[rows] > 0
    if won.all() or not won.any():
        return Router(p, lambda new: np.full(len(new), 1.0 if won.any() else -1.0))
    model = make()
    # Mean weight 1, so that the strength of the penalty means the same with and without weights.
    size = np.abs(gain[rows]) / np.abs(gain[rows]).mean() if p.weighted else np.ones(rows.sum())
    model.fit(x[rows][:, use], won, **{f"{model.steps[-1][0]}__sample_weight": size}
              if hasattr(model, "steps") else {"sample_weight": size})  # fmt: skip
    return Router(p, lambda new: model.predict_proba(new[:, use])[:, 1] - 0.5, parts=model)


def _regressor(p: RouterParams) -> Any:  # noqa: ANN401
    if p.kind in ("ridge", "quality"):
        return make_pipeline(StandardScaler(), Ridge(alpha=p.strength))
    if p.kind == "boosting":
        return HistGradientBoostingRegressor(
            learning_rate=0.05, max_iter=100, max_depth=p.depth, min_samples_leaf=p.leaf,
            l2_regularization=p.strength, early_stopping=False, random_state=0,
        )  # fmt: skip
    return RandomForestRegressor(
        300, max_depth=p.depth, min_samples_leaf=p.leaf, random_state=0, n_jobs=1
    )


def _difference(p: RouterParams, x: np.ndarray, known: Outcome) -> Router:
    """How much F1 does M2-5 gain over M0+?"""
    use = columns(p.inputs)
    model = _regressor(p).fit(x[:, use], known.gain(p.bonus))
    return Router(p, lambda new: model.predict(new[:, use]) - p.margin, parts=model)


def _qualities(p: RouterParams, x: np.ndarray, known: Outcome) -> Router:
    """Expected F1 of each method by itself; the higher one is chosen (after QUEST, 2025).

    With ridge and the same inputs this equals `_difference`, because ridge is linear in its
    target. Ridge therefore gives each method only the inputs that describe that method.
    """
    inputs = (OF_LINES, OF_VOTE) if p.kind == "quality" else (p.inputs, p.inputs)
    models = [_regressor(p).fit(x[:, columns(n)], known.f1[:, k]) for k, n in enumerate(inputs)]

    def quality(new: np.ndarray) -> np.ndarray:
        found = [m.predict(new[:, columns(n)]) for m, n in zip(models, inputs, strict=True)]
        return np.clip(np.stack(found, axis=1), 0, 1)

    return Router(p, lambda new: np.diff(quality(new))[:, 0] - p.margin, quality, models)


_KINDS: dict[str, Callable[[RouterParams, np.ndarray, Outcome], Router]] = {
    "rule": _rule,
    "logistic": _logistic,
    "ridge": _difference,
    "quality": _qualities,
    "forest": _forest,
    "forest gain": _difference,
    "forest quality": _qualities,
    "boosting": _difference,
}


def configurations() -> dict[str, RouterParams]:
    """Written down before the run. At most 50 (protocol 5.3). Simple before complex."""
    p = RouterParams
    return {
        "rule: mean score": p("rule", (SCORE,)),
        "rule: best score": p("rule", (FIRST,)),
        "rule: mean score and residual": p("rule", (SCORE, RESIDUAL)),
        "logistic, plain, C 0.01": p("logistic", strength=0.01, weighted=False),
        "logistic, plain, C 0.1": p("logistic", strength=0.1, weighted=False),
        "logistic, plain, C 1": p("logistic", strength=1.0, weighted=False),
        "logistic, weighted, C 0.01": p("logistic", strength=0.01),
        "logistic, weighted, C 0.1": p("logistic", strength=0.1),
        "logistic, weighted, C 1": p("logistic", strength=1.0),
        "logistic, weighted, structure bonus": p("logistic", bonus=0.1),
        "logistic, weighted, more inputs": p("logistic", WIDE),
        "ridge, alpha 1": p("ridge", strength=1.0),
        "ridge, alpha 10": p("ridge", strength=10.0),
        "ridge, alpha 100": p("ridge", strength=100.0),
        "ridge, structure bonus": p("ridge", strength=10.0, bonus=0.1),
        "ridge, margin 0.02": p("ridge", strength=10.0, margin=0.02),
        "ridge, more inputs": p("ridge", WIDE, strength=10.0),
        "two qualities, ridge, alpha 10": p("quality", strength=10.0),
        "two qualities, ridge, alpha 100": p("quality", strength=100.0),
        "forest, winner, depth 3": p("forest"),
        "forest, winner, depth 5": p("forest", depth=5, leaf=20),
        "forest, winner, more inputs": p("forest", WIDE, depth=5, leaf=20),
        "forest, gain, depth 3": p("forest gain"),
        "forest, gain, depth 5": p("forest gain", depth=5, leaf=20),
        "forest, gain, more inputs": p("forest gain", WIDE, depth=5, leaf=20),
        "two qualities, forest, depth 5": p("forest quality", depth=5, leaf=20),
        "boosting, depth 2": p("boosting", strength=1.0, depth=2),
        "boosting, depth 3": p("boosting", strength=1.0, depth=3),
        "boosting, more inputs": p("boosting", WIDE, strength=1.0, depth=2),
    }


FAMILIES = {
    "M3a rule": ("rule",),
    "M3b logistic": ("logistic",),
    "M3c ridge": ("ridge",),
    "M3q two qualities": ("quality",),
    "M3d forest": ("forest", "forest gain", "forest quality"),
    "M3e boosting": ("boosting",),
}
TIERS = (
    ("M3a rule",),
    ("M3b logistic", "M3c ridge", "M3q two qualities"),
    ("M3d forest", "M3e boosting"),
)
STEP = 0.005  # a more complex tier must beat the best simpler one by this much, on inner folds


def family(name: str) -> str:
    kind = configurations()[name].kind
    return next(f for f, kinds in FAMILIES.items() if kind in kinds)


def simplest_good(inner: Mapping[str, float]) -> str:
    """The setting M3 uses, from scores on inner folds only. The first listed wins ties."""
    best = ""
    for tier in TIERS:
        names = [n for n in configurations() if family(n) in tier]
        top = max(names, key=lambda n: inner[n])
        if not best or inner[top] >= inner[best] + STEP:
            best = top
    return best


JUDGED = ("expected F1", "structure right", "severe failure")
JUDGES = ("linear", "forest")  # the first is the main one, decided before the run
SEVERE = 0.5  # boundary F1 below this is a severe failure


def fit_judge(
    kind: str, x: np.ndarray, choice: np.ndarray, known: Outcome
) -> Callable[[np.ndarray, np.ndarray], np.ndarray]:
    """How good is the chosen answer? Says nothing about which answer to choose.

    Every input enters twice, once for each method, because the same signal means different
    things for M0+ and M2-5. Columns of the result: `JUDGED`.
    """
    use, rows = columns(WIDE), np.arange(len(x))
    f1, right = known.f1[rows, choice], known.right[rows, choice] > 0

    def inputs(new: np.ndarray, picked: np.ndarray) -> np.ndarray:
        second = picked[:, None]
        return np.hstack([new[:, use], new[:, use] * second, second])

    forest = {"max_depth": 5, "min_samples_leaf": 20, "random_state": 0, "n_jobs": 1}
    regressor = (
        make_pipeline(StandardScaler(), Ridge(alpha=10.0))
        if kind == "linear"
        else RandomForestRegressor(300, **forest)
    ).fit(inputs(x, choice), f1)
    models = []
    for target in (right, f1 < SEVERE):
        if target.all() or not target.any():
            models.append(float(target.mean()))
            continue
        model = (
            make_pipeline(StandardScaler(), LogisticRegression(alpha=10.0, max_iter=1000))
            if kind == "linear"
            else RandomForestClassifier(300, **forest)
        )
        models.append(model.fit(inputs(x, choice), target))

    def judge(new: np.ndarray, picked: np.ndarray) -> np.ndarray:
        z = inputs(new, picked)
        found = [np.clip(regressor.predict(z), 0, 1)]
        for m in models:
            found.append(np.full(len(z), m) if isinstance(m, float) else m.predict_proba(z)[:, 1])
        return np.stack(found, axis=1)

    return judge
