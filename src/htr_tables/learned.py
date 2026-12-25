"""M5: how likely is a candidate line to be a real one? Learned from the evidence that M4 uses.

A model gives each candidate of a page a value from 0 to 1. The path search of M4 then chooses the
lines, so order, sides and columns are handled as before and only the weights are learned.
No annotation is used here except as labels for training, which the caller hands over.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
except ModuleNotFoundError as exc:
    if exc.name != "sklearn":
        raise
    raise ModuleNotFoundError("Install htr-tables[research] to use learned") from exc

from htr_tables.fusion import Graph
from htr_tables.layouts import Layout

FEATURES = (
    "ruling", "longest piece", "ruling, relative", "references with a line here",
    "M0+ drew it", "M2-5 drew it", "both drew it", "distance to the next candidate",
    "distance, relative to the median column", "slope away from the page",
    "distance to the nearest reference line", "a side for most references",
)  # fmt: skip
EXTRA = (
    "retrieval score", "first five references with a line here", "side in M0+",
    "inner line of most references", "score times references", "score times M0+",
)  # fmt: skip


@dataclass(frozen=True)
class M5Params:
    model: str = "logistic"  # or boosting
    strength: float = 1.0  # logistic: C; boosting: learning rate
    leaves: int = 15


def evidence(graph: Graph, layout: Layout) -> np.ndarray:
    """One row per candidate, in the order of FEATURES. No annotation is used."""
    n = len(graph.x)
    others = graph.roles[1:11]
    any_role = others.sum(0) / max(1, len(others))
    own = graph.roles[0].any(1)
    level = max(0.3, float(np.median(graph.ruled[own])) if own.any() else 0.3)
    five = np.isin(np.arange(n), [i for t in graph.answers["M2-5"] for i in t])
    gaps = np.r_[np.inf, np.diff(graph.x), np.inf]
    near = np.minimum(np.minimum(gaps[:-1], gaps[1:]), 1.0)
    widths = [graph.x[b] - graph.x[a] for k in graph.columns[:6] for a, b in k]
    voted_x = graph.x[others.any(2).any(0)] if len(others) else np.array([])
    away = np.abs(graph.x[:, None] - voted_x).min(1) if len(voted_x) else np.ones(n)
    usual = np.array([layout.slope(x) for x in graph.x])
    return np.stack(
        [graph.ruled, graph.longest, graph.ruled / level, any_role.sum(1), own, five, own & five,
         near, near / (float(np.median(widths)) if widths else 0.05),
         -np.abs(graph.slope - usual), -away, any_role[:, 0] + any_role[:, 2]], axis=1,
    )  # fmt: skip


def inputs(graph: Graph, layout: Layout) -> np.ndarray:
    """One row per candidate: FEATURES, then EXTRA. Products let a linear model use trust."""
    x = evidence(graph, layout)
    near = graph.roles[1:6]
    five = near.sum((0, 2)) / max(1, len(near))
    others = graph.roles[1:11]
    inner = others[:, :, 1].sum(0) / max(1, len(others))
    own = graph.roles[0]
    score = np.full(len(x), graph.score)
    votes = x[:, FEATURES.index("references with a line here")]
    more = [score, five, own[:, 0] + own[:, 2], inner, score * votes, score * own.any(1)]
    return np.hstack([x, np.stack(more, axis=1)])


def fit(params: M5Params, x: np.ndarray, y: np.ndarray, weight: np.ndarray, seed: int = 0) -> Any:  # noqa: ANN401
    if params.model == "logistic":
        model = make_pipeline(
            StandardScaler(), LogisticRegression(alpha=1 / params.strength, max_iter=500)
        )
        return model.fit(x, y, logisticregression__sample_weight=weight)
    if params.model == "boosting":
        boosted = HistGradientBoostingClassifier(
            learning_rate=params.strength, max_leaf_nodes=params.leaves, max_iter=150,
            min_samples_leaf=40, l2_regularization=1.0, early_stopping=False, random_state=seed,
        )  # fmt: skip
        return boosted.fit(x, y, sample_weight=weight)
    raise ValueError(f"unknown model: {params.model}")


def value(model: Any, x: np.ndarray) -> np.ndarray:  # noqa: ANN401
    return model.predict_proba(x)[:, 1] if len(x) else np.zeros(0)
