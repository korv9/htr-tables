"""Run a caller-provided HTRflow recognition pipeline on detected or saved table cells."""

import argparse
import hashlib
from pathlib import Path
from typing import TYPE_CHECKING

from htr_tables import api

if TYPE_CHECKING:
    from htrflow.pipeline.pipeline import Pipeline


def recognize(path: Path, page: api.CellPage, pipeline: "Pipeline", source: str) -> api.CellPage:
    """Reuse an initialized recognition pipeline with a fresh document for every call."""
    from htrflow.document import Document

    if path.stem != page.page_id:
        raise ValueError(f"{path.stem} does not match page_id {page.page_id}")
    document = Document(str(path))
    api.attach(page, document)
    result = pipeline.run(document)
    return api.collect_readings(page, result, source, alternatives=True)


def main(args: argparse.Namespace) -> None:
    from htrflow.pipeline.pipeline import Pipeline

    digest = hashlib.sha256(args.input.read_bytes()).hexdigest()
    if args.sha256 and digest != args.sha256.lower():
        raise ValueError("input image SHA-256 mismatch")
    if args.geometry:
        page = api.from_json(args.geometry.read_text(encoding="utf-8"))
        if args.document != page.document_id:
            raise ValueError("stored geometry belongs to another document")
        print("Using saved geometry. New readings will be appended.")
    else:
        page = api.detect_cells(args.input, document_id=args.document, page_id=args.input.stem)
        print("Live line detection")
    if not page.cells:
        raise ValueError("no table cells to read")
    if args.output.exists() and any(args.output.iterdir()):
        raise ValueError("select an empty output directory for this reader")
    api.register()
    pipeline = Pipeline.from_config(str(args.pipeline))
    result = recognize(args.input, page, pipeline, args.source)
    count = sum(len(c.readings) for c in result.cells) - sum(len(c.readings) for c in page.cells)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "page.json").write_text(api.to_json(result), encoding="utf-8")
    (args.output / "table.page.xml").write_text(api.page_xml(result), encoding="utf-8")
    api.write_jsonl(api.cell_records(result, args.source, digest), args.output / "cells.jsonl")
    api.write_jsonl(api.row_records(result), args.output / "rows.jsonl")
    print(
        f"{len(page.cells)} cells, {count} new readings from {args.source}. "
        f"Unverified output in {args.output}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--document", required=True, help="Stable source document ID")
    parser.add_argument(
        "--geometry", type=Path, help="CellPage JSON. Omit for live line detection."
    )
    parser.add_argument("--sha256", help="Expected image digest from the original extraction")
    parser.add_argument("--pipeline", type=Path, required=True, help="Recognition-only YAML")
    parser.add_argument("--source", required=True, help="Reader name and revision")
    parser.add_argument("--output", type=Path, required=True)
    try:
        main(parser.parse_args())
    except (OSError, ValueError, ModuleNotFoundError) as error:
        parser.error(str(error))
