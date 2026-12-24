# Objectives and Research Questions

Scope decided in [ADR 0024](../adr/0024-swedish-register-as-application.md), 2026-12-24.

## Objective

> Investigate how historical Nordic population registers can be automatically reconstructed, transcribed and converted into structured, traceable information using computer vision, handwritten text recognition and historical register linkage. Rotemansarkivet is the primary Swedish application.

The first question of the project, whether retrieved reference pages improve columns, was asked and answered before this. It keeps its [protocol](../experiments/protocol-v1.md), its success rules and its [results](hypotheses.md). **Nothing measured earlier is judged by new rules.**

## Questions

*Measured* means that an experiment in this repository answers part of it. Everything else is a question or a hypothesis.

| | Question | Measured so far | Not known |
|---|---|---|---|
| RQ1 | How accurately can table structure be reconstructed across different layouts? | Finnish pages from unseen volumes: whole pages right 62% printed and 40% hand-drawn ([0021](../experiments/0021-table-division.md)); 45% and 37% of cells with the right person and variable ([0026](../experiments/0026-automatic-rows.md)) | Any other collection. The sealed test set |
| RQ2 | How do automatic tables and cells affect the reading of handwriting? | Dates: 64% right on annotated cells, 52% delivered by the automatic chain ([0033](../experiments/0033-reading-dates.md)) Words of 38 volumes: 11.1% of the letters wrong ([0046](../experiments/0046-names-occupations-places.md)) | Names and places delivered by the automatic chain |
| RQ3 | Does adapting a reader to dates help? | Yes where it learned: +5.5 points on Finnish dates, −12.4 on Swedish ([0039](../experiments/0039-learning-from-finnish-dates.md)). A quarter of the trained weights: +12.4 Finnish, +1.5 on new Swedish volumes ([0045](../experiments/0045-weights-on-the-way.md)). Knowledge of the format helps as much without training ([0037](../experiments/0037-dates-written-by-the-calendar.md)). Small networks from the earlier project: 0% of decades they had not seen ([previous research](previous-research.md)) | Other fields; more seeds; the unread volumes of DARE |
| RQ4 | How well does a system built on Finnish records work on Swedish registers? | Single date cells in DARE ([0035](../experiments/0035-dates-across-datasets.md)). On Rotemansarkivet only agreement with rules made for the form, 22 to 26% of the cells ([0041](../experiments/0041-the-chain-on-a-swedish-ledger.md)) | Any accuracy there ([protocol](../experiments/swedish-validation-protocol-v1.md)) |
| RQ5 | Can a structured register serve as weak supervision or as a check? | Records can be placed on rows of one ledger. No agreement is published | How often a register and the page differ, and who is right |
| RQ6 | Can sampling, uncertainty and visual clusters reduce annotation? | With real training and simulated annotation: no way of choosing beats chance, and 203 cells give two thirds of the gain ([0042](../experiments/0042-which-cells-to-annotate.md)) | Any saving of time. None may be claimed |
| RQ7 | How can this fit into HTRflow and similar systems? | As two steps added from outside: 15 ledger folios from scan to records ([cells in HTRflow](../htrflow-cells.md#a-whole-ledger)) | Batch runs, review tools ([integration](../integration.md)) |
| RQ9 | What do errors of reading do to what is counted afterwards? | HISCO codes bear one wrong letter in ten ([0047](../experiments/0047-occupations-to-codes.md)); search finds a misread word again 95 times in 100 ([0049](../experiments/0049-finding-the-same-word.md)) | Names, linkage of persons |
| RQ8 | How accurately does a value end up with the right person and the right field? | Finnish cells: *linked* in RQ1, *delivered* in RQ2 | Fields by name; Swedish pages |

## Which dataset answers what

The [registry](../datasets/registry.md) says what each dataset is for. RQ1 to RQ3 and RQ6 are answered on Finnish records. RQ4 and RQ8 need Swedish pages with truth made by people, which do not exist yet. RQ5 needs register data that stay on one computer, so its results may turn out not to be publishable.

## Hypotheses for the Swedish part

Written before any Swedish page was run through M6b. Rules are in the [protocol](../experiments/swedish-validation-protocol-v1.md).

| | Hypothesis | Why |
|---|---|---|
| S-H1 | M6b finds most column lines of the ledger but gives few whole pages | Rulings look alike; 41 columns are twice the most it saw in one table |
| S-H2 | Division into tables fails unless told about the folds | The form crosses two folds and a join; the network learned one fold |
| S-H3 | P2 is no worse than P4 here | P4 asks Finnish references how many tables there are |
| S-H4 | `lion` reads this ledger better than `fin` | Trained on Swedish hands. *Added 2026-12-24:* on DARE it was the other way round, and in the names of this ledger too, against one reading by eye ([0048](../experiments/0048-names-in-the-ward-ledger.md)) |
| S-H5 | Adapting to Finnish dates helps the columns for moves and death, not those for birth | Moves are written `80 16/10`; births have year, month as a word and day in three cells |
