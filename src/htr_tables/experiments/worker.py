"""What a running job may use: its name, checkpoints, a cache and listed files. Same here and on
Modal, which it knows nothing about."""

import hashlib
import os
import pickle
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from htr_tables.experiments.cloud_data import SOURCE, allowlist
from htr_tables.files import digest, file_hash, read, write_bytes_whole

HERE = Path("runs/cloud")  # one folder per experiment


def code_hash() -> str:
    """All modules of the package, whatever the line endings of the checkout."""
    files = sorted(Path(__file__).parents[1].rglob("*.py"))
    return digest([(f.name, f.read_text(encoding="utf-8")) for f in files])


@dataclass(frozen=True)
class Job:
    task: str
    args: Mapping[str, Any]
    seed: int = 0

    @property
    def key(self) -> str:
        return digest(self.task, dict(self.args), self.seed)


# --- what survives a machine ----------------------------------------------------------------------

# On Modal, `modal_app` puts the commit of a volume here. On this computer, writing is enough.
persist: dict[str, Callable[[], None]] = {"checkpoint": lambda: None, "cache": lambda: None}


class Checkpoint:
    """State of one long job. A job that is run again finds what the lost machine had saved.

    The state is bytes, so a task may use any format. Each file begins with the hash of the rest,
    and the one before is kept, so a file that was cut off is noticed and passed over.
    """

    def __init__(self, folder: Path) -> None:
        self.last, self.previous = folder / "last.bin", folder / "previous.bin"

    def save(self, state: bytes) -> None:
        if self.last.exists():
            self.last.replace(self.previous)
        write_bytes_whole(self.last, hashlib.sha256(state).digest() + state)
        persist["checkpoint"]()

    def load(self) -> bytes | None:
        for path in (self.last, self.previous):
            data = path.read_bytes() if path.exists() else b""
            if data and hashlib.sha256(data[32:]).digest() == data[:32]:
                return data[32:]
        return None

    def save_file(self, step: int, write: Callable[[Path], None]) -> None:
        """For a state too large to hold twice in memory. The name bears the hash; two are kept."""
        folder = self.last.parent
        folder.mkdir(parents=True, exist_ok=True)
        part = folder / "large.part"
        write(part)
        part.replace(folder / f"{step:09d}-{file_hash(part)}.bin")
        for old in sorted(folder.glob("*-*.bin"))[:-2]:
            old.unlink()
        persist["checkpoint"]()

    def load_file(self) -> Path | None:
        """The latest whole one."""
        for path in sorted(self.last.parent.glob("*-*.bin"), reverse=True):
            if file_hash(path) == path.stem.split("-")[1]:
                return path
        return None


def checkpoint() -> Checkpoint:
    """Of the job that is running."""
    return Checkpoint(Path(os.environ["HTR_EXPERIMENT"]) / "checkpoints" / os.environ["HTR_JOB"])


def cached(key: str, make: Callable[[], Any]) -> Any:  # noqa: ANN401
    """Result of `make`, kept under a name from `feature_key` or `digest` if a cache is set up."""
    if "HTR_CACHE" not in os.environ:
        return make()
    path = Path(os.environ["HTR_CACHE"]) / f"{key}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())  # own data, from a private folder or volume
    made = make()
    write_bytes_whole(path, pickle.dumps(made))
    persist["cache"]()
    return made


def gpu_name() -> str:
    query = ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]
    return subprocess.run(query, capture_output=True, text=True, check=True).stdout.strip()


# --- files of a dataset --------------------------------------------------------------------------


@lru_cache(4)
def listed(dataset: str, version: str) -> list[dict[str, str]]:
    """The approved list, here or as stored with the data on Modal."""
    if "HTR_DATA" in os.environ:
        root = Path(os.environ["HTR_DATA"])
        return read(root / "manifests" / dataset / f"{version}.json")["files"]
    return allowlist(dataset)


@lru_cache(4)
def _places(dataset: str, version: str) -> dict[str, dict[str, str]]:
    return {r["path"]: r for r in listed(dataset, version)}


def data_file(dataset: str, version: str, path: str) -> bytes:
    """A listed file, here or on Modal, after its hash has been checked against the list."""
    row = _places(dataset, version)[path]
    if "HTR_DATA" in os.environ:
        file = Path(os.environ["HTR_DATA"]) / "objects" / row["sha256"]
    else:
        file = SOURCE[dataset] / path
    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest() != row["sha256"]:
        raise ValueError(f"{row['sha256'][:12]}: the file is not the one on the list")
    return data
