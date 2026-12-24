# SwedPop: Rotemannen

A register made from the ward ledgers of Stockholm. Role, rights and version: [registry](registry.md#swedpop-rotemannen).

**Restricted.** The terms, reviewed by the owner on 2026-12-22, forbid passing on any part, commercial use, and use beyond the purpose stated in the order. This page has no values, counts or identifiers. Examples are invented.

## Files

Eight tables with `;` between fields, UTF-8 with a mark at the start. Read them as text: ids begin with zeros.

| Table | Holds | Used here |
|---|---|---|
| `person` | One row per person: sex, birth and death with date, kind and precision, places | Yes |
| `rotemanid` | One row per person and line of a ledger, with `ROTEMAN_ID` and an assigned date | Yes |
| `observation` | Periods of residence, with ledger, property, ward and parish | No |
| `occupation`, `civilstatus`, `income`, `deathcause` | Facts with dates, coded | No |
| `metadata` | Meaning of columns and codes | No |

DuckDB reads them where they lie. `roteman.connect` opens the two that are needed, with 2 GB of memory at most.

## Structure, checked on 2026-12-24 by yes or no

- Every `ROTEMAN_ID` is unique and fits the layout below. Every person in `rotemanid` is in `person`.
- Page 0, letters as page suffix, and rows 0, 28 and 81 occur. The form has rows 1 to 27.
- For ledger 07393, pages and rows fit the 15 folios and 27 printed rows. A row can have several records.
- A person can be in several ledgers.

## ROTEMAN_ID

```
12345 067 0 08 1      invented
ledger page suffix row sub-row
```

| Part | How sure |
|---|---|
| Ledger | Confirmed: equals the stamp on the cover of 07393, and the end of `OBSERVATION.LEDGER` |
| Page | Confirmed for one ledger: folio number |
| Row | Confirmed for one ledger: the printed row |
| Sub-row | Confirmed on one row with two persons |
| Suffix | **Inferred:** a letter may be an inserted page. Not seen on a picture |
| The layout as a whole | **Inferred.** SwedPop says only that the id is built from ledger, page and row |

## What the values are

- **One birth date per person,** the same in every ledger, whatever a clerk wrote there.
- `BIRTH_ESTIMATION` says whether a date is exact. Estimated dates have a month and day that nobody wrote, so only the year may be compared.
- A few dates are impossible, such as 29 February in an ordinary year.
- Dates of records are often assigned or interpolated.
- **Not every line has a record.** A line without a birth date or a struck line can lack one.
- Labels in the data and in the metadata differ in spelling in places.

## Open

| Question | Why it matters |
|---|---|
| Release: the landing page gives Rotemannen 2.0 of 2025-11-20, the files 2.0 of 2026-01-15 | Which version to cite. We cite the DOI of version 4 and state both |
| May totals computed from the records be published? | RQ5 cannot be reported before this is answered |
| Meaning of the page suffix, of page 0 and of rows 0, 28 and 81 | Such records are left unlinked |

How records meet cells: [register linkage](../register-linkage.md).
