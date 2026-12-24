"""Local pages to browse the fetched datasets, and the numbers about them.

    python -m htr_tables.experiments.outside_gallery development runs/gallery-lines/index.html
    python -m htr_tables.experiments.outside_gallery evaluation  runs/gallery-evaluation/index.html

RESTRICTED. Both show pictures whose terms are unknown or forbid passing on, and stay on this
computer. Evaluation material has its own page. Only its *open* lines are ever shown: about one in
twenty, chosen by a hash of the line's name (`is_open`). The others are read by program alone, for
counts. Lines are drawn by a fixed seed, not by eye.
"""

import argparse
import hashlib
import html
import json
import shutil
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from itertools import batched
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables import acquire, outside
from htr_tables.outside import Item

SEED = 20261224
SHOWN = 240  # items per dataset
BLANK = 4.0  # standard deviation of the grey values below which nothing seems to be written
SHOWN_OF_INDEX = ("birth_date", "child_first_name", "birth_place", "father_first_name",
                  "father_last_name", "mother_first_name")  # fmt: skip
OUT = {"development": Path("runs/gallery-lines"), "evaluation": Path("runs/gallery-evaluation")}


def is_open(name: str) -> bool:
    """Whether a line of evaluation material may be looked at. Fixed for good on 2026-12-24."""
    return hashlib.sha256(name.encode()).digest()[0] < 13  # 13 of 256 is 5.1%


def grey(picture: bytes) -> np.ndarray:
    image = cv2.imdecode(np.frombuffer(picture, np.uint8), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError("a picture cannot be decoded")
    return image


def contrast(image: np.ndarray) -> float:
    """Spread of the grey values, without the pure white that some sources paint around a line."""
    inside = image[image < 255]
    return float(inside.std()) if inside.size else 0.0


def look(item: Item) -> tuple[str, int, int, float] | None:
    """Hash, height, width and contrast of a picture, or nothing when it cannot be decoded."""
    try:
        image = grey(item.picture)
    except ValueError:
        return None
    height, width = image.shape
    return hashlib.sha256(item.picture).hexdigest(), height, width, contrast(image)


@dataclass
class Numbers:
    """What is counted over all items of a dataset. Holds no text of any line."""

    items: int = 0
    empty: int = 0
    with_digit: int = 0
    ditto: int = 0
    unreadable: int = 0
    blank_but_labelled: int = 0
    sources: Counter[str] = field(default_factory=Counter)
    signs: Counter[str] = field(default_factory=Counter)
    lengths: Counter[int] = field(default_factory=Counter)
    widths: list[int] = field(default_factory=list)
    heights: list[int] = field(default_factory=list)
    texts: Counter[str] = field(default_factory=Counter)
    pictures: Counter[str] = field(default_factory=Counter)

    def add(self, item: Item, seen: tuple[str, int, int, float] | None) -> None:
        self.items += 1
        text = item.text.strip()
        digit = any(c.isdigit() for c in text)
        nothing = not any(c.isalnum() or c == outside.DITTO for c in text)
        self.empty += nothing
        self.with_digit += digit
        self.ditto += outside.DITTO in text
        self.sources[f"{item.period} {item.source}"] += 1
        self.signs.update(text)
        self.lengths[len(text)] += 1
        self.texts[hashlib.sha256(text.encode()).hexdigest()] += not nothing
        if seen is None:
            self.unreadable += 1
            return
        name, height, width, spread = seen
        self.pictures[name] += 1
        self.heights.append(height)
        self.widths.append(width)
        self.blank_but_labelled += digit and spread < BLANK

    def summary(self) -> dict[str, Any]:
        def middle(values: list[int]) -> list[int]:
            return [int(v) for v in np.percentile(values, [5, 50, 95])] if values else []

        spread = [n for n, k in self.lengths.items() for _ in range(k)]
        return {
            "items": self.items, "empty": self.empty, "with_digit": self.with_digit,
            "ditto": self.ditto, "unreadable": self.unreadable,
            "blank_but_labelled": self.blank_but_labelled,
            "repeated_texts": sum(n - 1 for n in self.texts.values() if n > 1),
            "repeated_pictures": sum(n - 1 for n in self.pictures.values() if n > 1),
            "width_5_50_95": middle(self.widths), "height_5_50_95": middle(self.heights),
            "length_5_50_95": middle(spread), "different_signs": len(self.signs),
            "signs": dict(self.signs.most_common()),
            "lengths": {str(k): v for k, v in sorted(self.lengths.items())},
            "sources": dict(sorted(self.sources.items())),
        }  # fmt: skip


def draw(items: Iterable[Item], numbers: Numbers, may_show: Callable[[Item], bool]) -> list[Item]:
    """Counts everything; keeps an even sample over volumes, by the hash of the name."""
    kept: dict[str, list[tuple[bytes, Item]]] = {}
    with ThreadPoolExecutor(6) as pool:
        for part in batched(items, 64):
            for item, seen in zip(part, pool.map(look, part), strict=True):
                numbers.add(item, seen)
                if not may_show(item):
                    continue
                mark = hashlib.sha256(f"{SEED}{item.id}".encode()).digest()
                pile = kept.setdefault(item.source, [])
                pile.append((mark, item))
                if len(pile) > 2 * SHOWN:  # bounds the memory
                    pile.sort(key=lambda p: p[0])
                    del pile[SHOWN:]
    each = max(1, SHOWN // max(1, len(kept)))
    chosen = [i for s in sorted(kept) for _, i in sorted(kept[s], key=lambda p: p[0])[:each]]
    return chosen


def court(folder: Path, pages: int = 40) -> Iterator[Item]:
    """Lines cut from some of the pages, drawn by hash. Read twice: the XML comes after them all."""
    archive = folder / "FCR_500.tar.gz"
    layouts = {Path(n).stem: data for n, data in outside.members(archive) if n.endswith(".xml")}
    drawn = sorted(layouts, key=lambda n: hashlib.sha256(f"{SEED}{n}".encode()).digest())[:pages]
    for name, data in outside.members(archive):
        stem = Path(name).stem
        if not name.endswith(".jpg") or stem not in drawn:
            continue
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"cannot be decoded: {name}")
        place, years = stem.split("_")[:2]  # `Alavuden_1870-1870_24`
        for line, _, text, ring in outside.lines_of(layouts[stem])[1]:
            yield Item("finnish-court-500", f"{stem}:{line}", place, years, text,
                       outside.cut(image, ring))  # fmt: skip


def births(folder: Path) -> Iterator[Item]:
    """Whole pages. The text is the index, which is not what is written word for word."""
    rows: dict[str, list[dict[str, str]]] = {}
    for row in outside.birth_index(folder):
        rows.setdefault(row["image_path"], []).append(row)
    for path in outside.birth_pages(folder):
        key = path.as_posix().split("/images/")[1]
        text = "\n".join(" ".join(r[c] for c in SHOWN_OF_INDEX) for r in rows[key])
        yield Item("shibr", key, rows[key][0]["county"], "1800-1840", text, outside.unpacked(path))


def sources(which: str) -> dict[str, Callable[[], Iterator[Item]]]:
    at = acquire.root
    if which == "evaluation":
        return {"ra-ood-lines": lambda: outside.evaluation(at("ra-ood-lines"))}
    return {
        "ra-alvsborgs-losen": lambda: outside.ransom(at("ra-alvsborgs-losen")),
        "dare-swedish": lambda: outside.dare(
            at("dare-swedish"), at("dare-sample") / "DARE-sample.zip"
        ),
        "finnish-court-500": lambda: court(at("finnish-court-500")),
        "shibr": lambda: births(at("shibr")),
    }


def bars(title: str, counts: list[tuple[str, int]], unit: str) -> str:
    """Columns in one colour, with the value on hover and in a table."""
    most = max((n for _, n in counts), default=1)
    step = max(1, len(counts) // 12)
    marks = "".join(
        f'<div class="col" tabindex="0" title="{html.escape(k)}: {n:,} {unit}">'
        f'<i style="height:{100 * n / most:.1f}%"></i><b>{html.escape(k) if j % step == 0 else ""}'
        "</b></div>" for j, (k, n) in enumerate(counts))  # fmt: skip
    rows = "".join(f"<tr><td>{html.escape(k)}</td><td>{n:,}</td></tr>" for k, n in counts)
    return (f'<figure class="chart"><figcaption>{html.escape(title)} <span>highest: {most:,} '
            f'{unit}</span></figcaption><div class="cols">{marks}</div><details><summary>Table'
            f"</summary><table>{rows}</table></details></figure>")  # fmt: skip


def charts(facts: dict[str, Any]) -> str:
    lengths = {int(k): n for k, n in facts["lengths"].items()}
    top = max(lengths, default=0)
    wide = max(1, -(-(top + 1) // 24))
    piles = [(f"{a}-{a + wide - 1}" if wide > 1 else str(a),
              sum(lengths.get(a + d, 0) for d in range(wide)))
             for a in range(0, top + 1, wide)]  # fmt: skip
    signs = [(c, n) for c, n in facts["signs"].items() if not c.isspace()][:48]
    return bars("Length of the text, in signs", piles, "items") + bars("Signs", signs, "times")


STYLE = """
:root{--bg:#fcfcfb;--ink:#1f1f1e;--soft:#5f5e5a;--line:#dddcd7;--mark:#2a78d6;--warn:#fff4e5}
@media(prefers-color-scheme:dark){:root{--bg:#1a1a19;--ink:#f0efec;--soft:#b5b3ac;--line:#3a3936;
--mark:#3987e5;--warn:#3a2c14}}
*{box-sizing:border-box} body{font:15px/1.5 system-ui,sans-serif;margin:0 auto;max-width:1400px;
padding:20px;color:var(--ink);background:var(--bg)} .warn{background:var(--warn);padding:10px 14px}
form{display:flex;flex-wrap:wrap;gap:12px;position:sticky;top:0;background:var(--bg);padding:12px 0;
border-bottom:1px solid var(--line);z-index:1} label{display:grid;font-size:13px;color:var(--soft)}
select,input{font:inherit;color:var(--ink);background:var(--bg);border:1px solid var(--line);
padding:4px 6px;max-width:230px} #grid{display:grid;gap:14px;margin:16px 0;
grid-template-columns:repeat(auto-fill,minmax(min(100%,400px),1fr))} article{min-width:0;
border:1px solid var(--line);padding:10px} article img{max-width:100%;max-height:300px;
display:block;background:#fff} article p{margin:8px 0 4px;white-space:pre-wrap;
overflow-wrap:anywhere;max-height:200px;overflow:auto} small,.chart span{color:var(--soft)}
table{border-collapse:collapse;font-size:14px} td,th{border:1px solid var(--line);padding:3px 8px;
text-align:left} .wide{overflow-x:auto} .charts{display:flex;flex-wrap:wrap;gap:24px}
.chart{flex:1 1 420px;min-width:0;margin:12px 0} .cols{display:flex;gap:2px;height:130px;
border-bottom:1px solid var(--line);margin:8px 0 26px} .col{flex:1;display:flex;align-items:end;
position:relative;min-width:0} .col i{width:100%;max-width:24px;background:var(--mark);
border-radius:4px 4px 0 0;min-height:1px} .col:hover i,.col:focus i{opacity:.7}
.col b{position:absolute;top:100%;font:12px system-ui;color:var(--soft);white-space:nowrap}
"""
SCRIPT = """
const D=JSON.parse(document.getElementById('data').textContent),f=document.forms[0],
g=document.getElementById('grid'),n=document.getElementById('count');
const uniq=k=>[...new Set(D.map(d=>d[k]))].sort();
for(const k of['dataset','period','source'])for(const v of uniq(k))f[k].add(new Option(v,v));
function show(){const has=d=>['dataset','period','source'].every(k=>!f[k].value||d[k]===f[k].value)
&&(!f.kind.value||d.flags.includes(f.kind.value))&&d.length>=+f.min.value
&&d.length<=(+f.max.value||1e9);const r=D.filter(has);n.textContent=r.length+' of '+D.length+
' shown items';g.replaceChildren(...r.map(d=>{const a=document.createElement('article'),
i=new Image(),p=document.createElement('p'),s=document.createElement('small');i.src=d.image;
i.loading='lazy';i.alt='Picture of '+d.id;p.textContent=d.text||'(no text)';
s.textContent=[d.dataset,d.period,d.source,d.size,'contrast '+d.contrast,d.flags.join(', '),d.id]
.filter(Boolean).join(' | ');a.append(i,p,s);return a}))}
f.addEventListener('input',show);f.addEventListener('submit',e=>e.preventDefault());show();
"""


def entry(item: Item, out: Path, number: int) -> dict[str, Any]:
    image = cv2.imdecode(np.frombuffer(item.picture, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"cannot be decoded: {item.id}")
    spread = contrast(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
    size = f"{image.shape[1]} x {image.shape[0]} pixels"
    limit = 1600 if item.dataset == "shibr" else 1000
    if image.shape[1] > limit:
        image = cv2.resize(image, (limit, max(1, round(image.shape[0] * limit / image.shape[1]))),
                           interpolation=cv2.INTER_AREA)  # fmt: skip
    name = f"img/{number:04d}.jpg"
    data = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 82])[1]
    (out / name).write_bytes(data.tobytes())
    flags = []
    if any(c.isdigit() for c in item.text):
        flags.append("number")
    if outside.DITTO in item.text:
        flags.append("ditto mark")
    if not any(c.isalnum() or c == outside.DITTO for c in item.text):
        flags.append("no text")
    if spread < BLANK:
        flags.append("blank picture")
    return {"dataset": item.dataset, "id": item.id, "source": item.source, "period": item.period,
            "text": item.text, "length": len(item.text), "size": size,
            "contrast": round(spread), "flags": flags, "image": name}  # fmt: skip


def build(which: str) -> Path:
    out = OUT[which]
    shutil.rmtree(out / "img", ignore_errors=True)  # only what this program wrote
    (out / "img").mkdir(parents=True, exist_ok=True)
    pins, facts, parts = acquire.load(), {}, []
    shown: list[dict[str, Any]] = []
    for key, read in sources(which).items():
        needed = [key, "dare-sample"] if key == "dare-swedish" else [key]
        if any(acquire.state(pins[k], acquire.root(k))[0] != "ready" for k in needed):
            parts.append(f"<h2>{html.escape(pins[key]['title'])}</h2><p>Not on this computer.</p>")
            continue
        numbers = Numbers()
        chosen = draw(read(), numbers, (lambda i: is_open(i.id)) if which == "evaluation"
                      else lambda i: True)  # fmt: skip
        made = [entry(item, out, len(shown) + k) for k, item in enumerate(chosen)]
        low = sorted(m["contrast"] for m in made)[len(made) // 10]
        for m in made:
            m["flags"] += ["faint"] if m["contrast"] <= low else []
        shown += made
        facts[key] = numbers.summary()
        f = facts[key]
        plain = {k: v for k, v in f.items() if k not in ("signs", "lengths", "sources")}
        rows = "".join(f"<tr><th>{k.replace('_', ' ')}</th><td>{html.escape(str(v))}</td></tr>"
                       for k, v in plain.items())  # fmt: skip
        parts.append(f"<h2>{html.escape(pins[key]['title'])}</h2><p>{html.escape(pins[key]['use'])}"
                     f". Terms: {html.escape(pins[key]['licence'])}.</p><div class='wide'><table>"
                     f"{rows}</table></div><div class='charts'>{charts(f)}</div>")  # fmt: skip
        print(f"{key}: {f['items']:,} read, {len(made)} shown", flush=True)
    (out / "numbers.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1), "utf-8")
    note = {
        "development": "Development material. Never publish, send or upload this folder.",
        "evaluation": "Evaluation material. Only open lines are shown (5.1%, by hash). Leave them "
        "out of every blind test. Never tune on this page, and never publish it.",
    }[which]
    kinds = "".join(f"<option>{k}</option>" for k in
                    ("number", "ditto mark", "no text", "faint", "blank picture"))  # fmt: skip
    data = json.dumps(shown, ensure_ascii=False).replace("</", "<\\/")
    text = (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" '
        f'content="width=device-width"><title>Fetched datasets: {which}</title><style>{STYLE}'
        f"</style><h1>Fetched datasets: {which}</h1><p class='warn'><b>Local only.</b> {note}</p>"
        "<p>Faint: the tenth of a dataset's shown pictures with the least contrast. Hands and "
        "styles are not labelled in any source, so none can be chosen here.</p><form>"
        "<label>Dataset<select name=dataset><option value=''>All</option></select></label>"
        "<label>Period<select name=period><option value=''>All</option></select></label>"
        "<label>Volume or part<select name=source><option value=''>All</option></select></label>"
        f"<label>Kind<select name=kind><option value=''>All</option>{kinds}</select></label>"
        "<label>Shortest text<input name=min type=number min=0 value=0></label>"
        "<label>Longest text<input name=max type=number min=0></label>"
        "<p id=count role=status></p></form><div id=grid></div>"
        f"{''.join(parts)}<script id=data type=application/json>{data}</script>"
        f"<script>{SCRIPT}</script></html>"
    )
    target = out / "index.html"
    target.write_text(text, encoding="utf-8", newline="\n")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("which", choices=list(OUT))
    print(build(parser.parse_args().which).as_posix())


if __name__ == "__main__":
    main()
