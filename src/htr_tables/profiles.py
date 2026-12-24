"""What is known beforehand about a source: layout, fields, dates and limits. Data, not code.

A profile is knowledge about one collection. The general methods M0 to M6 and R0 to R4 may not
import this module: a run that uses a profile to find lines is *source-adapted*, never zero-shot.
Naming the columns of a grid that was found without a profile is allowed, and says so.
"""

from dataclasses import dataclass
from typing import Literal

Kind = Literal["text", "number", "mark", "year", "month", "day", "day/month year", "year day/month"]


@dataclass(frozen=True)
class Field:
    name: str
    heading: str  # as printed, in the spelling of the source
    kind: Kind = "text"


@dataclass(frozen=True)
class SourceProfile:
    name: str
    dataset: str  # key in benchmark/datasets.json
    material: str
    period: tuple[int, int]  # years of the entries, for years written with two digits
    fields: tuple[Field, ...]  # by column from the left; empty when the layout varies
    rows: int | None  # printed rows per page, when fixed
    row_numbers: str
    panels: tuple[tuple[int, int], ...]  # columns, from 1, between folds and joins
    image: str
    coordinates: str
    limits: tuple[str, ...]

    def field(self, column: int) -> Field | None:
        """Column from 1."""
        return self.fields[column - 1] if 1 <= column <= len(self.fields) else None


MIGRATION = SourceProfile(
    name="finnish-migration",
    dataset="finnish-migration",
    material="Moving-in and moving-out records of Finnish parishes; printed forms and hand-drawn",
    period=(1739, 1975),  # by the names of the volumes; `replace` it with those of the volume read
    fields=(),  # dozens of layouts, and no annotation says what a column means
    rows=None,
    row_numbers="Sometimes written, not relied on",
    panels=(),
    image="JPEG, 1,900 to 8,000 pixels wide, one opening per picture",
    coordinates="Pixels of the image; the sizes in the XML are wrong on six pages",
    limits=(
        "The meaning of a column is not annotated",
        "Transcribed training cells are dates only",
        "Day above month is transcribed as day/month",
    ),
)

_BOTH = ("man", "woman")
WARD_LEDGER = SourceProfile(
    name="stockholm-ward-ledger",
    dataset="rotemansarkivet",
    material="Mantalsbok för Stockholms stad, ledger 07393, one property, 1878 to 1884",
    period=(1878, 1884),
    fields=(
        Field("name_and_occupation", "Personernas namn, yrke eller näringsfång"),
        Field("nationality", "Nationalitet (utlänning)"),
        Field("nobility", "Adelsstånd"),
        Field("birth_year", "Födelseår", "year"),
        Field("birth_month", "Födelsemånad", "month"),
        Field("birth_day", "Födelsedag", "day"),
        Field("birth_book_folio", "Fol. i födelseboken", "number"),
        Field("birth_parish", "Födelseort: Församling"),
        Field("birth_county", "Födelseort: Län eller stad"),
        *(Field(f"unmarried_{w}", "Ogift", "mark") for w in _BOTH),
        *(Field(f"married_{w}", "Gift", "mark") for w in _BOTH),
        Field("widower", "Enkling", "mark"),
        Field("widow", "Enka", "mark"),
        *(Field(f"divorced_{w}", "Frånskild", "mark") for w in _BOTH),
        Field("reputation", "Fräjd"),
        Field("smallpox_natural", "Koppor: Naturliga", "mark"),
        Field("smallpox_vaccination", "Koppor: Vaccination", "mark"),
        Field("schooling", "Undervisning"),
        Field("church_parish_territorial", "Kyrkoskrifningsort: territoriel"),
        Field("church_parish_other", "Kyrkoskrifningsort: annan"),
        Field("church_parish_outside", "Kyrkoskrifningsort: utom Stockholm"),
        Field("tax_registered_in", "Mantalsskrifven i"),
        Field("poor_relief_folio", "Fattigunderstöd: Fol. i fattigboken", "number"),
        *(Field(f"tax_exempt_{w}", "För fattigdom fria från personskatt", "mark") for w in _BOTH),
        Field("moved_in_date", "Flyttat till egendomen: År", "year day/month"),
        Field("moved_in_from", "Från hvilken församling, i hvilket län eller stad"),
        Field("moved_in_folio", "Fol. i inflyttningslängd", "number"),
        Field("moved_in_ward", "Roten n:r", "number"),
        Field("moved_in_same_ward_folio", "Inom roten: Fol. i denna bok"),
        Field("notes", "Särskilda anteckningar"),
        Field("moved_out_date", "Flyttat från egendomen: År", "year day/month"),
        Field("moved_out_to", "Till hvilken församling, i hvilket län eller stad"),
        Field("moved_out_folio", "Fol. i utflyttningslängd", "number"),
        Field("moved_out_ward", "Roten n:r", "number"),
        Field("moved_out_same_ward_folio", "Inom roten: Fol. i denna bok"),
        Field("death_date", "Död: År", "year day/month"),
        Field("death_book_folio", "Död: Fol. i dödboken", "number"),
    ),
    rows=27,
    row_numbers="Printed in both margins of each opening, just above the lower ruling of the row",
    panels=((1, 9), (10, 21), (22, 28), (29, 41)),
    image="JPEG, 3,298 to 3,546 by 1,451 to 1,482 pixels, 100 per inch of the PDF page",
    coordinates="Pixels of the JPEG in the PDF. PDF page k + 1 is folio k; page 1 is the cover",
    limits=(
        "One folio is two openings, photographed apart and joined side by side",
        "Two persons can share one printed row",
        "Strokes through entries look like rulings; row rulings are often dotted",
        "Numbers in a birth-year cell are about 10 to 15 pixels high",
        "A column beside a fold can be partly hidden",
    ),
)

PROFILES = {p.name: p for p in (MIGRATION, WARD_LEDGER)}
