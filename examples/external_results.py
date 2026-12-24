"""Adapt stored CSV regions and reader output without loading a detector or a model."""

import csv
import json
from pathlib import Path

from htr_tables import api

DATA = Path(__file__).resolve().parents[1] / "results" / "rotemansarkivet"


def main() -> None:
    # Use the actual reader input box for the grouped birth field, not three separate predictions.
    with (DATA / "records.csv").open(encoding="utf-8", newline="") as stream:
        row = next(r for r in csv.DictReader(stream) if r["record_id"] == "07393-f007-r24")
    height, width = api.read_grey(DATA / "images/07393-f007.jpg").shape
    left, top, right, bottom = map(int, row["birth_box_px"].split())
    cell = api.ExtractedCell(
        table=0,
        row=int(row["row"]) - 1,
        col=3,
        col_span=3,
        polygon=((left, top), (right, top), (right, bottom), (left, bottom)),
    )
    page = api.CellPage(
        "07393-f007",
        "SE_SSA_0032-H07393",
        width,
        height,
        "predicted",
        api.Provenance(
            row["structure_model"], steps=("birth strip",), references=(row["record_id"],)
        ),
        cells=(cell,),
    )
    reading = api.Reading(
        row["birth_text_raw"], "predicted", row["birth_model"], float(row["birth_confidence"])
    )
    result = api.with_readings(page, {page.cell_id(cell): reading})
    print("Precomputed geometry and recognition from Stockholms stadsarkiv, ledger 07393.")
    print(json.dumps(next(api.cell_records(result, "csv-import")), ensure_ascii=False))
    rows = api.row_records(result, {3: "birth"}, date_layouts={"birth": "year month day"})
    record = next(rows)
    record["source_row_flags"] = row["flags"].split(";") if row["flags"] else []
    print(json.dumps(record, ensure_ascii=False))


if __name__ == "__main__":
    main()
