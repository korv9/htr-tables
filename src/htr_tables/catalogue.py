"""The Finnish project's catalogue of volumes: which were photographed twice, and which form.

    python -m htr_tables.catalogue     # about 1.0 MB, into data/

For building the benchmark and for analysis. Form identity never reaches an automatic method.
Source: TurkuNLP/htr-table-pipeline, Apache-2.0. The files are read, not redistributed.
"""

import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from htr_tables.dataset import ROOT, request

COMMIT = "1a200e7791638bec9ab1900aa7636048d56346bd"
URL = (
    "https://raw.githubusercontent.com/TurkuNLP/htr-table-pipeline/"
    f"{COMMIT}/annotation-tools/sampling/"
)
VOLUMES, OVERLAPS, FORMS = (
    "book_ids.json",
    "overlapping_books.csv",
    "Moving_record_parishes_with_formats_v2.xlsx",
)
SHA256 = {
    VOLUMES: "ecaf51bd2acec6ba9b1a06cad5f851817b549c58fc7a974b05421ffe4e8a6347",
    OVERLAPS: "6872e2bbc7af2e5bac64ae5e928a5c43c62bd9a2e064796e4f808dd1e87babe5",
    FORMS: "c30265676daacb2292b78b2b88b15684b906be8f441977bbb8ccdc62613f82e4",
}


def fetch(root: Path) -> Path:
    """Download what is missing. Every file is checked against its pinned hash, each time."""
    folder = root / "catalogue"
    folder.mkdir(parents=True, exist_ok=True)
    for name, expected in SHA256.items():
        path = folder / name
        if not path.exists():
            with request(URL + name) as response:
                path.write_bytes(response.read())
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"Checksum mismatch for {path}. Delete it and run again.")
    return folder


def _key(parish: str, years: str, source: str) -> str:
    return f"{parish}_muuttaneet_{years}_{source}".lower().replace(" ", "_")


def rephotographed(folder: Path) -> list[tuple[str, str]]:
    """Pairs of document ids that show the same volume, in whole or in part."""
    volumes = json.loads((folder / VOLUMES).read_text(encoding="utf-8"))
    ids = {
        number: _key(v["parish_normalized"], f"{v['Start_year']}-{v['End_year']}", v["source"])
        for number, v in volumes.items()
    }
    with (folder / OVERLAPS).open(encoding="utf-8", newline="") as handle:
        return sorted(
            (ids[row["book_id_a"]], ids[row["book_id_b"]]) for row in csv.DictReader(handle)
        )


def forms(folder: Path) -> dict[str, str]:
    """Printed form of each volume whose note names exactly one, as `print N`."""
    space = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(folder / FORMS) as archive:
        shared = [
            "".join(t.text or "" for t in item.iter(space + "t"))
            for item in ET.fromstring(archive.read("xl/sharedStrings.xml"))
        ]
        sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    result = {}
    for number, row in enumerate(sheet.iter(space + "row")):
        values = {}
        for cell in row:
            text = cell.findtext(space + "v")
            if text is not None:
                column = (cell.get("r") or "").rstrip("0123456789")
                values[column] = shared[int(text)] if cell.get("t") == "s" else text
        if number == 0 or not {"A", "H", "I"} <= values.keys():
            continue
        found = set(re.findall(r"print\s*(\d+)", values.get("R", "").lower()))
        if len(found) == 1:
            result[_key(values["A"], values["H"], values["I"])] = f"print {int(found.pop())}"
    return result


if __name__ == "__main__":
    print(fetch(ROOT))
