"""Detect ruled tables on one local image. No text recognition or demonstration fallback."""

import argparse
import time
from pathlib import Path

import cv2
from _output import save

from htr_tables import api


def main(source: Path, folder: Path) -> None:
    start = time.perf_counter()
    if not source.is_file():
        raise FileNotFoundError(f"input file not found: {source}")
    print(f"Input: {source} · Live CPU line detection · No recognition (0 readings)")
    image = api.read_grey(source)
    page = api.detect_cells(image, document_id=source.name, page_id=source.stem)
    if not page.cells:
        raise ValueError("No usable table cells detected. Check contrast and visible ruling lines.")
    if page.refused or any("no_rows_found" in cell.flags for cell in page.cells):
        print("Warning: incomplete grid or uncertain rows. Inspect the overlay.")
    save(folder, source, cv2.cvtColor(image, cv2.COLOR_GRAY2BGR), page, list(api.row_records(page)))
    print(f"Geometry only. Verify against the scan. Elapsed: {time.perf_counter() - start:.2f} s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        main(args.input, args.output)
    except (OSError, ValueError, cv2.error) as error:
        parser.error(str(error))
