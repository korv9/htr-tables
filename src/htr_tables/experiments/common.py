"""What several studies share: quiet processes, files of a run, and the check that closes truth."""

import contextlib
import ctypes
import json
import os
import pickle
import sys
from collections.abc import Callable, Iterable, Sequence
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.contracts import Prediction, to_dict
from htr_tables.dataset import ROOT

WORKERS = 3


def quiet_worker() -> None:
    """One thread each and, on Windows, below normal priority, so other work goes first."""
    cv2.setNumThreads(1)
    if sys.platform == "win32":
        kernel = ctypes.windll.kernel32
        kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)


def free_memory() -> int:
    """Bytes that can be used now without swapping."""
    if sys.platform != "win32":
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")

    class Status(ctypes.Structure):
        _fields_ = (
            ("size", ctypes.c_ulong),
            ("load", ctypes.c_ulong),
            *((name, ctypes.c_ulonglong) for name in ("total", "free", "a", "b", "c", "d", "e")),
        )

    status = Status(size=ctypes.sizeof(Status))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError("cannot read how much memory is free")
    return int(status.free)


def at_once(most: int, each: float = 0.25) -> int:
    """How many processes of `each` gigabytes fit in three quarters of the free memory.

    Never above `most`, never below one. The number changes how long a study takes, not its result.
    """
    return max(1, min(most, int(0.75 * free_memory() / (each * 1e9))))


def in_parallel(work: Callable[[Any], Any], jobs: Sequence[Any]) -> list[Any]:
    with ProcessPoolExecutor(at_once(WORKERS), initializer=quiet_worker) as pool:
        return list(pool.map(work, jobs, chunksize=4))


def peak_memory() -> int:
    """Largest working set of this process so far, in bytes."""
    if sys.platform != "win32":
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024

    class Counters(ctypes.Structure):
        _fields_ = (
            ("cb", ctypes.c_ulong),
            ("faults", ctypes.c_ulong),
            *((name, ctypes.c_size_t) for name in ("peak", "now", "a", "b", "c", "d", "e", "f")),
        )

    counters = Counters()
    process = ctypes.c_void_p(-1)  # this process
    size = ctypes.sizeof(counters)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(process, ctypes.byref(counters), size):
        raise OSError("cannot read the memory counters")
    return int(counters.peak)


def image_files(root: Path = ROOT) -> dict[str, Path]:
    return {p.stem: p for p in (root / "images").rglob("*.jpg")}


def close_annotations(also: Sequence[str] = ()) -> list[str]:
    """From now on, opening anything in the data folder but images is an error in this process.

    `also` names further files. Returns the list that later attempts are added to.
    """
    data = str(ROOT.absolute()).lower()
    allowed = str((ROOT / "images").absolute()).lower()
    blocked: list[str] = []

    def guard(event: str, arguments: tuple[Any, ...]) -> None:
        if event == "open" and isinstance(arguments[0], str | bytes | Path):
            name = arguments[0].decode() if isinstance(arguments[0], bytes) else str(arguments[0])
            full = str(Path(name).absolute()).lower()
            closed = Path(name).name in ("pages.csv", *also)
            if closed or (full.startswith(data) and not full.startswith(allowed)):
                blocked.append(name)
                raise PermissionError(f"closed during the isolation check: {name}")

    sys.addaudithook(guard)
    with contextlib.suppress(PermissionError, StopIteration):
        next((ROOT / "annotations").rglob("*.xml")).read_bytes()
    if not blocked:
        raise SystemExit("the guard does not work: an annotation could be opened")
    blocked.clear()
    return blocked


def criterion(values: np.ndarray, printed: np.ndarray) -> float:
    """Average of the printed mean and the hand-drawn mean (protocol 5.2)."""
    return float(values[printed].mean() + values[~printed].mean()) / 2


def save_pickle(path: Path, value: object) -> None:
    """Write beside the target first, so that an interrupted run leaves no half file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part")
    part.write_bytes(pickle.dumps(value))
    part.replace(path)


def load_pickle(path: Path) -> Any:  # noqa: ANN401
    with path.open("rb") as file:  # own data
        return pickle.load(file)


def write_predictions(predictions: Iterable[Prediction], out: Path, name: str) -> None:
    text = "\n".join(json.dumps(to_dict(p)) for p in predictions) + "\n"
    (out / f"{name}.jsonl").write_text(text, encoding="utf-8")
