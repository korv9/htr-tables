"""Describe the acquired dataset: report, charts and local page overlays.

    python -m htr_tables.quality

Test pages are checked for integrity only. Their content is neither summarised nor drawn.
Overlays contain image pixels that may not be redistributed, so they stay under data/.
"""

import argparse
import collections
import hashlib
import json
import random
import statistics
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from PIL import Image, ImageDraw

from htr_tables.dataset import COMMIT, ROOT, SPLITS, annotation_files, book
from htr_tables.page2013 import Page, Table, read_page

SEEN = ("train", "dev")  # splits whose content may be looked at
KINDS = ["line", "multi-line", "same-as", "empty"]
COLOURS = dict(zip(KINDS, ["#257de0", "#f47230", "#00b894", "#f2a600"], strict=True))
INK, MUTED = "#191919", "#666666"
TOLERANCE = 2  # pixels


@dataclass
class Item:
    stem: str
    split: str
    material: str
    page: Page
    size: tuple[int, int]  # of the image; the size in the XML is wrong on some pages


def area(polygon: list) -> float:
    pairs = zip(polygon, polygon[1:] + polygon[:1], strict=True)
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in pairs)) / 2


def table_problems(table: Table, width: int, height: int) -> collections.Counter:
    """Count annotation problems. Each one could silently distort an evaluation."""
    found: collections.Counter[str] = collections.Counter()
    slots = collections.Counter(
        (r, c)
        for cell in table.cells
        for r in range(cell.row, cell.row + cell.row_span)
        for c in range(cell.col, cell.col + cell.col_span)
    )
    rows = max(r for r, _ in slots) + 1
    cols = max(c for _, c in slots) + 1
    found["slot used twice"] = sum(n > 1 for n in slots.values())
    found["grid slot without cell"] = rows * cols - len(slots)
    centres = {}
    for cell in table.cells:
        if len(cell.polygon) < 3 or area(cell.polygon) < 4:
            found["cell without area"] += 1
            continue
        xs, ys = zip(*cell.polygon, strict=True)
        if (
            min(xs) < -TOLERANCE
            or min(ys) < -TOLERANCE
            or max(xs) > width + TOLERANCE
            or max(ys) > height + TOLERANCE
        ):
            found["cell outside image"] += 1
        centres[cell.row, cell.col] = (sum(xs) / len(xs), sum(ys) / len(ys))
    for (row, col), (x, y) in centres.items():
        below, right = centres.get((row + 1, col)), centres.get((row, col + 1))
        found["row order contradicts position"] += bool(below and below[1] <= y)
        found["column order contradicts position"] += bool(right and right[0] <= x)
    return +found


def data_tables(items: list[Item]) -> list[Table]:
    """Tables with more than one cell. Single-cell tables mark page and table headers."""
    return [t for i in items for t in i.page.tables if len(t.cells) > 1]


def cell_kinds(table: Table) -> list[str] | None:
    """Cell types, or None when the table was never typed.

    In many typed training tables only the special types are marked and `line` never occurs,
    so an unmarked cell in a typed table is read as `line`. This is inferred, not documented.
    """
    if all(c.kind is None for c in table.cells):
        return None
    return [c.kind or "line" for c in table.cells]


def shape(table: Table) -> tuple[int, int]:
    return (
        max(c.row + c.row_span for c in table.cells),
        max(c.col + c.col_span for c in table.cells),
    )


def markdown(header: list[str], rows: list[list]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(map(str, line)) + " |" for line in lines)


def style(axis: Axes, title: str, xlabel: str) -> None:
    axis.set_title(title, loc="left", color=INK, fontsize=11)
    axis.set_xlabel(xlabel, color=MUTED)
    axis.tick_params(colors=MUTED, length=0)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color("#cccccc")


def chart_shapes(groups: dict[str, list[Table]], path: Path) -> None:
    figure, axes = plt.subplots(2, 2, figsize=(9, 5), sharex="col", layout="constrained")
    for line, (material, tables) in zip(axes, groups.items(), strict=True):
        for axis, index, name in zip(line, (0, 1), ("Rows", "Columns"), strict=True):
            values = [shape(t)[index] for t in tables]
            top = max(shape(t)[index] for g in groups.values() for t in g)
            axis.hist(
                values, bins=range(1, top + 2), color=COLOURS["line"], edgecolor="white", lw=1
            )
            middle = statistics.median(values)
            axis.set_ylim(0, axis.get_ylim()[1] * 1.2)
            axis.set_ylabel("Tables", color=MUTED)
            axis.axvline(middle + 0.5, color=INK, lw=1)
            axis.annotate(
                f"median {middle:g}",
                (middle + 0.5, 0.92),
                xycoords=("data", "axes fraction"),
                xytext=(5, 0),
                textcoords="offset points",
                color=INK,
            )
            style(axis, f"{material}, {len(tables)} tables", f"{name} per table")
    figure.savefig(path, dpi=130)
    plt.close(figure)


def chart_kinds(counts: dict[str, collections.Counter], path: Path) -> None:
    figure, axis = plt.subplots(figsize=(9, 2.8), layout="constrained")
    names = list(counts)
    left = [0.0] * len(names)
    for kind in KINDS:
        share = [100 * counts[n][kind] / max(1, sum(counts[n][k] for k in KINDS)) for n in names]
        axis.barh(names, share, left=left, color=COLOURS[kind], edgecolor="white", lw=2, label=kind)
        for y, (start, width) in enumerate(zip(left, share, strict=True)):
            if width >= 6:
                axis.text(
                    start + width / 2, y, f"{width:.0f}%", ha="center", va="center", color=INK
                )
        left = [a + b for a, b in zip(left, share, strict=True)]
    axis.invert_yaxis()
    axis.set_xlim(0, 100)
    style(axis, "Cell types in typed tables (unmarked cells read as line)", "Share of cells, %")
    axis.legend(ncols=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.3))
    figure.savefig(path, dpi=130)
    plt.close(figure)


def overlay(item: Item, image_path: Path, target: Path, width: int = 1600) -> None:
    with Image.open(image_path) as source:
        image = source.convert("RGB")
    scale = width / image.width
    image = image.resize((width, round(image.height * scale)))
    draw = ImageDraw.Draw(image)
    for table in item.page.tables:
        for cell in table.cells:
            if len(cell.polygon) > 2:
                points = [(x * scale, y * scale) for x, y in cell.polygon]
                colour = COLOURS.get(
                    cell.kind or "", "#ec4647" if len(table.cells) == 1 else "#6a4ce2"
                )
                draw.line([*points, points[0]], fill=colour, width=2)
                if len(table.cells) > 1 and (cell.row == 0 or cell.col == 0):
                    draw.text(
                        (points[0][0] + 3, points[0][1] + 2), f"{cell.row},{cell.col}", colour
                    )
    image.save(target, quality=85)


def describe(root: Path, docs: Path) -> dict:
    verified = json.loads((root / "verify.json").read_text())
    names = {s: annotation_files(root, s) for s in SPLITS}
    images = {p.stem: p for p in (root / "images").rglob("*.jpg")}
    items = []
    for split in SEEN:
        for stem, path in names[split].items():
            if stem in images and stem not in verified["no_cells"]:
                with Image.open(images[stem]) as image:  # reads the header only
                    size = image.size
                material = "printed" if "printed" in str(path.parent) else "hand-drawn"
                items.append(Item(stem, split, material, read_page(path), size))

    # Splits and leakage. Uses file names only, so test content stays unseen.
    books = {s: {book(x) for x in names[s]} for s in SPLITS}
    split_rows = []
    for split in SPLITS:
        pages = names[split]
        shared = sum(book(x) in books["train"] for x in pages) if split != "train" else None
        split_rows.append(
            [
                split,
                len(pages),
                verified["pages"][split]["usable"],
                len(books[split]),
                "–" if shared is None else shared,
                "–" if shared is None else len(pages) - shared,
            ]
        )

    def digest(path: Path) -> str:
        with path.open("rb") as handle:
            return hashlib.file_digest(handle, "sha256").hexdigest()

    with ThreadPoolExecutor(4) as pool:
        hashes = collections.defaultdict(list)
        for stem, value in zip(images, pool.map(digest, images.values()), strict=True):
            hashes[value].append(stem)
    duplicates = [stems for stems in hashes.values() if len(stems) > 1]

    # Structure
    structure: list[list] = []
    typed_rows: list[list] = []
    kinds: dict[str, collections.Counter[str]] = {}
    groups: dict[str, list[Table]] = {}
    problem_rows: dict[str, dict[str, tuple[int, int]]] = collections.defaultdict(dict)
    examples: dict[str, list[tuple[int, Item]]] = {}
    for split in SEEN:
        for material in ("printed", "hand-drawn"):
            chosen = [i for i in items if (i.split, i.material) == (split, material)]
            tables = data_tables(chosen)
            cells = [c for t in tables for c in t.cells]
            shapes = [shape(t) for t in tables]
            label = f"{split}, {material}"
            groups[label] = tables
            typed = [k for t in tables if (k := cell_kinds(t)) is not None]
            kinds[label] = collections.Counter(k for table in typed for k in table)
            implicit = sum(
                any(c.kind for c in t.cells) and all(c.kind != "line" for c in t.cells)
                for t in tables
            )
            typed_rows.append([label, len(tables), len(typed), implicit])
            structure.append(
                [
                    label,
                    len(chosen),
                    len(tables),
                    len(cells),
                    f"{statistics.median(r for r, _ in shapes):g} ({min(shapes)[0]}–{max(shapes)[0]})",
                    (
                        f"{statistics.median(c for _, c in shapes):g} "
                        f"({min(c for _, c in shapes)}–{max(c for _, c in shapes)})"
                    ),
                    sum(c.row_span > 1 or c.col_span > 1 for c in cells),
                    sum(c.kind is not None for c in cells),
                    sum(c.text is not None for c in cells),
                    sum(any(c.text for t in i.page.tables for c in t.cells) for i in chosen),
                ]
            )
            for item in chosen:
                for table in item.page.tables:
                    if len(table.cells) < 2:
                        continue
                    found = table_problems(table, *item.size)
                    for name, count in found.items():
                        cell_count, table_count = problem_rows[name].get(label, (0, 0))
                        problem_rows[name][label] = (cell_count + count, table_count + 1)
                        examples.setdefault(name, []).append((count, item))
    labels = list(groups)
    problems = [
        [name, *(f"{by[x][0]} in {by[x][1]} tables" if x in by else 0 for x in labels)]
        for name, by in sorted(problem_rows.items())
    ]
    kind_rows = [[*row, *(kinds[row[0]][k] for k in [*KINDS, "misc"])] for row in typed_rows]
    other = sorted({k for c in kinds.values() for k in c} - {*KINDS, "misc"})

    widths = [i.size[0] for i in items]
    charts = docs / "figures"
    charts.mkdir(parents=True, exist_ok=True)
    (docs / "datasets").mkdir(exist_ok=True)
    chart_shapes(
        {m: groups[f"train, {m}"] for m in ("printed", "hand-drawn")}, charts / "table_shapes.png"
    )
    chart_kinds(kinds, charts / "cell_types.png")

    local = root / "visualisations"
    local.mkdir(exist_ok=True)
    for old in local.glob("*.jpg"):
        old.unlink()
    chooser = random.Random(0)
    for label in labels:
        split, material = label.split(", ")
        pool_ = [i for i in items if (i.split, i.material) == (split, material)]
        for item in chooser.sample(pool_, 2):
            overlay(item, images[item.stem], local / f"sample_{split}_{material}_{item.stem}.jpg")
    for name, seen in examples.items():
        _, item = max(seen, key=lambda pair: pair[0])
        overlay(
            item, images[item.stem], local / f"problem_{name.replace(' ', '_')}_{item.stem}.jpg"
        )

    gigabytes = sum(p.stat().st_size for p in images.values()) / 1e9
    report = f"""# Dataset quality report: Finnish migration records

Generated by `python -m htr_tables.quality`. Do not edit by hand.

## Source and terms

| Part | Source | Terms |
|---|---|---|
| Annotations | [TurkuNLP/htr-annotations](https://github.com/TurkuNLP/htr-annotations) at `{
        COMMIT[:7]
    }` | CC BY according to its README |
| Images, {len(images)} files, {
        gigabytes:.2f} GB | [Zenodo 15836012](https://zenodo.org/records/15836012) | May train models, and those models may be distributed. **Images may not be redistributed.** Name Finland's Family History Association as the source |

## Splits

Official splits are unchanged. Test pages are checked for integrity only.

{
        markdown(
            [
                "Split",
                "Annotated pages",
                "Usable",
                "Books",
                "Pages from a book also in train",
                "Pages from unseen books",
            ],
            split_rows,
        )
    }

**No page occurs in two splits, but books do.** Development and test file names carry a `mands-` prefix that hides this. Pages from one book share form, hand and scanner, so results on the whole split may overstate how well a model handles new books. Report seen and unseen books separately.

{len(books["dev"] & books["test"])} books occur in both development and test.

## Integrity

{
        markdown(
            ["Check", "Result"],
            [
                [
                    "Annotated page without image",
                    ", ".join(f"`{x}`" for x in verified["missing_image"]) or 0,
                ],
                ["Image without annotation", len(verified["images_without_annotation"])],
                ["Unreadable image or XML, or wrong split", len(verified["errors"])],
                [
                    "Page without any annotated cell",
                    ", ".join(f"`{x}`" for x in verified["no_cells"]) or 0,
                ],
                [
                    "Image size differs from the XML",
                    ", ".join(f"`{x[0]}`" for x in verified["size_mismatch"]) or 0,
                ],
                ["Byte-identical images", len(duplicates)],
                [
                    "Image width, train and dev",
                    f"median {statistics.median(widths):g} px, {min(widths)}–{max(widths)}",
                ],
            ],
        )
    }

Handling:

- **Use the size of the image, never the size in the XML.** On the pages where they differ, the cell coordinates fit the image as it is and must not be scaled.
- Leave the pages without cells out of training. One is a loose note without a table; `hameenkoski_…_19` does show a table that was never annotated, so using it would teach a model to ignore tables.

## Table structure

A data table has more than one cell. Single-cell tables mark headers and are left out.

{
        markdown(
            [
                "Group",
                "Pages",
                "Data tables",
                "Cells",
                "Rows, median (range)",
                "Columns, median (range)",
                "Merged cells",
                "Typed cells",
                "Transcribed cells",
                "Pages with text",
            ],
            structure,
        )
    }

![Rows and columns per table in the training split](../figures/table_shapes.png)

## Cell types

**A missing type means two things.** Most tables were never typed. In others, only the special types are marked and `line` never occurs; there, an unmarked cell is almost certainly a single line. The counts below cover typed tables and read unmarked cells in them as `line`. This rule is inferred from the counts. Check it against the annotation guidelines before training a cell classifier.

{markdown(["Group", "Data tables", "Typed", "Typed without any `line`", *KINDS, "misc"], kind_rows)}
{chr(10) + "Unexpected types: " + ", ".join(other) + "." + chr(10) if other else ""}
![Share of cell types](../figures/cell_types.png)

## Annotation problems

Counted on data tables. "Order contradicts position" compares the centres of neighbouring cells. Cells outside the image overshoot by a few pixels in most cases: clip them before cropping.

{markdown(["Problem", *labels], problems) if problems else "None found."}

## Local visualisations

`{(local).as_posix()}` holds {
        len(list(local.glob("*.jpg")))
    } page overlays: two random pages per group and the worst page per problem. They contain restricted pixels and must not be shared or committed.
"""
    (docs / "datasets" / "finnish-migration-quality.md").write_text(
        report, encoding="utf-8", newline="\n"
    )
    return {"duplicates": duplicates, "structure": structure, "problems": problems, "other": other}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--docs", type=Path, default=Path("docs"))
    args = parser.parse_args()
    print(json.dumps(describe(args.root, args.docs), indent=1))


if __name__ == "__main__":
    main()
