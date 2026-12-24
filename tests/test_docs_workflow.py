"""The docs workflow checker passes on this repository and catches each class of fault."""

import shutil
from pathlib import Path

import pytest

from scripts import check_docs_workflow as checker

ROOT = Path(__file__).resolve().parents[1]
SPRINT = "docs/sprints/tables/1.0-repository-foundation.md"


@pytest.fixture
def repo(tmp_path):
    """A copy of the workflow docs, safe to break."""
    for name in (
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        "README.md",
        "LICENSE",
        "NOTICE",
        "pyproject.toml",
    ):
        shutil.copy(ROOT / name, tmp_path / name)
    for folder in (".claude", "docs", "scripts", "src", "tests"):
        shutil.copytree(ROOT / folder, tmp_path / folder)
    return tmp_path


def _edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def test_repository_passes():
    errors, counts = checker.check(ROOT)
    assert errors == []
    assert counts["skills"] == 5
    assert counts["sprints"] >= 1


def test_copy_passes(repo):
    assert checker.check(repo)[0] == []


def _errors(repo):
    return "\n".join(checker.check(repo)[0])


def test_broken_link(repo):
    _edit(
        repo / "docs/agents/CONTINUITY.md", "# Continuity\n", "# Continuity\n[gone](missing.md)\n"
    )
    assert "broken link -> missing.md" in _errors(repo)


def test_crlf(repo):
    path = repo / "docs" / "sprints" / "ROADMAP.md"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert "CRLF" in _errors(repo)


def test_invalid_status(repo):
    _edit(repo / SPRINT, "| Status | `", "| Status | `DONE_ISH` `")
    assert "invalid Status" in _errors(repo)


def test_invalid_delivery_target(repo):
    _edit(repo / SPRINT, "| Delivery target | `local`", "| Delivery target | `prod`")
    assert "invalid Delivery target" in _errors(repo)


def test_unregistered_sprint(repo):
    shutil.copy(repo / SPRINT, repo / "docs/sprints/tables/1.1-next-step.md")
    assert "does not link tables/1.1-next-step.md" in _errors(repo)


def test_duplicate_sprint_id(repo):
    dup = repo / "docs/sprints/tables/1.0-duplicate.md"
    shutil.copy(repo / SPRINT, dup)
    _edit(
        repo / "docs/sprints/README.md",
        "](tables/1.0-repository-foundation.md)",
        "](tables/1.0-repository-foundation.md) [d](tables/1.0-duplicate.md)",
    )
    assert "Duplicate sprint ID '1.0'" in _errors(repo)


def test_project_folder_mismatch(repo):
    _edit(repo / SPRINT, "| Project | `tables`", "| Project | `other`")
    assert "!= folder 'tables'" in _errors(repo)


def test_shim_must_import_agents(repo):
    (repo / "GEMINI.md").write_text("Gemini instructions\n", encoding="utf-8", newline="\n")
    assert "GEMINI.md must exist and import @AGENTS.md" in _errors(repo)


def test_missing_sprint_operation(repo):
    _edit(repo / ".claude/skills/sprint/SKILL.md", "| `history` |", "| `past` |")
    assert "operation 'history'" in _errors(repo)


def test_unlisted_skill(repo):
    skill = repo / ".claude/skills/extra/SKILL.md"
    skill.parent.mkdir()
    skill.write_text("---\nname: extra\ndescription: x\n---\n", encoding="utf-8", newline="\n")
    assert "does not list .claude/skills/extra/SKILL.md" in _errors(repo)


def test_empty_project_folder(repo):
    (repo / "docs/sprints/empty").mkdir()
    assert "Empty project sprint directory" in _errors(repo)


def test_missing_required_skill(repo):
    shutil.rmtree(repo / ".claude/skills/experiment")
    assert "Missing .claude/skills/experiment/SKILL.md" in _errors(repo)


def test_adr_must_be_complete_and_listed(repo):
    adr = repo / "docs/adr/0099-new.md"
    adr.write_text("# ADR 0099\n\n- **Status:** x\n", encoding="utf-8", newline="\n")
    found = _errors(repo)
    assert "docs/adr/README.md does not link 0099-new.md" in found
    assert "0099-new.md: missing field 'Limitations'" in found


def test_unlisted_experiment(repo):
    (repo / "docs/experiments/e1-x.md").write_text("x\n", encoding="utf-8", newline="\n")
    assert "docs/experiments/README.md does not link e1-x.md" in _errors(repo)


def test_continuity_stays_short_and_complete(repo):
    path = repo / "docs/agents/CONTINUITY.md"
    _edit(path, "- **Blockers:**", "- **Problems:**")
    path.write_text(path.read_text(encoding="utf-8") + "- x\n" * 40, encoding="utf-8", newline="\n")
    found = _errors(repo)
    assert "missing field 'Blockers'" in found
    assert "longer than" in found


def test_model_card_without_a_field(repo):
    _edit(repo / "docs/models/cards/m0.md", "- **Ablations:** ", "- **Ablations:**\n")
    assert "cards/m0.md: missing or empty field 'Ablations'" in _errors(repo)


def test_model_card_outside_the_registry(repo):
    shutil.copy(repo / "docs/models/cards/m0.md", repo / "docs/models/cards/m9.md")
    assert "model-registry.md does not link m9.md" in _errors(repo)


def test_model_documents_are_required(repo):
    (repo / "docs/models/failure-taxonomy.md").unlink()
    assert "Missing docs/models/failure-taxonomy.md" in _errors(repo)


def test_numbers_of_the_model_documents_are_those_of_the_results():
    from htr_tables import model_docs

    assert model_docs.stale() == []
    assert {p.stem for p in model_docs.parts() if p.parent.name == "cards"} == {
        p.stem for p in (ROOT / "docs/models/cards").glob("*.md")
    }
    with pytest.raises(ValueError, match="expected one part"):
        model_docs.filled("no marks", "results", "x")
