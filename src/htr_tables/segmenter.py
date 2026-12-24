"""M6: small networks that mark column lines on a page. The only module that needs PyTorch.

U-Net from scratch (M6a) or on a ResNet-18 trained on ImageNet (M6b). Three maps come out: any
column line, left side and right side of a table. Targets are drawn from the annotated lines after
the page has been bent and shifted, on the same device, so nothing thin is ever resampled.
"""

import hashlib
import io
import math
import os
import random
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

try:
    import torch
    import torch.nn.functional as nnf
    from torch import Tensor, nn
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise ModuleNotFoundError("Install htr-tables[neural] to use segmenter") from exc

from htr_tables.separators import CHANNELS, LINE, TALL, WEIGHTS, WIDE, found_lines

QUIET = 6.0  # pixels past a line where silence begins
LEAST = (0.3, 0.4, 0.5, 0.6)  # support that a line needs, tried at every validation


@dataclass(frozen=True)
class M6Params:
    encoder: str = "scratch"  # or resnet18
    target: str = "soft"  # or binary
    width: int = 24  # channels of the first level, from scratch
    sigma: float = 2.0  # soft target: spread sideways, pixels
    half: float = 1.5  # binary target: half width, pixels
    positive: float = 8.0  # weight of line pixels in the cross-entropy
    rate: float = 1e-3
    batch: int = 8
    epochs: int = 40
    patience: int = 8  # validations without gain before stopping
    every: int = 2  # epochs between validations
    augment: bool | str = True  # as in the pilot; "mild" for the weaker one; "rows": not mirrored
    most_seconds: float = 1200.0


# --- networks ------------------------------------------------------------------------------------


def _block(a: int, b: int) -> nn.Sequential:
    return nn.Sequential(
        nn.Conv2d(a, b, 3, padding=1, bias=False), nn.BatchNorm2d(b), nn.ReLU(True),
        nn.Conv2d(b, b, 3, padding=1, bias=False), nn.BatchNorm2d(b), nn.ReLU(True),
    )  # fmt: skip


class Decoder(nn.Module):
    """Nearest upsampling: it has a repeatable gradient on a GPU, bilinear has not."""

    def __init__(self, sizes: Sequence[int]) -> None:
        super().__init__()
        self.steps = nn.ModuleList(
            _block(a + b, b) for a, b in zip(sizes[:0:-1], sizes[-2::-1], strict=True)
        )

    def forward(self, levels: list[Tensor]) -> Tensor:
        x = levels[-1]
        for step, skip in zip(self.steps, levels[-2::-1], strict=True):
            x = step(torch.cat([nnf.interpolate(x, scale_factor=2.0, mode="nearest"), skip], 1))
        return x


class Scratch(nn.Module):
    def __init__(self, width: int) -> None:
        super().__init__()
        sizes = [width, 2 * width, 4 * width, 8 * width, 8 * width]
        self.down = nn.ModuleList(
            _block(a, b) for a, b in zip([CHANNELS, *sizes[:-1]], sizes, strict=True)
        )
        self.up = Decoder(sizes)
        self.head = nn.Conv2d(width, 3, 1)

    def forward(self, x: Tensor) -> Tensor:
        levels: list[Tensor] = []
        for k, step in enumerate(self.down):
            x = step(nnf.max_pool2d(x, 2) if k else x)
            levels.append(x)
        return self.head(self.up(levels))


class Pretrained(nn.Module):
    """ResNet-18 sees the page at half size and below; a thin layer keeps the full size."""

    def __init__(self, weights: Path | None) -> None:
        super().__init__()
        from torchvision.models import resnet18

        net = resnet18(weights=None)
        if weights:
            from safetensors.torch import load_file

            if hashlib.sha256(weights.read_bytes()).hexdigest() != WEIGHTS[weights.name]:
                raise ValueError(f"{weights.name}: not the file that was approved")
            net.load_state_dict(load_file(weights))
        self.full = _block(CHANNELS, 16)
        self.stem = nn.Sequential(net.conv1, net.bn1, net.relu)
        self.layers = nn.ModuleList(
            [nn.Sequential(net.maxpool, net.layer1), net.layer2, net.layer3, net.layer4]
        )
        self.up = Decoder([16, 64, 64, 128, 256, 512])
        self.head = nn.Conv2d(16, 3, 1)

    def forward(self, x: Tensor) -> Tensor:
        levels = [self.full(x), self.stem((x - 0.449) / 0.226)]  # grey ImageNet scale
        for layer in self.layers:
            levels.append(layer(levels[-1]))
        return self.head(self.up(levels))


def network(params: M6Params, folder: Path | None = None) -> nn.Module:
    """`folder` holds the pretrained weights; without it a ResNet starts from nothing."""
    if params.encoder == "scratch":
        net: nn.Module = Scratch(params.width)
    elif params.encoder == "resnet18":
        net = Pretrained(folder / next(iter(WEIGHTS)) if folder else None)
    else:
        raise ValueError(f"unknown encoder: {params.encoder}")
    # Lines are rare: begin by saying no nearly everywhere.
    head: Any = net.head
    nn.init.constant_(head.bias, -4.0)
    return net


def encoder_weights(net: nn.Module) -> list[nn.Parameter]:
    if isinstance(net, Pretrained):
        return [*net.stem.parameters(), *net.layers.parameters()]
    return []


# --- pages and targets ---------------------------------------------------------------------------


def pad_rows(rows: Sequence[np.ndarray]) -> Tensor:
    """Lines of several pages in one block; role -1 is no line."""
    most = max((len(r) for r in rows), default=0)
    block = np.zeros((len(rows), max(1, most), 5), np.float32)
    block[:, :, 4] = -1
    for k, r in enumerate(rows):
        block[k, : len(r)] = r
    return torch.from_numpy(block)


def draw_targets(rows: Tensor, params: M6Params) -> tuple[Tensor, Tensor]:
    """Maps of the lines and a weight per pixel. A ruling often goes on beyond its table, where
    the annotation is silent: pixels just above and below a line do not count."""
    n, m, _ = rows.shape
    y = (torch.arange(TALL, device=rows.device) + 0.5) / TALL
    x = torch.arange(WIDE, device=rows.device) + 0.5
    x0, y0, x1, y1, role = (rows[..., k, None] for k in range(5))
    centre = (x0 + (x1 - x0) * (y - y0) / (y1 - y0).clamp(min=1e-3)) * WIDE  # page, line, row
    real = (role >= 0) & (role < 3)  # 3 and 4: silent after, or before, this line
    on, near = (y >= y0) & (y <= y1) & real, (y >= y0 - 0.05) & (y <= y1 + 0.05) & real
    maps = torch.zeros(n, 3, TALL, WIDE, device=rows.device)
    weight = torch.ones(n, 1, TALL, WIDE, device=rows.device)
    for k in range(m):  # one line of every page at a time, to spare memory
        away = (x - centre[:, k, :, None]).abs()
        if params.target == "soft":
            line = torch.exp(-0.5 * (away / params.sigma) ** 2)
        else:
            line = (away <= params.half).float()
        line = line * on[:, k, :, None]
        maps[:, LINE] = torch.maximum(maps[:, LINE], line)
        for side in (1, 2):
            this = line * (role[:, k, :, None] == side)
            maps[:, side] = torch.maximum(maps[:, side], this)
        silent = near[:, k, :, None] & ~on[:, k, :, None] & (away <= 4)
        weight[:, 0].masked_fill_(silent, 0.0)
        if (role[:, k] >= 3).any():
            beyond, kind = x - centre[:, k, :, None], role[:, k, :, None]
            quiet = ((kind == 3) & (beyond > QUIET)) | ((kind == 4) & (beyond < -QUIET))
            weight[:, 0].masked_fill_(quiet, 0.0)
    return maps, weight


def distort(
    pages: Tensor, rows: Tensor, gen: torch.Generator, mirror: bool = True
) -> tuple[Tensor, Tensor]:
    """What scans of old forms do: skew, scale, uneven light, faded lines, ink from the other
    side, stains, blur and noise. Works on pages from 0 to 1 and moves the lines along."""
    n, device = len(pages), pages.device

    def draw(low: float, high: float, *shape: int) -> Tensor:
        return low + (high - low) * torch.rand(n, *shape, device=device, generator=gen)

    def chance(p: float) -> Tensor:
        return (torch.rand(n, device=device, generator=gen) < p).float().view(n, 1, 1, 1)

    # Page out to page in: x_in = a x + s (y - 1/2) + b, y_in = c y + d. Shares of the page.
    a, c = draw(0.88, 1.1), draw(0.9, 1.1)
    s = draw(-0.025, 0.025)
    b, d = 0.5 - 0.5 * a + draw(-0.04, 0.04), 0.5 - 0.5 * c + draw(-0.04, 0.04)
    x = (torch.arange(WIDE, device=device) + 0.5) / WIDE
    y = (torch.arange(TALL, device=device) + 0.5) / TALL
    across = a.view(n, 1, 1) * x + s.view(n, 1, 1) * (y.view(1, -1, 1) - 0.5) + b.view(n, 1, 1)
    along = (c.view(n, 1, 1) * y.view(1, -1, 1) + d.view(n, 1, 1)).expand(n, TALL, WIDE)
    grid = torch.stack([across * 2 - 1, along * 2 - 1], -1)
    pages = nnf.grid_sample(pages, grid, mode="bilinear", padding_mode="border",
                            align_corners=False)  # fmt: skip
    moved = rows.clone()
    for k in (0, 2):
        moved[..., k + 1] = (rows[..., k + 1] - d[:, None]) / c[:, None]
        lean = s[:, None] * (moved[..., k + 1] - 0.5)
        moved[..., k] = (rows[..., k] - b[:, None] - lean) / a[:, None]
    flip = (torch.rand(n, device=device, generator=gen) < 0.5) & mirror
    pages = torch.where(flip.view(n, 1, 1, 1), pages.flip(3), pages)
    turned = moved.clone()
    turned[..., 0], turned[..., 2] = 1 - moved[..., 0], 1 - moved[..., 2]
    role = moved[..., 4]
    turned[..., 4] = torch.where(role == 1, 2.0, torch.where(role == 2, 1.0, role))
    moved = torch.where(flip.view(n, 1, 1), turned, moved)

    def cloud(tall: int, wide: int) -> Tensor:
        small = torch.rand(n, 1, tall, wide, device=device, generator=gen)
        return nnf.interpolate(small, (TALL, WIDE), mode="bilinear", align_corners=False)

    other = pages.flip(3).roll(1, 0)  # another page, seen through the paper
    through = chance(0.3) * draw(0.05, 0.3, 1, 1, 1)
    pages = torch.minimum(pages, 1 - through * (1 - other))
    faded = chance(0.5) * draw(0.2, 0.8, 1, 1, 1) * (cloud(6, 8) > 0.6).float()
    paper = nnf.avg_pool2d(pages, (1, 31), 1, (0, 15), count_include_pad=False)
    pages = pages + faded * (paper - pages).clamp(min=0)
    light = 1 - chance(0.5) * draw(0, 0.4, 1, 1, 1) * cloud(3, 4)
    pages = (pages * light).clamp(1e-3, 1) ** draw(0.6, 1.6, 1, 1, 1)
    soft = nnf.avg_pool2d(pages, 3, 1, 1, count_include_pad=False)
    pages = torch.where(chance(0.25) > 0, soft, pages)
    noise = torch.randn(pages.shape, device=device, generator=gen)
    return (pages + draw(0, 0.05, 1, 1, 1) * noise).clamp(0, 1), moved


def mild(pages: Tensor, rows: Tensor, gen: torch.Generator) -> tuple[Tensor, Tensor]:
    """Weaker than `distort`: half a degree, 3% of scale, slight perspective, uneven light, some
    fading, gaps in single lines, a trace of blur and noise. No mirror and no other page."""
    n, device = len(pages), pages.device

    def draw(low: float, high: float, *shape: int) -> Tensor:
        return low + (high - low) * torch.rand(n, *shape, device=device, generator=gen)

    def chance(p: float) -> Tensor:
        return (torch.rand(n, device=device, generator=gen) < p).float().view(n, 1, 1, 1)

    def cloud(tall: int, wide: int) -> Tensor:
        small = torch.rand(n, 1, tall, wide, device=device, generator=gen)
        return nnf.interpolate(small, (TALL, WIDE), mode="bilinear", align_corners=False)

    # Page out to page in: x_in - 1/2 = (a + p v)(x - 1/2) + s v + b, y_in - 1/2 = c v + d, with
    # v = y - 1/2. Lines bend by less than a tenth of a pixel.
    a, c, p = draw(0.97, 1.03, 1), draw(0.97, 1.03, 1), draw(-0.01, 0.01, 1)
    s, b, d = draw(-0.006, 0.006, 1), draw(-0.01, 0.01, 1), draw(-0.01, 0.01, 1)
    x = (torch.arange(WIDE, device=device) + 0.5) / WIDE - 0.5
    v = (torch.arange(TALL, device=device) + 0.5) / TALL - 0.5
    across = (a + p * v)[..., None] * x + (s * v + b)[..., None]
    along = (c * v + d)[..., None].expand(n, TALL, WIDE)
    pages = nnf.grid_sample(pages, torch.stack([across, along], -1) * 2, mode="bilinear",
                            padding_mode="border", align_corners=False)  # fmt: skip
    moved = rows.clone()
    for k in (0, 2):
        at = (rows[..., k + 1] - 0.5 - d) / c
        moved[..., k + 1] = at + 0.5
        moved[..., k] = (rows[..., k] - 0.5 - s * at - b) / (a + p * at) + 0.5
    paper = nnf.avg_pool2d(pages, (1, 31), 1, (0, 15), count_include_pad=False)
    faded = chance(0.3) * draw(0.2, 0.5, 1, 1, 1) * (cloud(6, 8) > 0.7).float()
    # Gaps: every fifth line, on half of the pages, is missing over 3 to 12% of the height.
    m = rows.shape[1]
    first = draw(0, 1, m, 1) - 0.5
    gone = (v >= first) & (v <= first + draw(0.03, 0.12, m, 1)) & (moved[..., 4:] >= 0)
    gone = gone & (draw(0, 1, m, 1) < 0.2) & (chance(0.5)[:, 0] > 0)
    slope = (moved[..., 2] - moved[..., 0]) / (moved[..., 3] - moved[..., 1]).clamp(min=1e-3)
    for k in range(m):  # one line of every page at a time, to spare memory
        centre = moved[:, k, :1] + slope[:, k, None] * (v + 0.5 - moved[:, k, 1:2]) - 0.5
        hole = gone[:, k, :, None] & ((x - centre[..., None]).abs() * WIDE <= 3)
        faded = torch.maximum(faded, hole[:, None].float())
    pages = pages + faded * (paper - pages).clamp(min=0)
    light = 1 - chance(0.5) * draw(0, 0.2, 1, 1, 1) * cloud(3, 4)
    pages = (pages * light).clamp(1e-3, 1) ** draw(0.85, 1.2, 1, 1, 1)
    soft = nnf.avg_pool2d(pages, 3, 1, 1, count_include_pad=False)
    pages = torch.lerp(pages, soft, chance(0.25) * draw(0, 0.33, 1, 1, 1))
    noise = torch.randn(pages.shape, device=device, generator=gen)
    return (pages + draw(0, 0.02, 1, 1, 1) * noise).clamp(0, 1), moved


def loss_of(out: Tensor, maps: Tensor, weight: Tensor, positive: float) -> Tensor:
    """Cross-entropy with more weight on lines, and an overlap term that ignores their rarity."""
    point = nnf.binary_cross_entropy_with_logits(out, maps, reduction="none")
    point = (point * weight * (1 + (positive - 1) * maps)).mean()
    p, dims = out.sigmoid() * weight, (0, 2, 3)
    overlap = (2 * (p * maps).sum(dims) + 1) / ((p * p).sum(dims) + (maps * maps).sum(dims) + 1)
    return point + 1 - overlap.mean()


# --- training ------------------------------------------------------------------------------------


@dataclass
class Pages:
    images: Tensor  # 8 bits, on the device
    rows: list[np.ndarray]
    sizes: list[tuple[int, int]]

    def batch(self, which: Sequence[int]) -> Tensor:
        at = torch.as_tensor(list(which), device=self.images.device)
        return self.images[at].float() / 255


def heats(net: nn.Module, pages: Pages, batch: int = 8) -> np.ndarray:
    """Heat maps as 8 bits."""
    net.eval()
    found, device = [], pages.images.device
    with torch.no_grad(), torch.autocast(device.type, torch.float16, device.type == "cuda"):
        for k in range(0, len(pages.images), batch):
            out = net(pages.batch(range(k, min(len(pages.images), k + batch))))
            found.append((out.float().sigmoid() * 255).round().byte().cpu().numpy())
    return np.concatenate(found) if found else np.zeros((0, 3, TALL, WIDE), np.uint8)


def line_f1(net: nn.Module, pages: Pages) -> tuple[float, float]:
    """Best F1 of single lines over the thresholds, and the threshold."""
    total = np.zeros((len(LEAST), 3))
    for heat, rows, size in zip(heats(net, pages), pages.rows, pages.sizes, strict=True):
        total += found_lines(heat[LINE] / 255, rows, size, LEAST)
    f1 = 2 * total[:, 0] / np.maximum(1, total[:, 1] + total[:, 2])
    return float(f1.max()), LEAST[int(f1.argmax())]


def seed_all(seed: int) -> None:
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.backends.cudnn.benchmark = False
    torch.use_deterministic_algorithms(True, warn_only=True)


def train(
    params: M6Params, pages: Pages, check: Pages, seed: int, folder: Path | None = None,
    save: Callable[[bytes], None] = lambda state: None, kept: bytes | None = None,
    note: Callable[[dict[str, Any]], None] = lambda row: None, save_every: float = 60.0,
    judge: Callable[[nn.Module, Pages], tuple[float, float]] | None = None,
    begin: dict[str, Tensor] | None = None,
) -> tuple[nn.Module, dict[str, Any]]:  # fmt: skip
    """Best network by line F1 on `check`, and the course of training. Goes on from `kept`.

    `judge` replaces the measure on `check`. `begin` holds weights of an earlier network.
    """
    seed_all(seed)
    device = pages.images.device
    fast = device.type == "cuda"
    net = network(params, folder)
    if begin:
        net.load_state_dict(begin)
    net = net.to(device)
    early = {id(p) for p in encoder_weights(net)}
    groups = [
        {"params": [p for p in net.parameters() if id(p) not in early], "lr": params.rate},
        {"params": [p for p in net.parameters() if id(p) in early], "lr": params.rate / 4},
    ]
    best_rate = [params.rate, params.rate / 4]
    adam = torch.optim.AdamW([g for g in groups if g["params"]], weight_decay=1e-2)
    scaler = torch.amp.GradScaler(device.type, enabled=fast)
    gen = torch.Generator(device).manual_seed(seed)
    steps = max(1, len(pages.images) // params.batch)
    state: dict[str, Any] = {"epoch": 0, "best": -1.0, "best epoch": 0, "least": 0.5,
                             "curve": [], "seconds": 0.0, "net": None}  # fmt: skip
    if kept:
        data = torch.load(io.BytesIO(kept), map_location=device, weights_only=True)
        net.load_state_dict(data["now"])
        adam.load_state_dict(data["adam"])
        scaler.load_state_dict(data["scaler"])
        gen.set_state(data["gen"].cpu())
        state = data["state"]
    began_at, before, start, saved = state["epoch"], state["seconds"], time.time(), time.time()
    end = "all epochs"
    for epoch in range(began_at, params.epochs):
        net.train()
        order = np.random.default_rng((seed, epoch)).permutation(len(pages.images))
        total = torch.zeros((), device=device)
        for step in range(steps):
            done = (epoch + step / steps) / params.epochs
            share = min(1.0, done * params.epochs) * 0.5 * (1 + math.cos(math.pi * done))
            for group, rate in zip(adam.param_groups, best_rate, strict=False):
                group["lr"] = rate * max(0.01, share)
            which = order[step * params.batch : (step + 1) * params.batch].tolist()
            x, rows = pages.batch(which), pad_rows([pages.rows[k] for k in which]).to(device)
            if params.augment:
                if params.augment == "mild":
                    x, rows = mild(x, rows, gen)
                else:
                    x, rows = distort(x, rows, gen, mirror=params.augment != "rows")
            maps, weight = draw_targets(rows, params)
            with torch.autocast(device.type, torch.float16, fast):
                out = net(x)
            loss = loss_of(out.float(), maps, weight, params.positive)
            adam.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(adam)
            nn.utils.clip_grad_norm_(net.parameters(), 5.0)
            scaler.step(adam)
            scaler.update()
            total += loss.detach()
        mean = float(total) / steps
        if not math.isfinite(mean):
            raise FloatingPointError(f"loss is not a number in epoch {epoch + 1}")
        row = {"epoch": epoch + 1, "of": params.epochs, "loss": round(mean, 5)}
        spent = before + time.time() - start
        last = epoch + 1 == params.epochs or spent > params.most_seconds
        if (epoch + 1) % params.every == 0 or last:
            f1, least = (judge or line_f1)(net, check)
            row |= {"line F1": round(f1, 4), "support": least}
            if f1 > state["best"]:
                weights = {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
                state |= {"best": f1, "best epoch": epoch + 1, "least": least, "net": weights}
        row["seconds"] = round(before + time.time() - start, 1)
        state["curve"].append(row)
        state |= {"epoch": epoch + 1, "seconds": before + time.time() - start}
        note(row)
        if time.time() - saved > save_every:
            data = io.BytesIO()
            torch.save({"now": net.state_dict(), "adam": adam.state_dict(), "state": state,
                        "scaler": scaler.state_dict(), "gen": gen.get_state()}, data)  # fmt: skip
            save(data.getvalue())
            saved = time.time()
        if epoch + 1 - state["best epoch"] >= params.patience * params.every:
            end = "no gain"
            break
        if last and epoch + 1 < params.epochs:
            end = "out of time"
            break
    net.load_state_dict(state["net"])
    report = {k: v for k, v in state.items() if k != "net"} | {
        "ended": end, "began at epoch": began_at, "steps per epoch": steps,
        "params": asdict(params), "weights": sum(p.numel() for p in net.parameters()),
        "device": torch.cuda.get_device_name() if fast else "CPU",
        "peak GPU memory MB": round(torch.cuda.max_memory_allocated() / 1e6) if fast else 0,
    }  # fmt: skip
    return net, report
