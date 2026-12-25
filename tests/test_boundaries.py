"""Who may import whom. One place for the rules that keep truth out of methods, studies out of the
library, and heavy or paid packages out of a plain import."""

import ast
import subprocess
import sys
from functools import cache
from importlib.util import resolve_name
from pathlib import Path

import pytest

SOURCE = Path(__file__).parents[1] / "src" / "htr_tables"
FILES = {p.relative_to(SOURCE).with_suffix("").as_posix(): p for p in SOURCE.rglob("*.py")}
LIBRARY = sorted(n for n in FILES if "/" not in n and n != "__init__")
TRUTH = {"truth", "benchmark", "metrics", "cell_truth", "cell_metrics", "page2013", "splits"}
SOURCES = {"ledger", "profiles", "fields", "roteman"}  # what is known about one archive


@cache
def imports(name: str) -> frozenset[str]:
    """Modules of this package as in `FILES`, others by their first name. Late imports count."""
    found = set()
    for node in ast.walk(ast.parse(FILES[name].read_text(encoding="utf-8"))):
        named = [a.name for a in node.names] if isinstance(node, ast.Import) else []
        if isinstance(node, ast.ImportFrom):
            package = "htr_tables" + (".experiments" if "/" in name else "")
            base = resolve_name("." * node.level + (node.module or ""), package)
            named = [f"{base}.{a.name}" for a in node.names]
        for full in named:
            parts = full.split(".")
            if parts[0] != "htr_tables":
                found.add(parts[0])
            else:
                if len(parts) > 1 and (
                    parts[1] == "experiments" or f"experiments/{parts[1]}" in FILES
                ):
                    found.add("experiments")
                found |= {"/".join(parts[1:k]) for k in (2, 3, 4)} & FILES.keys()
    return frozenset(found - {name})


def reached(name: str) -> set[str]:
    seen, todo = set(), [name]
    while todo:
        for other in imports(todo.pop()) - seen:
            seen.add(other)
            todo += [other] if other in FILES else []
    return seen


def test_the_library_never_imports_a_study() -> None:
    for name in [*LIBRARY, "__init__"]:
        assert not [m for m in imports(name) if m.startswith("experiments")], name


def test_no_module_reaches_itself() -> None:
    assert [n for n in FILES if n in reached(n)] == []


def test_nothing_builds_on_an_oracle_but_other_oracles() -> None:
    for name in FILES:
        if not name.endswith("_oracle"):
            assert not [m for m in imports(name) if m.endswith("_oracle")], name
    assert "experiments/oracle_study" not in set().union(*map(imports, FILES))


@pytest.mark.parametrize(
    ("method", "allowed"),
    [
        ("rulings", {"contracts"}),
        ("baselines", {"contracts", "rulings"}),
        ("layouts", {"contracts", "rulings", "baselines"}),
        ("joint_retrieval", {"contracts", "rulings", "baselines", "layouts"}),
        ("consensus", {"contracts", "layouts", "joint_retrieval"}),
        # `metrics` pairs the answers of two methods with each other here, never with the truth.
        ("routing", {"baselines", "consensus", "contracts", "joint_retrieval", "layouts",
                     "metrics"}),
    ],
)  # fmt: skip
def test_methods_import_only_what_they_may(method: str, allowed: set[str]) -> None:
    assert imports(method) & FILES.keys() <= allowed


@pytest.mark.parametrize("method", ["fusion", "partition", "bands"])
def test_methods_do_not_name_the_annotation(method: str) -> None:
    assert not imports(method) & (TRUTH | {"forms"})
    text = FILES[method].read_text(encoding="utf-8")
    assert "truths" not in text and "GroundTruth" not in text


def test_general_methods_know_no_source() -> None:
    """What is measured as zero-shot must not be able to look up a form or a register."""
    # Studies of that one ledger. In `ledger_dates` the zero-shot networks get its pictures only.
    # `publish` copies finished results of every source and takes part in no method.
    users = SOURCES | {f"experiments/{n}" for n in ("gallery", "ledger_dates", "ledger_figures",
                                                    "publish")}  # fmt: skip
    for name in FILES.keys() - users:
        assert not imports(name) & SOURCES, name


def test_only_the_cloud_modules_import_modal() -> None:
    assert {n for n in FILES if "modal" in imports(n)} == {
        "experiments/cloud_data", "experiments/modal_app"}  # fmt: skip


@pytest.mark.slow
def test_the_library_loads_without_studies_and_heavy_packages() -> None:
    """As from the wheel, which holds no studies. Only `segmenter` is a network and needs torch."""
    heavy = ["torch", "transformers", "onnxruntime", "modal", "duckdb", "pypdf", "matplotlib"]
    names = [n for n in LIBRARY if n != "segmenter"]
    code = f"""if True:
        import importlib, sys
        for name in {names}:
            importlib.import_module("htr_tables." + name)
        loaded = sorted({{"htr_tables.experiments", *{heavy}}} & set(sys.modules))
        print(*loaded)"""
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert (done.returncode, done.stdout.strip()) == (0, ""), done.stderr


@pytest.mark.slow
def test_studies_answer_to_their_old_names() -> None:
    """Saved results and frozen protocols use them."""
    import pickle

    import htr_tables.cell_study as old

    from htr_tables.experiments import cell_study as new

    assert old is new
    assert pickle.loads(b"chtr_tables.reading_study\nTarget\n.").__name__ == "Target"
    with pytest.raises(ModuleNotFoundError):
        import htr_tables.no_such_study  # noqa: F401
    done = subprocess.run(
        [sys.executable, "-m", "htr_tables.cloud", "plan", "smoke"],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert "1 jobs on local" in done.stdout, done.stderr


def test_processes_fit_in_free_memory(monkeypatch):
    from htr_tables.experiments import common

    assert common.free_memory() > 0
    monkeypatch.setattr(common, "free_memory", lambda: 4 * 10**9)
    assert (common.at_once(8), common.at_once(5, 1.3), common.at_once(8, 9)) == (8, 2, 1)
