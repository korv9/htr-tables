# Rotemansarkivet: Ledger 07393

The Swedish application. Role, rights and version: [registry](registry.md#rotemansarkivet-ward-ledger-07393). *Checked* means done again here on 2026-12-24, by program or by looking.

![Folio](../figures/ledger_anatomy.jpg)

## Two files, two documents

| | `rotemansarkivet-78-79.pdf` | `rotemansarkivet-78-79-en-sida.pdf` |
|---|---|---|
| What | *Mantalsbok för Stockholms stad*, cover stamp 07393: Roten 7, kvarteret Pumpstocken 3, Norrmalmsgatan 6 | A handwritten *Uppgift till Mantals- och Skattskrifning* for 1870, dated 18 November 1869, for another address |
| Period | 1878 to 1884 | 1869 |
| Pages (*checked*) | Cover and 15 folios. **PDF page k + 1 is folio k** | 1 |
| Picture (*checked*) | One RGB JPEG per page, 100 per inch, no text | One CMYK JPEG, 300 per inch, no text |
| Archive | Rotemansarkivet | Överståthållarämbetet |

They share a web post and a famous resident, August Strindberg. They share no picture. **The tax return is not a part of the ledger** and cannot be linked to Rotemannen, whose records begin later.

## The form

- **41 numbered columns and 27 printed rows** (*checked* on seven folios). The columns by name: `profiles.WARD_LEDGER`, read from the heading of folio 5.
- Four panels on two openings. The earlier project described this [differently](../research/previous-research.md#two-openings-not-one).
- Row numbers are printed at both sides of each opening, just above the lower ruling. Row 1 is 58 pixels high, the others 45 to 46.
- 405 cells for birth years, 27 on each of 15 folios. A cell is about 48 by 46 pixels.

## How it was written

![Cells](../figures/ledger_cells.jpg)

- Clerks wrote **on** the lower ruling: digits cross it, and tails reach into the row below. The outline of a cell cuts them. A crop must reach further down.
- Most entries are struck through once the person had moved or died. The stroke runs 4 to 9 pixels above the ruling and is darker than it. Red pencil crosses whole households.
- Some rows hold two persons, one above the other.
- `d:o`, ditto marks and braces stand for values further up.
- Birth: `1849`, `Jan`, `22` in three columns; month as a word or shortened. Moves and death: `78`, `79 27/5`, `80 16/10`, year first and the day as a fraction.
- Births read by eye on two folios are from 1796 to 1883. None lies within the years of ARDIS.
- On folio 5 the last row lies at the lower edge of the left opening.

## Truth

| Exists | Made by | Good for |
|---|---|---|
| Centres of row numbers, 4 folios | An agent, ±5 pixels | Finding faults |
| Places of rulings, 5 folios | An agent, ±3 pixels | Finding faults |
| Outlines of cells | Nobody | – |
| Transcriptions | **Nobody** | – |

**All 15 folios have been looked at and used for development.** No result on them can be called held out or independent.

## Reading it here

```sh
uv sync --extra registers
uv run python -m htr_tables.ledger      # cells of columns 1 to 7, to runs/ledger-07393/
```

The method is [ledger-v3](../models/cards/ledger-v3.md): rules made for this form. It repeats the stored results of the earlier project cell by cell.

## Further volumes

Found on 2026-12-22 by the earlier project, not checked again. **Nobody has been contacted.**

- No other volume of Rotemansarkivet was found online. The database of the city archive is closed until spring 2027.
- Copies can be ordered at 300 per inch. Price list 2026: 100 SEK for a simple copy up to A3, 300 SEK for a camera picture; larger orders by the hour. **Not stated:** the price of whole volumes, and the licence of new pictures.
- Candidates were chosen with help of register data, so the list is not given here. A letter with questions was drafted and never sent.

**Before a new volume is opened:** record its source and licence, draw the reserved folios by number, store the list with a hash, and only then look at the others.
