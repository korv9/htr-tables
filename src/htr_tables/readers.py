"""Pretrained readers of handwriting, by pinned revision and checked hash. Reads, never trains.

lion  Riksarkivet, TrOCR large, letter by letter, Swedish
fin   Kansallisarkisto, TrOCR large, Finnish and Swedish
ctc   Kansallisarkisto, PP-OCRv6 medium with CTC, Finnish and Swedish
tab   Kansallisarkisto, TrOCR large for single cells of Finnish tables from the 1930s

No code from the model repositories is run: the first two are plain `transformers` classes, the
third is an ONNX graph, the fourth is like the first two. `torch` and `transformers` are imported
only when a network is loaded.
"""

import math
import os
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from htr_tables.files import file_hash

LONGEST = 32  # tokens; the longest date in the training split has 14 characters
LONG = 128  # for other text: a token of `lion` is one letter


@dataclass(frozen=True)
class Reader:
    repo: str
    revision: str
    licence: str
    files: dict[str, str]  # name: SHA-256


READERS = {
    "lion": Reader(
        "Riksarkivet/swedish-lion-trocr-large-handwritten-char",
        "211e6b9c155ff7744e5d189901543a6a78a34938", "CC-BY-4.0",
        {"added_tokens.json": "e6e8acfca69fdd42a316e7edeb108d3ad6f85aaaf26bf78529134f3cbce18106",
         "config.json": "6ad76ed8766a01ec82682b90000746db6cd5d36f69657ef6370a997b62d00c2a",
         "example_line_192_1024.jpg":
             "207ce13d4dab2fa0f616698d675c4bc20a20e8eab925d5b9f4e859e798d58931",
         "generation_config.json":
             "295c5356ba59b44d6733e5cf5e0ac62656b3a0284311e3f760540c3541f86e73",
         "model.safetensors": "2fa7a79193286ee728d6df6eb3c6b23c9e722b12f08199164357c7eea090b5a0",
         "preprocessor_config.json":
             "11b36ffe69787b569548ab68c6c6b6c873d867df9c0171efd85cb930bded5064",
         "processor_config.json":
             "1e38d5da6c6c36cf1dbce48a44b3ee73ab7fe592739de7f5018c52415fc2881c",
         "tokenizer_config.json":
             "cfda40c238bb287552f1809ec214e8265bd9e863bb922ecb393ff2f08e81b348"}),
    "fin": Reader(
        "Kansallisarkisto/multicentury-htr-model",
        "fe70dcf30a5856279c616b60271bc9c22d4d2ed6", "Apache-2.0",
        {"config.json": "10dca299378d3397b5c554dcf848c90e2db99cb2067eaf141feba6bcf5536d18",
         "generation_config.json":
             "7de2c697ba6f834dcd2ee62f7e6e34d7e9a7503b7ad1299bb5d9ce642b477c30",
         "merges.txt": "1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5",
         "preprocessor_config.json":
             "f139228ccdde5b385b6ec733b7334ab1f1b7b1977dfdcde5064276f32b398e49",
         "pytorch_model.bin": "a34010ddc9183d4a5cd4e1cab7a32642d3d1e00b9528beb771c5249e6688696f",
         "special_tokens_map.json":
             "8293ae960b0a0852d4d3813118030a1149a3ed9fe37bc2e1e7b3c2e62eb2d4b7",
         "tokenizer.json": "2f1a555a1ee93656b4e6f67aa75d492a843c225e5ef754bae24c36bd85851cd7",
         "tokenizer_config.json":
             "8e380dee1b43fa2eab3deac9efb8cc5cf128b6b721c3b47cff685ae024a77899",
         "vocab.json": "ed19656ea1707df69134c4af35c8ceda2cc9860bf2c3495026153a133670ab5e"}),
    "ctc": Reader(
        "Kansallisarkisto/multicentury-ppocrv6-medium",
        "01a6a5413959c8cff053e2aa60485de14b507f82", "Apache-2.0",
        {"inference.onnx": "a9d2b74c3ac08478fc31507ab03f84a818438d03d98d01e561d873f13e9a84ef",
         "inference.yml": "1f2b5249d592e19bd7f4c60f7fa40ac2dfc0331f749ceff8e79140e1f509dc1e"}),
    "tab": Reader(
        "Kansallisarkisto/tablecell-htr", "ff3b401a40508a3506ea342fe475191e93e2ec88", "MIT",
        {"config.json": "a8897c85f9a5201800cdd41871a3b34e6b2f1ad00fb845e18c13c57c2a96d038",
         "generation_config.json":
             "9775f268f43c0d40736f31987b5f965c1c80565ab43262fd4f1970fdb313f2c8",
         "merges.txt": "1ce1664773c50f3e0cc8842619a93edc4624525b728b188a9e0be33b7726adc5",
         "model.safetensors": "48625d788ccbd7af64b2af08d07027bf676d677fa819096874332a7a39a31bf4",
         "preprocessor_config.json":
             "88f73800cf47a61709906414dba6970168d361c5103cc63fd2762bee63d0daf8",
         "special_tokens_map.json":
             "8293ae960b0a0852d4d3813118030a1149a3ed9fe37bc2e1e7b3c2e62eb2d4b7",
         "tokenizer.json": "6e508d66ae84c27e485c39a00e34fda98dec30e0f94bfe08531d577ae5abd45d",
         "tokenizer_config.json":
             "c3064243d9588aa497fb3f572330458472dcfeebb13e02cf9404dd7f8d80bafe",
         "vocab.json": "ed19656ea1707df69134c4af35c8ceda2cc9860bf2c3495026153a133670ab5e"}),
}  # fmt: skip


@dataclass(frozen=True)
class Read:
    text: str
    confidence: float  # geometric mean of the chance of each token (`lion`, `fin`) or letter
    least: float  # the least sure of them


def models() -> Path:
    return Path(os.environ.get("HTR_MODELS", "models"))


def folder_of(name: str) -> Path:
    return models() / "readers" / f"{name}-{READERS[name].revision[:8]}"


def fetch(name: str) -> int:
    """Download what is missing at the pinned revision. A file with another hash is refused."""
    reader, got = READERS[name], 0
    for file, known in reader.files.items():
        target = folder_of(name) / file
        if target.exists() and file_hash(target) == known:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_name(target.name + ".part")
        url = f"https://huggingface.co/{reader.repo}/resolve/{reader.revision}/{file}"
        with urllib.request.urlopen(url, timeout=60) as source, part.open("wb") as out:
            while block := source.read(1 << 22):
                out.write(block)
        if file_hash(part) != known:
            part.unlink()
            raise ValueError(f"{name}: {file} is not the file that was approved")
        part.replace(target)
        got += 1
    return got


class Guide:
    """Lets a reader write one of the given texts and nothing else, or nothing at all.

    The texts say what may stand in a kind of cell, such as every day of a year. They come from
    the form and the calendar, never from a register or an annotation.
    """

    def __init__(self, texts: Sequence[str], tokenizer: Any, first: int, end: int) -> None:  # noqa: ANN401
        self.tree: dict[int, Any] = {}
        special = set(tokenizer.all_special_ids)
        for ids in tokenizer(list(texts), add_special_tokens=False).input_ids:
            at = self.tree
            for i in ids:
                at = at.setdefault(i, {})
            at[end] = {}
        self.special, self.end = special - {end}, end
        self.first = first if first in self.special else None

    def __call__(self, _: int, ids: Any) -> list[int]:  # noqa: ANN401
        at: dict[int, Any] | None = self.tree
        written = [i for i in ids.tolist()[1:] if i not in self.special]
        for i in written:
            at = at.get(i) if at else None
        if len(ids) == 1 and self.first is not None:  # some write a sign for the start
            return [self.first]
        return (list(at) + ([] if written else [self.end])) if at else [self.end]


class TrOCR:
    """The transformers. Half precision on a GPU."""

    def __init__(self, name: str, repeats: bool = False, beams: int = 1, layout: str = "",
                 state: dict[str, Any] | None = None,
                 longest: int = LONGEST) -> None:  # fmt: skip
        """`state`: weights already in memory, for a computer without room for the file."""
        import torch
        from transformers import AutoConfig, TrOCRProcessor, VisionEncoderDecoderModel

        self.torch, folder = torch, folder_of(name)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        kind = torch.float16 if self.device == "cuda" else torch.float32
        what: dict[str, Any] = {"dtype": kind}
        if state is not None:
            what |= {"config": AutoConfig.from_pretrained(folder), "state_dict": state}
        self.model = VisionEncoderDecoderModel.from_pretrained(
            folder if state is None else None, **what).to(self.device)  # fmt: skip
        self.model.eval()
        self.processor = TrOCRProcessor.from_pretrained(folder)
        size = self.processor.image_processor.size
        self.aspect = size["width"] / size["height"]
        self.options: dict[str, Any] = {
            "max_new_tokens": longest, "max_length": None, "num_beams": beams, "use_cache": True,
            "output_scores": True, "return_dict_in_generate": True,
            "interpolate_pos_encoding": True}  # fmt: skip
        if repeats:  # `fin` comes with a ban on repeating three tokens
            self.options["no_repeat_ngram_size"] = 0
        if layout:
            from htr_tables.date_norm import texts_of

            blank = np.full((size["height"], size["width"], 3), 255, np.uint8)
            with torch.inference_mode():
                made = self.model.generate(
                    self.prepared([blank]).to(self.device, kind), max_new_tokens=1,
                    max_length=None, interpolate_pos_encoding=True)  # fmt: skip
            self.options["prefix_allowed_tokens_fn"] = Guide(
                texts_of(layout), self.processor.tokenizer,
                int(made[0, -1]), self.model.generation_config.eos_token_id)  # fmt: skip

    def prepared(self, images: Sequence[np.ndarray]) -> Any:  # noqa: ANN401
        return self.processor(images=list(images), return_tensors="pt").pixel_values

    def read(self, images: Sequence[np.ndarray]) -> list[Read]:
        torch, pixels = self.torch, self.prepared(images)
        with torch.inference_mode():
            made = self.model.generate(pixels.to(self.device, self.model.dtype), **self.options)
            scores = self.model.decoder.compute_transition_scores(
                made.sequences, made.scores, getattr(made, "beam_indices", None),
                normalize_logits=True).float().cpu().numpy()  # fmt: skip
        ids = made.sequences.cpu().numpy()[:, -scores.shape[1] :]
        end = self.model.generation_config.eos_token_id
        texts = self.processor.batch_decode(made.sequences, skip_special_tokens=True)
        found = []
        for text, row, logs in zip(texts, ids, scores, strict=True):
            stop = np.flatnonzero(row == end)
            use = logs[: stop[0] + 1] if len(stop) else logs
            # `lion` marks its end and padding as ordinary tokens, so they are left in the text.
            clean = text.replace("<eos>", "").replace("<pad>", "").replace("<unk>", "").strip()
            found.append(Read(clean, float(np.exp(use.mean())), float(np.exp(use.min()))))
        return found


class CTC:
    """PP-OCRv6 as its makers prepare it: 96 pixels high, at least `WIDTH` wide, zeros after."""

    HEIGHT, WIDTH, WIDEST = 96, 1536, 3200

    def __init__(self, width: int = WIDTH, threads: int = 0) -> None:
        import onnxruntime
        import yaml

        if "HTR_DATA" in os.environ:  # on Modal: the CUDA libraries come with PyTorch
            import torch

            torch.cuda.empty_cache()  # what other readers have freed but PyTorch still holds
            onnxruntime.preload_dlls()

        folder, options = folder_of("ctc"), onnxruntime.SessionOptions()
        options.intra_op_num_threads = threads
        self.session = onnxruntime.InferenceSession(
            str(folder / "inference.onnx"), options,
            providers=[p for p in ("CUDAExecutionProvider", "CPUExecutionProvider")
                       if p in onnxruntime.get_available_providers()])  # fmt: skip
        if "HTR_DATA" in os.environ and "CUDA" not in self.session.get_providers()[0]:
            raise RuntimeError("the reader fell back to the processor on a paid GPU")
        self.width = width
        self.input = self.session.get_inputs()[0].name
        # `BaseLoader` keeps every letter a text: `~` is no null and `0` no number.
        config = yaml.load((folder / "inference.yml").read_text("utf-8"), yaml.BaseLoader)
        self.letters = ("", *config["PostProcess"]["character_dict"], " ")
        self.aspect = width / self.HEIGHT

    def prepared(self, images: Sequence[np.ndarray]) -> np.ndarray:
        wide = [min(self.WIDEST, math.ceil(self.HEIGHT * m.shape[1] / m.shape[0])) for m in images]
        out = np.zeros((len(images), 3, self.HEIGHT, max(self.width, *wide)), np.float32)
        for k, (made, w) in enumerate(zip(images, wide, strict=True)):
            small = cv2.resize(made[:, :, ::-1], (w, self.HEIGHT))
            out[k, :, :, :w] = small.astype(np.float32).transpose(2, 0, 1) / 127.5 - 1
        return out

    def read(self, images: Sequence[np.ndarray]) -> list[Read]:
        chance = self.session.run(None, {self.input: self.prepared(images)})[0]
        if chance.shape[2] != len(self.letters):
            raise ValueError(f"{chance.shape[2]} classes for {len(self.letters)} letters")
        return [collapse(p.argmax(1), p.max(1), self.letters) for p in chance]


def collapse(best: np.ndarray, chance: np.ndarray, letters: Sequence[str]) -> Read:
    """Greedy CTC: repeats become one letter, then blanks (0) go."""
    kept = np.r_[True, best[1:] != best[:-1]] & (best != 0)
    if not kept.any():
        return Read("", float(chance.mean()), float(chance.min()))
    sure = chance[kept]
    text = "".join(letters[k] for k in best[kept]).strip()
    return Read(text, float(np.exp(np.log(np.maximum(sure, 1e-9)).mean())), float(sure.min()))


@lru_cache(3)  # as many fit on one GPU
def load(name: str, variant: str = "") -> TrOCR | CTC:
    """Variants: `long` for text that is no date, `repeats` (no ban on repeated tokens),
    and `beams` of the transformers, and for
    `ctc` the least width in pixels. `guided <layout>` lets a transformer write dates only;
    `guided any` in every order."""
    if name == "ctc":
        return CTC(int(variant or CTC.WIDTH), int(os.environ.get("OMP_NUM_THREADS", "0")))
    if variant.startswith("guided "):
        return TrOCR(name, repeats=True, beams=4, layout=variant.removeprefix("guided "))
    if variant == "long":
        return TrOCR(name, longest=LONG)
    if variant == "free":  # as guided, without the guide
        return TrOCR(name, repeats=True, beams=4)
    return TrOCR(name, repeats=variant == "repeats", beams=4 if variant == "beams" else 1)
