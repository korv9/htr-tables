# ADR 0016: Finnish images may be processed in a private cloud

- **Status:** Accepted, 2026-12-23, by the owner. Changes the cloud rule of [0007](0007-public-and-restricted-data.md) and [0014](0014-optional-modal.md); their other rules stand.
- **Context:** Neural methods need a GPU and the images. The terms allow training and forbid redistribution. They do not mention cloud services. The owner approved private processing, provided that no term forbids it and that uncertainties are written down first.
- **Decision:** Training and development images, and what is computed from them, may be in the private Modal volumes. Images travel by a list with the SHA-256 of every file. The list stays local, since hashes and names are not published; its own hash is tracked in `benchmark/cloud/finnish-images.json`, and a list that differs is refused. Jobs that read them run on machines in the European Economic Area, and the machine itself checks where it is. The data volume is read-only for jobs. The test set, SwedPop and ARDIS are refused by name.
- **Alternatives considered:** Ask the association first (safest; may still be done). A bucket in Europe mounted into Modal (keeps files at rest in Europe; needs another paid account). Synthetic pages only (no rights question; does not show how a method does on real ones).
- **Evidence:** [Terms and uncertainties](../datasets/finnish-migration.md#cloud-processing); a pilot of 20 images in the [sprint record](../sprints/tables/1.5.1-line-fusion.md#cloud-policy).
- **Consequences:** GPU training on real pages is possible once a method is approved. Pinning costs 15% more. Files at rest are in the United States.
- **Limitations:** The reading of the terms is ours. The association has not confirmed it.
