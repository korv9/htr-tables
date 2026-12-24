"""Dates from text, when the order on the form is known. All texts are invented."""

import pytest

from htr_tables.date_norm import label_of, month_of, normalise, written
from htr_tables.dates import Date
from htr_tables.experiments.date_results import _judge, judge_finnish

BIRTH, DEATH = "year day month", "month day"


@pytest.mark.parametrize(
    ("text", "layout", "date"),
    [
        ("39 16/9", BIRTH, Date("16", "9", "39")),
        ("1866 14/4", BIRTH, Date("14", "4", "66")),
        ("00 24/09", BIRTH, Date("24", "9", "00")),
        ("3916/9", BIRTH, Date("16", "9", "39")),  # one way to cut only
        ("1866144", BIRTH, Date("14", "4", "66")),
        ("39 111", BIRTH, None),  # 11/1 or 1/11
        ("39 45/9", BIRTH, Date("45", "9", "39")),  # read so, impossible
        ("39", BIRTH, None),
        ("Jan. 22", DEATH, Date("22", "1", "")),
        ("1920 Maj 16", DEATH, Date("16", "5", "")),
        ('" 11', DEATH, Date("11", '"', "")),
        ("Aprit 4", DEATH, Date("4", "", "")),
        ("", DEATH, None),
        ("28/8 1874", "day month year", Date("28", "8", "74")),
    ],
)
def test_normalising(text, layout, date):
    assert normalise(text, layout) == date


def test_nearly_spelled_months():
    assert month_of("aprit", loose=True) == "4"
    assert month_of("jum", loose=True) == "" == month_of("ju", loose=True)  # june or july
    assert month_of("sten", loose=True) == ""


@pytest.mark.parametrize("label", ["16-09-39", "05-10-00", "22-01", '11-"'])
def test_every_way_of_writing_a_label_gives_it_back(label):
    layout = BIRTH if label.count("-") == 2 else DEATH
    truth = label_of(label)
    for text in written(truth, layout):
        assert normalise(text, layout) == truth
        verdict = _judge(truth, written(truth, layout), layout, text)
        assert verdict.date and verdict.exact and verdict.kind == "right"


def test_kinds_of_errors():
    def kind(label: str, text: str) -> str:
        layout = BIRTH if label.count("-") == 2 else DEATH
        return _judge(label_of(label), written(label_of(label), layout), layout, text).kind

    assert kind("16-09-39", "39 10/9") == "replaced"
    assert kind("16-09-39", "39 16") == "lost"
    assert kind("16-09-39", "39 16/99") == "added"
    assert kind("16-09-39", "Bo 16/9") == "letters"
    assert kind("11-01-39", "39 111") == "order"
    assert kind("16-04", "Aprit 16") == "word, near"
    assert kind("16-04", "Sten 16") == "word"
    assert kind("16-04", "") == "nothing"


def test_finnish_dates_keep_unread_digits_and_the_written_form():
    assert judge_finnish("2?/8 1874", "28/8 74").date
    assert not judge_finnish("28/8", "28/8 74").date  # a year was made up
    assert judge_finnish("28/8", "28.8").exact


def test_layout_is_guessed_from_how_a_date_is_written() -> None:
    from htr_tables.date_norm import guess_layout

    known = {"49 31/7": "year day month", "1846 31/3": "year day month", "Jan 22": "month day",
             '" 7': "month day", "31/7 49": "day month year", "31/7 1849": "day month year",
             "2/7": "day month year", "2 7 49": ""}  # fmt: skip
    assert {t: guess_layout(t) for t in known} == known


def test_a_month_word_after_the_year_is_understood() -> None:
    from htr_tables.date_norm import understood

    assert understood("1829 14 nov", "year day month") == Date("14", "11", "29")
    assert understood("Noo. 4", "month day") == Date("4", "11", "")
    assert understood("49 31/7", "year day month") == Date("31", "7", "49")


def test_every_text_a_guided_reader_may_write_is_a_date_of_its_layout() -> None:
    from htr_tables.date_norm import LAYOUTS, normalise, possible, texts_of

    for layout in LAYOUTS:
        for text in texts_of(layout)[::997]:
            found = normalise(text, layout)
            assert found and (possible(found) or '"' in text), text


def test_a_guide_follows_its_texts() -> None:
    import numpy as np

    from htr_tables.readers import Guide

    class Words:
        all_special_ids = (0, 1)

        def __call__(self, texts, add_special_tokens):
            assert not add_special_tokens
            return type("R", (), {"input_ids": [[ord(c) for c in t] for t in texts]})

    guide = Guide(["1/2", "1/3"], Words(), 0, 1)
    assert guide(0, np.array([1])) == [0]  # the sign for the start comes first
    assert guide(0, np.array([1, 0])) == [ord("1"), 1]  # or nothing at all
    assert guide(0, np.array([1, 0, ord("1"), ord("/")])) == [ord("2"), ord("3")]
    assert guide(0, np.array([1, 0, *map(ord, "1/2")])) == [1]
    assert guide(0, np.array([1, 0, *map(ord, "9")])) == [1]


def test_a_record_keeps_raw_text_and_adds_no_century() -> None:
    from htr_tables.date_norm import record

    known = {"46 31/3": ("XX46-03-31", "written"), "1846 31/3": ("1846-03-31", "written"),
             "Juni 2": ("XXXX-06-02", "missing"), '28/8 "': ("XXXX-08-28", "ditto mark"),
             "31/2": ("", "missing"), "Anders": ("", "missing")}  # fmt: skip
    for text, (date, source) in known.items():
        made = record(text)
        assert (made.raw_text, made.normalized_date, made.year_source) == (text, date, source)
