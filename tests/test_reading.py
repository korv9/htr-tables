"""Jobs that read cells, with a pretended reader and drawn images. No weights."""

import numpy as np
import pytest

from htr_tables import readers
from htr_tables.crops import Recipe
from htr_tables.experiments import cloud_cost, cloud_data, reading
from htr_tables.experiments.jobs import TASKS, write_whole

SQUARE = [10.0, 10.0, 60.0, 10.0, 60.0, 40.0, 10.0, 40.0]
AWAY = [v + 9000 for v in SQUARE]


class Pretended:
    aspect = 4.0

    def read(self, images):
        return [readers.Read(f"{m.shape[1]}x{m.shape[0]}", 0.9, 0.8) for m in images]


@pytest.fixture
def drawn(monkeypatch):
    import cv2

    page = cv2.imencode(".jpg", np.full((100, 100, 3), 200, np.uint8))[1].tobytes()
    monkeypatch.setattr(reading, "listed", lambda *a: [{"path": f"{k}.jpg"} for k in range(3)])
    monkeypatch.setattr(reading.worker, "data_file", lambda *a: page)
    monkeypatch.setattr(readers, "load", lambda *a: Pretended())
    monkeypatch.setattr(cloud_data, "allowlist", lambda name: [{"path": "a", "sha256": "b"}])


def _args(**more):
    return {"images": "v", "reader": "lion", "variant": "", "pages": [[0, [SQUARE, AWAY]]],
            "recipe": vars(Recipe("box")), "batch": 2, **more}  # fmt: skip


def test_answers_keep_the_order_and_cells_outside_the_image_are_none(drawn):
    pages = [[0, [SQUARE, AWAY, SQUARE]], [2, [SQUARE]]]
    cells = reading.read_cells(_args(pages=pages), 0)["cells"]
    assert [c and c[0] for c in cells] == ["50x30", None, "50x30", "50x30"]


def test_padding_follows_the_reader(drawn):
    recipe = vars(Recipe("box", fit="pad"))
    assert reading.read_cells(_args(recipe=recipe), 0)["cells"][0][0] == "120x30"


def test_nothing_is_read_twice(drawn, tmp_path):
    wanted = [("", Recipe("box"), [(0, SQUARE), (1, SQUARE), (0, SQUARE)])]
    (job,) = reading.jobs_for("lion", wanted, done={})
    assert [len(p) for _, p in job.args["pages"]] == [1, 1]
    row = {"job": {"task": "read-cells", "args": dict(job.args)},
           "value": reading.read_cells(job.args, 0)}  # fmt: skip
    write_whole(tmp_path / "read-x/jobs/1.json", row)
    done = reading.known(tmp_path)
    assert len(done) == 2
    assert reading.jobs_for("lion", wanted, done=done) == ()
    assert reading.jobs_for("fin", wanted, done=done) != ()


def test_pages_stay_whole():
    places = [(k % 5, [float(k)] * 8) for k in range(50)]
    parts = list(reading.split(places, 15))
    assert [sum(len(p) for _, p in part) for part in parts] == [20, 20, 10]


def test_reading_is_limited_to_europe_and_to_two_dollars():
    assert TASKS["read-cells"].needs & cloud_data.EUROPE
    assert cloud_cost.limit_of("read-formal-lion-modal-gpu-12345678") == (2.0, ("read-",))


def test_greedy_ctc():
    best = np.array([0, 1, 1, 0, 1, 2, 2, 0])
    made = readers.collapse(best, np.full(8, 0.5), ("", "8", "1"))
    assert made.text == "881" and made.confidence == pytest.approx(0.5)
    assert readers.collapse(np.zeros(3, int), np.ones(3), ("",)).text == ""


def test_a_changed_weight_file_is_refused(monkeypatch, tmp_path):
    import io

    monkeypatch.setenv("HTR_MODELS", str(tmp_path))
    monkeypatch.setattr(readers.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"other"))
    with pytest.raises(ValueError, match="not the file that was approved"):
        readers.fetch("ctc")
    assert not [f for f in tmp_path.rglob("*") if f.is_file()]
