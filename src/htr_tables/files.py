"""Small helpers for files: a hash, a name from content, and JSON that is never half written."""

import hashlib
import json
import uuid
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
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(f"{path.name}.{uuid.uuid4().hex}.part")
    part.write_bytes(data)
    part.replace(path)


def read(path: Path) -> Any:  # noqa: ANN401
    return json.loads(path.read_text(encoding="utf-8"))
