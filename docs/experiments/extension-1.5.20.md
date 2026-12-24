# Exploratory Extension 1.5.20

**Status:** written on 2026-12-24, before any reader had read a name in ledger 07393. Hash: [0048](0048-names-in-the-ward-ledger.md).

**Question:** how well do published readers read the first column of the ward ledger (names, relation, occupation), with no training on it?

**Material.** 405 strips from 15 folios, cut by the lines found by the ledger reader. 60 of them drawn by hash were read by eye first (`ledger-names-by-eye-v1.json`): one reader, the assistant, not an expert. Words that were not sure are marked `?`. All of it is one volume with a few hands, so it says nothing about other ledgers. Almost all entries are struck through.

**Readers.** `fin`, `lion` and `tab` as published, same crops, no settings chosen here. This computer only; the scans do not go to the cloud.

**Measures.** On strips read whole by eye: letter error rate without case and punctuation, whole strips right, words right by field, persons with every field right after the splitting rule in `ledger_text.person`; clean and struck through apart; text invented on blank strips. Strips with a `?` are left out, which favours the readers.

**Rules.** The reader with the lowest letter error rate reads the whole column for the records. A field is called *usable as a suggestion* if at least 80% of its words are right, and *needs reading by a person* otherwise. None is called verified.
