# Design: a First Test on a Swedish Register

**Status:** replaced on 2026-12-24 by [protocol v1](swedish-validation-protocol-v1.md), since a folio turned out to show two openings. Kept as written. *Before that:* proposal. Nothing has been run, copied or uploaded. Prepared in Sprint 1.5.5 from the documents of the owner's `swedish-historical-htr`, which was read and not changed.

## Question

Does M6b-P4 with automatic rows, trained on Finnish migration records only, find the cells of a Swedish population register it has never seen?

## Material

Ledger 07393, from Stockholms stadsarkiv, published through Stockholmskällan (post 8502) as CC BY: 15 folios.

| | Finnish training pages | Ledger 07393 |
|---|---|---|
| Tables | One or two per opening | One table over the whole opening |
| Columns | 6 to 14 per table, at most 21 (5 to 95% of tables) | **41** in one table |
| Rows | Usually 15 to 41, by person | 27, printed and numbered |
| Image width | 1,900 to 8,000 pixels, median 2,200 | 3,298 to 3,546, about 100 dpi |
| Row height | 38 to 80 pixels, typically | 45 to 46, first row 58 |
| Row rulings | Printed, drawn or none | Dotted and solid |
| Other | Fold, dark borders | Strips and seams; strikes that look like rulings |

**Expected trouble.** The dividing step chooses between one and two tables from a Finnish habit of two, and three of its inputs come from Finnish references: P2, which needs none, must be run too. Forty-one columns are twice the most the network saw in one table. Column lines will lie under 30 pixels apart on average after shrinking to 1,200 pixels.

## Reference

| Part | Exists | Enough? |
|---|---|---|
| Row-number centres, 4 folios of 27 rows, ±5 pixels | Yes, by an agent | Not checked by a person |
| Borders of one column | Yes, by an agent | One column of 41 |
| Ruling places, ±3 pixels | Yes, by an agent | Not checked by a person |
| Corners of whole cells | **No** | Must be made |

The references cannot support a claim until a person has checked them. **SwedPop is not a geometric reference** and takes no part. It says who is in a register, not where a cell lies.

## Protocol

1. **Annotate** 4 folios by hand in PAGE XML, by the written Finnish rules: table outline, 41 columns, 27 rows. A second person annotates one of them, to learn how far two people differ.
2. **Freeze** code, weights and this protocol with hashes. Use all five networks of M6b apart and report the spread. No setting is chosen on the ledger.
3. **Run on the owner's computer**, zero-shot: M6b-P2 and M6b-P4, rows with R2 and R3. Nothing goes to Modal: the owner has not approved it for this material.
4. **Score** with [cell-evaluation.md](../cell-evaluation.md): correct and linked cells, column and row F1, wrong variable, wrong person.
5. **Compare** with the special extractor for this ledger on the columns it covers, 1 to 8. It was built for this very form, so it is an upper reference and not a fair rival. It was also tuned on some of these folios.
6. **Report** each folio apart. Four folios of one volume are one source: no interval over volumes can be given.

**What would count as what,** decided now: over 50% linked cells, a start worth adapting; under 20%, the method does not carry over without Swedish training pages; between them, look at which part fails first.

## Selection bias

The ledger was chosen because it is open and legible, not at random. One volume from one city says nothing about Swedish registers in general.

## Further sources

A real test needs at least five volumes of different form. Candidates are to be found among openly licensed scans of parish catechetical registers, moving-in and moving-out registers and mantals registers. The moving registers are closest to the Finnish material. Rights must be read per volume. None has been selected.

## Needed first

- Owner: approval, and about a day of annotation. The time is a guess and must be measured.
- Someone who reads the script: a check of the references.
- Code: nothing new for the run; a reader for the chosen annotation tool if it is not PAGE XML.
