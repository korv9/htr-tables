"""What Sprints 1.5.11 to 1.5.15 must not get wrong. Data are invented."""

import json

import numpy as np
import pytest

from htr_tables import date_norm
from htr_tables.experiments import annotation_study, cloud, date_review, final, review_page
from htr_tables.experiments.cloud_data import Refused
from htr_tables.files import file_hash, write_whole


def test_half_way_is_the_mean_and_leaves_whole_numbers():
    torch = pytest.importorskip("torch")
    from htr_tables.experiments.tuning import blended

    old = {"w": torch.tensor([0.0, 2.0]), "n": torch.tensor([3])}
    new = {"w": torch.tensor([1.0, 4.0]), "n": torch.tensor([9])}
    half = blended(old, new, 0.5)
    assert half["w"].tolist() == [0.5, 3.0] and half["n"].tolist() == [3]
    assert blended(old, new, 0.0)["w"].tolist() == [0.0, 2.0]


def test_cells_to_annotate_are_chosen_without_their_labels(monkeypatch):
    rng = np.random.default_rng(0)
    known = rng.normal(size=(200, 8)), rng.random(200), [f"g{k % 7}" for k in range(200)]
    monkeypatch.setattr(annotation_study, "_known", lambda: known)
    monkeypatch.setattr(annotation_study.study, "targets", lambda: pytest.fail("a label was read"))
    for way in annotation_study.WAYS:
        some = annotation_study.choose(way, 0.1)
        assert len(set(some)) == len(some) == 20 and max(some) < 200, way
    assert set(annotation_study.choose("unsure", 0.1)) == set(np.argsort(known[1])[:20].tolist())
    spread = [known[2][k] for k in annotation_study.choose("spread", 0.1)]
    assert max(map(spread.count, set(spread))) - min(map(spread.count, set(spread))) <= 1


def test_the_guide_of_the_ward_ledger_writes_dates_that_are_understood_again():
    texts = list(date_norm.texts_of("year month day"))
    assert "1849 Maj 5" in texts and not any("Feb 31" in t for t in texts)
    for text in texts[:: len(texts) // 300]:
        date = date_norm.understood(text, "year month day")
        assert date is not None and date.year == text[2:4], text


def test_a_plan_is_refused_when_modal_has_other_code(tmp_path):
    file = tmp_path / "deployed.json"
    with pytest.raises(Refused):
        cloud.check_deployed(file)
    write_whole(file, {"code": "older"})
    with pytest.raises(Refused):
        cloud.check_deployed(file)
    write_whole(file, {"code": cloud.code_hash()})
    cloud.check_deployed(file)


def test_the_blind_page_shows_no_suggestion(monkeypatch, tmp_path):
    class Strip:
        id, folio, row, flags, box = "07393-f001-r01", 1, 1, (), (10, 20, 60, 40)
        picture = np.full((20, 50, 3), 200, np.uint8)

    folder = tmp_path / "htrflow"
    folder.mkdir()
    said = {"page_id": "07393-f001", "row": 1, "raw_text": "1849 Maj 5", "confidence": 0.4321}
    (folder / "a.records.jsonl").write_text(json.dumps(said) + "\n", "utf-8")
    scan = np.full((80, 600, 3), 200, np.uint8)
    monkeypatch.setattr(review_page.ledger_dates, "RUNS", tmp_path)
    monkeypatch.setattr(review_page.ledger_dates, "strips", lambda: (Strip(),))
    monkeypatch.setattr(review_page.ledger_dates, "drawn", lambda _: [0])
    monkeypatch.setattr(review_page.ledger_dates, "folios", lambda: ((scan, None),))
    assert "1849 Maj 5" in review_page.page(review_page.items("review"), "review")
    blind = review_page.page(review_page.items("blind"), "blind")
    assert "1849 Maj 5" not in blind and "0.4321" not in blind


def test_errors_found_by_cell_and_by_page():
    sure = np.array([0.1, 0.9, 0.2, 0.8, 0.95, 0.99, 0.97, 0.96, 0.98, 0.94])
    right = np.array([False, True, False, True, True, True, True, True, True, True])
    pages = list("aabbcccddd")
    assert date_review.found_at(sure, right, 0.2) == 1
    assert date_review.by_page(sure, right, pages, 0.2) == 0.5  # the good half of page b or a
    assert date_review.by_page(sure, right, pages, 0.4) == 1


def test_the_chance_is_fitted_on_development_cells_only():
    rng = np.random.default_rng(1)
    x, right = rng.normal(size=(120, 2)), rng.random(120) > 0.4
    made = date_review.Signals({"confidence": x}, right, ["v"] * 120, ["p"] * 120, 80)
    other = right.copy()
    other[80:] = ~other[80:]
    same = date_review.Signals({"confidence": x}, other, ["v"] * 120, ["p"] * 120, 80)
    np.testing.assert_array_equal(date_review.chance(made, ["confidence"]),
                                  date_review.chance(same, ["confidence"]))  # fmt: skip


def test_the_test_split_stays_closed_without_an_approval_of_this_protocol(monkeypatch, tmp_path):
    monkeypatch.setattr(final, "OUT", tmp_path)
    for name in ("read_manifest", "image_files", "annotation_files", "read_page", "predict"):
        monkeypatch.setattr(final, name, lambda *_: pytest.fail("the test split was touched"))
    with pytest.raises(final.Sealed):
        final.run("test")
    with pytest.raises(final.Sealed):
        final._truths([], "test")
    write_whole(tmp_path / "approval.json", {"protocol sha256": "of another protocol"})
    with pytest.raises(final.Sealed):
        final.run("test")
    write_whole(tmp_path / "approval.json", {"protocol sha256": file_hash(final.PROTOCOL)})
    final.approved()


def test_pages_of_unseen_volumes_are_the_frozen_cohort():
    assert len(final._fresh("test")) == 74 and len(final._fresh("dev")) == 90


def test_no_approval_has_been_written():
    """Remove this test only together with the logged opening of the test split."""
    assert not (final.OUT / "approval.json").exists()
