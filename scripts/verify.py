"""Repository verification runner.

Usage:
    uv run python scripts/verify.py quick     # lint, format, documents, publication, fast tests
    uv run python scripts/verify.py full      # quick + lockfile, types, slow tests, package build
    uv run python scripts/verify.py htrflow   # only the tests against the real, pinned HTRflow
    uv run python scripts/verify.py full --plan   # print the steps without running them

Steps do not depend on each other, so several run at a time and every failure is shown. Full output
of each step is saved under tmp/checks/. No step starts a paid job, reads private data or downloads
a dataset. Needs no network once `uv sync` has run and one build has been made: UV_OFFLINE=1 works.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "tmp" / "checks"
AT_ONCE = min(8, os.cpu_count() or 1)  # processes; together they stay below 3 GB
FAST = "not slow and not regression and not htrflow"
REST = "(slow or regression) and not htrflow"
PARTS = 5  # of the fast tests
SLOW_PARTS = 3
LONGEST = 300  # seconds for one step; one that hangs is stopped and shown


def _uv() -> str:
    # `uv run` exports the path of its own binary as UV.
    uv = os.environ.get("UV") or shutil.which("uv")
    if not uv:
        sys.exit("uv not found: run through `uv run python scripts/verify.py ...`")
    return uv


def _tests(name: str, marks: str, files: list[str]) -> tuple[str, list[str]]:
    """Each process of pytest has its own temporary folder, since it empties it at the start."""
    base = f"--basetemp=.pytest_tmp/{name}"
    return name, [sys.executable, "-m", "pytest", "-q", "-m", marks, base, *files]


def plan(level: str) -> list[tuple[str, list[str]]]:
    py = sys.executable
    if level == "htrflow":
        return [_tests("tests-htrflow", "htrflow", ["tests/test_htrflow.py"])]
    files = [f"tests/{p.name}" for p in sorted((ROOT / "tests").glob("test_*.py"))]
    quick = [
        ("ruff-check", [py, "-m", "ruff", "check", "."]),
        ("ruff-format", [py, "-m", "ruff", "format", "--check", "."]),
        ("docs-workflow", [py, "scripts/check_docs_workflow.py"]),
        ("publication", [py, "scripts/check_public.py"]),
        *(_tests(f"tests-fast-{k + 1}", FAST, files[k::PARTS]) for k in range(PARTS)),
    ]
    if level == "quick":
        return quick
    uv = _uv()
    # Files with such tests first, so that every part gets some: pytest fails when it has none.
    spread = sorted(files, key=lambda f: "mark.slow" not in (ROOT / f).read_text("utf-8"))
    return [
        # The longest first.
        *(_tests(f"tests-slow-{k + 1}", REST, spread[k::SLOW_PARTS]) for k in range(SLOW_PARTS)),
        ("mypy", [py, "-m", "mypy"]),
        ("build", [uv, "build", "--out-dir", str(LOG_DIR / "dist")]),
        ("uv-lock", [uv, "lock", "--check"]),
        *quick,
    ]


def run(step: tuple[str, list[str]]) -> bool:
    name, command = step
    begun = time.monotonic()
    one = {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "PYTHONUTF8": "1"}
    log = LOG_DIR / f"{name}.log"
    with log.open("w", encoding="utf-8") as out:  # a file, so what a stopped step said is kept
        try:
            code = subprocess.run(command, cwd=ROOT, env=os.environ | one, stdout=out,
                                  stderr=subprocess.STDOUT, timeout=LONGEST,
                                  check=False).returncode  # fmt: skip
        except subprocess.TimeoutExpired:
            code = -1
    word = "ok" if code == 0 else "FAIL"
    lines = [f"[{word}] {name} ({time.monotonic() - begun:.1f}s)"]
    if code:
        said = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()
        lines += [f"    {line}" for line in said[-60:]]
        lines.append(f"Full log: {log.relative_to(ROOT).as_posix()}")
    print("\n".join(lines), flush=True)
    return code == 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("quick", "full", "htrflow"):
        usage = "Usage: uv run python scripts/verify.py {quick|full|htrflow} [--plan]"
        print(usage, file=sys.stderr)
        return 2
    steps = plan(argv[0])
    if "--plan" in argv:
        for name, cmd in steps:
            print(f"{name}: {' '.join(cmd)}")
        return 0

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / ".pytest_tmp").mkdir(exist_ok=True)
    started = time.monotonic()
    with ThreadPoolExecutor(AT_ONCE) as pool:
        passed = all(list(pool.map(run, steps)))
    print(f"verify {argv[0]}: {'PASS' if passed else 'FAIL'} ({time.monotonic() - started:.1f}s)")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
