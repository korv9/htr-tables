"""Acquire the Finnish migration-record tables: annotations (CC BY) and images.

    python -m htr_tables.dataset sample     # 24 images from training and development
    python -m htr_tables.dataset full       # everything; refuses to start before a valid sample
    python -m htr_tables.dataset verify     # check what is on disk

The images may be used to train models but may NOT be redistributed. Keep them in data/.
Every step can be repeated: finished files are checked and skipped.
"""

import argparse
import collections
import hashlib
import io
import json
import random
import re
import shutil
import tarfile
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPResponse
from pathlib import Path, PurePosixPath
from typing import Any

try:
    from PIL import Image
except ModuleNotFoundError as exc:
    if exc.name != "PIL":
        raise
    raise ModuleNotFoundError("Install htr-tables[research] to use dataset") from exc

from htr_tables.page2013 import read_page

COMMIT = "07cea7ddf54c4d9c24d1e86dc6b677b7bdec0456"
ANNOTATIONS_URL = f"https://codeload.github.com/TurkuNLP/htr-annotations/tar.gz/{COMMIT}"
IMAGES_URL = (
    "https://zenodo.org/api/records/15836012/files/migration-data-image-release.zip/content"
)
IMAGES_SIZE = 2_547_793_596
IMAGES_MD5 = "b06c1cf1080f5d53c2ed8e5706f99ee7"
RESERVE = 6 * 10**9  # free bytes that must always remain
SPLITS = {
    "train": "training-set",
    "dev": "development-set",
    "test": "test-set",
    "extra": "pielavesi",
}
# Flaws in the published data, looked at by hand. Anything beyond these stops the script.
KNOWN_MISSING = {"lapua_muuttaneet_1885-1908_mko7-10_12"}  # annotated, but no image upstream
KNOWN_EMPTY = {
    "vastanfjard_muuttaneet_1837-1871_ap_48",  # a loose note; there is no table
    "hameenkoski_muuttaneet_1871-1887_mko1-2_19",  # has a table that nobody annotated
}
ROOT = Path("data/finnish-migration")


def log(message: str) -> None:
    print(time.strftime("%H:%M:%S"), message, flush=True)


def require_space(path: Path, needed: int) -> None:
    free = shutil.disk_usage(path).free
    if free - needed < RESERVE:
        raise SystemExit(
            f"Stopped: {free / 1e9:.1f} GB free, {needed / 1e9:.1f} GB needed, "
            f"{RESERVE / 1e9:.0f} GB must remain."
        )


def request(url: str, start: int | None = None, end: int | None = None) -> HTTPResponse:
    headers = {"User-Agent": "python-urllib"}
    if start is not None:
        headers["Range"] = f"bytes={start}-{'' if end is None else end}"
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60)


def safe_target(root: Path, name: str) -> Path:
    target = (root / name).resolve()
    if not target.is_relative_to(root.resolve()):
        raise ValueError(f"archive entry leaves the target directory: {name}")
    return target


class RemoteFile(io.RawIOBase):
    """Seekable view of a remote file, so single zip entries can be read."""

    def __init__(self, url: str, size: int) -> None:
        self.url, self.size, self.position = url, size, 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.position

    def seek(self, offset: int, whence: int = 0) -> int:
        self.position = offset + (0, self.position, self.size)[whence]
        return self.position

    def readinto(self, buffer: Any) -> int:  # noqa: ANN401 - any writable buffer
        end = min(self.size, self.position + len(buffer))
        if end <= self.position:
            return 0
        with request(self.url, self.position, end - 1) as response:
            if response.status != 206:
                raise OSError("server ignored the byte range")
            data = response.read()
        buffer[: len(data)] = data
        self.position += len(data)
        return len(data)


def download(url: str, target: Path, size: int, md5: str) -> None:
    """Resumable download, moved into place only when size and checksum match."""
    part = target.with_suffix(target.suffix + ".part")
    failures = 0
    while (have := part.stat().st_size if part.exists() else 0) < size:
        require_space(target.parent, size - have)
        try:
            with request(url, have) as response:
                if have and response.status != 206:
                    raise OSError("server ignored the byte range; not restarting silently")
                with part.open("ab") as out:
                    shown = have
                    while chunk := response.read(1 << 20):
                        out.write(chunk)
                        have += len(chunk)
                        if have - shown >= 250_000_000:
                            shown = have
                            require_space(target.parent, size - have)
                            log(f"  {have / 1e6:.0f} of {size / 1e6:.0f} MB")
            failures = 0
        except (OSError, urllib.error.URLError) as error:
            failures += 1
            if failures > 8:
                raise
            log(f"  interrupted ({error}); resuming in {2**failures} s")
            time.sleep(2**failures)
    with part.open("rb") as handle:
        found = hashlib.file_digest(handle, "md5").hexdigest()
    if found != md5:
        raise SystemExit(f"Checksum mismatch for {part}: {found}. Delete it and run again.")
    part.replace(target)


def get_annotations(root: Path) -> None:
    target = root / "annotations"
    marker = target / ".commit"
    if marker.exists() and marker.read_text(encoding="utf-8") == COMMIT:
        return
    require_space(root, 200_000_000)
    log(f"annotations at {COMMIT[:7]}")
    with request(ANNOTATIONS_URL) as response:
        archive = io.BytesIO(response.read())
    with tarfile.open(fileobj=archive) as tar:
        for member in tar:
            name = "/".join(PurePosixPath(member.name).parts[1:])
            source = tar.extractfile(member) if member.isfile() and name else None
            if source is not None:
                path = safe_target(target, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.read())
    marker.write_text(COMMIT, encoding="utf-8")


def annotation_files(root: Path, split: str) -> dict[str, Path]:
    files = sorted((root / "annotations" / SPLITS[split]).rglob("*.xml"))
    by_stem = {f.stem: f for f in files}
    if not files or len(by_stem) != len(files):
        raise ValueError(f"{split}: missing or duplicate annotation names")
    return by_stem


def image_members(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    return [m for m in archive.infolist() if m.filename.lower().endswith((".jpg", ".jpeg", ".png"))]


def crc(path: Path) -> int:
    value = 0
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            value = zlib.crc32(chunk, value)
    return value


def extract(archive: zipfile.ZipFile, members: list[zipfile.ZipInfo], root: Path) -> int:
    """Extract entries that are not already present and intact. zipfile checks each CRC."""
    written = 0
    for member in members:
        path = safe_target(root / "images", "/".join(PurePosixPath(member.filename).parts[1:]))
        if path.exists() and path.stat().st_size == member.file_size and crc(path) == member.CRC:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        with archive.open(member) as source, part.open("wb") as out:
            shutil.copyfileobj(source, out, 1 << 20)
        part.replace(path)
        written += 1
    return written


def book(stem: str) -> str:
    """Source book of a page. Development and test names carry a prefix that training lacks."""
    return re.sub(r"_\d+$", "", stem.removeprefix("mands-"))


def check_page(root: Path, split: str, stem: str, xml: Path, images: list[Path]) -> dict:
    if len(images) != 1:
        return {"missing_image": stem}
    folder = images[0].relative_to(root / "images").parts[0]
    if folder != ("additional-data-pielavesi" if split == "extra" else SPLITS[split]):
        return {"errors": f"{stem}: image and annotation are in different splits"}
    try:
        page = read_page(xml)
        with Image.open(images[0]) as image:
            image.load()  # decodes every pixel
            size = image.size
    except (OSError, ValueError, TypeError, SyntaxError) as error:  # ParseError is a SyntaxError
        return {"errors": f"{stem}: {type(error).__name__}: {error}"}
    if Path(page.image).stem != stem:
        return {"errors": f"{stem}: XML names image {page.image}"}
    if not any(t.cells for t in page.tables):
        return {"no_cells": stem}
    if size != (page.width, page.height):
        return {"size_mismatch": [stem, size, [page.width, page.height]]}
    return {}


def verify(root: Path, stems: set[str] | None = None) -> dict:
    """Match, decode and parse every page. `stems` limits the check to a sample."""
    images = collections.defaultdict(list)
    for path in (root / "images").rglob("*.jpg"):
        images[path.stem].append(path)
    report: dict[str, Any] = {
        "pages": {},
        "missing_image": [],
        "no_cells": [],
        "errors": [],
        "size_mismatch": [],
    }
    known: set[str] = set()
    for split in SPLITS:
        annotations = annotation_files(root, split)
        known |= annotations.keys()
        jobs = [(s, p) for s, p in annotations.items() if stems is None or s in stems]
        with ThreadPoolExecutor(4) as pool:
            found = list(
                pool.map(lambda j, s=split: check_page(root, s, j[0], j[1], images[j[0]]), jobs)
            )
        for result in found:
            for key, value in result.items():
                report[key].append(value)
        report["pages"][split] = {
            "annotated": len(jobs),
            "usable": sum(not r or "size_mismatch" in r for r in found),
        }
    report["images_without_annotation"] = sorted(
        s for s, p in images.items() if p and s not in known
    )
    return report


def acceptable(report: dict) -> bool:
    return (
        not report["errors"]
        and set(report["missing_image"]) <= KNOWN_MISSING
        and set(report["no_cells"]) <= KNOWN_EMPTY
    )


def sample(root: Path, count: int) -> None:
    get_annotations(root)
    chooser = random.Random(0)
    stems = {
        stem
        for split in ("train", "dev")  # never test
        for stem in chooser.sample(
            sorted(annotation_files(root, split).keys() - KNOWN_MISSING), count // 2
        )
    }
    remote = io.BufferedReader(RemoteFile(IMAGES_URL, IMAGES_SIZE), 1 << 21)
    with zipfile.ZipFile(remote) as archive:
        members = [m for m in image_members(archive) if PurePosixPath(m.filename).stem in stems]
        require_space(root, sum(m.file_size for m in members))
        log(f"sample: {len(members)} images, {sum(m.file_size for m in members) / 1e6:.0f} MB")
        extract(archive, members, root)
    report = verify(root, stems)
    log(json.dumps(report))
    if not acceptable(report) or len(members) != len(stems):
        raise SystemExit("Sample failed; the full download stays blocked.")
    (root / "sample.json").write_text(json.dumps(sorted(stems), indent=1), encoding="utf-8")


def full(root: Path) -> None:
    marker = root / "sample.json"
    if not marker.exists() or not acceptable(
        verify(root, set(json.loads(marker.read_text(encoding="utf-8"))))
    ):
        raise SystemExit("Run `sample` first.")
    if not (root / "images.json").exists():
        archive_path = root / "images.zip"
        if not archive_path.exists():
            part = root / "images.zip.part"
            have = part.stat().st_size if part.exists() else 0
            require_space(root, 2 * IMAGES_SIZE + 50_000_000 - have)  # archive and extracted
            log("images: download")
            download(IMAGES_URL, archive_path, IMAGES_SIZE, IMAGES_MD5)
        with zipfile.ZipFile(archive_path) as archive:
            members = image_members(archive)
            log(f"images: extract {len(members)}")
            require_space(root, sum(m.file_size for m in members))
            extract(archive, members, root)
            (root / "images.json").write_text(
                json.dumps({"md5": IMAGES_MD5, "images": len(members)}), encoding="utf-8"
            )
        archive_path.unlink()  # every entry passed its CRC; do not keep two copies
    finish(root)


def finish(root: Path) -> None:
    report = verify(root)
    (root / "verify.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    log(json.dumps({k: v if isinstance(v, dict) else len(v) for k, v in report.items()}))
    if not acceptable(report):
        raise SystemExit(f"Verification found problems; see {root / 'verify.json'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=["sample", "full", "verify"])
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--count", type=int, default=24)
    args = parser.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    if args.command == "sample":
        sample(args.root, args.count)
    else:
        run = full if args.command == "full" else finish
        run(args.root)


if __name__ == "__main__":
    main()
