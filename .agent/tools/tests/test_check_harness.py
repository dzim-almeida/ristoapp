"""Tests of the Harness validator (`.agent/tools/check_harness.py`).

Each check is exercised on a tiny repository built in `tmp_path`: it must flag the problem and
must not flag what is legitimate. The last tests run the checks that are green on the real
repository, so a drift between a code folder and its README fails here.
"""

import importlib.util
import sys
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[1] / "check_harness.py"
REPO = TOOL.parents[2]

spec = importlib.util.spec_from_file_location("check_harness", TOOL)
check_harness = importlib.util.module_from_spec(spec)
sys.modules["check_harness"] = check_harness
spec.loader.exec_module(check_harness)

README_OK = """# `backend/src/core/` — Core

## Propósito
x

## Arquivos
| Entrada | Responsabilidade |
|---------|------------------|
| `config.py` | settings |

## Dependências
- nada

## Testes
`backend/tests/core/`

## Docs e specs
- nada
"""


def write(root: Path, relative: str, text: str = "") -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def messages(findings) -> list[str]:
    return [str(f) for f in findings]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A minimal, clean repository."""
    write(tmp_path, ".agent/AGENT.md", "# Agent\n")
    write(tmp_path, ".agent/specs/active/README.md", "# active\n")
    write(tmp_path, "backend/src/core/config.py", "x = 1\n")
    write(tmp_path, "backend/src/core/README.md", README_OK)
    return tmp_path


# ------------------------------------------------------------------------- links


def test_links_accepts_existing_and_ignores_external_anchor_template_and_code(repo):
    write(repo, ".agent/docs/a.md", "# a\n")
    write(
        repo,
        ".agent/docs/b.md",
        "[ok](./a.md) [web](https://example.com/x.md) [top](#section) [t]({{link:x}})\n"
        "`[inline](./missing.md)`\n"
        "```\n[fenced](./missing.md)\n```\n",
    )

    assert check_harness.check_links(repo) == []


def test_links_flags_a_broken_relative_link_with_its_line(repo):
    write(repo, ".agent/docs/b.md", "# b\n\nsee [gone](./gone.md#x)\n")

    found = messages(check_harness.check_links(repo))

    assert found == ["[links] .agent/docs/b.md:3: broken link to ./gone.md#x"]


def test_links_checks_the_code_readmes_too(repo):
    write(repo, "backend/src/core/README.md", README_OK + "\n[x](../../../.agent/nope.md)\n")

    assert any("nope.md" in m for m in messages(check_harness.check_links(repo)))


# ------------------------------------------------------------------------ active


def test_active_allows_zero_or_one_spec_and_ignores_the_readme(repo):
    assert check_harness.check_active(repo) == []

    write(repo, ".agent/specs/active/SPEC-01.md")

    assert check_harness.check_active(repo) == []


def test_active_flags_two_specs_in_progress(repo):
    write(repo, ".agent/specs/active/SPEC-01.md")
    write(repo, ".agent/specs/active/SPEC-02.md")

    found = messages(check_harness.check_active(repo))

    assert len(found) == 1 and "2 specs in progress" in found[0]


# ----------------------------------------------------------------------- indexes


def test_indexes_flags_a_learning_missing_from_the_index(repo):
    write(repo, ".agent/rules/README.md", "# rules\n")
    write(repo, ".agent/skills/README.md", "# skills\n")
    write(repo, ".agent/docs/m/learn/README.md", "| [a](./2026-01-01-a.md) |\n")
    write(repo, ".agent/docs/m/learn/2026-01-01-a.md")
    write(repo, ".agent/docs/m/learn/2026-01-02-b.md")

    found = messages(check_harness.check_indexes(repo))

    assert found == ["[indexes] .agent/docs/m/learn/README.md: does not link to 2026-01-02-b.md"]


def test_indexes_ignores_an_empty_learn_folder(repo):
    write(repo, ".agent/rules/README.md", "# rules\n")
    write(repo, ".agent/skills/README.md", "# skills\n")
    write(repo, ".agent/docs/m/learn/.gitkeep")

    assert check_harness.check_indexes(repo) == []


def test_indexes_flags_a_file_in_a_learn_folder_without_a_readme(repo):
    write(repo, ".agent/rules/README.md", "# rules\n")
    write(repo, ".agent/skills/README.md", "# skills\n")
    write(repo, ".agent/docs/m/learn/2026-01-01-a.md")

    found = messages(check_harness.check_indexes(repo))

    assert found == ["[indexes] .agent/docs/m/learn: folder has no README.md index"]


def test_indexes_checks_rules_skills_and_completed_specs(repo):
    write(repo, ".agent/rules/README.md", "[a](./a.md)\n")
    write(repo, ".agent/rules/a.md")
    write(repo, ".agent/rules/b.md")
    write(repo, ".agent/skills/README.md", "[s](./s/SKILL.md)\n")
    write(repo, ".agent/skills/s/SKILL.md")
    write(repo, ".agent/skills/t/SKILL.md")
    write(repo, ".agent/specs/m/README.md", "[one](./completed/SPEC-01.md)\n")
    write(repo, ".agent/specs/m/completed/SPEC-01.md")
    write(repo, ".agent/specs/m/completed/SPEC-02.md")

    found = messages(check_harness.check_indexes(repo))

    assert sorted(found) == [
        "[indexes] .agent/rules/README.md: does not link to b.md",
        "[indexes] .agent/skills/README.md: does not link to t",
        "[indexes] .agent/specs/m/README.md: does not link to completed/SPEC-02.md",
    ]


# ----------------------------------------------------------------------- modules


def test_modules_flags_a_table_row_pointing_to_a_missing_folder(repo):
    write(repo, ".agent/docs/auth/SUMMARY.md")
    write(
        repo,
        ".agent/AGENT.md",
        "| auth | `@/docs/auth/` | `@/specs/auth/` |\nplain text `@/docs/ignored/`\n",
    )

    found = messages(check_harness.check_modules(repo))

    assert found == ["[modules] .agent/AGENT.md:1: missing folder @/specs/auth/"]


# --------------------------------------------------------------------------- docs


def test_docs_requires_a_module_readme_or_a_real_submodule_readme(repo):
    write(repo, ".agent/docs/ok/README.md")
    write(repo, ".agent/docs/split/process/README.md")
    write(repo, ".agent/docs/_shared/learn/README.md")
    write(repo, ".agent/docs/bad/previews/README.md")  # a support folder does not count
    write(repo, ".agent/docs/empty/SUMMARY.md")

    found = messages(check_harness.check_docs(repo))

    assert sorted(found) == [
        "[docs] .agent/docs/bad: module has no README.md",
        "[docs] .agent/docs/empty: module has no README.md",
    ]


# ------------------------------------------------------------- code READMEs


@pytest.fixture
def code(tmp_path, monkeypatch):
    monkeypatch.setattr(check_harness, "CODE_DIRS", ("backend/src/core",))
    write(tmp_path, "backend/src/core/config.py")
    write(tmp_path, "backend/src/core/README.md", README_OK)
    return tmp_path


def test_code_readmes_accepts_a_complete_readme_and_ignores_tests_and_dunders(code):
    write(code, "backend/src/core/test_config.py")
    write(code, "backend/src/core/__init__.py")
    write(code, "backend/src/core/__pycache__/x.pyc")
    write(code, "backend/src/core/button.test.ts")
    write(code, "backend/src/core/button.stories.ts")

    assert check_harness.check_code_readmes(code) == []


def test_code_readmes_flags_a_folder_without_readme(code):
    (code / "backend/src/core/README.md").unlink()

    found = messages(check_harness.check_code_readmes(code))

    assert found == ["[code-readmes] backend/src/core: folder has no README.md"]


def test_code_readmes_flags_a_missing_section(code):
    text = README_OK.replace("## Testes\n`backend/tests/core/`\n\n", "")
    write(code, "backend/src/core/README.md", text)

    found = messages(check_harness.check_code_readmes(code))

    assert found == ["[code-readmes] backend/src/core/README.md: missing section '## Testes'"]


def test_code_readmes_flags_an_entry_the_readme_does_not_mention(code):
    write(code, "backend/src/core/errors.py")
    write(code, "backend/src/core/database/base.py")

    found = messages(check_harness.check_code_readmes(code))

    assert sorted(found) == [
        "[code-readmes] backend/src/core/README.md: '## Arquivos' does not mention `database`",
        "[code-readmes] backend/src/core/README.md: '## Arquivos' does not mention `errors.py`",
    ]


def test_code_readmes_flags_a_listed_entry_that_no_longer_exists(code):
    text = README_OK.replace("| `config.py` | settings |", "| `config.py` | settings |\n| `old.py`, `gone/` | stale |")
    write(code, "backend/src/core/README.md", text)

    found = messages(check_harness.check_code_readmes(code))

    assert sorted(found) == [
        "[code-readmes] backend/src/core/README.md: lists `gone` but it does not exist",
        "[code-readmes] backend/src/core/README.md: lists `old.py` but it does not exist",
    ]


def test_code_readmes_accepts_a_row_that_groups_several_entries(code):
    write(code, "backend/src/core/BaseA/BaseA.vue")
    write(code, "backend/src/core/BaseB/BaseB.vue")
    text = README_OK.replace("| `config.py` | settings |", "| `config.py` | settings |\n| `BaseA`, `BaseB/` | group |")
    write(code, "backend/src/core/README.md", text)

    assert check_harness.check_code_readmes(code) == []


def test_code_dirs_expands_the_star_pattern(tmp_path, monkeypatch):
    monkeypatch.setattr(check_harness, "CODE_DIRS", ("backend/src/modules/*",))
    write(tmp_path, "backend/src/modules/auth/router.py")
    write(tmp_path, "backend/src/modules/team/router.py")
    write(tmp_path, "backend/src/modules/__pycache__/x.pyc")

    names = [p.name for p in check_harness.code_dirs(tmp_path)]

    assert names == ["auth", "team"]


# --------------------------------------------------------------------------- cli


def test_main_exits_zero_when_clean_and_one_with_findings(repo, capsys):
    assert check_harness.main(["--root", str(repo), "--check", "active", "--check", "links"]) == 0
    assert "Harness OK" in capsys.readouterr().out

    write(repo, ".agent/docs/b.md", "[gone](./gone.md)\n")

    assert check_harness.main(["--root", str(repo), "--check", "links"]) == 1
    assert "broken link" in capsys.readouterr().out


# ------------------------------------------------------------ the real repository


@pytest.mark.parametrize("check", ["active", "modules", "indexes", "code-readmes"])
def test_the_real_repository_is_clean(check):
    """Checks that must stay green. `links` and `docs` are not here yet: see the README of tools/."""
    findings = check_harness.CHECKS[check](REPO)

    assert messages(findings) == []
