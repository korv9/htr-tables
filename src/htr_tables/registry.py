"""The datasets of the project: what each may be used for, where it lies, and whether it is ready.

    python -m htr_tables.registry status [--hashes]   what is on this computer
    python -m htr_tables.registry write               docs/datasets/registry.md from the register
    python -m htr_tables.registry check               fail if that page is out of date

A folder is found by an environment variable, else by `data/roots.json`, which Git ignores, else
by the usual folder below `data/`. `status` prints no path, no file size and nothing from the data.
"""

import argparse
import csv
import hashlib
import json
import os
import sys
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import Any

REGISTER = Path("benchmark/datasets.json")
PAGE = Path("docs/datasets/registry.md")
LOCAL = Path("data/roots.json")
TRUTH = {"labels": "Labels", "weak": "Weak", "none": "None"}  # weak: not what is written there
CLOUD = ("never", "private-allowlist")
TEXTS = ("title", "role", "source", "version", "acquisition", "citation", "licence", "processing",
         "publication", "size", "annotation", "ground_truth", "groups", "env", "folder",
         "page", "language", "period", "documents", "unit", "splits", "overlap")  # fmt: skip
LISTS = ("purposes", "formats", "biases", "models", "suitable", "unsuitable")


@lru_cache(maxsize=4)
def load(path: Path = REGISTER) -> dict[str, dict[str, Any]]:
    """Raises ValueError when an entry lacks something, so that nothing stays unsaid."""
    data = json.loads(path.read_text(encoding="utf-8"))
    for name, d in data.items():
        lacking = [k for k in TEXTS if not isinstance(d.get(k), str) or not d[k]]
        lacking += [k for k in LISTS if not isinstance(d.get(k), list)]
        lacking += [] if d.get("files") else ["files"]
        lacking += [] if d.get("truth") in TRUTH else ["truth"]
        count = d.get("observations", "")  # None: known, but may not be told
        lacking += [] if count is None or isinstance(count, int) else ["observations"]
        if lacking or d.get("cloud") not in CLOUD or not isinstance(d.get("images_public"), bool):
            raise ValueError(
                f"dataset {name}: missing or wrong: {lacking or 'cloud, images_public'}"
            )
    return data


def root(name: str, env: Mapping[str, str] | None = None, local: Path = LOCAL) -> Path:
    """The folder of a dataset. It may not exist."""
    entry = load()[name]
    chosen = (os.environ if env is None else env).get(entry["env"])
    if not chosen and local.is_file():
        chosen = json.loads(local.read_text(encoding="utf-8")).get(entry["env"])
    return Path(chosen or entry["folder"])


def _digest(path: Path, blob: bool) -> str:
    """SHA-256, or the SHA-1 that Git gives a file."""
    made = hashlib.sha1(usedforsecurity=False) if blob else hashlib.sha256()
    if blob:
        made.update(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as f:
        while part := f.read(1 << 20):
            made.update(part)
    return made.hexdigest()


def ready(name: str, folder: Path, hashes: bool = False) -> tuple[str, list[str]]:
    """`ready`, `incomplete`, `damaged` or `absent`, with what is wrong. Names no private file."""
    entry = load()[name]
    if not folder.is_dir():
        return "absent", ["no folder"]
    missing = [f for f in entry["files"] if not (folder / f).exists()]
    if len(missing) == len(entry["files"]):
        return "absent", ["none of the expected files"]
    if missing:
        return "incomplete", [f"missing: {f}" for f in missing]
    wrong = []
    for file, wanted in entry.get("headers", {}).items():
        with (folder / file).open(encoding="utf-8-sig", newline="") as f:
            names = next(csv.reader(f, delimiter=";"), [])
        if lost := [w for w in wanted if w not in names]:
            wrong.append(f"{file} lacks the columns {', '.join(lost)}")
    if hashes:
        for file, sha in entry["files"].items():
            if sha and _digest(folder / file, blob=False) != sha:
                wrong.append(f"{file}: other content than registered")
        for file, sha in entry.get("blobs", {}).items():
            if _digest(folder / file, blob=True) != sha:
                wrong.append(f"{file}: other content than registered")
    return ("damaged", wrong) if wrong else ("ready", [])


def checked_by(name: str, hashes: bool) -> str:
    entry = load()[name]
    if hashes and (any(entry["files"].values()) or entry.get("blobs")):
        return "hashes"
    return "columns" if entry.get("headers") else "names"


def checksums(d: Mapping[str, Any]) -> str:
    known = sum(map(bool, d["files"].values())) + len(d.get("blobs", {}))
    if known:
        return f"{known} in `benchmark/datasets.json`"
    if "htr_tables.acquire" in d["acquisition"]:
        return "Every file in `benchmark/acquisitions.json`"
    if d["env"] == "FINNISH_DATA_ROOT":
        return "Commit of the annotations and archives of the images, in `htr_tables.dataset`"
    return "None. Only the columns are checked"


def page() -> str:
    data = load()
    lines = [
        "# Dataset Registry",
        "",
        "Written by `python -m htr_tables.registry write` from `benchmark/datasets.json`. "
        "Do not edit by hand.",
        "",
        "*Labels* say what is written, "
        "as somebody read it. *Weak* says something about the same person or page.",
        "",
        "**Datasets are never pooled into one evaluation.** Each has its own purpose, its own kind "
        "of truth and its own table of results. A result on one says nothing about another without "
        "an experiment that tests just that.",
        "",
        "| Dataset | Language, period | Documents | Truth | Amount | Cloud | Pictures may be shown "
        "| Seen by a published reader? |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for d in data.values():
        cloud = "Never" if d["cloud"] == "never" else "Private, by list"
        shown = "Yes, with credit" if d["images_public"] else "**No**"
        count = "" if d["observations"] is None else f"{d['observations']:,} "
        lines.append(f"| [{d['title']}]({d['page']}) | {d['language']}, {d['period']} "
                     f"| {d['documents']} | {TRUTH[d['truth']]} | {count}{d['unit']} | {cloud} "
                     f"| {shown} | {d['overlap']} |")  # fmt: skip
    lines += [
        "",
        "Research questions: [objectives](../research/project-objectives.md). Is everything in "
        "place on this computer? `python -m htr_tables.registry status`; how to say where data "
        "lies: [local data](../engineering.md#local-data).",
    ]
    rows = (("Role", "role"), ("Language", "language"), ("Period", "period"),
            ("Documents", "documents"), ("Source", "source"), ("Version", "version"),
            ("Acquired", "acquisition"),
            ("Citation", "citation"), ("Licence", "licence"), ("May be processed", "processing"),
            ("May be published", "publication"), ("Formats", "formats"), ("Size", "size"),
            ("Annotations", "annotation"), ("Reliability of the truth", "ground_truth"),
            ("Known biases", "biases"), ("Dependent sources", "groups"),
            ("Splits that exist", "splits"), ("Seen by a published reader?", "overlap"),
            ("Used for", "purposes"),
            ("Models", "models"), ("Suitable for", "suitable"),
            ("Not suitable for", "unsuitable"))  # fmt: skip
    for name, d in data.items():
        lines += ["", f"## {d['title']}", "", "| | |", "|---|---|"]
        for label, key in rows:
            value = d[key] if isinstance(d[key], str) else "; ".join(d[key]) or "None"
            lines.append(f"| {label} | {value} |")
        lines.append(f"| Checksums | {checksums(d)} |")
        lines.append(f"| Location | `{d['env']}`, else `{d['folder']}/` |")
        lines.append(f"| Key | `{name}` |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=["status", "write", "check"])
    parser.add_argument("--hashes", action="store_true", help="read the files too, where possible")
    args = parser.parse_args()
    if args.command == "write":
        PAGE.write_text(page(), encoding="utf-8", newline="\n")
    elif args.command == "check":
        if PAGE.read_text(encoding="utf-8") != page():
            sys.exit(f"{PAGE.as_posix()} is out of date: run `registry write`")
    else:
        for name, d in load().items():
            state, why = ready(name, root(name), args.hashes)
            how, shown = checked_by(name, args.hashes), "yes" if d["images_public"] else "no"
            print(f"{name:20} {state:10} checked by {how:8} cloud: {d['cloud']:17} images: {shown}")
            print(f"{'':20} {d['version']}")
            for line in why:
                print(f"{'':20} - {line}")


if __name__ == "__main__":
    main()
