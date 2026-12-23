"""Publication check: nothing restricted, local or secret among the files Git would track.

Looks at tracked files and at untracked files that are not ignored. Standard library only.
It cannot see whether a figure shows a restricted page, so every image must be listed with its
source in docs/figures/README.md, and a person must have looked at it.

Usage: python scripts/check_public.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 1_000_000
IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".gif", ".webp", ".bmp", ".svg", ".pdf"}
DATA = {
    *(".npz", ".npy", ".pt", ".pth", ".ckpt", ".onnx", ".safetensors", ".pkl", ".parquet"),
    *(".arrow", ".lance", ".zip", ".gz", ".tar", ".7z", ".xml", ".xlsx", ".sqlite", ".db"),
}
PRIVATE_FOLDERS = {"data", "runs", "models", "restricted", ".venv", "tmp"}
PATTERNS = {
    "absolute local path": re.compile(
        r"[A-Za-z]:[\\/]+Users[\\/]|(?<![\w.])/(?:c/Users|home|Users)/[\w.-]+/", re.I
    ),
    "e-mail address": re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b", re.I),
    "secret": re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_\w{30,}|"
        r"github_pat_\w{30,}|hf_[A-Za-z]{30,}|sk-[\w-]{30,})"
    ),
}


def candidates(root: Path) -> list[str]:
    """Files that a commit of everything would contain. Raises if Git cannot tell."""
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    names = {n for n in result.stdout.decode("utf-8").split("\0") if n}
    return sorted(n for n in names if (root / n).is_file())


def check(root: Path, names: list[str]) -> list[str]:
    errors = []
    manifest = root / "docs" / "figures" / "README.md"
    listed = manifest.read_text(encoding="utf-8") if manifest.is_file() else ""
    for name in names:
        path = PurePosixPath(name)
        suffix = path.suffix.lower()
        # docs/models/ describes models. Only text is let through; weights belong in models/.
        described = path.parts[:2] == ("docs", "models") and suffix == ".md"
        folders = path.parts[2:-1] if described else path.parts[:-1]
        if PRIVATE_FOLDERS & set(folders):
            errors.append(f"{name}: in a folder that must stay local")
        if suffix in DATA:
            errors.append(f"{name}: data or model file")
        if suffix in IMAGES and path.parent != PurePosixPath("docs/figures"):
            errors.append(f"{name}: image outside docs/figures/")
        elif suffix in IMAGES and f"`{path.name}`" not in listed:
            errors.append(f"{name}: image not listed in docs/figures/README.md")
        raw = (root / name).read_bytes()
        if len(raw) > MAX_BYTES:
            errors.append(f"{name}: larger than {MAX_BYTES} bytes")
        if suffix in IMAGES - {".svg"} or suffix in DATA:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            errors.append(f"{name}: neither UTF-8 text nor a known image")
            continue
        for number, line in enumerate(text.splitlines(), 1):
            errors += [f"{name}:{number}: {k}" for k, p in PATTERNS.items() if p.search(line)]
    return errors


def main() -> int:
    try:
        names = candidates(ROOT)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"check_public: FAIL\n  - cannot list files with Git: {error}")
        return 1
    errors = check(ROOT, names) if names else ["no files found"]
    if errors:
        print("check_public: FAIL")
        print("\n".join(f"  - {e}" for e in errors))
        return 1
    print(f"check_public: PASS ({len(names)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
