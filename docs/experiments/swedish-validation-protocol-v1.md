# Protocol: Swedish External Validation, Version 1

**Status:** written on 2026-12-24, **not frozen and not run.** It replaces the [design of Sprint 1.5.5](swedish-validation-design.md), which stays as it was. It is frozen with hashes when the owner has approved it and the annotations exist. Later changes need a version 2.

It does not touch [protocol v1](protocol-v1.md), and its results go into tables of their own.

## Questions

1. Does a system trained on Finnish records find the cells of a Swedish register it has never seen? (RQ4)
2. How much is gained by telling it about the form?
3. What do the readers make of the cells, and does a value reach the right person and field? (RQ2, RQ8)

## Material

Ledger 07393, 15 folios, CC BY ([description](../datasets/rotemansarkivet.md)). For M6b it is **unseen by the network**, but not independent: people and agents have looked at all of it, and this protocol was written with that knowledge.

| Differs | Effect on what may be concluded |
|---|---|
| Country, form, hands, period, resolution, way of writing dates | They change together. A fall in accuracy has no single cause |
| Rules for annotation | Finnish rules are used, so that scores mean the same. Where they are silent, the choice is written down first |
| Truth is missing | Everything must be made |

## Truth to be made

**Folios.** Four, drawn by a fixed seed from the 15 after the protocol is frozen. Nobody picks.

**Structure.** PAGE XML by the Finnish rules, by a person who sees neither the agent's references nor any output. **One table per panel**, so four per folio, with columns 9, 12, 7 and 13, and 27 rows each. The logical table of 41 columns is made by joining panels on the row number. One folio is annotated by a second person.

**Text.** 400 cells drawn by `review.draw` from birth year, birth month, birth day, moved in, moved out and death. Strata by flag, with weights. Two people read each cell apart from each other, without register or readings; a third look settles differences. They write what stands there, `?` for a sign that cannot be read, and mark cells that are empty, cut or hold two entries.

**Time** is measured for each folio and each hundred cells. No estimate is given, since none has been measured.

## Systems

| | Finds cells | Knows the form | Kind |
|---|---|---|---|
| S0 | [ledger-v3](../models/cards/ledger-v3.md), columns 1 to 7 | Yes, made for it | Upper reference, **not a rival** |
| S1 | M6b, and M6b-P4, with R3 | No | **Zero-shot** |
| S2 | M6b-P2 with R3, and with R2 | No, and no references | **Zero-shot** |
| S3 | S2 on each panel, cut at the folds and the join | Folds and join | Source-adapted |
| S4 | Lines of M6b with printed row numbers | Yes | Later; not part of version 1 |

All five networks of M6b are run and reported one by one. Weights, code and settings as on Finnish pages. **No setting is chosen on the ledger.** S1 and S2 are run and stored before S3 is written.

**Readers** on the same cells, annotated and automatic: `fin` and `lion` as published; `fin` adapted to dates if it exists by then. `ardis-m1` only on birth years, on the owner's computer, with a note that every such year lies outside its training years. `ctc` is left out: it was far behind on dates.

## Seven scores, never added up

| | Score | Truth | Measures from |
|---|---|---|---|
| 1 | Geometry | Structure | Column and row F1 ([evaluation](../evaluation.md)) |
| 2 | Cells | Structure | Correct cells ([cell evaluation](../cell-evaluation.md)) |
| 3 | Right row number and column | Structure | *Linked* cells; per panel, and for the 41 columns |
| 4 | Reading | Text | Annotated cells: all digits right, date right, errors per digit |
| 5 | Agreement with the register | **None**: a harmonised value | Local and restricted. Not a score of any system |
| 6 | Readings verified by people | Text | Share of cells that a blind reader confirms |
| 7 | End to end | Structure and text | *Delivered*: right text, row and field, of all sampled cells |

**Comparing with S0** uses columns 1 to 7 only.

**Panels.** A system that gives one table over two panels is scored against the panels as it stands and loses there. As a second number, marked `post-hoc join`, its columns are compared with the 41 in order, whatever the tables. Decided now, because the network may well do this.

**Uncertainty.** Four folios of one volume are **one source**. Each folio is shown; no interval for Swedish registers is given. For text, an interval over cells says how well this sample stands for this ledger, nothing more.

## Rules, set before any run

| Linked cells, best of S1 and S2 fixed by Finnish results (S1 with P4) | Reading |
|---|---|
| Over 50% | A start worth adapting |
| 20 to 50% | Find out which stage fails first |
| Under 20% | Does not carry over without Swedish training pages |

- S3 counts as a gain if linked cells rise by at least 10 points on at least three of four folios.
- `lion` or `fin` counts as better if the difference is at least 5 points and its interval over rows is above 0.
- Every failure is kept and shown.

## What it can support

| Claim | Needs |
|---|---|
| "Works on ledger 07393" | This protocol |
| "Transfers to the same form in other volumes" | At least five other volumes, reserved before anyone looks |
| "Transfers to Swedish registers" | Several forms, places and periods, and at least ten sources |
| "Reads as well as people" | Two readers and their agreement, on unseen volumes |

## Order

1. The owner approves this text, and says who annotates.
2. Freeze: hashes of text, code, weights and drawn folios.
3. Structure is annotated, then text. The register is not opened.
4. S1 and S2, then S0, then S3. Scores 1 to 3.
5. Readers. Scores 4, 6 and 7.
6. The register, if at all. Score 5 stays local.

Everything runs on the owner's computer. Sending the scans to Modal is allowed by their licence but has not been approved.

## Further volumes

[How to get them](../datasets/rotemansarkivet.md#further-volumes). It takes a letter from the owner. Until then the other eleven folios serve as development material for later adaptation, and the four drawn ones are left alone.
