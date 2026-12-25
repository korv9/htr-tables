"""Versioned projections and single-writer local file operations."""

import csv
import json
import math
import re
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from htr_tables.files import atomic, unique_fields

if TYPE_CHECKING:
    import pyarrow

Row = dict[str, Any]
VERSION = "htr-tables/records/1"
READING = dict.fromkeys(
    (
        "text",
        "kind",
        "source",
        "model_id",
        "model_version",
        "decoding_method",
        "run_id",
        "normalized_date",
        "date_status",
        "date_layout",
    ),
    str,
) | {"confidence": float}
COMMON: Row = dict.fromkeys(
    (
        "schema_version",
        "level",
        "document_id",
        "page_id",
        "image_filename",
        "image_sha256",
        "geometry_id",
        "run_id",
        "geometry_origin",
    ),
    str,
)
COMMON.update(
    image_width=int,
    image_height=int,
    provenance=dict(method=str, version=str, experiment=str, steps=[str], references=[str]),
    table_index=int,
    row_index=int,
)
CELL: Row = dict(
    cell_id=str,
    col_index=int,
    row_span=int,
    col_span=int,
    box=[float],
    polygon=[[float]],
    geometry_confidence=float,
    flags=[str],
    cell_state=str,
)
SCHEMAS = {
    "cell": COMMON | CELL | {"readings": [READING]},
    "row": COMMON | {"cells": [CELL | {"readings": [READING]}]},
    "reading": COMMON | CELL | {"reading_index": int, "reading": READING},
}


NULLABLE = {
    "confidence",
    "geometry_confidence",
    "image_filename",
    "image_sha256",
    "run_id",
    "model_id",
    "model_version",
    "decoding_method",
    "normalized_date",
    "date_status",
    "date_layout",
}


def _validate(value: Any, spec: Any) -> None:  # noqa: ANN401
    if isinstance(spec, dict):
        if not isinstance(value, dict) or value.keys() != spec.keys():
            raise ValueError("incompatible record fields")
        for key, child in spec.items():
            if value[key] is None and key not in NULLABLE:
                raise ValueError(f"missing field: {key}")
            _validate(value[key], child)
            if (
                key in ("confidence", "geometry_confidence")
                and value[key] is not None
                and not 0 <= value[key] <= 1
            ):
                raise ValueError(f"invalid {key}")
        if "polygon" in spec and (
            len(value["box"]) != 4
            or len(value["polygon"]) != 4
            or any(len(point) != 2 for point in value["polygon"])
        ):
            raise ValueError("invalid box or polygon")

    elif isinstance(spec, list):
        if not isinstance(value, (list, tuple)):
            raise ValueError("expected list")
        for item in value:
            if item is None:
                raise ValueError("null list element")
            _validate(item, spec[0])
    elif value is not None:
        if spec is float and type(value) in (float, int) and math.isfinite(value):
            return
        if type(value) is not spec or spec is float:
            raise ValueError("incompatible scalar")


def _arrow() -> Any:  # noqa: ANN401
    try:
        import pyarrow as pa
    except ModuleNotFoundError as e:
        if e.name != "pyarrow":
            raise
        raise ModuleNotFoundError(
            "Install PyArrow with uv sync --extra arrow or pip install pyarrow"
        ) from e
    return pa


def _schema(level: str) -> "pyarrow.Schema":
    pa = _arrow()

    def fields(mapping: Row) -> list["pyarrow.Field"]:
        return [pa.field(k, convert(v), nullable=k in NULLABLE) for k, v in mapping.items()]

    def convert(spec: Any) -> "pyarrow.DataType":  # noqa: ANN401
        if isinstance(spec, dict):
            return pa.struct(fields(spec))
        if isinstance(spec, list):
            return pa.list_(pa.field("element", convert(spec[0]), nullable=False))
        return {int: pa.int64(), str: pa.string(), float: pa.float64()}[spec]

    return pa.schema(
        fields(SCHEMAS[level]),
        metadata={"schema_version": VERSION, "level": level},
    )


def _dump(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _existing(path: Path, fmt: str, level: str) -> Iterator[Row]:
    schema = SCHEMAS[level]
    with path.open(encoding="utf-8", newline="") as stream:
        if fmt == "csv":
            reader = csv.reader(stream, strict=True)
            if next(reader, None) != list(schema):
                raise ValueError("incompatible CSV header")
            for fields in reader:
                row = {
                    k: (
                        v
                        if t is str and v
                        else json.loads(v or "null", object_pairs_hook=unique_fields)
                    )
                    for (k, t), v in zip(schema.items(), fields, strict=True)
                }
                yield row
        else:
            for line in stream:
                yield json.loads(line, object_pairs_hook=unique_fields)


@dataclass(frozen=True)
class PageWriter:
    _snapshot: Callable[[], str]
    _cells: Callable[[], Iterator[Row]]
    _xml: Callable[[str | None], str]
    _positions: tuple[tuple[int, int], ...]
    _identity: Row

    def _rows(self, level: str) -> Iterator[Row]:
        grouped: dict[tuple[int, int], list[Row]] = (
            {p: [] for p in self._positions} if level == "row" else {}
        )
        base = dict(self._identity, schema_version=VERSION, level=level)
        for record in self._cells():
            table, row = record["table_index"], record["row_index"]
            common = dict(base, table_index=table, row_index=row)
            cell = {k: record[k] for k in CELL}
            points = record["polygon"]
            cell["polygon"] = [points[i : i + 2] for i in range(0, len(points), 2)]
            if level == "reading":
                for i, reading in enumerate(record["readings"]):
                    yield dict(common, **cell, reading_index=i, reading=reading)
            else:
                cell["readings"] = record["readings"]
                if level == "cell":
                    yield common | cell
                else:
                    grouped.setdefault((table, row), []).append(cell)
        if level == "row":
            for (table, row), cells in sorted(grouped.items()):
                yield dict(
                    base,
                    table_index=table,
                    row_index=row,
                    cells=sorted(cells, key=lambda c: c["col_index"]),
                )

    def to_arrow(self, level: str = "cell") -> "pyarrow.Table":
        if level not in SCHEMAS:
            raise ValueError(f"unknown level: {level}")
        pa = _arrow()
        rows = list(self._rows(level))
        for row in rows:
            _validate(row, SCHEMAS[level])
        return pa.Table.from_pylist(rows, schema=_schema(level))

    def _single(self, path: str | Path, mode: str, render: Callable[[], str]) -> None:
        if mode == "append":
            raise ValueError("cannot append to a single page")
        with atomic(Path(path), mode) as part:
            if part:
                part.write_text(render(), encoding="utf-8", newline="\n")

    def json(self, path: str | Path, *, mode: str = "error") -> None:
        self._single(path, mode, self._snapshot)

    def page_xml(
        self, path: str | Path, *, mode: str = "error", image_filename: str | None = None
    ) -> None:
        self._single(path, mode, lambda: self._xml(image_filename))

    def jsonl(self, path: str | Path, *, mode: str = "error", level: str = "cell") -> None:
        self._text(Path(path), mode, level, "jsonl")

    def csv(self, path: str | Path, *, mode: str = "error", level: str = "cell") -> None:
        self._text(Path(path), mode, level, "csv")

    def _text(self, path: Path, mode: str, level: str, fmt: str) -> None:
        if level not in SCHEMAS:
            raise ValueError(f"unknown level: {level}")
        schema = SCHEMAS[level]
        with atomic(path, mode) as part:
            if part is None:
                return
            with part.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream)
                if fmt == "csv":
                    writer.writerow(schema)

                def emit(row: Row) -> None:
                    _validate(row, schema)
                    if row["schema_version"] != VERSION or row["level"] != level:
                        raise ValueError("incompatible version or level")
                    if fmt == "csv":
                        writer.writerow(
                            [
                                _dump(row[k]) if isinstance(t, (dict, list)) else row[k]
                                for k, t in schema.items()
                            ]
                        )
                    else:
                        print(_dump(row), file=stream)

                if mode == "append" and path.exists():
                    try:
                        for row in _existing(path, fmt, level):
                            emit(row)
                    except (csv.Error, ValueError, TypeError) as e:
                        raise ValueError(f"incompatible {fmt} file: {path}") from e
                for row in self._rows(level):
                    emit(row)

    def parquet(self, path: str | Path, *, mode: str = "error", level: str = "cell") -> None:
        target = Path(path)
        if level not in SCHEMAS:
            raise ValueError(f"unknown level: {level}")
        if mode == "append":
            if target.suffix.lower() == ".parquet" or target.is_file():
                raise ValueError("append requires a dataset directory without .parquet suffix")
            schema = _schema(level)
            import pyarrow.parquet as pq

            if target.exists():
                for part in target.iterdir():
                    # A killed writer can leave an unpublished staging file behind.
                    if re.fullmatch(r"\.[0-9a-f]{32}\.tmp", part.name):
                        continue
                    if not part.is_file() or part.suffix != ".parquet":
                        raise ValueError(f"unexpected dataset entry: {part}")
                    old = pq.read_schema(part)
                    if old != schema or old.metadata != schema.metadata:
                        raise ValueError(f"incompatible Parquet schema: {part}")
            target = target / f"part-{uuid.uuid4().hex}.parquet"
            mode = "error"
        with atomic(target, mode) as tmp:
            if tmp:
                table = self.to_arrow(level)
                import pyarrow.parquet as pq

                pq.write_table(table, tmp)
