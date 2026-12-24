"""Sprint 1.5.11: does a published reader get better at dates by learning from Finnish cells?

Texts of the training cells go with the plan (open annotations); those of the judging cells stay
here. Weights are kept in private.
"""

from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

from htr_tables import dates
from htr_tables.experiments import cloud_data, date_layout, date_study, reading, worker
from htr_tables.experiments import reading_study as study
from htr_tables.files import read

HELD_BACK = "reserve"  # Finnish folds 0 and 1, never read before
PER_PAGE = 10
ARMS: dict[str, dict[str, Any]] = {
    "published": {"epochs": 0},
    "whole": {"epochs": 5, "rate": 2e-5},  # every weight learns
    "decoder": {"epochs": 5, "rate": 5e-5},  # the picture encoder is frozen
}
HALF = 0.5  # Sprint 1.5.12: share of the way from published to trained weights
COMMON = {"batch": 16, "warm": 0.1, "decay": 0.01}


def held_back() -> list[int]:
    return [k for k in study.sample(HELD_BACK, PER_PAGE)
            if dates.date_of(study.targets()[k].text)]  # fmt: skip


def sources() -> dict[str, Path]:
    """Latest whole result of each arm."""
    found = {}
    for file in sorted(
        Path("runs/cloud").glob("tune-*/jobs/*.json"), key=lambda f: f.stat().st_mtime
    ):
        row = read(file)
        if "steps" not in row["job"]["args"]:
            found[row["job"]["args"]["arm"]] = file
    return found


def weights_of(arm: str) -> str:
    """Where the private volume keeps what an arm learned."""
    job = sources()[arm]
    return f"{job.parts[-3]}/files/{job.stem}/weights.bin"


def plan_of(name: str) -> tuple[worker.Job, ...]:
    rows, what = study.targets(), name.split("-")[1:]
    images = cloud_data.dataset_version(cloud_data.allowlist(reading.IMAGES))
    dare = cloud_data.dataset_version(cloud_data.allowlist(date_study.CELLS))
    recipe = asdict(study.chosen("fin")[1])

    def pages(which: Sequence[int]) -> tuple[list[Any], list[str]]:
        """Grouped by page, and the texts in the same order."""
        by: dict[int, list[int]] = {}
        for k in which:
            by.setdefault(rows[k].page, []).append(k)
        return ([[p, [list(rows[k].polygon) for k in v]] for p, v in by.items()],
                [rows[k].text for v in by.values() for k in v])  # fmt: skip

    def of(arm: str, **more: Any) -> dict[str, Any]:  # noqa: ANN401
        made = {"reader": "fin", "images": images, "recipe": recipe, "epochs": 0, **ARMS[arm],
                "arm": arm, "reads": [], **more}  # fmt: skip
        if made["epochs"]:
            learn = [k for k in study.of("evaluation") if "?" not in rows[k].text]
            made["train"], made["train texts"] = pages(learn)
            made["check"], made["check texts"] = pages(
                date_layout.dated("development", study.PER_PAGE)
            )
            made |= {**COMMON, "parts": 1 if arm == "decoder" else 2,
                     "frozen encoder": arm == "decoder"}  # fmt: skip
        return made

    if what[0] == "bench":
        jobs = [worker.Job("tune", of(a, steps=25)) for a in ("whole",)]
        for j in jobs:  # sixty pages less to cut
            n = sum(len(p) for _, p in j.args["train"][:8])
            j.args["train"][8:], j.args["train texts"][n:] = [], []
            j.args["check"][1:], j.args["check texts"][8:] = [], []
        return tuple(jobs)
    finnish = [(rows[k].page, rows[k].polygon) for k in held_back()]
    reads: list[dict[str, Any]] = []
    for how in ("", "form"):
        v, cut = date_layout.finnish_way("fin", how, False)
        reads.append(
            {
                "dataset": reading.IMAGES,
                "images": images,
                "variant": v,
                "recipe": asdict(cut),
                "pages": next(reading.split(finnish, 10**6)),
            }
        )
        way = "lower, guided" if how else "lower"
        if what[0] != "published":  # those answers are here since 1.5.10
            for v, cut, p in date_layout.wanted("fin", way, date_study.of("evaluation")):
                reads.append({"dataset": date_study.CELLS, "images": dare, "variant": v,
                              "recipe": asdict(cut),
                              "pages": next(reading.split(p, 10**6))})  # fmt: skip
    if what[0] == "half":
        blend = {"file": weights_of("decoder"), "share": HALF}  # `whole` was never finished
        args = of("published", blend=blend, reads=reads)
        return (worker.Job("tune", {**args, "arm": "decoder, half"}),)
    return (worker.Job("tune", of(what[0], reads=reads)),)
