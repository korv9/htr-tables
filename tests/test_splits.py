import random

import pytest

from htr_tables.splits import (
    PageRecord,
    assign_folds,
    check_references,
    cohorts,
    document_of,
    reference_pool,
    source_groups,
)


def test_page_names():
    d = document_of("mands-koski_tl_muuttaneet_1887-1916_ap_u_4")
    assert (d.parish, d.document_id) == ("koski_tl", "koski_tl_muuttaneet_1887-1916_ap_u")
    with pytest.raises(ValueError, match="scheme"):
        document_of("other_4")


def volume(parish, source):
    return document_of(f"{parish}_muuttaneet_1880-1890_{source}_1")


def test_groups_join_parishes_places_and_volumes_photographed_twice():
    a1, a2, b, c, d = (volume(*v) for v in ("a1", "a2", "b1", "c1", "d1"))
    joined = source_groups([a1, a2, b, c, d], [(b.document_id, c.document_id)], [("c", "d")])
    assert [g.group_id for g in joined] == ["a", "b"]
    assert len(joined[1].documents) == 3  # b to c by a second scan, c to d by place
    assert len(source_groups([a1, a2, b, c, d], [], [])) == 4


def test_scan_outside_the_data_still_connects_two_volumes():
    a, b = volume("a", "1"), volume("b", "1")
    unseen = "x_muuttaneet_1880-1890_1"
    pairs = [(a.document_id, unseen), (unseen, b.document_id)]
    assert len(source_groups([a, b], pairs, [])) == 1


def make_pages():
    rng = random.Random(0)
    return {
        f"g{g}-{i}": (f"g{g}", rng.choice(["printed", "hand-drawn"]))
        for g in range(60)
        for i in range(rng.randint(1, 9))
    }


def test_folds_keep_groups_whole_are_even_and_repeatable():
    pages = make_pages()
    folds = assign_folds(pages)
    items = list(pages.items())
    random.Random(1).shuffle(items)
    assert assign_folds(dict(items)) == folds  # the order of the input does not matter
    assert assign_folds(pages, seed=1) != folds
    for material in ("printed", "hand-drawn"):
        counts = [sum(folds[g] == f and m == material for g, m in pages.values()) for f in range(5)]
        assert max(counts) - min(counts) <= 3
    with pytest.raises(ValueError, match="cannot fill"):
        assign_folds({"a": ("g", "printed")})


TRAIN = [
    PageRecord(f"t{i}", "train", "printed", f"v{i}", g, f)
    for i, (g, f) in enumerate([("a", 0), ("a", 0), ("b", 1), ("c", 2), ("d", 1)])
]


def test_reference_pool():
    dev, test = (PageRecord(s, s, "printed", "v9", "b", None) for s in ("dev", "test"))
    pages = [*TRAIN, dev, test]
    assert [p.page_id for p in reference_pool(TRAIN[0], pages, held_out=0)] == ["t2", "t3", "t4"]
    assert [p.page_id for p in reference_pool(TRAIN[2], pages, held_out=2)] == [
        "t0",
        "t1",
    ]  # tuning
    for query in (dev, test):
        assert [p.page_id for p in reference_pool(query, pages)] == ["t0", "t1", "t3", "t4"]
    with pytest.raises(ValueError, match="held out"):
        reference_pool(TRAIN[0], pages)
    pool = reference_pool(test, pages)
    check_references(["t0"], pool)
    with pytest.raises(ValueError, match="outside the allowed pool"):
        check_references(["t0", "t2"], pool)


def test_cohorts():
    def page(name, split, group):
        return PageRecord(name, split, "printed", document_of(name).document_id, group)

    def name(parish, source, n):
        return f"{parish}_muuttaneet_1880-1890_{source}_{n}"

    pages = [
        page(name("a", "x", 1), "train", "a"),
        page(name("a", "y", 1), "dev", "a"),
        page(name("a", "x", 2), "test", "a"),  # same volume as training
        page(name("a", "z", 1), "test", "a"),  # second scan of a training volume
        page(name("a", "y", 2), "test", "a"),  # volume known from development only
        page(name("a", "w", 1), "test", "a"),  # new volume in a known parish
        page(name("b", "x", 1), "test", "a"),  # new parish at a known place
        page(name("c", "x", 1), "test", "c"),  # new altogether
    ]
    found = cohorts(
        pages, [(document_of(pages[0].page_id).document_id, "a_muuttaneet_1880-1890_z")]
    )
    assert {k: len(v) for k, v in found.items()} == {
        "all": 6,
        "no_training_volume": 4,
        "no_training_or_dev_volume": 3,
        "no_training_parish": 2,
        "no_training_group": 1,
        "no_training_or_dev_group": 1,
    }
