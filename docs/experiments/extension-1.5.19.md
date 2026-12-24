# Exploratory Extension 1.5.19

**Status:** written on 2026-12-24, before OccCANINE had coded any string here. Hash: [0047](0047-occupations-to-codes.md).

**Questions:** can Swedish occupational titles be turned into HISCO codes by [OccCANINE](https://github.com/christianvedels/OccCANINE) ([Vedel, Dahl and Johansson](https://arxiv.org/abs/2402.13604)), and how fast does that get worse when the titles are read by a machine with errors?

## What may be tested on what

OccCANINE learned from 1.79 million titles of **SwedPop**, and from three other Swedish sources. SwedPop is therefore no test for it, and is not used. The strikes in Sweden 1859 to 1902 ([Enflo, Molinder and Karlsson](https://doi.org/10.34894/81ADQZ), CC0) were kept outside its training by its makers and have codes by people. They report 89.6% agreement at five digits. The titles there are common ones, so many of the strings will have been seen in other sources: this is a new *source*, not new *words*.

No Swedish register with pictures, true text and codes is open to us. So two parts are kept apart:

| Part | Material | Truth |
|---|---|---|
| 1. Codes | Strikes: every title with a code, weighed by how often it occurs | Codes by people |
| 2. Real readings | Occupations in Swedish lines (Riksarkivet's evaluation lines and Finnish court records), found by a list of words from SWENER-1800, read by `fin` | **None.** Compared with the code that the correct text gets |

## Conditions

- **A** correct text.
- **B** text as read by `fin` (part 2 only): the piece of the reading aligned with the title.
- **C** nearest title on a list, if at most a third of the letters differ. Part 1: all titles of the source (favourable), and the same list without the true title (unfavourable). Part 2: the occupations of SWENER-1800.
- **D** simulated errors at 2.5, 5, 10, 20 and 30% of the letters, three draws: letters replaced at **random**, and errors drawn from what `fin` gets wrong in lines, **as read**. Simulated results are named so everywhere.

The first code is compared, with five digits, three and one. Language `se`. The fast decoder is used for all conditions; the slower one, the makers' default, for A and B as a check. Model and code at fixed versions, on this computer.

## Rules

1. **Usable on correct text** if at least 80% of the strikes get the right five digits.
2. **Robust** if at 5% letter errors, as read, less than 5 points are lost.
3. **Lists help** if C beats the same condition without it at 10% letter errors, interval above 0, with the *unfavourable* list as well.
4. Real errors are **like simulated ones** if part 2 keeps as many codes as simulated errors of the same size on the same titles, within the interval.

Intervals: 10,000 draws of titles (part 1) or of volumes and courts (part 2).
