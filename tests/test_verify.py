"""The verification runner leaves no test and no protection out, and starts nothing outside."""

import sys

import pytest

from scripts import verify


def steps(monkeypatch, level):
    monkeypatch.setenv("UV", "uv")  # only named in the plan
    return dict(verify.plan(level))


def test_every_test_file_is_in_one_fast_part_and_in_the_slow_one(monkeypatch):
    plan = steps(monkeypatch, "full")
    there = sorted(f"tests/{p.name}" for p in (verify.ROOT / "tests").glob("test_*.py"))
    fast = [f for n, c in plan.items() if n.startswith("tests-fast") for f in c if f in there]
    assert sorted(fast) == there
    assert [f for f in plan["tests-slow"] if f in there] == there


def test_full_does_all_of_quick_and_more(monkeypatch):
    quick, full = (steps(monkeypatch, level) for level in ("quick", "full"))
    assert quick.items() < full.items()
    assert {"publication", "docs-workflow"} <= quick.keys()
    assert {"uv-lock", "mypy", "tests-slow", "build"} <= full.keys()


def test_ordinary_levels_start_no_cloud_job_and_no_optional_integration(monkeypatch):
    for level in ("quick", "full"):
        for name, command in steps(monkeypatch, level).items():
            assert not [w for w in command if "modal" in w or ("cloud" in w and "/" not in w)], name
            if name.startswith("tests"):
                assert "not htrflow" in command[command.index("-m", 3) + 1]


def test_a_failing_step_is_reported_and_the_others_still_run(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(verify, "ROOT", tmp_path)
    monkeypatch.setattr(verify, "LOG_DIR", tmp_path / "logs")
    code = [sys.executable, "-c"]
    made = [("bad", [*code, "raise SystemExit('broken')"]), ("good", [*code, "print(1)"])]
    monkeypatch.setattr(verify, "plan", lambda level: made)
    assert verify.main(["quick"]) == 1
    said = capsys.readouterr().out
    assert "[FAIL] bad" in said and "broken" in said and "[ok] good" in said


@pytest.mark.parametrize("argv", [[], ["everything"]])
def test_unknown_level_is_rejected(argv):
    assert verify.main(argv) == 2
