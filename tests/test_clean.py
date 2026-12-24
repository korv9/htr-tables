import shutil
import subprocess
import sys

import pytest

from scripts import clean


@pytest.mark.skipif(shutil.which("git") is None, reason="needs Git")
def test_only_caches_go_and_only_when_asked(tmp_path, monkeypatch, capsys):
    root = tmp_path.resolve()
    kept = ["data/a.jpg", "models/m.pt", "runs/1.5/r.json", "tmp/note.txt", "src/a.py",
            "dist/followed.txt", "runs/__pycache__/x.pyc"]  # fmt: skip
    gone = [".mypy_cache/x", "src/p/__pycache__/a.pyc", "tmp/checks/log"]
    for name in kept + gone:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(b"1")
    for asked in (["init", "-q"], ["add", "dist"]):
        subprocess.run(["git", *asked], cwd=root, check=True)
    (root / gone[0]).chmod(0o444)
    monkeypatch.setattr(clean, "ROOT", root)
    monkeypatch.setattr(sys, "argv", ["clean"])
    clean.main()
    assert all((root / n).exists() for n in kept + gone) and "would go" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["clean", "--yes"])
    clean.main()
    assert all((root / n).exists() for n in kept)
    assert not any((root / n).exists() for n in gone)
