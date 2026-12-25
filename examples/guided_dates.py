"""Normalize dates on CPU. Add --recognize for a local Swedish Lion run on one birth strip."""

import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

import htr_tables as ht


def recognize(folder: Path) -> None:
    from htrflow.document import Document
    from htrflow.pipeline import steps
    from htrflow.pipeline.pipeline import Pipeline

    source = Path(__file__).resolve().parents[1] / "results/rotemansarkivet/images/07393-f007.jpg"
    page = ht.from_json((folder / "07393-f007.json").read_text("utf-8"))
    rows = (json.loads(line) for line in (folder / "rows.jsonl").read_text("utf-8").splitlines())
    row = next(r for r in rows if r["record_id"] == "07393-f007-r24")
    birth = row["fields"]["birth"]
    cells = [c for c in page.cells if page.cell_id(c) in birth["cell_ids"]]
    if len(cells) != 3 or any("little_ink" in c.flags for c in cells):
        raise ValueError("Expected three non-blank birth cells. Inspect the source first.")
    # Use only the location from the archived run. The old reading is never a model input.
    x, y, u, v = birth["box"]
    strip = replace(
        cells[0],
        col_span=3,
        polygon=((x, y), (u, y), (u, v), (x, v)),
        flags=tuple(sorted({flag for c in cells for flag in c.flags})),
        confidence=min(c.confidence or 0 for c in cells),
    )
    handover = replace(page, grids=(), cells=(strip,))
    ht.register_htrflow()
    guided = steps.get_step_class("GuidedDates")(
        reader="lion", layout="year month day", batch_size=1
    )
    pipeline = Pipeline([guided])
    document = Document(str(source))
    ht.attach_cells(handover, document)
    result = ht.collect_readings(handover, pipeline.run(document), "lion@211e6b9c guided")
    print("Live inference on stored strip geometry. Unverified.")
    for item in ht.row_records(result, {3: "birth"}, date_layouts={"birth": "year month day"}):
        print(json.dumps(item, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recognize", action="store_true")
    parser.add_argument("--folder", type=Path, default=Path("runs/quickstart"))
    args = parser.parse_args()
    print("Normalization only · illustrative strings")
    for value in ("28/8 74", "28/8", "2?/8 74", "31/2 1840"):
        print(json.dumps(asdict(ht.normalize_date(value, "day month year"))))
    if args.recognize:
        try:
            recognize(args.folder)
        except (FileNotFoundError, ModuleNotFoundError, ValueError) as error:
            parser.error(f"{error}. See examples/README.md for the optional setup.")
