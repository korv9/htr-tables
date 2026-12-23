"""The publication check catches each class of leak. Bad strings are assembled here so that
this file passes the check itself."""

import subprocess

import pytest

from scripts import check_public


def errors(root, name, content=b"x"):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode())
    return "\n".join(check_public.check(root, [name]))


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("docs/page.jpg", "image outside docs/figures/"),
        ("docs/figures/new.png", "not listed"),
        ("data/x.txt", "must stay local"),
        ("results/restricted/x.csv", "must stay local"),
        ("models/notes.md", "must stay local"),
        ("docs/models/weights.bin", "must stay local"),
        ("docs/models/data/x.md", "must stay local"),
        ("features.npz", "data or model file"),
        ("tests/page.xml", "data or model file"),
    ],
)
def test_files_that_must_not_be_published(tmp_path, name, expected):
    assert expected in errors(tmp_path, name)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("root = 'C:/Us" + "ers/someone/x'", "absolute local path"),
        ("root = 'C:\\\\Us" + "ers\\\\someone'", "absolute local path"),
        ("see /home" + "/someone/data", "absolute local path"),
        ("mail someone" + "@archive.example", "e-mail address"),
        ("token = ghp" + "_" + "a" * 36, "secret"),
    ],
)
def test_text_that_must_not_be_published(tmp_path, text, expected):
    assert f"a.py:1: {expected}" in errors(tmp_path, "a.py", text)


def test_size_limit(tmp_path):
    assert "larger than" in errors(tmp_path, "big.csv", b"1" * (check_public.MAX_BYTES + 1))


def test_listed_figure_and_plain_text_pass(tmp_path):
    (tmp_path / "docs/figures").mkdir(parents=True)
    (tmp_path / "docs/figures/README.md").write_text("| `ok.png` | own chart |")
    assert errors(tmp_path, "docs/figures/ok.png") == ""
    assert errors(tmp_path, "a.md", "https://doi.org/10.1/x and data/ and @AGENTS.md") == ""


def test_ignored_files_are_left_out_and_untracked_ones_are_not(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("/data/\n")
    (tmp_path / "data").mkdir()
    (tmp_path / "data/secret.jpg").write_bytes(b"x")
    (tmp_path / "new.jpg").write_bytes(b"x")
    assert check_public.candidates(tmp_path) == [".gitignore", "new.jpg"]


def test_text_about_models_may_be_published(tmp_path):
    assert errors(tmp_path, "docs/models/cards/m0.md", "Plain text.\n") == ""
