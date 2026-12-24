"""Words, lists of words, spoiled titles and the rule that chooses a share."""

from collections import Counter

import numpy as np
import pytest

from htr_tables.experiments import blending, cloud_data, occupation_study, spotting, text_study


def test_words_are_right_at_their_place():
    got = text_study.words("Drg. Anders Åhman", "Drg Andres Åhman -")
    assert [(w, ok) for w, _, ok in got] == [("Drg", True), ("Anders", False), ("Åhman", True)]
    assert [k for _, k, _ in got] == ["title", "name or place", "name or place"]
    assert text_study.words("Torparila", "")[0][1] == "name or place"  # one word is no title


def test_the_nearest_word_and_the_more_common_of_two():
    known = Counter({"kuopio": 5, "kuopia": 1, "iisalmi": 3})
    assert text_study.nearest("kuopi", known) == ("kuopio", pytest.approx(0.2))


def test_the_part_of_a_reading_that_stands_for_a_title(monkeypatch):
    monkeypatch.setattr(occupation_study, "known_words", lambda: Counter({"bonden": 2}))
    assert occupation_study.pieces("Kom bonden Pehr", "Kom bodcn Pehr") == [("bonden", "bodcn")]
    assert occupation_study.pieces("Kom Pehr", "Kom Pehr") == []


def test_spoiled_letters(monkeypatch):
    monkeypatch.setattr(occupation_study, "errors",
                        lambda: {"a": ["o"], "any": ["o"], "+": ["n"]})  # fmt: skip
    rng = np.random.default_rng(0)
    assert occupation_study.spoiled("smed", 0.0, "random", rng) == "smed"
    assert occupation_study.spoiled("smed", 1.0, "as read", rng) != "smed"
    many = "".join(occupation_study.spoiled("a" * 50, 0.1, "random", rng) for _ in range(100))
    assert 0.05 < 1 - many.count("a") / 5000 < 0.13


def test_a_title_is_mended_only_if_near():
    assert occupation_study.near("skomakore", ["skomakare", "smed"]) == "skomakare"
    assert occupation_study.near("xyz", ["skomakare", "smed"]) == "xyz"


def test_the_share_that_is_chosen():
    def row(swedish: float, finnish: float, rise: float) -> dict:
        return {"swedish, guided": [swedish], "finnish, guided": [finnish],
                "text": {"rise": [rise]}}  # fmt: skip

    rows = {"0.0": row(0.86, 0.66, 0), "0.25": row(0.88, 0.70, 0.2), "0.5": row(0.88, 0.701, 0.5),
            "0.75": row(0.9, 0.9, 3)}  # fmt: skip
    assert blending.chosen(rows) == 0.25  # a tie goes to less of the trained weights
    assert [blending.verdict(v) for v in (0.1, -1, -3)] == ["confirmed", "harmless", "failed"]


def test_no_reserve_volume_was_read_before():
    old = {r["path"].split("/")[1].split("_")[0] for r in cloud_data._rows("dare-cells")}
    new = {r["path"].split("/")[1].split("_")[0] for r in cloud_data._rows("dare-reserve")}
    assert len(new) == 31 and not old & new


def test_edits_at_once_are_those_of_the_plain_method():
    some = ["kuopio", "kuopia", "", "iisalmi", "kpio", "pielavesi"]
    for a in some:
        plain = [text_study.edits(a, b) / max(len(a), len(b), 1) for b in some]
        assert spotting.edits_to(a, some) == pytest.approx(plain)


def test_average_precision_with_and_without_ties():
    far, right = np.array([1.0, 2, 3, 4]), np.array([1.0, 0, 1, 0])
    assert spotting.average_precision(far, right) == pytest.approx((1 + 2 / 3) / 2)
    tied = spotting.average_precision(np.zeros(2), np.array([1.0, 0]))
    assert tied == pytest.approx(0.75)  # first or second, equally likely
    assert spotting.ranks(np.array([[0.2, 0.1, 0.2]])).tolist() == [[1.5, 0, 1.5]]


def test_one_reading_goes_to_the_cells_near_it():
    truth = ["a", "a", "a", "b", "b", "b"] * 4
    at = np.array([0.0 if t == "a" else 1.0 for t in truth])
    judged = np.arange(len(truth)) % 2 == 0
    got = spotting.spread(np.abs(at[:, None] - at), truth, judged, ["x"] * len(truth))
    assert got["read by a person"] == 2 and got["of them right"] == got["judged cells"]
