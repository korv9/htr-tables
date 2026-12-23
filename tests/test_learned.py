"""M5: values for candidates, and the path that uses them. Invented numbers only."""

from dataclasses import replace

import numpy as np
import pytest

from htr_tables.fusion import Graph, M4Params, best_path
from htr_tables.layouts import Layout
from htr_tables.learned import EXTRA, FEATURES, M5Params, fit, inputs, value

LAYOUT = Layout("p", (1600, 1200), np.array([]), np.array([]), 0.1, 0.9, (0.0, 0.0))
X = np.array([0.1, 0.3, 0.32, 0.6, 0.9])


def graph(learned: np.ndarray | None = None) -> Graph:
    roles = np.zeros((3, 5, 3))
    for voter in roles:
        voter[0, 0] = voter[4, 2] = 1
        voter[1, 1] = voter[3, 1] = 1
    columns = (((0, 1), (1, 3), (3, 4)),) * 3
    full = np.array([1, 0.9, 0.8, 0.2, 1.0])
    return Graph(X, np.zeros(5), full, full, np.ones(5, bool), roles, columns, ((),) * 3, 0.7,
                 {"M3": ((0, 1, 3, 4),), "M0+": ((0, 1, 3, 4),), "M2-5": ((0, 1, 4),)},
                 learned)  # fmt: skip


def test_every_candidate_gets_a_full_row() -> None:
    x = inputs(graph(), LAYOUT)
    assert x.shape == (5, len(FEATURES) + len(EXTRA)) and np.isfinite(x).all()


@pytest.mark.parametrize("params", [M5Params("logistic"), M5Params("boosting", 0.1, 7)])
def test_models_learn_a_simple_rule_and_give_shares(params: M5Params) -> None:
    rng = np.random.default_rng(0)
    x = rng.random((600, 4))
    y = x[:, 0] > 0.5
    model = fit(params, x, y, np.ones(600))
    v = value(model, x)
    assert ((v > 0.5) == y).mean() > 0.95 and v.min() >= 0 and v.max() <= 1
    assert value(model, np.zeros((0, 4))).shape == (0,)
    with pytest.raises(ValueError, match="unknown model"):
        fit(M5Params("other"), x, y, np.ones(600))


def test_the_path_takes_lines_that_are_worth_more_than_their_price() -> None:
    p = M4Params(voters=2, learned=4.0, price=0.5, neighbours=0.5)
    path, _ = best_path(graph(np.array([0.9, 0.9, 0.1, 0.8, 0.9])), p)
    assert path == ((0, 1, 3, 4),)
    path, _ = best_path(graph(np.array([0.9, 0.1, 0.9, 0.1, 0.9])), p)
    assert path == ((0, 2, 4),)
    with pytest.raises(ValueError, match="no learned values"):
        best_path(graph(), p)


def test_a_line_shared_by_two_tables_is_paid_once() -> None:
    roles = np.zeros((1, 3, 3))
    roles[0, 0, 0] = roles[0, 1, 0] = roles[0, 1, 2] = roles[0, 2, 2] = 1
    one = np.ones(3)
    g = Graph(np.array([0.1, 0.5, 0.9]), one * 0, one, one, one > 0, roles, ((),), (((1, 1),),),
              0.0, {}, one)  # fmt: skip
    p = M4Params(voters=0, low=2, high=3, learned=1.0, price=0.0, neighbours=1.0)
    path, total = best_path(g, p)
    assert path == ((0, 1), (1, 2))
    assert total == pytest.approx(3 * 1.0 + 4 * 0.5)  # three lines, four sides
    assert best_path(replace(g, gaps=((),)), p)[0] != path  # nobody says a table may end there
