"""Division into tables, a second look in bands, and the rules that choose. Invented pages."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from htr_tables import bands, partition, partition_oracle, partition_report, partition_study
from htr_tables.fusion import best_path
from htr_tables.partition import Advice, PartitionParams, choose, decoder, paths
from htr_tables.separators import LINE, WIDE, heat_graph
from htr_tables.separators import place as as_before
from tests.test_fusion import random_graph
from tests.test_separators import LAYOUT, heat, table, truth

SPREAD = truth(table(0.05, 0.2, 0.47), table(0.51, 0.66, 0.93))


@pytest.mark.parametrize("seed", range(12))
def test_the_paths_are_those_of_the_frozen_search(seed: int) -> None:
    rng = np.random.default_rng(seed)
    graph = replace(random_graph(rng, 7), x=np.sort(rng.random(7)), learned=rng.random(7))
    params = decoder(0.3, 2.0)
    found = paths(graph, params)
    for k, (path, total) in enumerate(found, 1):
        same, value = best_path(graph, params, k)
        assert (path, total) == (tuple(tuple(t) for t in same), pytest.approx(value))
    free, value = best_path(graph, params)
    assert max(t for _, t in found) == pytest.approx(value)
    assert choose(graph, PartitionParams()) == (tuple(map(tuple, free)) if value > 0 else ())


def test_tables_are_drawn_as_before_from_stored_ends() -> None:
    maps = heat(SPREAD)
    graph = heat_graph(maps, LAYOUT)
    path = choose(graph, PartitionParams())
    ends = partition.reach(maps[LINE], graph, LAYOUT)
    assert len(path) == 2
    assert partition.place(path, graph, ends, LAYOUT) == as_before(path, graph, maps, LAYOUT)


def undecided() -> partition.Graph:
    """Two alike halves whose table sides at the fold are too faint for M6b to divide."""
    maps = heat(SPREAD)
    maps[1:] *= 0.4
    return heat_graph(maps, LAYOUT)


def test_evidence_beyond_the_sides_can_divide_a_spread() -> None:
    graph = undecided()
    assert len(choose(graph, PartitionParams(sides=1.0))) == 1
    assert len(choose(graph, PartitionParams("P1", sides=1.0, alike=0.5))) == 2
    assert len(choose(graph, PartitionParams("P2", sides=1.0, alike=4.0))) == 2
    two = Advice((2, 2, 2, 1, 2), (0.49,), 0.7)
    asked = PartitionParams("P3", sides=1.0, votes=4.0, trust=0.6)
    assert len(choose(graph, asked, two)) == 2
    assert len(choose(graph, asked, replace(two, score=0.5))) == 1  # poor references: not asked
    assert len(choose(graph, asked)) == 1
    assert len(choose(graph, PartitionParams("P4", sides=1.0), learned=0.9)) == 2


def test_an_empty_page_stays_empty() -> None:
    empty = heat_graph(np.zeros((3, *heat(SPREAD).shape[1:])), LAYOUT)
    for kind in ("P0", "P1", "P2", "P3", "P4"):
        assert choose(empty, PartitionParams(kind, alike=1.0), learned=0.9) == ()


@pytest.mark.parametrize("way", ["path", "centre"])
@pytest.mark.parametrize("count", bands.COUNTS)
def test_a_line_that_was_read_beside_its_ridge_comes_back(way: str, count: int) -> None:
    maps = heat(truth(table(0.1, 0.4, 0.9, lean=0.03)))
    graph = heat_graph(maps, LAYOUT)
    ends = partition.reach(maps[LINE], graph, LAYOUT)
    beside = replace(graph, x=graph.x + 3 / WIDE)
    x, slope, bend = bands.refine_all(
        maps[LINE], beside, ends, LAYOUT, bands.BandParams(count, way)
    )
    assert np.abs(x - graph.x).max() < 0.35 / WIDE
    assert np.abs(slope - 0.03).max() < 0.002 and np.nanmax(bend) < 0.6


def test_a_line_without_evidence_stays_where_it_was() -> None:
    maps = heat(truth(table(0.1, 0.4, 0.9)))
    graph = heat_graph(maps, LAYOUT)
    ends = np.full((3, 2), np.nan)
    x, _, bend = bands.refine_all(
        np.zeros_like(maps[LINE]), graph, ends, LAYOUT, bands.BandParams()
    )
    assert x.tolist() == graph.x.tolist() and np.isnan(bend).all()


def test_listed_settings_fit_the_budget() -> None:
    assert all(len(v) <= 50 for v in partition_study.configurations().values())
    assert len(partition_study.refinements()) == 8


class Page:
    def __init__(self, f1: float, right: bool) -> None:
        self.f1, self.structure_right = lambda: f1, right


def test_whole_pages_decide_only_where_f1_is_kept() -> None:
    printed = np.array([True, False])
    scores = {
        "first": [Page(0.9, False)] * 2,
        "bold": [Page(0.8, True)] * 2,
        "good": [Page(0.9, True), Page(0.9, False)],
    }
    assert partition_study.best_of(scores, printed, 0.9) == "good"  # type: ignore[arg-type]
    assert partition_study.best_of(scores, printed, 0.99) == "bold"  # type: ignore[arg-type]


def test_kinds_of_wrong_division() -> None:
    assert partition_oracle.kind_of([15], [9, 7]) == "1 read as 2"
    assert partition_oracle.kind_of([15], [16]) == "same number, extra line"
    assert partition_oracle.kind_of([9, 7], [8, 8]) == "same number, line too few or shared"


def test_the_frozen_conditions_pick_the_winner() -> None:
    r = partition_report

    def gap(d: float, low: float) -> dict:
        return {"difference": d, "low": low, "high": 1.0}

    def entry(structure: float, low: float) -> dict:
        names = (r.HALF, "boundary F1 @1%", r.F1, r.COUNT)
        kept = {k: gap(0.02, 0.01) for k in names}
        kept[partition_report.STRUCTURE] = gap(structure, low)
        return {"averaged": kept, "averaged, folds 3 and 4": kept, "printed": kept,
                "hand-drawn": kept}  # fmt: skip

    d = {f"{n} minus P0": entry(0.02, 0.01) for n in ("P2", "P3", "P4")}
    d["P1 minus P0"] = entry(0.005, 0.001)  # too little
    d |= {f"P0 + {b} minus P0": entry(0, 0) for b in partition_report._bands()}
    d |= {"P0 + bands minus P0": entry(0, 0), "P3 minus P2": entry(0, 0),
          "P3 minus usual count": entry(0, 0), "P3 minus random references": entry(0, 0),
          "P4 minus P2": entry(0.004, 0.001), "P3 minus P4": entry(0, -1)}  # fmt: skip
    assert partition_report.verdict(d)["replaces the division of M6b"] == "P2"
    d["P4 minus P2"] = entry(0.006, 0.001)
    result = partition_report.verdict(d)
    assert result["replaces the division of M6b"] == "P4" and not result["P1"]["all"]


def test_only_the_oracle_reads_the_truth_to_divide() -> None:
    for path in Path("src/htr_tables").glob("*.py"):
        if path.stem != "partition_oracle":
            assert "partition_oracle" not in path.read_text(encoding="utf-8"), path.name
    for name in ("partition", "bands"):
        text = Path(f"src/htr_tables/{name}.py").read_text(encoding="utf-8")
        assert "truths" not in text and "GroundTruth" not in text
