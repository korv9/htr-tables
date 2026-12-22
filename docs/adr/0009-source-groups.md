# ADR 0009: Source groups are connected components

- **Status:** Accepted, 2026-12-22
- **Context:** Pages of one volume, of two scans of it, or of one parish are alike. If they are on both sides of an evaluation, results look better than they are.
- **Decision:** Join volumes that share a parish, are listed as photographed twice, or come from parishes of one place. Use these groups for folds, for reference exclusion and for resampling.
- **Alternatives considered:** Group by volume (second scans leak). Group by parish only (enough for the known pairs, but not where towns have several parishes). Group by form (would test unseen templates only, and needs form identity).
- **Evidence:** None of 731 catalogued pairs crosses a parish border. Joining six places turns 347 training parishes into 340 groups ([dataset audit](../datasets/finnish-migration.md)).
- **Consequences:** Folds are even in size and material. In 92 of 835 cases the query's form is absent from the references, which gives a natural test of unseen templates.
- **Limitations:** The six places were chosen from names. Clerks who moved between parishes are unknown. One group holds 52 of 1,252 pages.
