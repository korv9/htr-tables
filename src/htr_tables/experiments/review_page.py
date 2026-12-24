# ruff: noqa: E501  (the page is kept as one text)
"""Sprints 1.5.14, 1.5.15 and 1.5.20: a local page on which a person reads or checks the ledger.

blind      pictures only, drawn by hash: for a yardstick that no reader has coloured
review     with the reader's suggestion, the most doubtful first
names      names and occupations, pictures only, drawn by hash

Writes runs/review/<mode>.html, which needs no server and sends nothing. Answers are kept in the
browser and saved as a file, in the form that `fields.HumanReview` takes. Nothing of the register
is on the page.
"""

import base64
import json
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.experiments import ledger_dates, ledger_text
from htr_tables.files import write_bytes_whole

OUT, BLIND = Path("runs/review"), 120
PAGE = """<!doctype html><html lang="sv"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>__TITLE__</title><style>
body{font:16px/1.5 system-ui;margin:0 auto;max-width:60rem;padding:1rem;color:#1d1d1b;background:#fff}
img{max-width:100%;border:1px solid #bbb;display:block}#cell{min-width:26rem}
label{display:block;margin:.8rem 0 .2rem}input,select{font:inherit;padding:.4rem;min-width:18rem}
#text,#job{width:100%;max-width:44rem;box-sizing:border-box}
button{font:inherit;padding:.5rem .9rem;margin:.9rem .4rem 0 0}:focus-visible{outline:3px solid #2a78d6}
small,#where{color:#555}</style><h1>__TITLE__, liggare 07393</h1>
<p id="how"></p><p id="where" aria-live="polite"></p><p>Cell</p><img id="cell" alt="Cellen">
<p>Raden</p><img id="row" alt="Raden där cellen står"><form id="f">
<label for="who">Signatur (påhittad)</label><input id="who" required>
<label for="text">Läs exakt som det står. ? för ett tecken som inte går att läsa. Tomt fält: tom cell</label>
<input id="text" autocomplete="off" spellcheck="false">
<div id="work"><label for="job">Yrket ur samma text, om det står något</label>
<input id="job" autocomplete="off" spellcheck="false"></div>
<label for="place">Bilden</label><select id="place"><option value="right">visar rätt cell</option>
<option value="cut">är avskuren</option><option value="wrong place">visar fel plats</option>
<option value="unsure">osäker</option></select><br>
<button>Spara och nästa (Enter)</button><button type="button" id="no">Går inte att läsa</button>
<button type="button" id="back">Tillbaka</button><button type="button" id="save">Hämta svaren</button>
</form><script>const items=__ITEMS__,mode="__MODE__",key="htr-"+mode;
let kept=JSON.parse(localStorage.getItem(key)||"{}"),at=items.findIndex(i=>!(i.id in kept));
if(at<0)at=0;const $=i=>document.getElementById(i);let begun=0;
$("work").hidden=mode!="names";$("how").textContent=mode!="review"?"Blind läsning: inga förslag visas.":
"Förslaget kommer från en modell och är inte granskat. Rätta det som är fel.";
function show(){const i=items[at],k=kept[i.id];$("cell").src=i.cell;$("row").src=i.row;
$("text").value=k?(k.text??""):(i.said||"");$("place").value=k?k.geometry:"right";$("job").value=k?(k.occupation??""):"";
$("where").textContent=`${at+1} av ${items.length}, ${Object.keys(kept).length} klara. `+
`Folio ${i.folio}, rad ${i.number}`+(i.sure==null?"":`, modellens säkerhet ${i.sure.toFixed(2)}`);
begun=Date.now();$("text").focus()}
function keep(text){if(!$("who").value){$("who").focus();return}const i=items[at];
kept[i.id]={reviewer:$("who").value,at:new Date().toISOString(),text,geometry:$("place").value,
saw_reference:false,saw_prediction:mode=="review",seconds:(Date.now()-begun)/1000};
if(mode=="names")kept[i.id].occupation=$("job").value.trim();
localStorage.setItem(key,JSON.stringify(kept));at=Math.min(at+1,items.length-1);show()}
$("f").onsubmit=e=>{e.preventDefault();keep($("text").value.trim())};$("no").onclick=()=>keep(null);
$("back").onclick=()=>{at=Math.max(at-1,0);show()};$("save").onclick=()=>{const a=document.createElement("a");
a.href=URL.createObjectURL(new Blob([JSON.stringify(kept,null,1)],{type:"application/json"}));
a.download=key+".json";a.click()};show()</script></html>"""


def _shown(image: np.ndarray, wide: int) -> str:
    size = (wide, round(image.shape[0] * wide / image.shape[1]))
    small = cv2.cvtColor(cv2.resize(image, size, interpolation=cv2.INTER_CUBIC), cv2.COLOR_RGB2BGR)
    data = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()
    return "data:image/jpeg;base64," + base64.b64encode(data).decode()


def names() -> list[dict[str, Any]]:
    """Rows with writing, in the order of the reading by eye. No reader's text is on the page."""
    strips = ledger_text.strips()
    written = [k for k in ledger_text.drawn(len(strips)) if ledger_text.inked(strips[k])]
    return [{"id": s.id, "folio": s.folio, "number": s.row, "cell": _shown(s.picture, 940),
             "row": _shown(ledger_dates.folios()[s.folio - 1][0]
                           [max(s.box[1] - 30, 0) : s.box[3] + 30, : s.box[2] + 420], 1100),
             "said": None, "sure": None}
            for s in (strips[k] for k in written[:BLIND])]  # fmt: skip


def items(mode: str) -> list[dict[str, Any]]:
    if mode == "names":
        return names()
    found = {}
    for file in sorted((ledger_dates.RUNS / "htrflow").glob("*.records.jsonl")):
        for line in file.read_text("utf-8").splitlines():
            r = json.loads(line)
            found[f"{r['page_id']}-r{r['row']:02d}"] = r
    strips, order = ledger_dates.strips(), ledger_dates.drawn(BLIND)
    if mode == "review":  # unread and struck cells are no work for this list
        some = [k for k, s in enumerate(strips) if found.get(s.id, {}).get("raw_text")]
        order = sorted(some, key=lambda k: found[strips[k].id]["confidence"])
    made = []
    for k in order:
        s, image = strips[k], ledger_dates.folios()[strips[k].folio - 1][0]
        said = found.get(s.id, {}) if mode == "review" else {}
        made.append({"id": s.id, "folio": s.folio, "number": s.row,
                     "cell": _shown(s.picture, 520),
                     "row": _shown(image[s.box[1] - 10 : s.box[3] + 10, : s.box[2] + 420], 1100),
                     "said": said.get("raw_text"), "sure": said.get("confidence")})  # fmt: skip
    return made


def page(rows: list[dict[str, Any]], mode: str) -> str:
    data = json.dumps(rows).replace("<", "\\u003c")
    title = "Namn och yrken" if mode == "names" else "Födelsedatum"
    return PAGE.replace("__TITLE__", title).replace("__MODE__", mode).replace("__ITEMS__", data)


if __name__ == "__main__":
    which = sys.argv[1]
    if which not in ("blind", "review", "names"):
        raise SystemExit("blind, review or names")
    write_bytes_whole(OUT / f"{which}.html", page(items(which), which).encode())
    print(OUT / f"{which}.html")
