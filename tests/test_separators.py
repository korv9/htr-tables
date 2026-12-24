"""Lines from heat maps, targets and a very small training, on invented pages."""

import numpy as np
import pytest

from htr_tables import separators
from htr_tables.contracts import Boundary, GroundTruth, Prediction, Table
from htr_tables.layouts import Layout
from htr_tables.metrics import score_page
from htr_tables.separators import LINE, TALL, WIDE, heat_tables, line_rows, page_array

SIZE = (1600, 1200)
LAYOUT = Layout("p", SIZE, np.array([]), np.array([]), 0.1, 0.9, (0.0, 0.0))


def table(*x: float, top: float = 150, bottom: float = 1050, lean: float = 0.0) -> Table:
    ends = [((v * 1600, top), (v * 1600 + lean * (bottom - top), bottom)) for v in x]
    a, *inner, b = ends
    return Table((a[0], b[0], b[1], a[1]), tuple(Boundary(*v) for v in inner))


def truth(*tables: Table) -> GroundTruth:
    return GroundTruth("p", *SIZE, tables)


def heat(real: GroundTruth) -> np.ndarray:
    maps, y, x = np.zeros((3, TALL, WIDE)), (np.arange(TALL) + 0.5) / TALL, np.arange(WIDE) + 0.5
    for x0, y0, x1, y1, role in line_rows(real):
        centre = (x0 + (x1 - x0) * (y - y0) / (y1 - y0)) * WIDE
        line = np.exp(-0.5 * ((x - centre[:, None]) / 2) ** 2) * ((y >= y0) & (y <= y1))[:, None]
        for k in {LINE, int(role)}:
            maps[k] = np.maximum(maps[k], line)
    return maps


@pytest.mark.parametrize(
    "tables",
    [
        (table(0.1, 0.2, 0.5, 0.9),),
        (table(0.05, 0.2, 0.49, lean=-0.03), table(0.51, 0.7, 0.75, 0.95, lean=0.04)),
        (table(0.05, 0.3, 0.5), table(0.5, 0.8, 0.95)),  # one line for two tables
    ],
)
def test_right_maps_give_the_right_page(tables: tuple[Table, ...]) -> None:
    real = truth(*tables)
    found = heat_tables(heat(real), LAYOUT, 0.4, 1.0)
    assert score_page(real, Prediction("p", *SIZE, "M6", "R", tuple(found))).structure_right


def test_an_empty_map_gives_no_table() -> None:
    assert heat_tables(np.zeros((3, TALL, WIDE)), LAYOUT, 0.4, 1.0) == []


def test_lines_are_counted_at_each_threshold() -> None:
    real = truth(table(0.1, 0.3, 0.9))
    maps = heat(truth(table(0.1, 0.3, 0.6, 0.9)))[LINE]
    maps[TALL // 2 :, 600:630] = 0  # half of the wrong line
    count = separators.found_lines(maps, line_rows(real), SIZE, (0.3, 0.8))
    assert count.tolist() == [[3, 4, 3], [3, 3, 3]]


def test_a_thin_line_survives_a_large_page() -> None:
    page = np.full((4000, 9000), 230, np.uint8)
    page[:, 4000:4002] = 60
    small = page_array(page)
    assert small.shape == (3, TALL, WIDE) and small.dtype == np.uint8
    column = round(4000 / 9000 * WIDE)
    dark = 230 - small[:, 300, column - 2 : column + 3].min(1).astype(int)
    assert dark[1] > 100 and dark[1] > 2.5 * dark[0]


def test_roles_of_lines() -> None:
    rows = line_rows(truth(table(0.1, 0.3, 0.9)))
    assert rows[:, 4].tolist() == [1, 0, 2]
    assert rows[0].tolist() == pytest.approx([0.1, 0.125, 0.1, 0.875, 1])


# --- network -------------------------------------------------------------------------------------


def drawn(rows: np.ndarray) -> np.ndarray:
    page = np.full((3, TALL, WIDE), 230, np.uint8)
    for x0, y0, _, y1, _ in rows:
        page[:, round(y0 * TALL) : round(y1 * TALL), round(x0 * WIDE)] = 60
    return page


@pytest.mark.slow
@pytest.mark.parametrize("way", ["distort", "mild"])
def test_targets_follow_the_page_when_it_is_distorted(way: str) -> None:
    torch = pytest.importorskip("torch")
    from htr_tables import segmenter

    rows = line_rows(truth(table(0.2, 0.45, 0.8)))
    pages = torch.from_numpy(np.stack([drawn(rows)] * 4)).float() / 255
    gen = torch.Generator().manual_seed(3)
    params = segmenter.M6Params(target="binary", half=1.0)
    out, moved = getattr(segmenter, way)(pages, segmenter.pad_rows([rows] * 4), gen)
    maps, weight = segmenter.draw_targets(moved, params)
    assert set(moved[0, :, 4].tolist()) == {0.0, 1.0, 2.0}
    for page, line in zip(out[:, 1], maps[:, LINE], strict=True):
        assert page[line > 0].mean() < page[line == 0].mean() - 0.1
    assert weight.min() == 0 and maps[:, 1].sum() > 0 and maps[:, 2].sum() > 0


@pytest.mark.slow
def test_a_small_network_learns_and_goes_on_after_a_stop(monkeypatch) -> None:
    torch = pytest.importorskip("torch")
    from htr_tables import segmenter

    # A small page keeps this quick.
    for module in (segmenter, separators):
        monkeypatch.setattr(module, "TALL", 64)
        monkeypatch.setattr(module, "WIDE", 128)
    monkeypatch.setitem(globals(), "TALL", 64)
    monkeypatch.setitem(globals(), "WIDE", 128)
    rng, rows = np.random.default_rng(0), []
    for _ in range(4):
        x = np.sort(rng.choice(np.arange(10, 118, 9), 4, replace=False)) / 128
        rows.append(line_rows(truth(table(*x))))
    pages = segmenter.Pages(torch.from_numpy(np.stack([drawn(r) for r in rows])), rows, [SIZE] * 4)
    params = segmenter.M6Params(width=4, epochs=6, every=2, batch=2, augment=False, sigma=1.0)
    states: list[bytes] = []
    net, whole = segmenter.train(params, pages, pages, 0, save=states.append, save_every=0)
    assert whole["curve"][-1]["loss"] < whole["curve"][0]["loss"]
    again, rest = segmenter.train(params, pages, pages, 0, kept=states[2])
    assert rest["began at epoch"] == 3
    assert [r["loss"] for r in rest["curve"]] == [r["loss"] for r in whole["curve"]]
    for a, b in zip(net.state_dict().values(), again.state_dict().values(), strict=True):
        assert torch.equal(a, b)


@pytest.mark.slow
def test_both_networks_keep_the_size_of_the_page() -> None:
    torch = pytest.importorskip("torch")
    from htr_tables import segmenter

    for encoder in ("scratch", "resnet18"):
        net = segmenter.network(segmenter.M6Params(encoder=encoder, width=4)).eval()
        with torch.no_grad():
            assert net(torch.zeros(1, 3, 64, 96)).shape == (1, 3, 64, 96)
