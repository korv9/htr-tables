"""One public Stockholm folio. Recompute the grid before joining earlier machine readings."""

import argparse
import csv
import hashlib
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

from _output import save

import htr_tables as ht
from htr_tables import ledger

DATA = Path(__file__).resolve().parents[1] / "results" / "rotemansarkivet"
PAGE = "07393-f007"
CREDIT = (
    "Stockholms stadsarkiv · Rotemansarkivet · SE/SSA/0032 · Ledger 07393 · Folio 7 "
    "via Stockholmskällan, post 8502 · CC BY · Crops and overlays added"
)


def published(file: str) -> list[dict[str, str]]:
    with (DATA / file).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check_grid(page: ht.CellPage) -> None:
    expected = {
        (int(r["row"]) - 1, int(r["column"]) - 1): tuple(
            (int(r[f"x{i}"]), int(r[f"y{i}"])) for i in range(1, 5)
        )
        for r in published("cells.csv")
        if r["folio"] == "7"
    }
    found = {(c.row, c.col): tuple((round(x), round(y)) for x, y in c.polygon) for c in page.cells}
    if len(page.grids) != 1 or len(page.cells) != 189 or found != expected:
        raise ValueError("Live grid differs from the published coordinates. No readings joined.")


def join(page: ht.CellPage) -> tuple[ht.CellPage, list[dict[str, Any]]]:
    check_grid(page)
    lookup = {r["record_id"]: r for r in published("records.csv") if r["folio"] == "7"}
    comparison = {r["record_id"]: r["by_eye"] for r in published("birth-dates-by-reader.csv")}
    readings = {}
    for c in page.cells:
        if c.col == 0:
            saved = lookup[f"{PAGE}-r{c.row + 1:02}"]
            name = saved["name_text_raw"]
            readings[page.cell_id(c)] = ht.Reading(
                "" if name == "(empty)" else name,
                "predicted",
                saved["name_model"],
                float(saved["name_confidence"]),
            )
    page = ht.with_readings(page, readings)
    rows = list(ht.row_records(page, {0: "name_and_occupation"}))
    for row in rows:
        key = f"{PAGE}-r{row['row_index'] + 1:02}"
        saved = lookup[key]
        row.update(
            record_id=key,
            source=saved["source"],
            recognition="precomputed",
            name_box=list(map(int, saved["name_box_px"].split())),
            flags=saved["flags"].split(";") if saved["flags"] else [],
        )
        # One model read a shifted strip across three cells. Never copy it to each cell.
        row["fields"]["birth"] = {
            "cell_ids": [
                page.cell_id(c)
                for c in page.cells
                if c.row == row["row_index"] and c.col in (3, 4, 5)
            ],
            "box": list(map(int, saved["birth_box_px"].split())),
            "raw": saved["birth_text_raw"],
            "normalized": saved["birth_date_normalized"] or None,
            "confidence": float(saved["birth_confidence"]) if saved["birth_confidence"] else None,
            "model": saved["birth_model"],
            "skipped": saved["birth_not_read_because"] or None,
            "assistant_comparison": comparison.get(key),
        }
    return page, rows


def main(output: Path) -> None:
    start = time.perf_counter()
    source = DATA / "images" / f"{PAGE}.jpg"
    print(f"Input: {source.name} · {CREDIT}")
    print("Live CPU segmentation: ledger-v3, first seven columns only. Form-specific rules.")
    image = ledger.decode(source.read_bytes())
    page = ledger.read_page(image, PAGE, "SE_SSA_0032-H07393")
    page = replace(
        page,
        image_filename=source.name,
        image_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        run_id="example",
    )
    page, rows = join(page)
    names = sum(bool(c.readings and c.readings[0].text) for c in page.cells)
    dates = sum(bool(r["fields"]["birth"]["normalized"]) for r in rows)
    print(
        f"Grid matched published corners. Precomputed: {names} non-empty first columns, "
        f"{dates} birth dates. No live recognition. All readings unverified."
    )
    save(output, source, image, page, rows, credit=CREDIT)
    print(
        f"Compare rows 8 and 24. An AI assistant disagrees on day 29 vs 27 in row 24. "
        f"Elapsed: {time.perf_counter() - start:.2f} s"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("runs/quickstart"))
    try:
        main(parser.parse_args().output)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
