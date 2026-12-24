import hashlib
import json

import pytest

from htr_tables import acquire, registry
from htr_tables.experiments import cloud_data


def test_page_is_up_to_date():
    assert registry.PAGE.read_text(encoding="utf-8") == registry.page()


def test_rights_agree_with_the_cloud_module():
    for name, d in registry.load().items():
        assert (registry.PAGE.parent / d["page"]).is_file()
        if d["cloud"] == "never" and name != "mantalsuppgift-1870":  # one page, no task reads it
            assert name in cloud_data.FORBIDDEN_REMOTE


def test_where_data_lies(tmp_path):
    local = tmp_path / "roots.json"
    assert registry.root("ardis", {}, local).as_posix() == "data/ardis"
    local.write_text(json.dumps({"ARDIS_DATA_ROOT": "there"}), "utf-8")
    assert registry.root("ardis", {}, local).as_posix() == "there"
    assert registry.root("ardis", {"ARDIS_DATA_ROOT": "here"}, local).as_posix() == "here"


@pytest.fixture
def entry(monkeypatch):
    content = b"a;b\n"
    sha = hashlib.sha256(content).hexdigest()
    made = {"files": {"x.csv": sha, "y.csv": None}, "headers": {"x.csv": ["a", "b"]}}
    monkeypatch.setattr(registry, "load", lambda: {"made": made})
    return content


def test_ready(tmp_path, entry):
    assert registry.ready("made", tmp_path / "none")[0] == "absent"
    assert registry.ready("made", tmp_path)[0] == "absent"
    (tmp_path / "x.csv").write_bytes(entry)
    assert registry.ready("made", tmp_path) == ("incomplete", ["missing: y.csv"])
    (tmp_path / "y.csv").write_bytes(b"")
    assert registry.ready("made", tmp_path, hashes=True) == ("ready", [])
    (tmp_path / "x.csv").write_bytes(b"a;secret\n1;2\n")
    state, why = registry.ready("made", tmp_path, hashes=True)
    assert state == "damaged" and len(why) == 2
    assert "secret" not in " ".join(why)


def test_git_hash(tmp_path):
    (tmp_path / "f").write_bytes(b"hello\n")
    # `git hash-object` of the same bytes
    assert registry._digest(tmp_path / "f", True) == "ce013625030ba8dba906f756967f9e9ca394464a"


def test_register_must_be_complete(tmp_path):
    data = json.loads(registry.REGISTER.read_text(encoding="utf-8"))
    del data["ardis"]["licence"]
    (tmp_path / "d.json").write_text(json.dumps(data), "utf-8")
    with pytest.raises(ValueError, match="licence"):
        registry.load(tmp_path / "d.json")


def test_what_is_fetched_is_registered_and_the_two_lists_agree():
    known = registry.load()
    for name, pin in acquire.load().items():
        if name not in known:  # parts of others
            assert name in ("georg-younger-maps", "dare-sample", "dare-spread", "dare-reserve")
            continue
        assert known[name]["cloud"] == pin["cloud"]
        assert known[name]["images_public"] == pin["images_public"]
        assert known[name]["licence"] == pin["licence"]


def test_a_count_from_swedpop_is_never_told():
    assert registry.load()["swedpop"]["observations"] is None
