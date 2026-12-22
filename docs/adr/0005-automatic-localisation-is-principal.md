# ADR 0005: Automatic localisation is the principal setting

- **Status:** Accepted, 2026-12-22
- **Context:** Published template methods often assume a known table box or form. That hides the hardest step.
- **Decision:** The principal evaluation starts from the raw image. Runs with true boxes or true forms are oracles, with their own label and tables. All methods share one localisation component.
- **Alternatives considered:** Report results on true boxes as the main result. Let each method bring its own localisation.
- **Evidence:** Exploratory: on printed pages, copying the nearest reference scored 0.84 with an automatic box and 0.96 with true outer edges.
- **Consequences:** Localisation errors count against every method. Sprint 1.2 must work on localisation before retrieval is judged.
- **Limitations:** Weak shared localisation can hide differences between methods. The oracle runs exist to show this.
