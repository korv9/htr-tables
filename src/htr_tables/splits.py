"""Source groups, folds, reference pools and test cohorts. Uses page names, never page content."""

import hashlib
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

FOLDS = 5
SEED = 0
# Parishes of one place that share a town, church or clergy. No shared volume is known; they are
# joined as a precaution. Judged from their names, by hand.
SAME_PLACE = (
    ("helsingin_pitaja", "helsinki"),
    ("iisalmen_kaupunkiseurakunta", "iisalmen_maaseurakunta"),
    ("kuopio", "kuopion_tuomiokirkkosrk"),
    ("lappee", "lappeenranta"),
    ("oulu", "oulujoki"),
    ("turun_ruotsalainen", "turun_suomalainen", "turun_tuomiokirkkosrk"),
)


@dataclass(frozen=True)
class Document:
    """One archival volume, as photographed once."""

    document_id: str
    parish: str


@dataclass(frozen=True)
class SourceGroup:
    """Volumes that must never be on both sides of an evaluation."""

    group_id: str
    documents: tuple[Document, ...]


@dataclass(frozen=True)
class PageRecord:
    """One image: a page or an opening. For the evaluation code; methods never see it."""

    page_id: str
    split: str
    material: str  # printed or hand-drawn
    document_id: str
    group_id: str
    fold: int | None = None  # training split only


def document_of(page_id: str) -> Document:
    """Development and test names carry a prefix that training names lack."""
    match = re.fullmatch(r"(?:mands-)?((.+?)_muuttaneet_\d{4}-\d{4}_.+)_\d+", page_id)
    if not match:
        raise ValueError(f"page name does not follow the scheme: {page_id}")
    return Document(match[1], match[2])


def source_groups(
    documents: Iterable[Document],
    rephotographed: Iterable[tuple[str, str]] = (),
    same_place: Iterable[Sequence[str]] = SAME_PLACE,
) -> list[SourceGroup]:
    """Connected components over parish, place and volumes photographed twice."""
    documents = sorted(set(documents), key=lambda d: d.document_id)
    parent: dict[str, str] = {}

    def find(node: str) -> str:
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def join(a: str, b: str) -> None:
        first, last = sorted((find(a), find(b)))
        parent[last] = first

    for d in documents:
        join(f"parish:{d.parish}", f"volume:{d.document_id}")
    for names in same_place:
        for other in names[1:]:
            join(f"parish:{names[0]}", f"parish:{other}")
    for a, b in rephotographed:
        join(f"volume:{a}", f"volume:{b}")
    members: dict[str, list[Document]] = {}
    for d in documents:
        members.setdefault(find(f"volume:{d.document_id}"), []).append(d)
    return sorted(
        (SourceGroup(min(d.parish for d in ds), tuple(ds)) for ds in members.values()),
        key=lambda g: g.group_id,
    )


def assign_folds(
    pages: Mapping[str, tuple[str, str]], folds: int = FOLDS, seed: int = SEED
) -> dict[str, int]:
    """Fold per group from {page: (group, material)}.

    The largest group goes first, always to the fold where it keeps the number of pages of each
    material most even. The seed decides the order among groups of equal size.
    """
    materials = sorted({m for _, m in pages.values()})
    sizes: dict[str, dict[str, int]] = {}
    for group, material in pages.values():
        sizes.setdefault(group, dict.fromkeys(materials, 0))[material] += 1
    if folds < 2 or len(sizes) < folds:
        raise ValueError(f"{len(sizes)} groups cannot fill {folds} folds")
    total = {m: sum(s[m] for s in sizes.values()) for m in materials}
    load = [dict.fromkeys(materials, 0) for _ in range(folds)]

    def order(group: str) -> tuple[int, str]:
        return -sum(sizes[group].values()), hashlib.sha256(f"{seed}:{group}".encode()).hexdigest()

    result = {}
    for group in sorted(sizes, key=order):

        def cost(fold: int, group: str = group) -> tuple[float, int]:
            size = sizes[group]
            growth = sum(
                ((load[fold][m] + size[m]) ** 2 - load[fold][m] ** 2) / total[m] ** 2
                for m in materials
            )
            return growth, fold

        chosen = min(range(folds), key=cost)
        result[group] = chosen
        for m in materials:
            load[chosen][m] += sizes[group][m]
    return result


def reference_pool(
    query: PageRecord, pages: Iterable[PageRecord], held_out: int | None = None
) -> list[PageRecord]:
    """Pages a method may retrieve from for this query.

    Only training pages, never from the query's source group or fold. `held_out` names the fold
    being evaluated, and none of its pages may be used either. A training query needs it: it is
    the query's own fold when scoring, and another fold when tuning.
    """
    if query.split == "train" and held_out is None:
        raise ValueError("a training query needs the fold that is held out")
    if query.split != "train" and held_out is not None:
        raise ValueError("folds apply to training queries only")
    folds = {query.fold, held_out} - {None}
    return [
        p
        for p in pages
        if p.split == "train" and p.group_id != query.group_id and p.fold not in folds
    ]


def check_references(used: Iterable[str], pool: Iterable[PageRecord]) -> None:
    if outside := set(used) - {p.page_id for p in pool}:
        raise ValueError(f"references outside the allowed pool: {sorted(outside)[:3]}")


def cohorts(
    pages: Sequence[PageRecord], rephotographed: Iterable[tuple[str, str]]
) -> dict[str, list[str]]:
    """Test pages by how much of the development process knew their source. Names only."""
    twins: dict[str, set[str]] = {}
    for a, b in rephotographed:
        twins.setdefault(a, set()).add(b)
        twins.setdefault(b, set()).add(a)

    def volumes(*splits: str) -> set[str]:
        own = {p.document_id for p in pages if p.split in splits}
        return own.union(*(twins.get(v, set()) for v in own))

    def parishes(*splits: str) -> set[str]:
        return {document_of(p.page_id).parish for p in pages if p.split in splits}

    def groups(*splits: str) -> set[str]:
        return {p.group_id for p in pages if p.split in splits}

    train, known = volumes("train"), volumes("train", "dev")
    test = [p for p in pages if p.split == "test"]
    return {
        "all": [p.page_id for p in test],
        "no_training_volume": [p.page_id for p in test if p.document_id not in train],
        "no_training_or_dev_volume": [p.page_id for p in test if p.document_id not in known],
        "no_training_parish": [
            p.page_id for p in test if document_of(p.page_id).parish not in parishes("train")
        ],
        "no_training_group": [p.page_id for p in test if p.group_id not in groups("train")],
        "no_training_or_dev_group": [
            p.page_id for p in test if p.group_id not in groups("train", "dev")
        ],
    }
