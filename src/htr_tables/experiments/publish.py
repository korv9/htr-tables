"""Everything that was computed here and may be shown, written to `results/` as CSV and JSON.

    python -m htr_tables.experiments.publish [part ...]

Nothing is computed anew: values come from `benchmark/`, `runs/` and the open sources. What a model
said is a column of its own (`*_raw`) and never replaced by what a rule made of it. Nothing known
is an empty field in CSV and null in JSON; an empty reading is written as `(empty)`.

What may leave this computer is decided here, by source, and tested in `tests/test_publish.py`:
Rotemansarkivet, DARE and the Finnish Court Records are CC BY, the strikes CC0. Of the Finnish
migration records only counts and scores, by page or parish. Of ARDIS and the lines of Riksarkivet
only totals. Of SwedPop nothing.
"""

import csv
import io
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from htr_tables.files import read, write_bytes_whole

OUT = Path("results")
BENCH = Path("benchmark")
CLOUD = Path("runs/cloud")
EMPTY = "(empty)"
ARCHIVE = "Stockholms stadsarkiv, SE/SSA/0032, Rotemansarkivet, ledger 07393"
LINES_ALLOWED = "finnish-court-500"  # of the lines read, the only source with a licence

MINUS = "letter error rate, minus the best general reader"

Row = dict[str, Any]


def said(text: str | None) -> str | None:
    """An answer as it came. None if nobody asked, `(empty)` if the reader saw no text."""
    return None if text is None else text or EMPTY


def short(value: Any) -> Any:  # noqa: ANN401
    """Numbers of a file for people: four decimals; numpy types as plain ones."""
    if isinstance(value, bool | np.bool_):
        return bool(value)
    if isinstance(value, float | np.floating):
        return round(float(value), 4)
    return int(value) if isinstance(value, np.integer) else value


def table(name: str, rows: Iterable[Row]) -> None:
    made = [{k: short(v) for k, v in r.items()} for r in rows]
    if not made:
        raise ValueError(f"{name} would be empty")
    out = io.StringIO()
    writer = csv.DictWriter(out, list(dict.fromkeys(k for r in made for k in r)),
                            lineterminator="\n")  # fmt: skip
    writer.writeheader()
    writer.writerows(made)
    write_bytes_whole(OUT / name, out.getvalue().encode())
    print(f"{name}: {len(made)} rows, {len(out.getvalue().encode()) // 1000} kB")


def flat(value: Any, *path: str) -> Iterator[Row]:  # noqa: ANN401
    """One row for each number of a nested result. Three numbers are a value and its interval."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield from flat(v, *path, str(k))
        return
    numbers = isinstance(value, list) and all(isinstance(x, int | float) for x in value)
    row: Row = {f"level_{n}": p for n, p in enumerate(path, 1)}
    if numbers and len(value) == 3 and value[1] <= value[0] <= value[2]:
        yield {**row, "value": value[0], "low_95": value[1], "high_95": value[2]}
    else:
        plain = value if not isinstance(value, list) else json.dumps(value, ensure_ascii=False)
        yield {**row, "value": plain, "low_95": None, "high_95": None}


def flattened(name: str, *parts: tuple[str, Any]) -> None:
    rows = [r for label, value in parts for r in flat(value, label)]
    levels = max(sum(k.startswith("level_") for k in r) for r in rows)
    order = [*(f"level_{n}" for n in range(1, levels + 1)), "value", "low_95", "high_95"]
    table(name, [{k: r.get(k) for k in order} for r in rows])


def jobs(run: str) -> Iterator[tuple[str, dict[str, Any]]]:
    for file in sorted(CLOUD.glob(f"{run}/jobs/*.json")):
        yield file.parts[-3], read(file)


# --- Rotemansarkivet -----------------------------------------------------------------------------


def rotemansarkivet() -> None:
    from htr_tables import ledger
    from htr_tables.experiments import ledger_dates, ledger_text
    from htr_tables.registry import root

    folder = "rotemansarkivet"
    names = read(ledger_text.RUNS / "fin-all.json")
    dates_ = {}
    for file in sorted((ledger_dates.RUNS / "htrflow").glob("*.records.jsonl")):
        for r in map(json.loads, file.read_text("utf-8").splitlines()):
            dates_[f"{r['page_id']}-r{r['row']:02d}"] = r
    records = []
    for s in ledger_text.strips():
        text, sure = names[s.id]
        born, person = dates_[s.id], ledger_text.person(text)
        asked = born["confidence"] is not None
        x = [p[0] for p in born["polygon"]]
        y = [p[1] for p in born["polygon"]]
        records.append({
            "record_id": s.id, "source": ARCHIVE, "folio": s.folio, "row": s.row,
            "name_text_raw": said(text), "name_confidence": sure,
            "surname": person.surname or None, "given_names": person.given or None,
            "occupation": person.occupation or None, "relation": person.relation or None,
            "birth_text_raw": said(born["raw_text"]) if asked else None,
            "birth_date_normalized": born["normalized_date"] or None,
            "birth_confidence": born["confidence"],
            "birth_not_read_because": None if asked else "little ink: taken as blank by rule",
            "cell_confidence": born["geometry_confidence"],
            "flags": ";".join(sorted({*s.flags, *born["flags"]})) or None,
            "name_box_px": " ".join(map(str, s.box)),
            "birth_box_px": " ".join(str(round(v)) for v in (min(x), min(y), max(x), max(y))),
            "structure_model": born["structure_model"],
            "name_model": f"fin@{ledger_text.readers.READERS['fin'].revision[:8]}",
            "birth_model": born["reader"], "status": "unverified"})  # fmt: skip
    table(f"{folder}/records.csv", records)
    whole = {
        "source": ARCHIVE,
        "licence": "CC BY",
        "status": "unverified, read by models",
        "records": [{k: short(v) for k, v in r.items() if k != "source"} for r in records],
    }
    text = json.dumps(whole, ensure_ascii=False, indent=1) + "\n"
    write_bytes_whole(OUT / folder / "records.json", text.encode())

    cells = []
    for folio, (_, page) in enumerate(ledger_text.folios(), 1):
        cells += [{"folio": folio, "row": c.row + 1, "column": c.col + 1,
                   **{f"{a}{n}": round(p[k]) for n, p in enumerate(c.polygon, 1)
                      for k, a in enumerate("xy")},
                   "confidence": c.confidence, "flags": ";".join(c.flags) or None}
                  for c in page.cells]  # fmt: skip
    table(f"{folder}/cells.csv", cells)

    eye = read(ledger_text.EYE)["strips"]
    got = {r: read(ledger_text.RUNS / f"{r}.json") for r in ledger_text.READERS}
    old = {k: read(ledger_dates.RUNS / f"lion-{k}.json") for k in ("plain", "guided")}
    born_eye = read(BENCH / "ledger-by-eye-v1.json")["cells"]
    table(f"{folder}/names-by-reader.csv", (
        {"record_id": k, "by_eye_relation": e["relation"] or None,
         "by_eye_names": e["names"] or None, "by_eye_occupation": e["occupation"] or None,
         "struck_by_eye": e["struck"],
         **{f"{r}_{part}": v for r in got
            for part, v in (("raw", said(got[r][k][0])), ("confidence", got[r][k][1]))}}
        for k, e in eye.items()))  # fmt: skip
    table(f"{folder}/birth-dates-by-reader.csv", (
        {"record_id": k, "by_eye": e[0] or None, "by_eye_second_entry": e[1] or None,
         **{f"lion_{how}_{part}": v for how in old
            for part, v in (("raw", said(old[how][k][0])), ("confidence", old[how][k][1]))}}
        for k, e in born_eye.items()))  # fmt: skip

    found = read(ledger_dates.RUNS / "cells.json")
    table(f"{folder}/tables-by-neural-networks.csv", (
        {"network": int(k.split("/")[0]) + 1, "folio": int(k.split("/")[1]), "table": n + 1,
         "columns": v["columns"][n], "rows": v["rows"][n],
         "outline_px": " ".join(str(round(x)) for p in outline for x in p)}
        for k, v in found.items() for n, outline in enumerate(v["tables"])))  # fmt: skip
    flattened(f"{folder}/agreement.csv",
              ("structure and dates", read(BENCH / "ledger-chain-v1.json")),
              ("names", read(BENCH / "ledger-text-v1.json")))  # fmt: skip

    # The scans as they lie in the PDF, so that the coordinates above can be used.
    scans = ledger.embedded_images(root("rotemansarkivet") / "rotemansarkivet-78-79.pdf")[1:]
    for folio, data in enumerate(scans, 1):
        write_bytes_whole(OUT / folder / "images" / f"07393-f{folio:03d}.jpg", data)
    print(len(scans), "scans")


# --- reading -------------------------------------------------------------------------------------


def handwriting() -> None:
    from htr_tables.experiments import date_layout, forgetting, occupation_study
    from htr_tables.experiments.date_results import swedish
    from htr_tables.experiments.date_study import cells, of

    which = of("evaluation")
    ways = {n: g for n, (g, _) in date_layout.outcomes()["swedish"].items()}
    right = {n: [v.date for v in vs]
             for n, (_, vs) in date_layout.outcomes()["swedish"].items()}  # fmt: skip
    ctc = swedish("ctc")
    ways["ctc, plain"] = [[t, float(c)] for t, c in zip(ctc.texts, ctc.confidence, strict=True)]
    right["ctc, plain"] = [v.date for v in ctc.verdicts]
    table("handwriting/swedish-dates-by-reader.csv", (
        {"cell": cells()[k].id, "volume": cells()[k].volume, "kind": cells()[k].kind,
         "label": cells()[k].label,
         **{f"{way.replace(', ', '_').replace(' ', '_')}_{part}": v for way, got in ways.items()
            for part, v in (("raw", said(got[n][0])), ("confidence", got[n][1]),
                            ("right", right[way][n]))}}
        for n, k in enumerate(which)))  # fmt: skip

    texts = read(BENCH / "text-v1.json")
    flattened("handwriting/words-in-finnish-tables.csv",
              *((k, texts[k]) for k in ("cells", "readers", "lists") if k in texts),
              ("difference", texts[MINUS]))  # fmt: skip
    flattened("handwriting/word-search.csv", ("kinds", read(BENCH / "spotting-v1.json")["kinds"]))
    flattened(
        "handwriting/date-errors-and-review.csv",
        *((k, read(BENCH / f"dates-{k}-v1.json")) for k in ("quality", "layout", "review")),
    )

    lines = read(occupation_study.RUNS / "lines.json").values()
    open_ = [r for r in lines if r["source"].startswith(LINES_ALLOWED)]
    table("handwriting/occupations-in-court-records.csv", (
        {"source": r["source"], "title": r["truth"], "text_raw": said(r["said"]),
         "confidence": r["sure"]} for r in open_))  # fmt: skip
    court = [i for i in forgetting.lines() if i.dataset == LINES_ALLOWED]
    arms = {f.stem: read(f) for f in sorted(forgetting.RUNS.glob("*.json"))}
    table("handwriting/court-lines-by-mixture.csv", (
        {"line": i.id, "source": i.source, "transcription": i.text,
         **{f"{a}_raw": said(v[i.id][0]) for a, v in arms.items()}} for i in court))  # fmt: skip

    given, codes = occupation_study.strikes(), read(occupation_study.RUNS / "codes-flat.json")
    slow = read(occupation_study.RUNS / "codes-greedy.json")
    table("handwriting/occupation-codes.csv", (
        {"title": t, "strikes": sum(c.values()),
         "codes_by_researchers": ";".join(f"{k}:{n}" for k, n in c.items()),
         "hisco_predicted": codes[t] or None, "hisco_predicted_slower_decoder": slow.get(t) or None,
         "strikes_right": c[codes[t]]} for t, c in given.items()))  # fmt: skip
    spoiled = read(occupation_study.RUNS / "conditions.json")
    table("handwriting/occupation-codes-with-simulated-errors.csv", (
        {"condition": name, "title": t, "text_simulated": said(s), "hisco_predicted": codes[s]
         or None, "right_for_strikes": given[t][codes[s]]}
        for name, row in spoiled.items() if name.startswith("D as read")
        for t, s in zip(given, row, strict=True)))  # fmt: skip
    flattened("handwriting/occupation-codes-summary.csv",
              ("occupations", read(BENCH / "occupations-v1.json")))  # fmt: skip


def adaptation() -> None:
    from htr_tables.experiments import blending, tuning_results
    from htr_tables.experiments.date_results import judge

    cells = blending.reserve_cells()
    runs = {arm: blending._result(f"tune-confirm-{arm}") for arm in blending.ARMS}
    wide: list[Row] = [{"cell": c.id, "volume": c.volume, "kind": c.kind, "label": c.label}
                       for c in cells]  # fmt: skip
    long: dict[str, list[Row]] = {"raw": [dict(r) for r in wide], "sure": [dict(r) for r in wide]}
    for arm, run in runs.items():
        for s in blending.SHARES[1:] if arm == "whole" else blending.SHARES:
            for way in ("plain", "guided"):
                name = f"{arm}_{s}_{way}" if s else f"published_{way}"
                got = blending._table(run, blending.RESERVE, s, way == "guided")
                for k, c in enumerate(cells):
                    text, sure = got[(k,)][:2]
                    long["raw"][k][f"{name}_raw"] = said(text)
                    long["raw"][k][f"{name}_right"] = judge(c, text).date
                    long["sure"][k][name] = sure
    table("domain-adaptation/new-swedish-dates.csv", long["raw"])
    table("domain-adaptation/new-swedish-dates-confidence.csv", long["sure"])

    known, rows = read(blending.OUT), []
    for arm in blending.ARMS:
        for share, row in known[arm]["development"].items():
            for part in ("swedish", "finnish"):
                for way in ("plain", "guided"):
                    v = row[f"{part}, {way}"]
                    rows.append({"trained_part": arm, "share_of_trained_weights": share,
                                 "cells": f"{part}, used before", "way": way, "dates_right": v[0],
                                 "low_95": v[1], "high_95": v[2],
                                 "chosen": float(share) == known[arm]["chosen share"]})  # fmt: skip
    for name, row in known["confirmation"]["rows"].items():
        head, way = name.split(", ")
        arm, s = head.split()
        rows.append({"trained_part": arm, "share_of_trained_weights": s,
                     "cells": "swedish, 31 new volumes", "way": way, "dates_right": row["date"][0],
                     "low_95": row["date"][1], "high_95": row["date"][2],
                     "chosen": arm != "published" and float(s) == known[arm]["chosen share"],
                     "digit_error_rate": row["digit error rate"]})  # fmt: skip
    table("domain-adaptation/mixtures.csv", rows)
    table("domain-adaptation/running-text-by-mixture.csv", (
        {"trained_part": arm, "share_of_trained_weights": s,
         "letter_error_rate_percent": row["text"]["letter error rate"],
         "word_error_rate_percent": row["text"]["word error rate"],
         "rise": row["text"]["rise"][0], "rise_low_95": row["text"]["rise"][1],
         "rise_high_95": row["text"]["rise"][2]}
        for arm in blending.ARMS for s, row in known[arm]["development"].items()))  # fmt: skip

    curves = []
    for arm in ("decoder", "whole"):
        for where, job in jobs(f"tune-{arm}-modal-gpu-*"):
            curves += [{"run": where, "trained_part": arm, "epoch": e, "training_loss": loss,
                        "check_dates_right": good, "check_letter_error_rate": wrong}
                       for e, loss, good, wrong in job["value"]["curve"]]  # fmt: skip
    table("domain-adaptation/learning-curves.csv", curves)

    names = tuning_results.groups()["finnish"]
    done = tuning_results.outcomes()["finnish"]
    count = Counter(names)
    table("domain-adaptation/finnish-dates-by-parish.csv", (
        {"source_group": g, "cells": count[g],
         **{f"{way} right": sum(v.date for v, n in zip(vs, names, strict=True) if n == g)
            for way, (_, vs) in done.items()}} for g in sorted(count)))  # fmt: skip


# --- structure -----------------------------------------------------------------------------------


def segmentation() -> None:
    from htr_tables.experiments.partition_report import METHODS, Division

    v = Division()
    scores = {name: v.scores[key] for name, key in METHODS.items()}
    table("segmentation/pages-by-method.csv", (
        {"page": r.page_id, "material": r.material, "fold": r.fold, "source_group": r.group_id,
         "true_tables": scores["M0+"][i].tables_true,
         "true_boundaries": scores["M0+"][i].lines_true,
         **{f"{m}_{part}": x for m in ("M0+", "M1", "M2-5", "M3", "M5", "M6b", "M6b-P4")
            for part, x in (("F1", scores[m][i].f1()), ("whole", scores[m][i].structure_right),
                            ("tables", scores[m][i].tables_found))}}
        for i, r in enumerate(v.records)))  # fmt: skip
    rows = []
    for m, own in scores.items():
        for kind in ("printed", "hand-drawn"):
            at = [own[i] for i, r in enumerate(v.records) if r.material == kind]
            rows.append({"method": m, "material": kind, "pages": len(at),
                         **{f"boundary_F1_at_{t}_percent": np.mean([s.f1(t / 100) for s in at])
                            for t in (1, 2, 3)},
                         "whole_pages": np.mean([s.structure_right for s in at]),
                         "number_of_tables_right": np.mean([s.table_count_right for s in at]),
                         "missing_boundaries": sum(s.missing for s in at),
                         "extra_boundaries": sum(s.additional for s in at)})  # fmt: skip
    table("segmentation/methods.csv", rows)
    curves = []
    for name in ("pilot", "folds", "mild", "overfit", "targets", "rows-overfit", "rows-pilot"):
        for n, (run, job) in enumerate(jobs(f"{name}-modal-gpu-*"), 1):
            value = job.get("value") or {}
            curves += [{"run": run, "encoder": value["params"]["encoder"],
                        "finds": "rows" if name.startswith("rows") else "columns",
                        "job": n, "settings": settings(job), "epoch": e["epoch"],
                        "training_loss": e["loss"],
                        "check_line_F1": e.get("line F1"), "seconds": e["seconds"]}
                       for e in value.get("curve", ())]  # fmt: skip
    table("segmentation/learning-curves.csv", curves)
    first, cells, lines = (read(BENCH / f"results-{s}.json") for s in ("1.2", "1.5.5", "1.5.6"))
    flattened("segmentation/cells.csv",
              *((k, cells[k]) for k in ("macro", "micro", "differences", "trust")))  # fmt: skip
    flattened("segmentation/neural-rows.csv", ("rows", lines["rows"]), ("after", lines["after"]))
    division = read(BENCH / "results-1.5.4.json")
    flattened("segmentation/errors.csv",
              ("M0+ failure categories", first["failure categories, share of pages"]),
              ("cells, simulated and observed", cells["errors"]),
              ("division into tables", division["differences"]))  # fmt: skip


def settings(job: dict[str, Any]) -> str:
    """What was asked of a training."""
    a = job["job"]["args"]
    p = a["params"]
    begins = "the trained column model" if a.get("begin") else p.get("encoder")
    return (f"{len(a['train'])} pages, augment {p.get('augment', 'default')}, "
            f"target {p.get('target', 'soft')}, begins from {begins}")  # fmt: skip


def annotation() -> None:
    known = read(BENCH / "annotation-v1.json")
    table("annotation-efficiency/sets.csv", (
        {"choice": name.rsplit(" ", 1)[0], "share": name.rsplit(" ", 1)[1], "cells": r["cells"],
         "source_groups": r["source groups"], "dates_right": r["dates"][0],
         "low_95": r["dates"][1], "high_95": r["dates"][2],
         "letter_error_rate": r["letter error rate"], "hand_drawn_right": r["hand-drawn tables"],
         "ditto_marks_right": r["ditto marks"]} for name, r in known["sets"].items()))  # fmt: skip
    table("annotation-efficiency/choices-against-chance.csv", (
        {"choice": name, "mean_of_5_and_10_percent": r["mean of 5 and 10%"],
         "minus_random": r["minus random"][0], "low_95": r["minus random"][1],
         "high_95": r["minus random"][2], "better_than_chance": r["better than chance"]}
        for name, r in known["ways"].items()))  # fmt: skip


def impact(queue: Path = Path("runs/impact-review/queue-swedish.jsonl")) -> None:
    known = read(BENCH / "impact-review-v1.json")
    rows = []
    for part in ("register", "register, silent", "swedish"):
        for name, s in known[part]["strategies"].items():
            for budget, b in s["budgets"].items():
                found = b["share found"]
                v = found if isinstance(found, list) else [found, None, None]
                rows.append({"records": part, "strategy": name, "budget": budget,
                             "checked": b["checked"], "errors_found": b["found"],
                             "share_found": v[0], "low_95": v[1], "high_95": v[2],
                             "precision": b.get("precision"),
                             "errors_left": b["consequential left"]})  # fmt: skip
    table("impact-review/strategies.csv", rows)
    flattened("impact-review/research-questions.csv", ("questions", known["questions"]))
    flattened("impact-review/common-causes.csv", ("causes", known["causes"]))
    rows = []
    for r in map(json.loads, queue.read_text("utf-8").splitlines()):
        rows.append({"rank": r["rank"], "cell": r["cell"], "kind": r["field"]["kind"],
                     "wanted": r["field"]["part"], "text_raw": said(r["reading"]["text"]),
                     "reader": r["reading"]["reader"], "confidence": r["reading"]["confidence"],
                     "value_normalized": r["value"], "chance_of_value": r["chance"]["value"],
                     "alternatives": ";".join(f"{a['value']}:{a['chance']:.4f}"
                                              for a in r["alternatives"]) or None,
                     "risk": r["risk"], "reasons": ";".join(r["reasons"]),
                     "verified": r["verified"]})  # fmt: skip
    table("impact-review/swedish-queue.csv", rows)


# --- everything ----------------------------------------------------------------------------------


def benchmarks() -> None:
    rows = []
    for line in Path("docs/experiments/README.md").read_text("utf-8").splitlines():
        cell = [c.strip() for c in line.strip("|").split(" | ")]
        if len(cell) == 2 and line.startswith("| [0"):
            title, file = cell[0].strip("[ ").split("](")[:2]
            number, name = title.split(": ", 1)
            rows.append({"experiment": number, "title": name,
                         "outcome": cell[1].replace("**", "").replace("`", "").strip(" |"),
                         "record": f"docs/experiments/{file.split(')')[0]}"})  # fmt: skip
    table("benchmarks/experiments.csv", rows)

    machines = defaultdict(list)
    for run, job in jobs("*"):
        machines[run].append(job)
    booked: dict[str, float] = defaultdict(float)
    upper: dict[str, float] = defaultdict(float)
    for r in read(CLOUD / "ledger.json"):
        name = "image build" if r["what"].startswith("image build") else r["what"]
        booked[name] += r["cap"]
        upper[name] += r.get("upper cost", 0.0)
    table("benchmarks/cloud-runs.csv", (
        {"run": run, "where": "Modal" if "-modal-" in run else "this computer" if "-local-" in run
         else "Modal, building the image", "jobs": len(machines[run]) or None,
         "processor": gpu(machines[run]),
         "seconds": sum(j.get("seconds") or 0 for j in machines[run]) or None,
         "upper_cost_usd": upper.get(run) or None, "booked_usd": booked.get(run)}
        for run in sorted({*machines, *booked})))  # fmt: skip


def gpu(done: Sequence[dict[str, Any]]) -> str | None:
    for job in done:
        value = job.get("value")
        if isinstance(value, dict) and (name := value.get("gpu") or value.get("device")):
            return str(name).split(",")[0]
    return None


PARTS: dict[str, Callable[[], None]] = {
    "rotemansarkivet": rotemansarkivet, "handwriting": handwriting,
    "domain-adaptation": adaptation, "segmentation": segmentation,
    "annotation-efficiency": annotation, "impact-review": impact,
    "benchmarks": benchmarks}  # fmt: skip


if __name__ == "__main__":
    for part in sys.argv[1:] or PARTS:
        PARTS[part]()
