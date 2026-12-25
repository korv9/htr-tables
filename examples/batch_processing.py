"""Run twice on a directory of PNG images and print the ordered outcomes."""

import argparse
from pathlib import Path

import htr_tables as ht


def main(images: Path, output: Path, document: str) -> None:
    sources = sorted(images.glob("*.png"))
    if not sources:
        raise ValueError(f"No PNG files in {images}")
    for _ in range(2):
        report = ht.process_batch(sources, output, document_id=document, run_id="example")
        print(f"{report.successful} successful, {report.failed} failed, {report.skipped} skipped")
        for page in report.pages:
            print(page.source, page.status, page.error or page.output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path)
    parser.add_argument("--output", type=Path, default=Path("runs/volume"))
    parser.add_argument("--document", default="example")
    args = parser.parse_args()
    main(args.images, args.output, args.document)
