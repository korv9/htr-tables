"""Show, and with `--yes` delete, what the tools of this project make again by themselves.

    uv run python scripts/clean.py          what would go, and how much it is
    uv run python scripts/clean.py --yes    delete it

Only the names below, only in this folder. Data, models, runs, results and anything Git follows
are never touched, and neither are caches shared with other projects. For those the tools have
their own commands: docs/resources.md.
"""

import argparse
import os
import shutil
import stat
import subprocess
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHES = (".mypy_cache", ".pytest_cache", ".pytest_tmp", ".ruff_cache", "build", "dist",
          "tmp/checks")  # fmt: skip
CODE = ("src", "scripts", "tests")  # __pycache__ is looked for here only


def size(path: Path) -> int:
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def followed(root: Path, path: Path) -> bool:
    """Whether Git follows anything in the folder. Fails if Git cannot tell."""
    asked = ["git", "ls-files", "--", path.relative_to(root).as_posix()]
    return bool(subprocess.run(asked, cwd=root, check=True, capture_output=True).stdout.strip())


def found(root: Path) -> list[Path]:
    paths = [root / name for name in CACHES]
    paths += [p for name in CODE for p in sorted((root / name).rglob("__pycache__"))]
    return [p for p in paths if p.is_dir() and not p.is_symlink() and not p.is_junction()
            and p.resolve().is_relative_to(root) and not followed(root, p)]  # fmt: skip


def _writable(again: Callable[[str], object], path: str, _: BaseException) -> None:
    """Windows refuses to delete files marked read-only, such as the objects of Git in a test."""
    os.chmod(path, stat.S_IWRITE)  # noqa: PTH101
    again(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--yes", action="store_true", help="delete; without it nothing is changed")
    args = parser.parse_args()
    total = 0
    for path in found(ROOT):
        bytes_ = size(path)
        total += bytes_
        print(f"{bytes_ / 1e6:9.1f} MB  {path.relative_to(ROOT).as_posix()}")
        if args.yes:
            shutil.rmtree(path, onexc=_writable)
    print(f"{total / 1e6:9.1f} MB  {'deleted' if args.yes else 'would go; delete with --yes'}")


if __name__ == "__main__":
    main()
