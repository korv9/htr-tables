"""Fetch outside datasets by pinned version, check every file, and say what is here.

    python -m htr_tables.acquire pin KEY...        look up version, sizes and checksums, write them
    python -m htr_tables.acquire fetch [KEY...]    download what is missing; safe to run again
    python -m htr_tables.acquire status [--hashes] what is on this computer

`benchmark/acquisitions.json` says where each dataset comes from, under which terms, and which
files at which checksum. Files land in `data/<key>/`, which Git ignores, or where `<KEY>_DATA_ROOT`
or `data/roots.json` says. A `manifest.json` beside them records what was received.

A file with `of` and `span` is a piece of a larger file: those bytes and no others are fetched.

Only sources that answer without a login are used, unless KAGGLE_USERNAME and KAGGLE_KEY are set.
Credentials are sent to kaggle.com alone and never printed. No terms are accepted for the owner.
"""

import argparse
import base64
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from email.message import Message
from pathlib import Path
from typing import Any

PINS = Path("benchmark/acquisitions.json")
LOCAL = Path("data/roots.json")
KINDS = ("huggingface", "zenodo", "kaggle", "url")
LIMIT = 2_000_000_000  # bytes per dataset, set by the owner on 2026-12-24
FLOOR = 4_000_000_000  # bytes that must stay free, likewise; HTR_MIN_FREE_BYTES raises it
TRIES = 5
BLOCK = 1 << 20
AGENT = "htr-tables-acquire/1"


class Refused(RuntimeError):
    """The download would break a limit or a term."""


class Corrupt(RuntimeError):
    """What came is not what was pinned."""


@dataclass(frozen=True)
class Checksum:
    kind: str  # "sha256" or "md5"
    value: str


def load(path: Path = PINS) -> dict[str, dict[str, Any]]:
    data: dict[str, dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))
    for key, entry in data.items():
        lacking = [k for k in ("title", "kind", "ref", "licence", "cloud", "use") if k not in entry]
        if lacking or entry["kind"] not in KINDS:
            raise ValueError(f"dataset {key}: missing or wrong: {lacking or 'kind'}")
        for name in entry.get("files", {}):
            inside(Path("x"), name)
    return data


def inside(folder: Path, name: str) -> Path:
    """Refuses a name from outside that would leave the folder."""
    if (
        not name
        or name.startswith(("/", "\\"))
        or ":" in name
        or ".." in Path(name.replace("\\", "/")).parts
    ):
        raise Refused(f"unsafe file name: {name!r}")
    return folder / name


def root(key: str, env: Mapping[str, str] | None = None, local: Path = LOCAL) -> Path:
    name = key.upper().replace("-", "_") + "_DATA_ROOT"
    chosen = (os.environ if env is None else env).get(name)
    if not chosen and local.is_file():
        chosen = json.loads(local.read_text(encoding="utf-8")).get(name)
    return Path(chosen or f"data/{key}")


def digest(path: Path, kind: str = "sha256") -> str:
    made = hashlib.new(kind, usedforsecurity=False)
    with path.open("rb") as f:
        while part := f.read(BLOCK):
            made.update(part)
    return made.hexdigest()


# --- the net -------------------------------------------------------------------------------------


def _again[T](work: Callable[[], T], pause: float = 2.0) -> T:
    """Tries again after faults that may pass. A refusal by the server (4xx) is final."""
    for turn in range(TRIES):
        try:
            return work()
        except urllib.error.HTTPError as error:
            if (error.code < 500 and error.code not in (408, 429)) or turn == TRIES - 1:
                raise
            wait = float(error.headers.get("Retry-After") or pause * 2**turn)
        except (OSError, Corrupt):  # OSError covers lost connections and timeouts
            if turn == TRIES - 1:
                raise
            wait = pause * 2**turn
        time.sleep(min(wait, 60))
    raise AssertionError("unreachable")


def _json(url: str) -> dict[str, Any]:
    def ask() -> dict[str, Any]:
        request = urllib.request.Request(url, headers={"User-Agent": AGENT})
        with urllib.request.urlopen(request, timeout=60) as answer:
            found: dict[str, Any] = json.load(answer)
            return found

    return _again(ask)


def _kaggle_login() -> dict[str, str]:
    user, key = os.environ.get("KAGGLE_USERNAME"), os.environ.get("KAGGLE_KEY")
    if not (user and key):
        return {}
    return {"Authorization": "Basic " + base64.b64encode(f"{user}:{key}".encode()).decode()}


def _said_md5(headers: Message) -> str | None:
    """The MD5 that Google's storage states for a file, as hexadecimal."""
    for line in headers.get_all("x-goog-hash") or []:
        for part in line.split(","):
            if part.strip().startswith("md5="):
                return base64.b64decode(part.strip()[4:]).hex()
    return None


def download(
    url: str,
    target: Path,
    wanted: Checksum | None,
    login: dict[str, str],
    span: tuple[int, int] | None = None,
) -> str:
    """Goes on where an earlier try stopped. Returns how the file was checked.

    `span` asks for some bytes of a large file only, from the first up to but not with the last.
    """
    part = target.with_name(target.name + ".part")
    target.parent.mkdir(parents=True, exist_ok=True)

    def once() -> str:
        have = part.stat().st_size if part.exists() else 0
        request = urllib.request.Request(url, headers={"User-Agent": AGENT})
        for name, value in login.items():
            request.add_unredirected_header(name, value)  # never sent on to another host
        if have or span:
            first, end = span or (0, None)
            request.add_header("Range", f"bytes={first + have}-{end - 1 if end else ''}")
        try:
            answer = urllib.request.urlopen(request, timeout=60)
        except urllib.error.HTTPError as error:
            if error.code == 416:  # nothing left, or a stale part: start over next time
                part.unlink(missing_ok=True)
                raise Corrupt(f"{target.name}: cannot be continued") from error
            raise
        with answer:
            goes_on = answer.status == 206
            if span and not goes_on:
                raise Refused(f"{target.name}: the server sends the whole file only")
            length = int(answer.headers.get("Content-Length") or 0)
            check = wanted
            if check is None and (said := _said_md5(answer.headers)):
                check = Checksum("md5", said)
            with part.open("ab" if goes_on else "wb") as out:
                shutil.copyfileobj(answer, out, BLOCK)
        whole = length + (have if goes_on else 0)
        if length and part.stat().st_size < whole:
            raise OSError(f"{target.name}: broken off")  # the part is kept and continued
        if check and digest(part, check.kind) != check.value:
            part.unlink()
            raise Corrupt(f"{target.name}: other content than stated by the source")
        part.replace(target)
        if check is None:
            return "size only"
        return f"{check.kind}, {'pinned' if wanted else 'stated by the server'}"

    return _again(once)


# --- the sources ---------------------------------------------------------------------------------


def _wanted(entry: dict[str, Any], name: str) -> bool:
    only = entry.get("only")
    return not only or any(name.startswith(o) for o in only)


def look_up(entry: dict[str, Any]) -> tuple[str, dict[str, dict[str, Any]]]:
    """Version and files, with sizes and checksums, as the source states them now."""
    kind, ref = entry["kind"], entry["ref"]
    files: dict[str, dict[str, Any]] = {}
    if kind == "huggingface":
        data = _json(f"https://huggingface.co/api/datasets/{ref}?blobs=true")
        if data.get("gated"):
            raise Refused(f"{ref} asks for consent; only the owner can give it")
        for f in data["siblings"]:
            if f["rfilename"] != ".gitattributes" and _wanted(entry, f["rfilename"]):
                files[f["rfilename"]] = {"bytes": f["size"]} | (
                    {"sha256": f["lfs"]["sha256"]} if f.get("lfs") else {})  # fmt: skip
        return data["sha"], files
    if kind == "zenodo":
        data = _json(f"https://zenodo.org/api/records/{ref}")
        for f in data["files"]:
            if _wanted(entry, f["key"]):
                how, _, value = f["checksum"].partition(":")
                files[f["key"]] = {"bytes": f["size"], how: value}
        return f"record {ref}, {data['metadata'].get('publication_date')}", files
    if kind == "kaggle":
        data = _json(f"https://www.kaggle.com/api/v1/datasets/view/{ref}")
        # The list states sizes before packing, so they are not pinned.
        return f"version {data['currentVersionNumber']}", {n: {} for n in entry["only"]}
    return entry.get("revision", "unversioned"), entry.get("files", {})


def address(entry: dict[str, Any], name: str) -> str:
    kind, ref, quoted = entry["kind"], entry["ref"], urllib.parse.quote(name)
    if kind == "huggingface":
        return f"https://huggingface.co/datasets/{ref}/resolve/{entry['revision']}/{quoted}"
    if kind == "zenodo":
        return f"https://zenodo.org/api/records/{ref}/files/{quoted}/content"
    if kind == "kaggle":
        # Tables are served packed: `x.csv.zip` here is `x.csv` there.
        there = urllib.parse.quote(name.removesuffix(".zip"), safe="")
        number = entry["revision"].removeprefix("version ")
        return (f"https://www.kaggle.com/api/v1/datasets/download/{ref}/{there}"
                f"?datasetVersionNumber={number}")  # fmt: skip
    return ref + quoted  # `ref` is everything before the name


def _receive(entry: dict[str, Any], folder: Path, name: str, pin: dict[str, Any]) -> str:
    target = inside(folder, name)
    checks = [Checksum(k, pin[k]) for k in ("sha256", "md5") if k in pin]
    wanted = checks[0] if checks else None
    if entry["kind"] != "huggingface":
        login = _kaggle_login() if entry["kind"] == "kaggle" else {}
        span = tuple(pin["span"]) if "span" in pin else None
        return download(address(entry, pin.get("of", name)), target, wanted, login, span)
    # Written straight to the folder. The other way (Xet) would keep a second copy in a cache.
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    from huggingface_hub import hf_hub_download

    def once() -> str:
        hf_hub_download(entry["ref"], name, repo_type="dataset", revision=entry["revision"],
                        local_dir=folder)  # fmt: skip
        if wanted and digest(target, wanted.kind) != wanted.value:
            target.unlink()
            raise Corrupt(f"{name}: other content than pinned")
        return f"{wanted.kind}, pinned" if wanted else "by huggingface_hub"

    return _again(once)


# --- the commands --------------------------------------------------------------------------------


def expected(entry: dict[str, Any], folder: Path) -> dict[str, dict[str, Any]]:
    """The pinned files, and those of a private `selection.json`, whose names are not published."""
    files = dict(entry.get("files", {}))
    chosen = folder / "selection.json"
    if entry.get("selection") and chosen.is_file():
        files |= {n: {} for n in json.loads(chosen.read_text(encoding="utf-8"))["files"]}
    return files


def received(folder: Path) -> dict[str, Any]:
    path = folder / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"files": {}}


def _whole(folder: Path, name: str, pin: dict[str, Any], got: dict[str, Any]) -> bool:
    path = inside(folder, name)
    if name not in got or not path.is_file() or path.stat().st_size != got[name]["bytes"]:
        return False
    return all(got[name].get(k) == pin[k] for k in ("bytes", "sha256") if k in pin)


def room(needed: int, folder: Path, free: int | None = None) -> None:
    floor = max(FLOOR, int(os.environ.get("HTR_MIN_FREE_BYTES", 0)))
    if free is None:
        there = folder.absolute()
        while not there.exists():
            there = there.parent
        free = shutil.disk_usage(there).free
    if free - needed < floor:
        raise Refused(f"{needed / 1e9:.2f} GB would leave {(free - needed) / 1e9:.2f} GB free, "
                      f"and {floor / 1e9:.2f} GB must stay")  # fmt: skip


def fetch(key: str, entry: dict[str, Any], folder: Path, guess: int = 3_000_000) -> int:
    """Downloads what is missing. `guess` stands for the size of a file whose size is not known."""
    if "revision" not in entry:
        raise Refused(f"{key} is not pinned: run `acquire pin {key}` first")
    files, manifest = expected(entry, folder), received(folder)
    got = manifest["files"]
    if sum(p.get("bytes", guess) for p in files.values()) > LIMIT:
        raise Refused(f"{key} is larger than {LIMIT / 1e9:.0f} GB")
    missing = [n for n, p in files.items() if not _whole(folder, n, p, got)]
    if not missing:
        return 0
    room(sum(files[n].get("bytes", guess) for n in missing), folder)
    folder.mkdir(parents=True, exist_ok=True)
    manifest |= {k: entry[k] for k in ("title", "kind", "ref", "revision", "licence", "cloud")}

    def one(name: str) -> None:
        how = _receive(entry, folder, name, files[name])
        path = inside(folder, name)
        got[name] = {"bytes": path.stat().st_size, "sha256": digest(path), "checked": how,
                     "received": datetime.now(UTC).isoformat(timespec="seconds")}  # fmt: skip

    try:
        with ThreadPoolExecutor(4) as pool:
            for done, _ in enumerate(pool.map(one, missing), 1):
                if done == len(missing) or done % 10 == 0 or len(missing) < 30:
                    print(f"{key}: {done} of {len(missing)} files", flush=True)
    finally:  # what did arrive is kept and recorded
        text = json.dumps(manifest, indent=1, ensure_ascii=False)
        (folder / "manifest.json").write_text(text, encoding="utf-8", newline="\n")
    return len(missing)


def state(entry: dict[str, Any], folder: Path, hashes: bool = False) -> tuple[str, list[str]]:
    files, got = expected(entry, folder), received(folder)["files"]
    missing = [n for n, p in files.items() if not _whole(folder, n, p, got)]
    if len(missing) == len(files):
        return "absent", []
    if missing:
        return "incomplete", [f"{len(missing)} of {len(files)} files missing or of another size"]
    if hashes:
        names = list(files)
        with ThreadPoolExecutor(4) as pool:
            found = pool.map(lambda n: digest(inside(folder, n)), names)
        wrong = [n for n, sha in zip(names, found, strict=True) if sha != got[n]["sha256"]]
        if wrong:
            return "damaged", [f"{len(wrong)} files changed since they were received"]
    return "ready", []


def pin(keys: list[str], path: Path = PINS) -> None:
    data = load(path)
    for key in keys:
        if any("of" in f for f in data[key].get("files", {}).values()):
            raise Refused(f"{key} is made of pieces that were chosen by hand")
        revision, files = look_up(data[key])
        data[key] |= {"revision": revision, "files": files}
        size = sum(f.get("bytes", 0) for f in files.values())
        print(f"{key}: {revision}, {len(files)} files, {size / 1e6:.1f} MB")
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("command", choices=["pin", "fetch", "status"])
    parser.add_argument("keys", nargs="*", help="default: all, except for `pin`")
    parser.add_argument("--hashes", action="store_true", help="read every file again")
    args = parser.parse_args()
    data = load()
    if unknown := set(args.keys) - set(data):
        parser.error(f"unknown: {', '.join(sorted(unknown))}")
    if args.command == "pin":
        if not args.keys:
            parser.error("name what to pin: a new version is a decision")
        pin(args.keys)
        return
    failed = False
    for key in args.keys or data:
        entry, folder = data[key], root(key)
        if args.command == "fetch":
            try:  # one source that fails must not stop the others
                print(f"{key}: {fetch(key, entry, folder)} files fetched", flush=True)
            except (Refused, Corrupt, OSError) as error:
                failed = True
                print(f"{key}: FAILED: {type(error).__name__}: {error}", flush=True)
        else:
            word, why = state(entry, folder, args.hashes)
            size = sum(f["bytes"] for f in received(folder)["files"].values())
            print(f"{key:20} {word:10} {size / 1e6:8.1f} MB  cloud: {entry['cloud']}")
            for line in why:
                print(f"{'':20} - {line}")
    print(f"free: {shutil.disk_usage('.').free / 1e9:.2f} GB")
    sys.exit(failed)


if __name__ == "__main__":
    main()
