"""Comparing readings of dates. All texts are invented."""

import pytest

from htr_tables import dates


@pytest.mark.parametrize(("text", "form"), [
    ("28/8 1874", "dmY"), ("28/8 74.", "dmy"), ("1.2.03", "dmy"), ("28/8", "dm"),
    ('28/8 "', 'dm"'), ("1874.", "Y"), ("18 26/6 10.", "dmY"), ("2?/8 74", "dmy"),
    ("187", "other"), ("abc", "other"), ("", "other"),
])  # fmt: skip
def test_format(text, form):
    assert dates.format_of(text) == form


def test_separators_do_not_matter_but_digits_do():
    s = dates.score("28/8 74.", "28 8.74")
    assert (s.exact, s.numbers, s.digits, s.date) == (False, True, True, True)
    s = dates.score("28/8 74", "28/874")  # the space before the year is lost
    assert (s.numbers, s.digits, s.date) == (False, True, False)
    assert not dates.score("28/8 74", "23/8 74").digits


def test_an_unread_digit_matches_one_digit_only():
    assert dates.score("2?/1 80", "24/1 80").date
    assert not dates.score("2?/1 80", "2/1 80").digits
    assert not dates.score("2?/1 80", "2x/1 80").digits


def test_nothing_is_filled_in():
    assert not dates.score("28/8 74", "28/8 1874").date
    assert not dates.score("28/8", "28/8 74").digits


def test_edits_and_alignment():
    assert dates.edits("1874", "184") == (0, 1, 0)
    assert dates.edits("1874", "18774") == (0, 0, 1)
    assert dates.edits("1874", "1834") == (1, 0, 0)
    assert dates.edits("", "12") == (0, 0, 2)
    assert dates.align("12", "13") == [("1", "1"), ("2", "3")]
    assert dates.rate([(1, 0, 0), (0, 0, 2)], [4, 2]) == 0.5


def test_empty_and_invented_readings():
    assert dates.score("1/2", "").empty
    assert dates.score("1/2", "Maria").letters
    assert not dates.score("1/2", '1/2 "').letters


def test_what_each_digit_stands_for():
    assert dates.places_of("28/8 74") == (
        "day tens", "day ones", "month ones", "year tens", "year ones")  # fmt: skip
    assert len(dates.places_of("28/8 1874")) == len(dates.digits("28/8 1874"))


def test_calendar():
    assert dates.possible("29/2 74") is True  # the year is not looked at
    assert dates.possible("31/4") is False
    assert dates.possible("3/13") is False
    assert dates.possible("?/3") is None and dates.possible("1874") is None
