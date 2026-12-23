# Failure taxonomy

Common names for errors, so that models can be compared. Share of pages with M6b as reported, all five folds, unless said.

| Error | Definition | Printed / hand-drawn | Seen in | What has been tried |
|---|---|---|---|---|
| **Tables merged** | Fewer tables than annotated | 5.8% / 12.6% | All methods | P2 to P4: 1.6% / 2.3% |
| **Tables split** | More tables than annotated | 2.2% / 2.8% | All methods | No real change so far |
| **Doubled line** | Right number of tables, one line too many beside a true one | At least 44 / 13 pages | M0+, M6b | Price of a sliver at the fold (P2) |
| **Narrow column at the fold** | One table across the opening; the fold is a column in the answer or the annotation, not in both | At least 29 / 4 pages | M6b | Cannot be solved without a rule for annotators |
| **Side missing or misplaced** | First or last line of a table | About half of the missing lines | All | True sides would give +5 / +12 points of whole pages (`oracle`) |
| **Line 2 to 4% off** | Right line, wrong place | 152 / 144 lines | M6b | Bands: no gain. About half lie nearer the ruling than the annotation does |
| **Faint line missing** | Nothing in the map | 57 / 83 lines | M6b, mostly hand-drawn | Nothing yet |
| **Line read, not chosen** | In the list, left out by the path | 41 / 128 lines | M6b | In part by better division |
| **Wrong reference** | Copied columns of another form | – | M1, M2 | Router (M3); M6b does not copy |
| **Header, margin or paper edge as line** | Line outside the table | 54% of printed pages with M0+ | M0, M0+ | M6b seldom does this |

Sources: [0002](../experiments/0002-m0-plus.md), [0020](../experiments/0020-where-errors-arise.md), [0022](../experiments/0022-division-errors.md).

## Rules for counting

- Count pages for errors of division and lines for errors of place. Say which.
- A page may have several errors. Do not add up the rows.
- "Every line right but wrongly divided" is not a useful class. It mixed doubled lines with wrong divisions, and led to a wrong conclusion in 0020.
- An error against the annotation is not always an error against the page.
