"""Which data may leave this computer, and how. Rules about rights live here and nowhere else."""

import csv
import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any, Protocol

from htr_tables.benchmark import read_manifest
from htr_tables.dataset import COMMIT, ROOT, SPLITS
from htr_tables.files import digest, file_hash, read, write_whole

APP = "htr-tables"
VOLUMES = {n: f"htr-tables-{n}" for n in ("data", "features", "experiments", "models")}
# Never in a cloud: the sealed test set, collections whose terms do not allow it or are unknown, and
# Swedish scans, which are open but were not approved for it.
FORBIDDEN_REMOTE = frozenset(
    {"finnish-test", "swedpop", "ardis", "rotemansarkivet", "shibr"}
    | {"ra-ood-lines", "ra-1887-1892", "ra-alvsborgs-losen"}
)
# May be processed in private by the owner's decision of 2026-12-23 (ADR 0016), on machines in the
# European Economic Area only. Modal stores volumes in the United States.
EUROPE = frozenset({"finnish-images", "finnish-features"})


class Refused(SystemExit):
    """A rule about rights or money says no."""


def _modal() -> Any:  # noqa: ANN401
    try:
        import modal
    except ImportError:
        raise SystemExit("Modal is not installed: uv sync --extra cloud") from None
    return modal


# --- datasets ------------------------------------------------------------------------------------

# File names and hashes of images are not published, so their lists stay beside the images. The
# summary of a list is tracked, and the list must agree with it.
SUMMARY = Path("benchmark/cloud/finnish-images.json")
ALLOWED = {
    "finnish-annotations": Path("benchmark/cloud/finnish-annotations.csv"),
    "finnish-images": ROOT / "manifests/finnish-images.csv",
    "finnish-images-pilot": ROOT / "manifests/finnish-images-pilot.csv",
    "finnish-images-extra": ROOT / "manifests/finnish-images-extra.csv",  # Pielavesi, 1.5.18
    "dare-cells": Path("benchmark/cloud/dare-cells.csv"),
    "dare-reserve": Path("benchmark/cloud/dare-reserve.csv"),  # one confirmation, 1.5.17
}
SOURCE = {
    "finnish-annotations": ROOT / "annotations",
    "finnish-images": ROOT / "images",
    "finnish-images-pilot": ROOT / "images",
    "finnish-images-extra": ROOT / "images",
    "dare-cells": Path("data/dare-cells"),
    "dare-reserve": Path("data/dare-reserve-cells"),
}
PILOT = 20  # training pages, spread evenly
ATTRIBUTION = f"""Page annotations of Finnish migration records, by TurkuNLP and Finland's Family
History Association. https://github.com/TurkuNLP/htr-annotations, commit {COMMIT}.
Licence: CC BY, as stated in the README of that repository. Files are unchanged.
The test set is left out because it is sealed in this project. Images are not included.
"""
DARE = """Single cells of the DARE database by Dahl, Johansen, Sørensen, Wittrock and Westermann,
https://doi.org/10.5281/zenodo.17589563. Licence: CC BY 4.0. Files are unchanged.
"""
RESTRICTED = """Images of Finnish migration records, property of Finland's Family History
Association (Suomen Sukuhistoriallinen Yhdistys ry), https://doi.org/10.5281/zenodo.15836012.
MAY NOT BE REDISTRIBUTED. They may train computer vision models. Kept in private for one project.
Do not share this volume, make an endpoint that shows it, or copy it elsewhere.
"""


def list_annotations() -> None:
    """Write the allowlist: training and development annotations and the README, nothing else."""
    base = SOURCE["finnish-annotations"]
    files = [base / "README.md"]
    files += [f for s in ("train", "dev") for f in (base / SPLITS[s]).rglob("*.xml")]
    target = ALLOWED["finnish-annotations"]
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as out:
        table = csv.writer(out, lineterminator="\n")
        table.writerow(("path", "bytes", "sha256"))
        for f in sorted(files, key=lambda f: f.relative_to(base).as_posix()):
            name = f.relative_to(base).as_posix()
            table.writerow((name, f.stat().st_size, file_hash(f)))


def list_images() -> None:
    """Lists of training and development images, and the summary that is tracked.

    Every file is hashed. Names come from the page manifest, so a test page cannot get in.
    """
    base, found = SOURCE["finnish-images"], []
    pages = {r.page_id: r.split for r in read_manifest() if r.split in ("train", "dev")}
    for split in ("train", "dev"):
        files = {f.stem: f for f in (base / SPLITS[split]).rglob("*.jpg")}
        for page in sorted(p for p, s in pages.items() if s == split):
            f = files[page]
            found.append((f.relative_to(base).as_posix(), f.stat().st_size, file_hash(f)))
    train = [row for row in found if row[0].startswith(SPLITS["train"])]
    summary = {}
    pilot = train[:: len(train) // PILOT][:PILOT]
    for name, rows in (("finnish-images", found), ("finnish-images-pilot", pilot)):
        ALLOWED[name].parent.mkdir(parents=True, exist_ok=True)
        with ALLOWED[name].open("w", encoding="utf-8", newline="") as out:
            table = csv.writer(out, lineterminator="\n")
            table.writerow(("path", "bytes", "sha256"))
            table.writerows(rows)
        summary[name] = {
            "version": dataset_version(_rows(name)), "files": len(rows),
            "bytes": sum(r[1] for r in rows), "sha256 of the list": file_hash(ALLOWED[name]),
        }  # fmt: skip
    write_whole(SUMMARY, summary)


def _rows(dataset: str) -> list[dict[str, str]]:
    with ALLOWED[dataset].open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def allowlist(dataset: str) -> list[dict[str, str]]:
    if dataset not in ALLOWED:
        raise Refused(f"{dataset} has no allowlist and stays on this computer")
    images = dataset.startswith("finnish-images")
    if images and file_hash(ALLOWED[dataset]) != read(SUMMARY)[dataset]["sha256 of the list"]:
        raise Refused(f"the list of {dataset} is not the one that was approved")
    rows = _rows(dataset)
    kinds = (".xml", ".md") if dataset == "finnish-annotations" else (".jpg",)
    for row in rows:
        path = PurePosixPath(row["path"])
        sealed = path.parts[0] == SPLITS["test"]
        if path.is_absolute() or ".." in path.parts or sealed or path.suffix not in kinds:
            raise Refused(f"{row['path']} may not be uploaded")
    return rows


class Store(Protocol):
    def sizes(self, folder: str) -> dict[str, int]: ...
    def put(self, files: Iterable[tuple[Path | bytes, str]]) -> None: ...
    def get(self, name: str) -> bytes: ...


class FolderStore:
    """A volume played by a folder: for tests, and for trying a run without the cloud."""

    def __init__(self, root: Path) -> None:
        self.root = root

    def sizes(self, folder: str) -> dict[str, int]:
        found = (self.root / folder).rglob("*")
        return {f.relative_to(self.root).as_posix(): f.stat().st_size for f in found if f.is_file()}

    def put(self, files: Iterable[tuple[Path | bytes, str]]) -> None:
        for source, name in files:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source if isinstance(source, bytes) else source.read_bytes())

    def get(self, name: str) -> bytes:
        return (self.root / name).read_bytes()


class ModalStore:
    def __init__(self, volume: str, create: bool = False) -> None:
        self.volume = _modal().Volume.from_name(
            VOLUMES[volume], version=2, create_if_missing=create
        )

    def sizes(self, folder: str) -> dict[str, int]:
        modal = _modal()
        try:
            entries = list(self.volume.iterdir(folder or "/", recursive=True))
        except (modal.exception.NotFoundError, FileNotFoundError):
            return {}
        return {e.path.lstrip("/"): e.size for e in entries if e.type.name == "FILE"}

    def put(self, files: Iterable[tuple[Path | bytes, str]]) -> None:
        import io

        with self.volume.batch_upload(force=True) as batch:
            for source, name in files:
                batch.put_file(io.BytesIO(source) if isinstance(source, bytes) else source, name)

    def get(self, name: str) -> bytes:
        return b"".join(self.volume.read_file(name))


def upload(dataset: str, store: Store) -> dict[str, Any]:
    """Files are stored under their hash, so equal files are sent once, across versions too.

    The manifest of a version is written last. Without it, an interrupted upload is not a dataset.
    """
    rows, base = allowlist(dataset), SOURCE[dataset]
    there, wanted = store.sizes("objects"), {}
    for row in rows:
        name = f"objects/{row['sha256']}"
        if there.get(name) == int(row["bytes"]):
            continue
        if file_hash(base / row["path"]) != row["sha256"]:
            raise Refused(f"{row['path']} is not the file on the allowlist")
        wanted[name] = base / row["path"]
    store.put([(path, name) for name, path in wanted.items()])
    label = dataset_version(rows)
    note = {"finnish-annotations": ATTRIBUTION, "dare-cells": DARE, "dare-reserve": DARE}.get(
        dataset, RESTRICTED
    )
    store.put(
        [
            (note.encode(), f"manifests/{dataset}/ATTRIBUTION.md"),
            (json.dumps({"version": label, "files": rows}).encode(),
             f"manifests/{dataset}/{label}.json"),
        ]
    )  # fmt: skip
    sent = sum(p.stat().st_size for p in wanted.values())
    return {"version": label, "files": len(rows), "sent": len(wanted), "bytes sent": sent}


def dataset_version(rows: Sequence[Mapping[str, str]]) -> str:
    return f"{COMMIT[:7]}-{digest(sorted((r['path'], r['sha256']) for r in rows))[:8]}"


def verify_dataset(dataset: str, store: Store) -> int:
    """Read every file back. Raises at the first that differs."""
    from concurrent.futures import ThreadPoolExecutor

    label = dataset_version(allowlist(dataset))
    names = {
        r["sha256"] for r in json.loads(store.get(f"manifests/{dataset}/{label}.json"))["files"]
    }
    if names != {r["sha256"] for r in allowlist(dataset)}:
        raise ValueError("the manifest in the volume is not the allowlist")
    with ThreadPoolExecutor(48) as pool:
        for name, data in zip(
            names, pool.map(lambda n: store.get(f"objects/{n}"), names), strict=True
        ):
            if hashlib.sha256(data).hexdigest() != name:
                raise ValueError(f"{name}: damaged in the volume")
    return len(names)
