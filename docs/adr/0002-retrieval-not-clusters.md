# ADR 0002: Retrieval, not fixed clusters

- **Status:** Accepted, 2026-12-22
- **Context:** Pages must be linked to pages with the same form without a form name.
- **Decision:** Search for nearest neighbours in a layout space and allow the answer "none is close". No method depends on cluster membership. Clustering stays as an exploratory tool.
- **Alternatives considered:** k-means, agglomerative clustering or HDBSCAN as form categories. A hand-made catalogue, as in the Finnish project.
- **Evidence:** Exploratory: the nearest page had the same form in 80% of cases, while clusters changed with the seed, and HDBSCAN either left 47% to 71% of pages unassigned or merged nearly everything ([prior findings](../research/prior-findings.md)).
- **Consequences:** Needs a reference index and a distance threshold. New forms can be added without re-clustering.
- **Limitations:** The feature space was chosen after seeing results on the same data.
