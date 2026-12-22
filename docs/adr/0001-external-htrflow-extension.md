# ADR 0001: External HTRflow extension, not upstream changes

- **Status:** Accepted, 2026-12-22
- **Context:** HTRflow has no table step, but its Python API accepts custom steps. The owner may not change upstream repositories.
- **Decision:** Keep `htr-tables` a separate package. One optional module will register a step with HTRflow. The core works without HTRflow.
- **Alternatives considered:** Fork or patch HTRflow (not allowed, and costly to follow). A stand-alone tool without integration (less useful to its users).
- **Evidence:** Custom steps were checked at HTRflow `ad686f5`: the `STEPS` lookup accepts a registered class, and the JSON export keeps rows and columns.
- **Consequences:** HTRflow is an external dependency and is never copied. `STEPS` is not a promised interface, so pin the version and test registration.
- **Limitations:** HTRflow is EUPL-1.2 and this code is Apache-2.0. Installing them side by side is the plan; distributing a combined product needs a licence review first. Nothing here is legal advice.
