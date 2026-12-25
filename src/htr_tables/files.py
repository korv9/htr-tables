"""Small helpers for files: a hash, a name from content, and JSON that is never half written."""

import hashlib
import json
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any


def digest(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def file_hash(path: Path, kind: str = "sha256") -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, kind).hexdigest()


def write_whole(path: Path, data: object) -> None:
    """A reader sees the old file or the new one, never half of it."""
    write_bytes_whole(path, json.dumps(data, indent=1).encode())


def write_bytes_whole(path: Path, data: bytes) -> None:
    with atomic(path, "overwrite") as part:
        assert part
        part.write_bytes(data)


@contextmanager
def atomic(path: Path, mode: str) -> Iterator[Path | None]:
    """Publish only complete files. Hard-link creation fails if another writer got there first."""
    if mode not in ("error", "ignore", "overwrite", "append"):
        raise ValueError(f"unknown write mode: {mode}")
    if path.exists():
        if mode == "ignore":
            yield None
            return
        if mode == "error":
            raise FileExistsError(path)
        if not path.is_file():
            raise ValueError(f"expected a file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f".{uuid.uuid4().hex}.tmp")
    try:
        yield part
        if mode in ("error", "ignore"):
            try:
                path.hardlink_to(part)
            except FileExistsError:
                if mode == "error":
                    raise
        else:
            part.replace(path)
    finally:
        part.unlink(missing_ok=True)


def unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate JSON object keys before a rewrite can discard their values."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def read(path: Path) -> Any:  # noqa: ANN401
    return json.loads(path.read_text(encoding="utf-8"))
