# ADR 0007: Public and restricted data

- **Status:** Accepted, 2026-12-22. Its rule on images in a cloud is changed by [0016](0016-images-in-private-cloud.md)
- **Context:** The images may train models but may not be redistributed.
- **Decision:** Images and everything that shows or encodes them stay in ignored folders: crops, thumbnails, overlays, features and hashes. Tracked files hold code, documentation, synthetic test data and aggregates. `scripts/check_public.py` guards this, and each figure is listed with its source.
- **Alternatives considered:** Rely on `.gitignore` alone (a forced add or a figure gets through). Keep data outside the project folder (safer, but makes paths harder to handle).
- **Evidence:** Terms on the dataset's Zenodo page and in the annotation README.
- **Consequences:** Demonstrations need a page that may be shown, from another source or synthetic.
- **Limitations:** The check cannot see what a figure shows. Whether features may be published was not asked, so they are treated as restricted.
