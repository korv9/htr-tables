# Exploratory Extension 1.5.14

**Status:** written on 2026-12-24, before any network of this project had seen a page of the ledger and before the ledger's dates were read as a whole. Known beforehand: 60 strips read by eye and then by `lion` (below). Hash: [0041](0041-the-chain-on-a-swedish-ledger.md). It does not replace the [validation protocol](swedish-validation-protocol-v1.md), which needs annotations by people.

**Question:** how far does the whole chain get on ledger 07393 of Rotemansarkivet: finding cells without knowing the form, reading dates of birth, and handing them over with their place?

**No annotated truth exists.** Three weak yardsticks are used, each named wherever a number stands:

| Yardstick | What it is | What it is not |
|---|---|---|
| Cells of [ledger-v3](../models/cards/ledger-v3.md) | A program made for this form | Annotation. Agreement is not accuracy |
| 60 strips read by eye, `benchmark/ledger-by-eye-v1.json` | One reading by the assistant, before any reader had read them | An expert, or two independent people |
| The register | Restricted, on this computer. Numbers are not published | Transcription |

## Part A: cells without knowing the form

M6b, its five networks, division by P2, rows by R3: weights and settings of the Finnish folds, nothing chosen here. Fifteen folios, on this computer. Against ledger-v3, columns 1 to 7: share of its cells that meet an automatic cell with an overlap (intersection by union) of at least 0.5; share that also get the right row and column number when counted from the first column and row found; tables per page (the form has four panels).

Read with the levels of the validation protocol: over 50% a start worth adapting; 20 to 50% find the stage that fails; under 20% does not carry over.

## Part B: dates of birth

Year, month word and day stand in three printed columns. They are cut as **one strip** and read by `lion`, freely and under a guide for `year month day` (1790 to 1885, usual ways of shortening a month). `fin` is not kept on this computer; the scans may not leave it.

Scores on the strips read by eye: whole dates the same; blank strips that get a date. The hypothesis that the guide helps as on DARE is **not** settled by 60 strips and is not claimed either way unless the interval over rows excludes 0.

A strip is taken as blank when ledger-v3 flags `little_ink` for all three cells. Chosen before the count of blanks was compared with the flags.

## Part C: handing over

One JSON record per strip and field with document, folio, row, column, polygon, field, raw text, value, confidence, reader, flags and status `unverified`; PAGE XML; a run through HTRflow's own text step. Passes if every record can be traced to its cell and survives the round trip.

## Part D: for people

A local page for blind annotation of the 60 strips and more, without suggestions, so that a real yardstick can be made.
