# Experiment 0027: what does one error cost downstream?

**Label:** `simulated` for the first table, `oracle` for the second. Training pages. Rules: [extension 1.5.5](extension-1.5.5.md). Run 2026-12-23, [Sprint 1.5.5](../sprints/tables/1.5.5-cell-extraction.md). Module: `cell_study harm`. Numbers: `benchmark/results-1.5.5.json`.

## Short answer

**Errors that shift numbers do the harm, not errors of place.** Missing one outer side of a table costs 68% / 58% of the page's cells, one missing column line 41% / 35%, and one column line slightly off 8% / 7%. Row errors cost 3 to 7%, as long as nobody relies on the row number.

Most of the loss is **silent**: the crop is fine, the reader reads it right, and the value ends up under another variable.

![Errors](../figures/cells_errors.png)

## One error at a time

One error was put at a random place in the annotated grid of 834 printed and 385 hand-drawn pages with a table of at least four columns and five rows. Everything else stayed true. Share of the page's linked cells lost, printed / hand-drawn.

| Error | Lost | Filed under the wrong variable | Under the wrong person | Pages losing half or more |
|---|---|---|---|---|
| Outer side missed (first or last column gone) | **67.7% / 58.1%** | 61.3% / 50.2% | 0 | 62.6% / 54.8% |
| Two tables read as one | 56.9% / 69.5% | 41.6% / 43.3% | 32.0% / 29.6% | 33.4% / 55.6% |
| One table read as two | 49.6% / 46.6% | 49.7% / 46.7% | 0 | 49.8% / 44.2% |
| Column line missing | 40.7% / 35.3% | 32.0% / 24.7% | 0 | 26.3% / 17.7% |
| Column line too many | 39.9% / 38.3% | 34.6% / 32.0% | 0 | 24.5% / 20.8% |
| Column line 2% off | 7.6% / 7.1% | 0.0% / 0.0% | 0 | 0 / 0 |
| Row line missing | 6.8% / 6.2% | 0 | 0.1% / 0.1% | 0 / 0 |
| Row line too many | 3.5% / 3.2% | 0 | 0 | 0 / 0 |
| First row missed | 3.4% / 3.1% | 0 | 0 | 0 / 0 |

A cell can be both under the wrong variable and the wrong person, so columns do not add up. Tables read as one was tried on the 619 and 347 pages where it is possible.

**One missing column line spoils 149 cells** on an average printed page and 117 on a hand-drawn one. Only 40 of them have lost their place on the page; the others are whole crops with the wrong heading.

**Row numbers are as fragile as column numbers.** By exact number, a missed first row costs 67.8% / 57.6%. It is harmless only because persons are kept together. Joining to another source by row number would break in the same way.

Two invented examples:

![Wrong place](../figures/cells_wrong_place_invented.png)

## The same in M6b-P4

Pages by what is wrong with their columns, with annotated rows (`oracle`):

| | Pages | Linked | Wrong variable |
|---|---|---|---|
| Nothing | 688 | 95.4% | 0.0% |
| One column line 2% off or more | 106 | 81.8% | 8.6% |
| One line missing | 87 | 64.9% | 23.4% |
| One line too many | 100 | 61.8% | 32.8% |
| Wrong number of tables | 52 | 37.8% | 45.5% |

The other 210 pages have more than one error. Observed and simulated losses are of the same size, so the simulation is not far from reality.

## What follows

- **Matching columns to a known form could repair more than a sharper line.** If a page's columns are known to be 14 and 13 were found, numbers after the gap can be put right, or the page flagged. References already say how many tables there are; they could say how many columns. `Hypothesis`, not tried.
- For persons: keep two tables apart. It is the only error here that mixes persons.
- When a page is reviewed, the first question should be "is the number of columns right?", not "is every line in place?".

## Limits

- One error at a time, at an even chance over lines. Real errors come together and prefer some places.
- The order of variables is taken from column numbers. A user who recognises columns by their headings would lose less.
- Nothing here counts characters. How many wrong persons or dates end up in a database is not known.

## Record

Random places by a fixed seed per page. Hashes: [0025](0025-cells-with-annotated-rows.md#record). Four minutes on the owner's computer.
