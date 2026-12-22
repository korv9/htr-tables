# ADR 0004: Canonical column representation

- **Status:** Accepted, 2026-12-22
- **Context:** References and predictions come from pages with different sizes, crops and skew.
- **Decision:** Store a boundary in pixels of the original image, as a line that may slant. For comparison, also express positions as a share of the located table width, from 0 to 1. A page may hold several tables.
- **Alternatives considered:** Cell polygons as the base form (hundreds per page, and derived from the lines). Normalised positions only (loses the link to the image).
- **Evidence:** The data has no merged cells, so rows and columns determine the cells. About 18% of training tables lean more than 1°. The size stated in the XML is wrong on six pages, so the image decides.
- **Consequences:** One conversion in each direction, tested in Sprint 1.1.
- **Limitations:** Merged cells and curved lines cannot be expressed. Rows are outside the present scope.
