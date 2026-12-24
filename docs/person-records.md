# One Record for Each Person

What the chain leaves behind for one row of ledger 07393, and how a program or an assistant could ask for it. Made by `python -m htr_tables.experiments.ledger_text records fin` (Sprint 1.5.20). **Everything is unverified**, and how much is right was judged by one reader on 60 rows ([0048](experiments/0048-names-in-the-ward-ledger.md)).

## The record

One line of JSON for each row with a date of birth:

| Key | Holds | Never holds |
|---|---|---|
| `id`, `document`, `folio`, `row` | Where the row is: volume, folio, printed row number | |
| `text`, `text confidence`, `text polygon` | The first column as it was read, and its place on the scan | A mended text |
| `person` | `surname`, `given`, `occupation`, `relation`, split by rule from `text` | Anything that is not in `text` |
| `birth`, `birth confidence` | The date as read under the calendar guide | A date from a register |
| `flags` | Struck through, two entries, cut writing | |
| `models` | Reader and revision for text and date | |
| `status` | `unverified` until a person has read the row blind | |

**The records are public:** [results/rotemansarkivet](../results/rotemansarkivet/README.md), all 405 rows as CSV and JSON, with flat column names.

The ledger gives 347 records from 15 folios. In 40 of them the reader found no text, although the row holds a date. An example, of the second row of the first folio:

```json
{
 "id": "07393-f001-r02",
 "document": "SE/SSA/0032, ledger 07393",
 "folio": 1,
 "row": 2,
 "text": "Nordström, Karl Georg, kammanhusikas",
 "person": {
  "surname": "Nordström",
  "given": "Karl Georg",
  "occupation": "kammanhusikas",
  "relation": ""
 },
 "text confidence": 0.8198,
 "text polygon": [
  64,
  265,
  704,
  315
 ],
 "birth": "1851 Dec. 6",
 "birth confidence": 0.9697951078414917,
 "flags": [
  "cut_writing",
  "struck_through"
 ],
 "models": {
  "text": "fin@fe70dcf3",
  "date": "Riksarkivet/swedish-lion-trocr-large-handwritten-char@211e6b9c, guided"
 },
 "status": "unverified"
}
```

It is not chosen for being right: the occupation is no word.

The split is a rule for this book: `Surname, Given names, occupation`, or `Relation: Given names`. It is a guess where the clerk left out the comma. The HISCO code of an occupation is a further guess, made from the text ([0047](experiments/0047-occupations-to-codes.md)); it belongs in a field of its own with its model, not in the occupation.

**The mark `struck_through` misses most strokes:** 68 of 347 records carry it, while 31 of the 36 rows read by eye have one. It was made for thick lines in the date columns.

What the record leaves out: who belongs to whom (a `son` belongs to a name above, which one is not told), where a stroke through the row means moved or dead, and the thirty columns to the right.

## From cell to person in HTRflow

`TableCells` hands over all cells of columns 1 to 7; HTRflow's own `TextRecognition` can read column 1 and our `GuidedDates` the dates ([how](htrflow-cells.md)). Names were read here outside HTRflow, with `fin`, because `fin` needs its picture size set in HTRflow, which was not tried. Joining cells of a row to a person is done afterwards, from `row`.

## If a language model is to use it

Prepared, not built. A server for the [Model Context Protocol](https://modelcontextprotocol.io) would need three read-only tools over the file above, and no write access:

| Tool | In | Out |
|---|---|---|
| `find_persons` | Words, year of birth, occupation; how many | Records whose *reading* lies near the words, by letter edits, with confidence |
| `get_person` | `id` | The whole record |
| `get_picture` | `id` | The strip cut from the scan, with its credit |

Three rules follow from what was measured:

1. **Search by likeness, not equality.** Two to four words in ten are read wrong, yet search by letter edits finds the same word 95 times in 100 ([0049](experiments/0049-finding-the-same-word.md)).
2. **Every answer carries `status`, confidence and the picture**, so that an assistant can show the source and cannot pass a reading off as a fact.
3. **Only sources whose pictures may be shown.** Finnish pages and SwedPop never.
