"""The checker of the workflow documents catches each class of fault, on a small made project.

This repository itself is checked by the step `docs-workflow` of `scripts/verify.py`.
"""

import shutil
from pathlib import Path

import pytest

from scripts import check_docs_workflow as checker

ROOT = Path(__file__).resolve().parents[1]
SPRINT = "docs/sprints/demo/1.0-first.md"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


@pytest.fixture
def repo(tmp_path):
    """The least that passes, built from the lists of the checker."""
    fields = lambda names: "".join(f"- **{n}:** x\n" for n in names)  # noqa: E731
    sprint = "".join(
        f"| {k} | `{v}` |\n"
        for k, v in (("Project", "demo"), ("Status", "VERIFIED"), ("Delivery target", "local"),
                     ("Confidence", "VERIFIED"))
    )  # fmt: skip
    files = {
        "AGENTS.md": " ".join(f"**{m}**" for m in checker.WORK_MODES),
        "CLAUDE.md": "@AGENTS.md\n",
        "GEMINI.md": "@AGENTS.md\n",
        ".claude/skills/README.md": "".join(
            f"`.claude/skills/{s}/SKILL.md`\n" for s in checker.REQUIRED_SKILLS
        ),
        **{f"docs/sprints/{n}": "x\n" for n in checker.REQUIRED_SPRINT_DOCS},
        "docs/sprints/README.md": "[first](demo/1.0-first.md)\n",
        SPRINT: sprint,
        "docs/adr/README.md": "[one](0001-one.md)\n",
        "docs/adr/0001-one.md": fields(checker.ADR_FIELDS),
        "docs/experiments/README.md": "none\n",
        "docs/agents/CONTINUITY.md": fields(checker.CONTINUITY_FIELDS),
        **{f"docs/models/{n}": "x\n" for n in checker.MODEL_DOCS},
        "docs/models/model-registry.md": "[M0](cards/m0.md)\n",
        "docs/models/cards/m0.md": fields(checker.CARD_FIELDS)
        + "**Evidence:** x\nHeld-out test: x\n<!-- generated: results -->\n1\n<!-- end -->\n",
    }
    for skill in checker.REQUIRED_SKILLS:
        files[f".claude/skills/{skill}/SKILL.md"] = (
            f"---\nname: {skill}\ndescription: x\n---\n"
            + "".join(f"| `{o}` |\n" for o in checker.SPRINT_OPERATIONS)
        )
    for name, text in files.items():
        write(tmp_path / name, text)
    return tmp_path


def errors(repo: Path) -> str:
    return "\n".join(checker.check(repo)[0])


def test_the_small_project_passes(repo):
    assert errors(repo) == ""


@pytest.mark.parametrize(
    ("file", "old", "new", "expected"),
    [
        ("docs/agents/CONTINUITY.md", "x\n", "[gone](missing.md)\n", "broken link -> missing.md"),
        ("docs/sprints/ROADMAP.md", "x\n", "x\r\n", "CRLF"),
        (SPRINT, "| Status | `", "| Status | `DONE_ISH` `", "invalid Status"),
        (SPRINT, "`local`", "`prod`", "invalid Delivery target"),
        (SPRINT, "| Project | `demo`", "| Project | `other`", "!= folder 'demo'"),
        ("GEMINI.md", "@AGENTS.md", "Gemini", "GEMINI.md must exist and import @AGENTS.md"),
        (".claude/skills/sprint/SKILL.md", "| `history` |", "| `past` |", "operation 'history'"),
        ("docs/adr/0001-one.md", "**Limitations:**", "", "missing field 'Limitations'"),
        ("docs/adr/README.md", "(0001-one.md)", "", "does not link 0001-one.md"),
        ("docs/agents/CONTINUITY.md", "**Blockers:**", "", "missing field 'Blockers'"),
        ("docs/agents/CONTINUITY.md", "x\n", "x\n\n\n\n\n", "longer than"),
        ("docs/models/cards/m0.md", "**Ablations:** x", "**Ablations:**", "field 'Ablations'"),
        ("docs/models/cards/m0.md", "results -->\n1\n", "results -->\n", "not generated"),
        ("docs/models/model-registry.md", "(cards/m0.md)", "", "does not link m0.md"),
    ],
)
def test_a_changed_document_is_caught(repo, file, old, new, expected):
    path = repo / file
    text = path.read_bytes().decode()
    assert old in text
    path.write_bytes(text.replace(old, new).encode())
    assert expected in errors(repo)


@pytest.mark.parametrize(
    ("file", "expected"),
    [
        (".claude/skills/experiment/SKILL.md", "Missing .claude/skills/experiment/SKILL.md"),
        ("docs/models/failure-taxonomy.md", "Missing docs/models/failure-taxonomy.md"),
        (SPRINT, "Empty project sprint directory"),
    ],
)
def test_a_missing_document_is_caught(repo, file, expected):
    (repo / file).unlink()
    assert expected in errors(repo)


@pytest.mark.parametrize(
    ("like", "file", "expected"),
    [
        (SPRINT, "docs/sprints/demo/1.1-next.md", "does not link demo/1.1-next.md"),
        (SPRINT, "docs/sprints/demo/1.0-again.md", "Duplicate sprint ID '1.0'"),
        (".claude/skills/sprint/SKILL.md", ".claude/skills/extra/SKILL.md", "does not list"),
        ("GEMINI.md", "docs/experiments/e1-x.md", "README.md does not link e1-x.md"),
    ],
)
def test_an_unlisted_document_is_caught(repo, like, file, expected):
    (repo / file).parent.mkdir(exist_ok=True)
    shutil.copy(repo / like, repo / file)
    assert expected in errors(repo)


@pytest.mark.regression
def test_numbers_of_the_model_documents_are_those_of_the_results():
    pytest.importorskip("matplotlib")
    from htr_tables.experiments import model_docs

    assert model_docs.stale() == []
    assert {p.stem for p in model_docs.parts() if p.parent.name == "cards"} == {
        p.stem for p in (ROOT / "docs/models/cards").glob("*.md")
    }
    with pytest.raises(ValueError, match="expected one part"):
        model_docs.filled("no marks", "results", "x")
