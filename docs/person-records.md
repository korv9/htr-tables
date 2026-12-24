# From a printed row to a proposed record

Open [ledger.html](ledger.html) in a browser **from a local checkout** to toggle the detected cells and reveal each prediction. GitHub displays the HTML source. The same examples appear below.

![Crops with date readings, including disputed dates on the bottom row](figures/ledger_records.jpg)

*Stockholms stadsarkiv, Rotemansarkivet, SE/SSA/0032, ledger 07393, via [Stockholmskällan](https://stockholmskallan.stockholm.se/post/8502), CC BY. Cropped and labelled. “By eye” refers to an AI assistant. The figure includes selected agreements and all four discrepancies in the comparison with the assistant. It cannot estimate accuracy.*

## Trace a date

1. Open [folio 4](../results/rotemansarkivet/images/07393-f004.jpg) and find printed row 25. The [form-specific extractor](models/cards/ledger-v3.md) locates the first seven columns. See the [whole form](figures/ledger_anatomy.jpg) and [ruling detection on folio 5](figures/ledger_cells.jpg) for context.
2. Filter [cells.csv](../results/rotemansarkivet/cells.csv) by folio 4 and row 25. Columns 4–6 contain year, month and day. Clerks wrote on the lower ruling. The [strip calculation](../src/htr_tables/experiments/ledger_dates.py) shifts the crop down. The resulting box is (788, 1316) to (915, 1366) in original pixels from the upper left.
3. Look up `07393-f004-r25` in [records.json](../results/rotemansarkivet/records.json). Guided Swedish Lion returned `1817 Juni 4`, normalised to `1817-06-04`. The reader score is 0.9867, geometry 0.8. The combined row flags include `cut_writing`. The date matches the [assistant reading](../results/rotemansarkivet/birth-dates-by-reader.csv). The parser assigned “Piga” to given names and left occupation empty. A researcher counting occupations could lose a servant even when the word survived recognition.
4. Compare [folio 7](../results/rotemansarkivet/images/07393-f007.jpg), row 24, box (777, 1272) to (904, 1324). Both free and guided readings end in 29. The assistant read 27. Either day passes a calendar check. A strict date join could drop a match. Inspect the last digit, adjacent entries and the ruling before deciding.
5. For correction, keep the machine output and the review separately. The [local review page](../src/htr_tables/experiments/review_page.py) saves answers by ID in browser storage and downloads JSON. The [field schema](../src/htr_tables/fields.py) separates a human reading from a register comparison. The public CSV contains no adjudication. The scored review queue excludes unread strips, so sample these separately when checking omissions.

The dates come from HTRflow records and the names from a separate run. [Publication code](../src/htr_tables/experiments/publish.py) joins them by row. Compare scores within the same export. The reader comparison uses a separate run and scores can differ.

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

The earlier nested export contains only the 347 rows with a normalised birth date. The flat public export also includes 52 rows skipped by the ink rule and six empty reader outputs ([counts](experiments/0041-the-chain-on-a-swedish-ledger.md)). A printed row need not correspond to one person. An example, of the second row of the first folio:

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

**Strike detection needs validation.** The flag occurs on 68 of 347 dated rows. The assistant identified strokes on 31 of 36 selected rows. Different denominators preclude estimating recall from these totals. It was made for thick lines in the date columns.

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
