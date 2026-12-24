import cv2
import numpy as np

from htr_tables.cell_layout import around_writing, dark, flags, look, verticals, without_rules


def cell(rule: int | None = 130, text: str = "46", at: tuple[int, int] = (20, 190)) -> np.ndarray:
    made = np.full((240, 260, 3), 225, np.uint8)
    if rule:
        cv2.line(made, (rule, 0), (rule + 2, 239), (60, 60, 60), 2)
    cv2.putText(made, text, at, cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.8, (40, 40, 40), 4)
    return made


def test_a_printed_rule_is_found_and_painted_over_but_writing_stays() -> None:
    before = cell()
    assert len(verticals(dark(before))) == 1
    after = without_rules(before)
    assert verticals(dark(after)) == []
    assert after[10:100, 125:138].min() > 200
    assert np.array_equal(after[:, :110], before[:, :110])


def test_flags() -> None:
    assert flags(look(cell(text="")), 0.5) == ("blank",)
    assert flags(look(cell(rule=60, at=(90, 190))), 0.62) == ("shifted",)
    assert "shifted" not in flags(look(cell(rule=60, at=(90, 190))))  # the form is not known
    above = cell()
    cv2.putText(above, "1918", (10, 55), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.6, (40, 40, 40), 4)
    assert "writing above" in flags(look(above), 0.5)
    crossed = cell()
    cv2.line(crossed, (0, 175), (259, 165), (40, 40, 40), 4)
    assert "crossed" in flags(look(crossed), 0.5)


def test_the_box_around_writing() -> None:
    box = around_writing(cell(), 0.25)
    assert box is not None
    left, top, right, low = box
    assert left < 30 and right < 125 and 100 < top < 160 and 185 < low < 215
    assert around_writing(cell(text=""), 0.25) is None
