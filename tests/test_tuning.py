"""A training that is cut off and taken up again must learn the same as one that was not."""

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")

from htr_tables.experiments import tuning, worker  # noqa: E402


class Words:
    def __call__(self, text: str, **_: object) -> SimpleNamespace:
        return SimpleNamespace(input_ids=[3 + int(c) for c in text])

    def batch_decode(self, rows, **_: object) -> list[str]:
        return ["".join(str(int(i) - 3) for i in r if i >= 3) for r in rows]


def reader() -> SimpleNamespace:
    torch.manual_seed(1)
    small = {"hidden_size": 16, "num_hidden_layers": 1, "num_attention_heads": 2}
    model = transformers.VisionEncoderDecoderModel(
        transformers.VisionEncoderDecoderConfig.from_encoder_decoder_configs(
            transformers.ViTConfig(**small, intermediate_size=16, image_size=16, patch_size=8),
            transformers.TrOCRConfig(vocab_size=13, d_model=16, decoder_layers=1, dropout=0.2,
                                     decoder_attention_heads=2, decoder_ffn_dim=16,
                                     cross_attention_hidden_size=16)))  # fmt: skip
    known = model.generation_config
    known.decoder_start_token_id, known.pad_token_id, known.eos_token_id = 2, 1, 2
    options = {"max_new_tokens": 4, "return_dict_in_generate": True}
    return SimpleNamespace(
        model=model, device="cpu", options=options, processor=SimpleNamespace(tokenizer=Words())
    )


ARGS = {"train": 24, "check": 8, "train texts": ["12", "345"] * 12, "check texts": ["12"] * 8,
        "batch": 4, "parts": 2, "frozen encoder": False, "rate": 1e-3, "decay": 0.01, "warm": 0.1,
        "epochs": 3}  # fmt: skip


def test_a_training_cut_off_learns_the_same(tmp_path: Path, monkeypatch) -> None:
    def pictures(_args, n: int, _processor):
        return torch.from_numpy(np.random.default_rng(n).integers(0, 255, (n, 3, 16, 16), np.uint8))

    monkeypatch.setattr(tuning, "_inputs", pictures)
    monkeypatch.setenv("HTR_EXPERIMENT", str(tmp_path))
    monkeypatch.setenv("HTR_JOB", "whole")
    straight: dict = {}
    wanted = tuning._train(reader(), 2, ARGS, 7, straight)

    monkeypatch.setenv("HTR_JOB", "cut")
    saves = []

    def lost() -> None:
        saves.append(1)
        if len(saves) == 2:
            raise KeyboardInterrupt

    monkeypatch.setitem(worker.persist, "checkpoint", lost)
    with pytest.raises(KeyboardInterrupt):
        tuning._train(reader(), 2, ARGS, 7, {})
    torch.manual_seed(99)  # another machine
    report: dict = {}
    made = tuning._train(reader(), 2, ARGS, 7, report)
    assert report["taken up after epochs"] == [2]
    assert report["curve"] == straight["curve"] and len(report["curve"]) == 4
    assert wanted.keys() == made.keys()
    assert all(torch.equal(v, made[n]) for n, v in wanted.items())


def test_a_large_checkpoint_that_was_cut_is_passed_over(tmp_path: Path) -> None:
    keep = worker.Checkpoint(tmp_path / "job")
    assert keep.load_file() is None
    for step in (1, 2, 3):
        keep.save_file(step, lambda path, n=step: path.write_bytes(bytes([n]) * 9) and None)
    files = sorted((tmp_path / "job").glob("*.bin"))
    assert len(files) == 2 and keep.load_file() == files[1]
    files[1].write_bytes(b"half")
    assert keep.load_file() == files[0]


def test_weights_mixed_in_place_are_those_of_the_plain_mix():
    import torch

    from htr_tables.experiments.tuning import blend_into, blended

    torch.manual_seed(0)
    model, other = torch.nn.Linear(4, 3).half(), torch.nn.Linear(4, 3).half()
    old = {n: v.clone() for n, v in model.state_dict().items()}
    for share in (0.25, 0.75, 1.0, 0.0):  # from the start each time, never from the last mix
        blend_into(model, old, other.state_dict(), share)
        right = blended({n: v.float() for n, v in old.items()}, other.state_dict(), share)
        assert all(torch.equal(v, right[n].half()) for n, v in model.state_dict().items())
