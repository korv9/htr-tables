# ADR 0006: Unseen reference volumes by exclusion

- **Status:** Accepted, 2026-12-22
- **Context:** 118 of 192 test pages share a book, or a second scan of one, with training. Only 74 do not.
- **Decision:** Remove the query's whole parish from the index before every search. Describe the result as "unseen reference volumes". Keep the official test split, and report the 74 pages separately. In development, use folds by parish for all fitting.
- **Alternatives considered:** Use only the 74 pages (too few). Make a new split (breaks comparison with the paper). Ignore the overlap (leaks).
- **Evidence:** Counts from file names and the public catalogue, checked twice on 2026-12-22 ([dataset audit](../datasets/finnish-migration.md)).
- **Consequences:** The evaluation code does the exclusion, so methods never learn a page's source.
- **Limitations:** Exclusion does not undo tuning on the same volumes. Test results are not evidence for unseen templates, writers or collections.
