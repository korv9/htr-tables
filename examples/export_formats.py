"""Export one saved page and inspect the nested Arrow schema. Needs the arrow extra."""

import argparse
from pathlib import Path

import pyarrow.parquet as pq

import htr_tables as ht


def main(source: Path, output: Path) -> None:
    page = ht.from_json(source.read_text(encoding="utf-8"))
    page.write.csv(output / "cells.csv")
    page.write.jsonl(output / "cells.jsonl")
    page.write.page_xml(output / "page.xml")
    for level in ("cell", "row", "reading"):
        path = output / f"{level}.parquet"
        page.write.parquet(path, level=level)
        table = pq.read_table(path)
        assert table.equals(page.to_arrow(level))
        print(level, table.num_rows)
    print(page.to_arrow().schema)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("page", type=Path)
    parser.add_argument("--output", type=Path, default=Path("runs/exports"))
    args = parser.parse_args()
    main(args.page, args.output)
