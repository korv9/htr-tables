# Exploratory Extension 1.5.18

**Status:** written on 2026-12-24, before any reader had read one of these cells. The annotated texts had been looked at, to define kinds of words. Hash: [0046](0046-names-occupations-places.md).

**Questions:** how well do published readers read names, titles, occupations and places in tables? Is a reader made for table cells better than general ones? Does a list of known words mend readings, or spoil them?

Earlier work reports lexicons as a doubtful help for historical censuses ([Petitpierre 2023](https://doi.org/10.1007/s10032-023-00428-9)); the makers of [tablecell-htr](https://huggingface.co/Kansallisarkisto/tablecell-htr) warn that it "may generalize poorly to other datasets". Both are put to the test here.

## Cells

Annotated cells of one line, with a letter and without `?`:

| Part | Cells | Groups | Use |
|---|---|---|---|
| Finnish development pages | 695 | 38 volumes | **Judges the readers.** Intervals over source groups |
| Pielavesi, ruled part, by column | names, parishes, villages, marital status, occupations | one parish, three volumes, 1875 to 1887 | Described by variable, no intervals over groups |

Mostly Finnish, with Swedish titles, names and places in some volumes. Nothing here is a Swedish register: that needs the cells of ledger 07393, which wait for a person to transcribe them.

**Words:** in cells of two or more words, a first word on the list `TITLES` in `text_study.py` is a title; other words with a capital are names or places. A word is right if it stands at its place in the aligned reading, without regard to case and to `. , : - "` around it.

## Readers

`fin`, `lion`, `ctc` with the cuts frozen in [1.5.7](extension-1.5.7.md); `tab` with the cut of `fin`. No reader is tuned, trained or given a language. Read once, in the private cloud. Pielavesi pages are of the same release and under the same terms as the training pages; they get a list of their own.

## Measures and rules

1. Main: letter error rate without regard to case and outer marks, development pages. The best general reader is the one with the lowest.
2. **A reader for cells is better** if `tab` beats the best general reader and the interval of the difference lies below 0; **worse** if above.
3. Beside it: whole cells right, words right by kind, by variable, with and without å, ä, ö.

## Lists of words

For cells of the best reader, development and Pielavesi. The list holds the words of the same kind from all *other* volumes, with their counts; for development cells also those of Pielavesi.

- `nearest`: every reading becomes the nearest entry by edits, ties to the more common.
- `careful`: only if the distance is at most a third of the length and the confidence is below a limit; the limit is chosen on the other volumes.
- **A list helps** if whole cells right rise, interval above 0, for development cells. Else it is reported as no help or harm. Cells whose true text is not on the list are counted apart, since that is where a list can only do harm.

Intervals: 10,000 draws of source groups.
