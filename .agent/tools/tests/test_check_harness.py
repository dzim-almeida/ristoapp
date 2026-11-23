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


def test_docs_requires_a_readme_at_the_root_of_every_module(repo):
    write(repo, ".agent/docs/ok/README.md")
    write(repo, ".agent/docs/_shared/learn/README.md")  # _shared is not a module
    write(repo, ".agent/docs/bad/learn/README.md")  # a sub-folder README does not count
    write(repo, ".agent/docs/empty/SUMMARY.md")

    found = messages(check_harness.check_docs(repo))

    assert found == [
        "[docs] .agent/docs/bad: module has no README.md at its root",
        "[docs] .agent/docs/empty: module has no README.md at its root",
    ]


def test_docs_accepts_every_allowed_subfolder(repo):
    write(repo, ".agent/docs/m/README.md")
    for folder in sorted(check_harness.DOC_MODULE_DIRS):
        write(repo, f".agent/docs/m/{folder}/x.md")

    assert check_harness.check_docs(repo) == []


def test_docs_flags_a_module_split_into_sub_modules_again(repo):
    write(repo, ".agent/docs/m/README.md")
    write(repo, ".agent/docs/m/process/SUMMARY.md")
    write(repo, ".agent/docs/m/batch/ACORDO.md")

    found = messages(check_harness.check_docs(repo))

    assert len(found) == 2
    assert all(f.startswith("[docs] .agent/docs/m: unexpected folder '") for f in found)
    assert any("'batch'" in f for f in found) and any("'process'" in f for f in found)


# ------------------------------------------------------------------------ changelogs


def test_changelogs_flags_only_a_changelog_above_the_limit(repo):
    write(repo, ".agent/docs/ok/CHANGELOG.md", "x\n" * check_harness.MAX_CHANGELOG_LINES)
    write(repo, ".agent/docs/big/CHANGELOG.md", "x\n" * (check_harness.MAX_CHANGELOG_LINES + 1))

    found = messages(check_harness.check_changelogs(repo))

    assert len(found) == 1
    assert ".agent/docs/big/CHANGELOG.md" in found[0] and "rotate_changelogs.py" in found[0]


# ---------------------------------------------------------------------------- specs


def spec(repo: Path, relative: str, status: str | None) -> None:
    header = "# Spec\n\n| Campo | Valor |\n|---|---|\n" + (f"| Status | {status} |\n" if status else "") + "| Camada | Backend |\n"
    write(repo, f".agent/specs/{relative}", header)


def test_specs_accepts_consistent_specs_and_ignores_a_spec_without_a_status_row(repo):
    spec(repo, "m/completed/SPEC-01-A.md", "Concluída (2026-10-01) — revisão 2")
    spec(repo, "m/SPEC-02-B.md", "Backlog")
    spec(repo, "active/SPEC-03-C.md", "Em andamento")
    spec(repo, "m/completed/SPEC-04-D.md", None)

    assert check_harness.check_specs(repo) == []


def test_specs_flags_a_completed_spec_that_is_not_marked_done_and_the_reverse(repo):
    spec(repo, "m/completed/SPEC-01-A.md", "Em andamento")
    spec(repo, "m/SPEC-02-B.md", "Concluída (2026-10-01)")

    found = messages(check_harness.check_specs(repo))

    assert sorted(found) == [
        "[specs] .agent/specs/m/SPEC-02-B.md: has Status Concluída but is not in completed/",
        "[specs] .agent/specs/m/completed/SPEC-01-A.md: is in completed/ but its Status is 'Em andamento'",
    ]


def test_specs_checks_the_situacao_column_of_the_module_index(repo):
    write(
        repo,
        ".agent/specs/m/README.md",
        "| Spec | Arquivo | Situação |\n|---|---|---|\n"
        "| 01 | [a](./completed/SPEC-01-A.md) | Concluída |\n"
        "| 02 | [b](./completed/SPEC-02-B.md) | Backlog |\n"
        "| 03 | [c](./SPEC-03-C.md) | Concluída |\n"
        "| 04 | [d](./SPEC-04-D.md) | Backlog |\n",
    )

    found = messages(check_harness.check_specs(repo))

    assert found == [
        "[specs] .agent/specs/m/README.md:4: links a completed spec but Situação is not Concluída",
        "[specs] .agent/specs/m/README.md:5: says Concluída but the spec is not in completed/",
    ]


def test_specs_ignores_an_index_without_a_situacao_column(repo):
    write(
        repo,
        ".agent/specs/m/README.md",
        "| Spec | Arquivo | Camada |\n|---|---|---|\n| 01 | [a](./completed/SPEC-01-A.md) | Backend |\n",
    )

    assert check_harness.check_specs(repo) == []


# ----------------------------------------------------------------------- environment


SKILL = ".agent/skills/environment/SKILL.md"


def environment_learning(repo: Path, name: str, tipo: str, module: str = "_shared") -> None:
    write(repo, f".agent/docs/{module}/learn/{name}", LEARNING.replace("armadilha", tipo))


def test_environment_flags_a_missing_skill(repo):
    found = messages(check_harness.check_environment(repo))

    assert found == ["[environment] .agent/skills/environment/SKILL.md: file does not exist"]


def test_environment_requires_every_shared_environment_learning_to_be_linked(repo):
    environment_learning(repo, "2026-10-08-linked.md", "ambiente")
    environment_learning(repo, "2026-10-08-missing.md", "ambiente")
    environment_learning(repo, "2026-10-08-trap.md", "armadilha")  # other Tipo: not required
    environment_learning(repo, "2026-10-08-other.md", "ambiente", module="m")  # other module: not required
    write(repo, SKILL, "| x | [a](../../docs/_shared/learn/2026-10-08-linked.md) |\n")

    found = messages(check_harness.check_environment(repo))

    assert found == [f"[environment] {SKILL}: does not link the environment learning 2026-10-08-missing.md"]


def test_environment_accepts_a_link_with_an_anchor(repo):
    environment_learning(repo, "2026-10-08-linked.md", "ambiente")
    write(repo, SKILL, "[a](../../docs/_shared/learn/2026-10-08-linked.md#x)\n")

    assert check_harness.check_environment(repo) == []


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


# ---------------------------------------------------------------------- learnings

LEARNING = """# Title with `thing`

- **Data:** 2026-10-08
- **Módulo:** m
- **Tipo:** armadilha

## Contexto
c

## Aprendizado
a

## Como aplicar
h
"""


def learning(repo: Path, name: str = "2026-10-08-a.md", text: str = LEARNING, module: str = "m") -> Path:
    return write(repo, f".agent/docs/{module}/learn/{name}", text)


def test_learnings_accepts_a_conforming_learning_and_ignores_the_index(repo):
    learning(repo)
    write(repo, ".agent/docs/m/learn/README.md", "# index\n")

    assert check_harness.check_learnings(repo) == []


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("# Title with `thing`\n", "Title without hash\n", "first line must be the '# ' title"),
        ("- **Tipo:** armadilha\n", "", "missing field 'Tipo'"),
        ("## Como aplicar\nh\n", "", "missing section '## Como aplicar'"),
        ("armadilha", "testes · frontend", "Tipo 'testes · frontend' is not one of:"),
        ("2026-10-08\n- **Módulo", "2026-10-09\n- **Módulo", "does not match the file name date 2026-10-08"),
        ("- **Módulo:** m", "- **Módulo:** other", "does not match the folder 'm'"),
    ],
)
def test_learnings_flags_each_format_problem(repo, old, new, expected):
    assert old in LEARNING
    learning(repo, text=LEARNING.replace(old, new))

    found = messages(check_harness.check_learnings(repo))

    assert len(found) == 1 and expected in found[0]


def test_learnings_flags_a_file_name_without_a_date_and_a_learning_that_is_too_long(repo):
    learning(repo, name="no-date.md")
    learning(repo, name="2026-10-08-long.md", text=LEARNING + "x\n" * check_harness.MAX_LEARNING_LINES)

    found = messages(check_harness.check_learnings(repo))

    assert any("must start with YYYY-MM-DD-" in m for m in found)
    assert any("lines, the limit is" in m for m in found)


def test_learnings_flags_two_learnings_sharing_a_term_in_the_title_as_duplicates(repo):
    first = LEARNING.replace("# Title with `thing`", "# Host without `VITE_API_BASE_URL` gets 404")
    second = LEARNING.replace("# Title with `thing`", "# `VITE_API_BASE_URL` missing: API goes to Vite").replace(
        "2026-10-08", "2026-10-14"
    )
    learning(repo, name="2026-10-08-a.md", text=first)
    learning(repo, name="2026-10-14-b.md", text=second)

    found = messages(check_harness.check_learnings(repo))

    assert len(found) == 1
    assert "share VITE_API_BASE_URL" in found[0] and "merge them" in found[0]


def test_learnings_does_not_compare_titles_across_folders(repo):
    learning(repo, name="2026-10-08-a.md", module="m")
    learning(repo, name="2026-10-08-a.md", module="n", text=LEARNING.replace("**Módulo:** m", "**Módulo:** n"))

    assert check_harness.check_learnings(repo) == []


# ------------------------------------------------------------------------ codemap


@pytest.fixture
def mapped(repo, monkeypatch):
    """A repository whose CODEMAP maps its only code folder, docs module and specs module."""
    monkeypatch.setattr(check_harness, "CODE_DIRS", ("backend/src/core",))
    write(repo, ".agent/docs/core/SUMMARY.md")
    write(repo, ".agent/specs/core/README.md")
    write(
        repo,
        ".agent/CODEMAP.md",
        "| `core` | `backend/src/core/` | `.agent/docs/core/` | `.agent/specs/core/` |\n",
    )
    return repo


def test_codemap_accepts_a_complete_map(mapped):
    assert check_harness.check_codemap(mapped) == []


def test_codemap_flags_a_missing_file(repo):
    found = messages(check_harness.check_codemap(repo))

    assert found == ["[codemap] .agent/CODEMAP.md: file does not exist"]


def test_codemap_flags_a_cited_path_that_does_not_exist(mapped):
    text = (mapped / ".agent/CODEMAP.md").read_text() + "| `x` | `backend/src/gone/` |\n"
    write(mapped, ".agent/CODEMAP.md", text)

    found = messages(check_harness.check_codemap(mapped))

    assert found == ["[codemap] .agent/CODEMAP.md: cites `backend/src/gone` but it does not exist"]


def test_codemap_flags_a_new_code_folder_docs_module_and_specs_module_left_out(mapped, monkeypatch):
    monkeypatch.setattr(check_harness, "CODE_DIRS", ("backend/src/core", "backend/src/modules/*"))
    write(mapped, "backend/src/modules/billing/router.py")
    write(mapped, ".agent/docs/billing/README.md")
    write(mapped, ".agent/specs/billing/README.md")
    write(mapped, ".agent/specs/active/SPEC-01.md")  # active/ is not a module
    write(mapped, ".agent/docs/_shared/learn/README.md")  # _shared is not a module

    found = messages(check_harness.check_codemap(mapped))

    assert sorted(found) == [
        "[codemap] .agent/CODEMAP.md: does not map `.agent/docs/billing`",
        "[codemap] .agent/CODEMAP.md: does not map `.agent/specs/billing`",
        "[codemap] .agent/CODEMAP.md: does not map `backend/src/modules/billing`",
    ]


def test_codemap_counts_a_subfolder_as_covering_its_parent(mapped):
    write(mapped, ".agent/docs/core/process/SUMMARY.md")
    write(
        mapped,
        ".agent/CODEMAP.md",
        "`backend/src/core/` `.agent/docs/core/process/` `.agent/specs/core/`\n",
    )

    assert check_harness.check_codemap(mapped) == []


# --------------------------------------------------------------------------- cli


def test_main_exits_zero_when_clean_and_one_with_findings(repo, capsys):
    assert check_harness.main(["--root", str(repo), "--check", "active", "--check", "links"]) == 0
    assert "Harness OK" in capsys.readouterr().out

    write(repo, ".agent/docs/b.md", "[gone](./gone.md)\n")

    assert check_harness.main(["--root", str(repo), "--check", "links"]) == 1
    assert "broken link" in capsys.readouterr().out


# ------------------------------------------------------------ the real repository


@pytest.mark.parametrize("check", sorted(check_harness.CHECKS))
def test_the_real_repository_is_clean(check):
    """Every check must stay green on the real repository."""
    findings = check_harness.CHECKS[check](REPO)

    assert messages(findings) == []
