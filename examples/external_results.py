"""Adapt stored CSV regions and reader output without loading a detector or a model."""

import csv
import hashlib
import json
from pathlib import Path

import htr_tables as ht

DATA = Path(__file__).resolve().parents[1] / "results" / "rotemansarkivet"


def main() -> None:
    # Use the actual reader input box for the grouped birth field, not three separate predictions.
    with (DATA / "records.csv").open(encoding="utf-8", newline="") as stream:
        row = next(r for r in csv.DictReader(stream) if r["record_id"] == "07393-f007-r24")
    source = DATA / "images/07393-f007.jpg"
    height, width = ht.read_grey(source).shape
    left, top, right, bottom = map(int, row["birth_box_px"].split())
    cell = ht.ExtractedCell(
        table=0,
        row=int(row["row"]) - 1,
        col=3,
        col_span=3,
        polygon=((left, top), (right, top), (right, bottom), (left, bottom)),
    )
    page = ht.CellPage(
        "07393-f007",
        "SE_SSA_0032-H07393",
        width,
        height,
        "predicted",
        ht.Provenance(
            row["structure_model"], steps=("birth strip",), references=(row["record_id"],)
        ),
        cells=(cell,),
        image_filename=source.name,
        image_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    )
    model, _, decoding = row["birth_model"].partition(", ")
    model_id, _, version = model.partition("@")
    reading = ht.Reading(
        row["birth_text_raw"],
        "predicted",
        row["birth_model"],
        float(row["birth_confidence"]),
        model_id=model_id,
        model_version=version or None,
        decoding_method=decoding or None,
        run_id="csv-import",
    )
    result = ht.with_readings(page, {page.cell_id(cell): reading}, date_layout="year month day")
    print("Precomputed geometry and recognition from Stockholms stadsarkiv, ledger 07393.")
    print(json.dumps(next(ht.cell_records(result, "csv-import")), ensure_ascii=False))
    rows = ht.row_records(result, {3: "birth"}, date_layouts={"birth": "year month day"})
    record = next(rows)
    record["source_row_flags"] = row["flags"].split(";") if row["flags"] else []
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main()
