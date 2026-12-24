---
name: dataset-audit
description: Audit a new or changed dataset for htr-tables before it is used - rights, integrity, schema, duplicates, leakage and coverage. Load when a dataset is added, updated or re-split, or when its publication status is questioned.
---

# Dataset audit

Output: an entry in `benchmark/datasets.json` (then `python -m htr_tables.registry write`), a page `docs/datasets/<name>.md`, plus a contract that tests can check on synthetic data. Raw data stays in the ignored `data/`.

## Order

Stop at the first blocking answer.

1. **Rights:** source, version, licence, redistribution, cloud processing. Unknown is written as unknown and treated as not allowed, unless the owner decides otherwise after the uncertainty is written down. Quote the terms that were read, and say which were not.
2. **Integrity:** hashes, counts, corrupt files, missing pairs.
3. **Schema:** formats, coordinate system, units, missing values, annotation consistency.
4. **Duplicates:** exact, near, and the same volume photographed twice. View near-duplicate candidates before calling them duplicates.
5. **Splits:** shared volumes, parishes and forms across splits.
6. **Coverage:** layout and class balance, periods, places, what is missing, how the sample was drawn.
7. **Limits:** what the data cannot support.

## Keep apart

Raw data, processed data, ground truth, weak labels, model predictions, synthetic data, results that may be published, restricted results. Every derived file says which it is.

## Rules

- Do not accept terms, register or request access for the owner.
- Sealed split: counts, names, hashes and overlap only.
- Ground truth never enters a method that is meant to run on unannotated pages. Contract tests check the inputs.
- Thumbnails, crops and overlays of restricted images are restricted.
- Never overwrite raw data. Never commit it. Machine paths go in `data/roots.json`, never in a tracked file.
- A register is a weak reference: say what it records and what was harmonised. It is no transcription.
- Cloud: only by a versioned list with SHA-256 per file, checked before upload and before use. For the Finnish images see `docs/adr/0016-images-in-private-cloud.md`. The sealed split never leaves the computer.
