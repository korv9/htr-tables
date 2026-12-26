"""Synthetic personal data detection and redaction demonstration.

Uses invented data only (no real archival personal records). Writes private source outputs
and sharing-oriented redacted outputs into separate folders under `--output`.

Usage: python examples/redaction_demo.py [--output runs/redaction-demo]
"""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

import htr_tables as ht
from htr_tables.cells import ExtractedCell, Provenance, Reading, RegisteredValue


def _draw_synthetic_register() -> tuple[np.ndarray, ht.CellPage]:
    """Create a synthetic ruled image with invented names, PNRs, emails and historical notes."""
    image = np.full((340, 760, 3), 248, dtype=np.uint8)
    cols = [20, 220, 440, 600, 740]
    rows = [30, 100, 170, 240, 310]
    for x in cols:
        cv2.line(image, (x, rows[0]), (x, rows[-1]), (80, 80, 80), 2)
    for y in rows:
        cv2.line(image, (cols[0], y), (cols[-1], y), (80, 80, 80), 2)

    # Row 0: merged cell spanning columns 0 and 1 (Name + PNR) + email + historical note.
    entries: list[tuple[int, int, int, tuple[Reading, ...], tuple[RegisteredValue, ...]]] = [
        (
            0,
            0,
            2,
            (
                Reading("Anna Testsson 811218-9876", "predicted", "demo@1", confidence=0.92),
                Reading("Anna Testsson 811218-9875", "predicted", "demo@2", confidence=0.41),
            ),
            (RegisteredValue("Anna Testsson", "invented-reg", "811218-9876"),),
        ),
        (
            0,
            2,
            1,
            (
                Reading(
                    "@".join(("anna.test", "example.se")),
                    "predicted",
                    "demo@1",
                    confidence=0.96,
                ),
            ),
            (),
        ),
        (0, 3, 1, (Reading("Volym 07393, 1850", "predicted", "demo@1", confidence=0.98),), ()),
        # Row 1: OCR-corrupted PNR (I for 1) + Swedish phone + non-sensitive occupation.
        (1, 0, 1, (Reading("Erik Demo", "predicted", "demo@1", confidence=0.89),), ()),
        (1, 1, 1, (Reading("81I218-9876", "predicted", "demo@1", confidence=0.72),), ()),
        (1, 2, 1, (Reading("070-123 45 67", "predicted", "demo@1", confidence=0.91),), ()),
        (1, 3, 1, (Reading("Snickare, 1862-1888", "predicted", "demo@1", confidence=0.95),), ()),
        # Row 2: Unread sensitive cell in column 1 + coordination number with check-digit error.
        (2, 0, 1, (Reading("Karin Exempel", "predicted", "demo@1", confidence=0.90),), ()),
        (2, 1, 1, (), ()),
        (2, 2, 1, (Reading("701063-2392", "predicted", "demo@1", confidence=0.68),), ()),
        (2, 3, 1, (Reading("111 22 Stockholm", "predicted", "demo@1", confidence=0.94),), ()),
    ]
    cells = []
    for row, col, span, readings, reg in entries:
        x0, x1 = float(cols[col]), float(cols[col + span])
        y0, y1 = float(rows[row]), float(rows[row + 1])
        label = readings[0].text if readings else "(unread ink)"
        cv2.putText(
            image,
            label[:28],
            (int(x0) + 8, int(y0) + 42),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.48,
            (25, 25, 25),
            1,
            cv2.LINE_AA,
        )
        cells.append(
            ExtractedCell(
                table=0,
                row=row,
                col=col,
                col_span=span,
                polygon=((x0, y0), (x1, y0), (x1, y1), (x0, y1)),
                readings=readings,
                registered=reg,
            )
        )
    page = ht.CellPage(
        page_id="synthetic-folio-01",
        document_id="synthetic-volume-01",
        width=image.shape[1],
        height=image.shape[0],
        origin="predicted",
        provenance=Provenance("synthetic-demo", version="1", experiment="local-demo"),
        cells=tuple(cells),
        image_filename="synthetic-folio-01.png",
        run_id="demo-run",
    )
    return image, page


def main(output: Path) -> None:
    private_dir = output / "private"
    shared_dir = output / "shared"
    private_dir.mkdir(parents=True, exist_ok=True)
    shared_dir.mkdir(parents=True, exist_ok=True)

    image, page = _draw_synthetic_register()
    ht.write_masked_image(image, private_dir / "original.png", mode="overwrite")
    page.write.json(private_dir / "original_page.json", mode="overwrite")

    standard_policy = ht.RedactionPolicy(
        columns=[1], swedish_pnr=True, email=True, phone=True, postal_code=True, mode="standard"
    )
    conservative_policy = ht.RedactionPolicy(
        columns=[1],
        swedish_pnr=True,
        email=True,
        phone=True,
        postal_code=True,
        mode="conservative",
        mask_padding=6,
    )

    std_res = ht.redact(page, policy=standard_policy)
    con_res = ht.redact(page, policy=conservative_policy, image=image)
    assert con_res.masked_image is not None

    shared_page = ht.sanitize_for_sharing(
        con_res.page, document_id="demo-shared-doc", page_id="demo-shared-page"
    )
    ht.write_masked_image(con_res.masked_image, shared_dir / "redacted.png", mode="overwrite")
    shared_page.write.json(shared_dir / "redacted_page.json", mode="overwrite")
    shared_page.write.jsonl(shared_dir / "redacted_cells.jsonl", mode="overwrite")
    shared_page.write.csv(shared_dir / "redacted_cells.csv", mode="overwrite")
    shared_page.write.page_xml(shared_dir / "redacted.page.xml", mode="overwrite")
    (shared_dir / "redaction_report.json").write_text(
        json.dumps(con_res.report.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    print("Standard mode report:    ", json.dumps(std_res.report.to_dict(), ensure_ascii=False))
    print("Conservative mode report:", json.dumps(con_res.report.to_dict(), ensure_ascii=False))
    print(f"Private inputs: {private_dir.as_posix()}/")
    print(f"Shared outputs: {shared_dir.as_posix()}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("runs/redaction-demo"))
    main(parser.parse_args().output)
