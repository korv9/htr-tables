import hashlib
import io
import json
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from htr_tables import acquire, outside
from htr_tables.acquire import Checksum, Corrupt, Refused
from htr_tables.experiments import outside_gallery

BODY = bytes(range(256)) * 400
SHA = hashlib.sha256(BODY).hexdigest()


@pytest.fixture
def server(monkeypatch):
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            asked = self.headers.get("Range")
            seen.append((self.path, asked, self.headers.get("Authorization")))
            if self.path == "/no":
                self.send_error(403)
                return
            first, last = 0, len(BODY) - 1
            if asked and self.path != "/whole":
                a, b = asked.removeprefix("bytes=").split("-")
                first, last = int(a), int(b or last)
                self.send_response(206)
            else:
                self.send_response(200)
            self.send_header("Content-Length", str(last + 1 - first))
            self.end_headers()
            part = BODY[first : last + 1]
            breaks = self.path == "/breaks" and len(seen) == 1
            self.wfile.write(part[:1000] if breaks else part)

        def log_message(self, *_):
            pass

    monkeypatch.setattr(acquire.time, "sleep", lambda _: None)
    made = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=made.serve_forever, args=(0.01,), daemon=True).start()
    yield f"http://127.0.0.1:{made.server_port}", seen
    made.shutdown()
    made.server_close()


def test_broken_download_goes_on(server, tmp_path):
    url, seen = server
    how = acquire.download(url + "/breaks", tmp_path / "f", Checksum("sha256", SHA), {})
    assert (tmp_path / "f").read_bytes() == BODY and how == "sha256, pinned"
    assert [s[1] for s in seen] == [None, "bytes=1000-"]
    assert not list(tmp_path.glob("*.part"))


def test_other_content_is_not_kept(server, tmp_path):
    with pytest.raises(Corrupt):
        acquire.download(server[0] + "/f", tmp_path / "f", Checksum("sha256", "0" * 64), {})
    assert not list(tmp_path.iterdir())


def test_refusal_is_final(server, tmp_path):
    with pytest.raises(acquire.urllib.error.HTTPError):
        acquire.download(server[0] + "/no", tmp_path / "f", None, {})
    assert len(server[1]) == 1  # asked once, not again


def test_piece_of_a_file(server, tmp_path):
    acquire.download(server[0] + "/f", tmp_path / "f", None, {}, (300, 700))
    assert (tmp_path / "f").read_bytes() == BODY[300:700]
    with pytest.raises(Refused, match="whole file"):
        acquire.download(server[0] + "/whole", tmp_path / "g", None, {}, (300, 700))


def test_fetch_is_idempotent_and_state_sees_damage(server, tmp_path):
    url, seen = server
    entry = {"title": "made", "kind": "url", "ref": url + "/", "revision": "1", "licence": "none",
             "cloud": "never", "files": {"a/f": {"bytes": len(BODY), "sha256": SHA}}}  # fmt: skip
    assert acquire.state(entry, tmp_path) == ("absent", [])
    assert acquire.fetch("made", entry, tmp_path) == 1
    assert acquire.fetch("made", entry, tmp_path) == 0 and len(seen) == 1
    assert acquire.state(entry, tmp_path, hashes=True) == ("ready", [])
    (tmp_path / "a/f").write_bytes(BODY[::-1])  # same size
    assert acquire.state(entry, tmp_path)[0] == "ready"
    assert acquire.state(entry, tmp_path, hashes=True)[0] == "damaged"
    (tmp_path / "a/f").write_bytes(b"")
    assert acquire.state(entry, tmp_path)[0] == "absent"
    with pytest.raises(Refused, match="pinned"):
        acquire.fetch("made", {k: v for k, v in entry.items() if k != "revision"}, tmp_path)
    entry["files"]["big"] = {"bytes": acquire.LIMIT}
    with pytest.raises(Refused, match="larger"):
        acquire.fetch("made", entry, tmp_path)


def test_room(tmp_path, monkeypatch):
    acquire.room(1_000, tmp_path / "not/there/yet", free=acquire.FLOOR + 1_000)
    with pytest.raises(Refused, match="must stay"):
        acquire.room(1_001, tmp_path, free=acquire.FLOOR + 1_000)
    monkeypatch.setenv("HTR_MIN_FREE_BYTES", str(acquire.FLOOR + 1))
    with pytest.raises(Refused):
        acquire.room(1_000, tmp_path, free=acquire.FLOOR + 1_000)


@pytest.mark.parametrize("name", ["../x", "a/../../x", "/x", "C:/x", "a\\..\\..\\x", ""])
def test_unsafe_names(tmp_path, name):
    with pytest.raises(Refused):
        acquire.inside(tmp_path, name)


def test_login_stays_with_the_first_host(monkeypatch):
    monkeypatch.setenv("KAGGLE_USERNAME", "u")
    monkeypatch.setenv("KAGGLE_KEY", "k")
    request = acquire.urllib.request.Request("https://www.kaggle.com/x")
    for name, value in acquire._kaggle_login().items():
        request.add_unredirected_header(name, value)
    moved = acquire.urllib.request.HTTPRedirectHandler().redirect_request(
        request, None, 302, "", {}, "https://storage.googleapis.com/y"
    )
    assert request.has_header("Authorization") and not moved.has_header("Authorization")


def test_pins_are_complete():
    for key, entry in acquire.load().items():
        assert entry["revision"] and entry["files"], key
        assert entry["cloud"] in ("never", "private-allowlist")
        for name, pin in entry["files"].items():
            assert {"sha256", "md5"} & set(pin) or entry["kind"] == "huggingface", (key, name)
        assert all(n in entry["files"] for part in entry.get("subsets", {}).values() for n in part)


def test_pieces_of_a_zip():
    made = io.BytesIO()
    with zipfile.ZipFile(made, "w", zipfile.ZIP_DEFLATED) as z:
        for n in range(5):
            z.writestr(f"{n}.jpg", bytes([n]) * 5000)
    data = made.getvalue()
    second = data.find(b"PK\x03\x04", 10)
    fourth = [i for i in range(len(data)) if data[i : i + 4] == b"PK\x03\x04"][3]
    found = list(outside.pieces(data[second - 5 : fourth + 40]))  # cut on both sides
    assert found == [("1.jpg", bytes([1]) * 5000), ("2.jpg", bytes([2]) * 5000)]
    spoiled = bytearray(data)
    spoiled[14] ^= 1  # the checksum of the first
    with pytest.raises(ValueError, match="damaged"):
        list(outside.pieces(bytes(spoiled)))


def test_labels_and_volumes(tmp_path):
    with zipfile.ZipFile(tmp_path / "z", "w") as z:
        for part, page in (("train", "A1_1.jpg"), ("test", "A1_2.jpg")):
            z.writestr(f"d/swedish-records-birth-dates/labels/{part}/TypeA_birth-dates-1.csv",
                       f'image_id,date\r\n{page},"09-"""\r\n')  # fmt: skip
    found = outside.dare_labels(tmp_path / "z")
    assert found["TypeA_birth-dates-1", "A1_1.jpg"] == ('09-"', "train")
    assert found["TypeA_birth-dates-1", "A1_2.jpg"][1] == "test"
    assert outside.volume_of("1843-1899_mixed_1800_eval_lines_1.parquet")[1] == "1843-1899"
    with pytest.raises(ValueError):
        outside.volume_of("other.parquet")


def test_evaluation_lines_stay_closed(tmp_path):
    names = [f"line:{n}" for n in range(4000)]
    share = sum(map(outside_gallery.is_open, names)) / len(names)
    assert 0.04 < share < 0.062
    items = [outside.Item("d", n, "v", "p", "secret 1", b"no picture") for n in names[:300]]
    numbers = outside_gallery.Numbers()
    shown = outside_gallery.draw(items, numbers, lambda i: outside_gallery.is_open(i.id))
    assert numbers.items == 300 and numbers.unreadable == 300 and shown
    assert all(outside_gallery.is_open(i.id) for i in shown)
    assert "secret" not in json.dumps(numbers.summary())
