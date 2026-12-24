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
