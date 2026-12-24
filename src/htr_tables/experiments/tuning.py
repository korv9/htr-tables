"""The job of Sprint 1.5.11: train a published reader further on cells, then read with it.

Plans come from `tuning_study`. Weights stay in the private volume.
"""

import io
import os
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from htr_tables.crops import Recipe
from htr_tables.experiments import reading, worker
from htr_tables.experiments.reading import IMAGES
from htr_tables.files import file_hash, write_bytes_whole

if TYPE_CHECKING:
    from htr_tables.readers import TrOCR

# --- on the machine ------------------------------------------------------------------------------


def _inputs(args: Mapping[str, Any], pages: Sequence[Any], processor: Any) -> Any:  # noqa: ANN401
    """Cells as the reader gets them, as whole numbers to save memory."""
    import torch

    recipe, made = Recipe(**args["recipe"]), []
    for k, polygons in pages:
        place = (int(k), polygons)
        shown = reading._pictures(args["images"], recipe, place, args.get("dataset", IMAGES))
        ready = processor(images=shown, return_tensors="pt").pixel_values
        made.append(((ready * 0.5 + 0.5) * 255).round().clamp(0, 255).to(torch.uint8))
    return torch.cat(made)


def _varied(x: Any, rng: Any) -> Any:  # noqa: ANN401
    """Small turns, slants, shifts and changes of size and light, another for every cell."""
    import torch
    from torch.nn import functional

    n, tall, wide = x.shape[0], x.shape[2], x.shape[3]

    def some(size: float) -> Any:  # noqa: ANN401
        return (torch.rand(n, device=x.device, generator=rng) * 2 - 1) * size

    turn, slant = some(0.03), some(0.15)
    rows = torch.stack([
        torch.stack([1 + some(0.06), (slant - turn) * tall / wide, some(0.04)], 1),
        torch.stack([turn * wide / tall / 4, 1 + some(0.08), some(0.06)], 1),
    ], 1)  # fmt: skip
    grid = functional.affine_grid(rows, list(x.shape), align_corners=False)
    moved = functional.grid_sample(x, grid, padding_mode="border", align_corners=False)
    return moved * (1 + some(0.2))[:, None, None, None] + some(0.15)[:, None, None, None]


def _pace(total: int, share: float) -> Callable[[int], float]:
    """Of the rate: up quickly, then down in a straight line."""
    warm = max(int(share * total), 1)
    return lambda step: min((step + 1) / warm, max((total - step) / max(total - warm, 1), 0.0))


def _keep_state(keep: worker.Checkpoint, model: Any, adam: Any, rate: Any, rng: Any,  # noqa: ANN401
                order: np.random.Generator, now: Mapping[str, Any]) -> None:  # fmt: skip
    """All that the next epoch depends on, so that a run cut in two learns the same weights."""
    import torch

    state = {"model": model.state_dict(), "adam": adam.state_dict(), "rate": rate.state_dict(),
             "varied": rng.get_state(), "order": order.bit_generator.state,
             "torch": torch.get_rng_state(),
             "cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
             **now}  # fmt: skip
    keep.save_file(now["done"], lambda path: torch.save(state, path))


def _take_up(path: Path, model: Any, adam: Any, rate: Any, rng: Any,  # noqa: ANN401
             order: np.random.Generator) -> dict[str, Any]:  # fmt: skip
    import torch

    state: dict[str, Any] = torch.load(path, map_location="cpu", weights_only=True, mmap=True)
    model.load_state_dict(state.pop("model"))
    adam.load_state_dict(state.pop("adam"))
    rate.load_state_dict(state.pop("rate"))
    rng.set_state(state.pop("varied"))
    order.bit_generator.state = state.pop("order")
    torch.set_rng_state(state.pop("torch"))
    if cuda := state.pop("cuda"):
        torch.cuda.set_rng_state_all(cuda)
    return state


def _train(
    reader: "TrOCR", start: int | None, args: Mapping[str, Any], seed: int, report: dict[str, Any]
) -> dict[str, Any]:  # fmt: skip
    """Weights of the epoch with most whole dates right on the check cells, in half precision."""
    import torch

    from htr_tables import dates

    begun, steps = time.perf_counter(), args.get("steps")  # `steps`: a few, to measure speed
    model, words, device = reader.model, reader.processor.tokenizer, reader.device
    known = model.generation_config
    model.config.decoder_start_token_id = known.decoder_start_token_id
    model.config.pad_token_id = known.pad_token_id
    x = _inputs(args, args["train"], reader.processor)
    if device == "cuda":
        x = x.pin_memory()
    check, wanted = _inputs(args, args["check"], reader.processor), args["check texts"]
    report["cut s"] = round(time.perf_counter() - begun, 1)
    ids = [([] if start is None else [start]) + words(t, add_special_tokens=False).input_ids
           + [known.eos_token_id] for t in args["train texts"]]  # fmt: skip
    long, size = max(map(len, ids)), args["batch"]
    labels = torch.tensor([i + [-100] * (long - len(i)) for i in ids], device=device)
    model.float()
    if args["frozen encoder"]:
        model.encoder.requires_grad_(False)
    learn = [p for p in model.parameters() if p.requires_grad]
    report["weights that learn"] = sum(p.numel() for p in learn)
    adam = torch.optim.AdamW(learn, args["rate"], weight_decay=args["decay"], fused=True)
    total = steps or args["epochs"] * (len(ids) // size)
    rate = torch.optim.lr_scheduler.LambdaLR(adam, _pace(total, args["warm"]))
    rng, order = torch.Generator(device).manual_seed(seed), np.random.default_rng(seed)
    torch.manual_seed(seed)

    keep = worker.checkpoint()

    def score() -> list[float]:
        model.eval()
        right, edits, length = 0, 0, 0
        options = {**reader.options, "output_scores": False}
        with torch.inference_mode(), torch.autocast(device, torch.bfloat16):
            for k in range(0, len(check), 64):
                part = check[k : k + 64].to(device).float() / 127.5 - 1
                made = model.generate(part, **options).sequences
                texts = words.batch_decode(made, skip_special_tokens=True)
                for a, t in zip(texts, wanted[k : k + 64], strict=True):
                    s = dates.score(t, a.strip())
                    right += bool(s.date)
                    edits += sum(s.digit_edits)
                    length += s.digit_length
        return [right / len(check), edits / length]

    best: dict[str, Any] = {"right": -1.0}
    done, first = 0, 1
    if found := keep.load_file():
        old = _take_up(found, model, adam, rate, rng, order)
        report["curve"], best, done = old["curve"], old["best"], old["done"]
        first = len(report["curve"])  # row 0 is before training
        report["taken up after epochs"] = [*old["taken up"], first - 1]
        print(f"goes on after epoch {first - 1}, step {done}", flush=True)
    else:
        report["curve"] = [] if steps else [[0, None, *score()]]
    clock = time.perf_counter()
    for epoch in range(first, args["epochs"] + 1):
        model.train()
        losses, turn = [], order.permutation(len(ids))
        for k in range(0, len(ids) - size + 1, size):
            loss = torch.zeros((), device=device)
            for part in np.split(turn[k : k + size], args["parts"]):  # what memory allows
                use = torch.from_numpy(part)
                shown = _varied(x[use].to(device).float() / 127.5 - 1, rng)
                with torch.autocast(device, torch.bfloat16):
                    one = model(pixel_values=shown, labels=labels[use.to(device)],
                                interpolate_pos_encoding=True).loss / args["parts"]  # fmt: skip
                one.backward()
                loss += one.detach()
            torch.nn.utils.clip_grad_norm_(learn, 1.0)
            adam.step()
            rate.step()
            adam.zero_grad(set_to_none=True)
            losses.append(loss)
            done += 1
            if steps and done == 3:  # the first steps are slow
                torch.cuda.synchronize()
                clock = time.perf_counter()
            if done == steps:
                torch.cuda.synchronize()
                report["cells per s"] = (done - 3) * size / (time.perf_counter() - clock)
                report["GPU MiB"] = round(torch.cuda.max_memory_allocated() / 2**20)
                report["losses"] = [float(v) for v in losses]
                return {}
        row = [epoch, float(torch.stack(losses).mean()), *score()]
        report["curve"].append(row)
        print(row, f"{time.perf_counter() - begun:.0f} s", flush=True)
        if row[2] > best["right"]:
            state = {n: v.half().cpu().clone() for n, v in model.state_dict().items()}
            best = {"right": row[2], "epoch": epoch, "state": state}
        _keep_state(keep, model, adam, rate, rng, order, {
            "curve": report["curve"], "best": best, "done": done,
            "taken up": report.get("taken up after epochs", [])})  # fmt: skip
    if device == "cuda":
        report["GPU MiB"] = round(torch.cuda.max_memory_allocated() / 2**20)
    report["train s"] = round(time.perf_counter() - begun, 1)
    report["kept epoch"] = best["epoch"]
    kept: dict[str, Any] = best["state"]
    return kept


def blended(published: Mapping[str, Any], trained: Mapping[str, Any], share: float) -> Any:  # noqa: ANN401
    """Weights on the way from published (0) to trained (1). Whole numbers stay as published."""
    return {n: v + share * (trained[n].to(v) - v) if v.is_floating_point() else v
            for n, v in published.items()}  # fmt: skip


def blend_into(model: Any, published: Mapping[str, Any], trained: Mapping[str, Any],  # noqa: ANN401
               share: float) -> None:  # fmt: skip
    """`blended`, one tensor at a time, so that no third copy of the weights is ever held."""
    own = model.state_dict()
    for n, v in published.items():
        full = {n: v.float() if v.is_floating_point() else v}
        own[n].copy_(blended(full, trained, share)[n])


def tune(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    import torch

    from htr_tables import readers

    name = args["reader"]

    def loaded(variant: str) -> readers.TrOCR:
        readers.load.cache_clear()  # one at a time
        torch.cuda.empty_cache()
        made = readers.load(name, variant)
        assert isinstance(made, readers.TrOCR)
        return made

    report: dict[str, Any] = {"gpu": worker.gpu_name(), "reads": []}
    state: dict[str, Any] = {}
    if args["epochs"]:
        guide = loaded("guided month day").options["prefix_allowed_tokens_fn"]
        report["first sign"] = guide.first
        state = _train(loaded(""), guide.first, args, seed, report)
    if state:
        data = io.BytesIO()
        torch.save(state, data)
        folder = Path(os.environ["HTR_EXPERIMENT"]) / "files" / os.environ["HTR_JOB"]
        write_bytes_whole(folder / "weights.bin", data.getvalue())
        worker.persist["checkpoint"]()
    if args.get("blend"):  # with weights kept by an earlier run, checked by hash
        where = args["blend"]
        file = Path(os.environ["HTR_EXPERIMENT"]).parent / where["file"]
        report["weights"] = file_hash(file)
        trained = torch.load(file, map_location="cuda", weights_only=True)
        base = {n: v.clone() for n, v in loaded("").model.state_dict().items()}
        if "share" in where:
            state = blended(base, trained, where["share"])
    for one in args["reads"]:  # by the same program as the published weights
        ready = loaded(one["variant"])
        for share in args.get("blend", {}).get("shares", [None]):
            if share is not None:
                blend_into(ready.model, base, trained, share)
            elif state:
                ready.model.load_state_dict(state)
            made = {**one, **reading.read_cells({**one, "reader": name}, seed)}
            report["reads"].append(made if share is None else made | {"share": share})
    return report


def learn(args: Mapping[str, Any], seed: int) -> dict[str, Any]:
    """Sprint 1.5.13: the decoder learns from one set of cells after another, always from the
    published weights and for as many steps. The encoder is frozen, so it sees each cell once."""
    import torch
    from transformers.modeling_outputs import BaseModelOutput

    from htr_tables import readers

    reader, begun = readers.load(args["reader"]), time.perf_counter()
    assert isinstance(reader, readers.TrOCR)
    model, words, device = reader.model, reader.processor.tokenizer, reader.device
    known = model.generation_config
    model.config.decoder_start_token_id = known.decoder_start_token_id
    model.config.pad_token_id = known.pad_token_id

    def seen(where: Mapping[str, Any]) -> Any:  # noqa: ANN401
        x, made = _inputs(where, where["pages"], reader.processor), []
        with torch.inference_mode():
            for k in range(0, len(x), 64):
                part = (x[k : k + 64].to(device).float() / 127.5 - 1).to(model.dtype)
                out = model.encoder(pixel_values=part, interpolate_pos_encoding=True)
                made.append(out.last_hidden_state.half())
        return torch.cat(made)

    pool, judged = seen(args["pool"]), [seen(j) for j in args["judged"]]
    start = args["first sign"]
    ids = [[start, *words(t, add_special_tokens=False).input_ids, known.eos_token_id]
           for t in args["texts"]]  # fmt: skip
    long, size = max(map(len, ids)), args["batch"]
    labels = torch.tensor([i + [-100] * (long - len(i)) for i in ids], device=device)
    model.encoder.requires_grad_(False)
    model.float()
    kept = {n: v.cpu().clone() for n, v in model.state_dict().items() if "encoder." not in n[:8]}
    learns = [p for p in model.parameters() if p.requires_grad]
    report: dict[str, Any] = {"gpu": worker.gpu_name(), "seen s": time.perf_counter() - begun,
                              "sets": {}}  # fmt: skip
    options = {k: v for k, v in reader.options.items() if k != "interpolate_pos_encoding"}
    options["output_scores"] = False
    for name, chosen in args["sets"].items():
        clock = time.perf_counter()
        if clock - begun > args["last start"]:  # what is booked must not run out
            break
        model.load_state_dict(kept, strict=False)
        adam = torch.optim.AdamW(learns, args["rate"], weight_decay=args["decay"], fused=True)
        total = args["steps"]
        rate = torch.optim.lr_scheduler.LambdaLR(adam, _pace(total, args["warm"]))
        order, turn = np.random.default_rng(seed), np.zeros(0, int)
        torch.manual_seed(seed)
        model.train()
        losses = []
        for _ in range(total):
            while len(turn) < size:
                turn = np.r_[turn, order.permutation(chosen)]
            use, turn = torch.as_tensor(turn[:size], device=device), turn[size:]
            with torch.autocast("cuda", torch.bfloat16):
                loss = model(encoder_outputs=BaseModelOutput(pool[use].float()),
                             labels=labels[use]).loss  # fmt: skip
            loss.backward()
            torch.nn.utils.clip_grad_norm_(learns, 1.0)
            adam.step()
            rate.step()
            adam.zero_grad(set_to_none=True)
            losses.append(loss.detach())
        model.eval()
        said = []
        with torch.inference_mode(), torch.autocast("cuda", torch.bfloat16):
            for some in judged:
                texts: list[str] = []
                for k in range(0, len(some), 128):
                    out = model.generate(encoder_outputs=BaseModelOutput(some[k : k + 128].float()),
                                         **options).sequences  # fmt: skip
                    texts += words.batch_decode(out, skip_special_tokens=True)
                said.append([t.strip() for t in texts])
        end = float(torch.stack(losses[-20:]).mean())
        report["sets"][name] = {"said": said, "loss at the end": end}
        print(name, len(chosen), f"{time.perf_counter() - clock:.0f} s", flush=True)
    report["GPU MiB"] = round(torch.cuda.max_memory_allocated() / 2**20)
    return report
