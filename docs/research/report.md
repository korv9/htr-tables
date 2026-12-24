# From Scan to Structured Record: Research Report

State on 2026-12-24, after Sprints 1.5.17 to 1.5.21. Everything here is exploratory: measured on training and evaluation cells by rules frozen beforehand, not confirmed on the sealed test pages. Each number links to its experiment.

## In short

1. **Tables:** a small network finds every column on 62% of printed and 40% of hand-drawn Finnish pages from unseen volumes. Rows are the weak part.
2. **Text:** the best published reader gets 78% of Swedish and 58% to 61% of Finnish dates right as it is. **Allowed to write nothing but dates, it gets 86% and 64 to 66%, without training.**
3. **Training** on 3,927 Finnish dates helps Finnish dates and ruins Swedish ones. **Mixing a quarter of the trained weights with the published ones keeps most of the gain and forgets nearly nothing:** 78% and 86%.
4. **Annotation:** a few hundred cells chosen at random give most of the gain that was found. No clever choice did better.
5. **Review:** where two readers disagree, look first. No answer is shown to be safe unseen.
6. **Words:** the same reader gets 11% of the letters wrong in names, places and occupations. A list of known words mends closed columns by 12 to 24 points and does nothing for names. **HISCO codes bear one wrong letter in ten.**
7. **Swedish ledger:** dates of birth of 15 folios go from scan to traceable records inside HTRflow. **Nothing in them is verified by people,** and the networks trained on Finnish pages do not find the cells of this form well enough by themselves.

## Where the gains came from

Whole dates right, in points, each step against the one before. Finnish: cells of new source groups. Swedish: DARE, 744 cells.

| Step | Costs | Finnish | Swedish | |
|---|---|---:|---:|---|
| Published reader | – | 58.4% | 78.0% | [0035](../experiments/0035-dates-across-datasets.md), [0039](../experiments/0039-learning-from-finnish-dates.md) |
| Cutting and cleaning the picture | Work, no gain | about 0 | about 0 | [0032](../experiments/0032-cutting-cells.md), [0037](../experiments/0037-dates-written-by-the-calendar.md) |
| **Knowledge of the form:** only dates may be written | A list of possible texts | **+7.5** | **+8.1** | [0037](../experiments/0037-dates-written-by-the-calendar.md) |
| Training, decoder only, half-way weights | 3,927 annotated cells, ten minutes on a graphics card | **+6.2** | +1.7 | [0040](../experiments/0040-what-the-reader-forgets.md) |
| Or: training of all weights, a quarter of them | The same cells, 21 minutes | **+12.4** | +0.4 | [0045](../experiments/0045-weights-on-the-way.md) |
| Best together | | 78.4% | 86.4 to 87.8% | |

**On 31 Swedish volumes that nobody had read** (1,775 cells, once): guide +8.8 [7.4, 10.3], half-way weights +0.3 [−0.5, 1.1], a quarter of all weights +1.5 [0.3, 2.6]. So the guide holds, and the +1.7 of the half-way weights does not. The Finnish gains could not be tested on unread cells.

**Data quality** sets a ceiling: one Swedish cell in ten cannot give its label, since it is cut aside, blank or labelled otherwise ([0036](../experiments/0036-quality-of-date-cells.md)). Without such cells the published reader stands at 82% instead of 78%. Part of what looks like error of recognition is error of data.

## Questions of the programme

| | Question | Answer |
|---|---|---|
| 1 | Do published readers carry over between collections? | Their order does, their level does not: `fin`, `lion`, `ctc` in both countries ([0035](../experiments/0035-dates-across-datasets.md)) |
| 2 | How much error comes from picture, cutting, order and labels? | About a third of the errors of `fin` on DARE. Reading order is no cause ([0036](../experiments/0036-quality-of-date-cells.md)) |
| 3 | Can the layout help without training? | Yes, the largest and cheapest gain of all ([0037](../experiments/0037-dates-written-by-the-calendar.md)) |
| 4 | Does Finnish training help Swedish dates? | No as trained, −12.4 points. Mixed in, hardly: the +1.7 seen first shrank to +0.3 on new volumes ([0045](../experiments/0045-weights-on-the-way.md), [0039](../experiments/0039-learning-from-finnish-dates.md), [0040](../experiments/0040-what-the-reader-forgets.md)) |
| 5 | How much is forgotten? | Letter errors in running text rise from 6.3 to 13.5%; half-way to 6.8%, and to 24% with all weights trained, 6.4% with a quarter of them ([0040](../experiments/0040-what-the-reader-forgets.md)) |
| 6 | Can formats and odd cells be found without labels? | Odd cells yes, stable formats no ([0038](../experiments/0038-groups-of-alike-cells.md)) |
| 7 | Which cells should be annotated? | Random ones ([0042](../experiments/0042-which-cells-to-annotate.md)) |
| 8 | Which answers should be checked? | Those where two readers differ: 55% of the wrong Swedish dates in 10% of the cells ([0043](../experiments/0043-which-dates-to-check.md)) |
| 9 | Does the chain work on Rotemansarkivet? | It runs, with rules made for the form. Its accuracy is unknown ([0041](../experiments/0041-the-chain-on-a-swedish-ledger.md)) |
| 10 | Does it fit HTRflow without changing it? | Yes, as two added steps. Only its JSON keeps rows and columns ([cells in HTRflow](../htrflow-cells.md)) |

## Names, occupations and search

| | Question | Answer |
|---|---|---|
| 11 | Special reader or general one? | General. `fin` 11.1% of the letters wrong, `lion` 13.9%, the reader for table cells 14.4% ([0046](../experiments/0046-names-occupations-places.md)). Adapted to the very task it wins, and loses elsewhere |
| 12 | How well are Swedish names read? | Accuracy unknown. In the ledger 80 of 101 words agree with one reading by eye, nearly all rows struck through ([0048](../experiments/0048-names-in-the-ward-ledger.md)) |
| 13 | Occupations? | Finnish: 63% of the cells, 87% with a list. Ledger: 14 of 27 words |
| 14 | Can they be coded? | Nearly: 79.7% of Swedish strikes at five digits, 91.8% at one, on correct text ([0047](../experiments/0047-occupations-to-codes.md)) |
| 15 | What do reading errors do to that? | Little up to one letter in ten, −3 points; −16 at one in five. The clean wrong word is worse than the garbled one |
| 16 | Is word spotting of use? | Its task yes, its pictures no. Searching misread text finds the word 95 times in 100, and 17 readings by a person settle 112 of 113 cells of occupations ([0049](../experiments/0049-finding-the-same-word.md)) |

Earlier research beside ours: [six works](earlier-text-research.md), [methods compared](methods-compared.md).

## What did not work

- Retrieved forms on hand-drawn tables, learned judgement of single lines, a second look in bands, a network for rows (Sprints 1.3 to 1.5.6, [hypotheses](hypotheses.md)).
- Fields read one by one, removal of printed lines, tighter cuts, a vote of three readers.
- Clusters of cells, for review and for choosing what to annotate.
- Distance and picture measures as extra alarms beside confidence and a second reader.
- Training the whole network, by itself: 80% of Finnish dates, but 58% of Swedish ones with the guide and 15% without ([0039](../experiments/0039-learning-from-finnish-dates.md#addendum-2026-12-24-the-arm-whole-trained-again)).
- A published reader made for table cells: worse than a general one on other books ([0046](../experiments/0046-names-occupations-places.md)).
- **Half-way weights for Swedish dates:** a gain on used volumes that did not hold on new ones ([0045](../experiments/0045-weights-on-the-way.md)).
- Word lists for names, and in front of the occupation coder when the right word is missing.
- Search by likeness of pictures: always behind search in the text ([0049](../experiments/0049-finding-the-same-word.md)).

## Bottlenecks now

1. **No Swedish page has a truth made by people.** Without it no Swedish accuracy of the chain can be stated.
2. **Rows and columns.** Of Finnish dates, 52% arrive right with the right person and column, against 64% on annotated cells, before the later gains in reading ([0033](../experiments/0033-reading-dates.md)). A new form needs its own rules or some annotated pages.
3. **Small, stacked digits** in the Finnish books, and scans of 100 dots per inch in the ledger.
4. **Names in the ledger** rest on 36 rows and one reader of the truth, who is no expert ([0048](../experiments/0048-names-in-the-ward-ledger.md)). A page for blind reading is ready.

## Ready for use?

No. It is a research prototype. What could be used at once in other projects are ideas and small parts: the guide for columns with a known format, a small share of the new weights after fine-tuning, disagreement as an alarm, and the two steps for HTRflow. Before use on a register, 300 to 500 cells of it must be read blind by two people, and limits for review must be set and checked there.

## What archives may find useful

Our suggestions from public material. **Nobody at an archive has been asked whether they need them.**

- **Transcribed cells of Swedish tables.** Public Swedish training sets hold lines of running text. A few hundred cells per form, drawn at random, seem to be enough for a first gain on dates; whether that holds for names is unknown.
- **More forms, a few pages each,** before many pages of one.
- **Scans with more pixels** of narrow columns: a digit of the ledger is 10 to 15 pixels high.
- **A few pages annotated twice, apart from each other,** to know what people themselves agree on.
- **HTRflow:** rows and columns in its PAGE export, the name of the reader in its JSON, a way to add a step from a settings file, and a constraint on what a reader may write in a column.
- **Annotation and review tools:** a cell as an item with its row and column; a blind mode that hides every suggestion and register value.

Details: [data gaps](data-gaps.md), [integration](../integration.md).

## Costs

Metered cloud use of the whole project on 2026-12-24: $11.62, of which $1.66 after the last approval of $16. Sprints 1.5.17 to 1.5.21 cost at most $2.11 by the upper estimate, and $0.74 of that went to runs that ended without a result for lack of memory. The metering covers the owner's whole account, and it is late. Bookings are higher. Names in the ledger, codes of occupations and running text were computed on a laptop.

## What remains before the seal is broken

[Protocol v2](../experiments/protocol-v2.md) is approved for one opening, which waits for the owner to write the approval file. In the [rehearsal](../experiments/0044-rehearsal-of-the-final-test.md) on 188 development pages the final method got 57% whole pages, M3 32%. The command exists and refuses to run without a written approval.
