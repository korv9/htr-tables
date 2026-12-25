"""Sequential, restartable extraction. One writer owns a volume directory."""

import hashlib
import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

import cv2
import numpy as np

from htr_tables.api import _COLUMNS, _ROWS, _path_key, detect_cells
from htr_tables.cells import SCHEMA
from htr_tables.files import atomic, file_hash, write_whole


@dataclass(frozen=True)
class PageResult:
    source: str
    page_id: str
    output: str
    status: Literal["successful", "failed", "skipped"]
    image_sha256: str | None = None
    output_sha256: str | None = None
    error: str | None = None


@dataclass(frozen=True)
class BatchReport:
    document_id: str
    run_id: str
    config_id: str
    pages: tuple[PageResult, ...]

    @property
    def successful(self) -> int:
        return sum(p.status == "successful" for p in self.pages)

    @property
    def failed(self) -> int:
        return sum(p.status == "failed" for p in self.pages)

    @property
    def skipped(self) -> int:
        return sum(p.status == "skipped" for p in self.pages)


def _complete(receipt: Path, output: Path, expected: dict[str, str]) -> str | None:
    if not receipt.is_file() or not output.is_file():
        return None
    try:
        stored = json.loads(receipt.read_text("utf-8"))
    except ValueError:
        return None
    if isinstance(stored, dict) and stored.get("inputs") == expected:
        digest = file_hash(output)
        if stored.get("output_sha256") == digest:
            return digest
    return None


def process_batch(
    sources: Iterable[str | Path],
    path: str | Path,
    *,
    document_id: str,
    run_id: str,
    resume: bool = True,
) -> BatchReport:
    """Detect cells for a volume. A new run or detector revision invalidates checkpoints."""
    if any(not isinstance(s, str) or not s.strip() for s in (document_id, run_id)):
        raise ValueError("document_id and run_id must be non-empty strings")
    root = Path(path)
    marker = root / ".htr-tables-volume"
    if marker.is_file():
        if marker.read_text("utf-8") != document_id:
            raise ValueError("output belongs to another document")
    else:
        if root.exists() and any(root.iterdir()):
            raise ValueError("choose a new or empty volume output directory")
        with atomic(marker, "error") as part:
            assert part
            part.write_text(document_id, encoding="utf-8", newline="\n")
    files = sorted({Path(p).resolve() for p in sources}, key=lambda p: p.as_posix())
    settings = json.dumps([asdict(_COLUMNS), asdict(_ROWS)], sort_keys=True, allow_nan=False)
    params = hashlib.sha256(settings.encode()).hexdigest()
    config = f"M0+R1/v1/{SCHEMA}/opencv-{cv2.__version__}/numpy-{np.__version__}/{params}"
    results = []
    for source in files:
        key = _path_key(source)
        page_id = f"page-{key}"
        output = root / "pages" / f"{page_id}.json"
        receipt = root / "checkpoints" / f"{page_id}.json"
        info = (str(source), page_id, output.relative_to(root).as_posix())
        digest = None
        try:
            digest = file_hash(source)
            inputs = dict(
                document_id=document_id,
                page_id=page_id,
                run_id=run_id,
                config_id=config,
                image_sha256=digest,
            )
            done = _complete(receipt, output, inputs) if resume else None
            if done:
                results.append(PageResult(*info, "skipped", digest, done))
                continue
            page = detect_cells(source, document_id=document_id, page_id=page_id, run_id=run_id)
            if page.image_sha256 != digest:
                raise ValueError("source changed during detection")
            page.write.json(output, mode="overwrite")
            checksum = file_hash(output)
            write_whole(receipt, dict(inputs=inputs, output_sha256=checksum))
            results.append(PageResult(*info, "successful", digest, checksum))
        except (OSError, ValueError, RuntimeError, ArithmeticError, cv2.error) as error:
            results.append(
                PageResult(*info, "failed", digest, error=f"{type(error).__name__}: {error}")
            )
    report = BatchReport(document_id, run_id, config, tuple(results))
    write_whole(root / "manifest.json", asdict(report))
    return report
