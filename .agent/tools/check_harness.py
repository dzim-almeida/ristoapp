#!/usr/bin/env python3
"""Structural validator for the RistoApp Harness (`.agent/`) and the code READMEs.

Standard library only, so it runs anywhere with Python 3.11+ (no `uv sync` needed).

Checks (run all by default, or pick with `--check`):

* ``links``        relative Markdown links in the Harness resolve to existing files.
* ``active``       at most one spec lives in ``specs/active/``.
* ``indexes``      every file of ``rules/``, ``skills/``, ``learn/`` and ``specs/<module>/``
                   is linked from the README that indexes its folder.
* ``modules``      the module table of ``AGENT.md`` points to docs/specs folders that exist.
* ``docs``         every ``docs/<module>/`` has a ``README.md`` at its root and only the allowed
                   sub-folders (``_shared`` is exempt).
* ``learnings``    every learning of ``docs/**/learn/`` follows ``rules/session-learnings.md`` §3
                   (title, fields, sections, size) and no two of one folder look like duplicates.
* ``changelogs``   no ``docs/<module>/CHANGELOG.md`` is longer than the limit; older entries move to
                   ``archive/CHANGELOG.md`` with ``tools/rotate_changelogs.py``.
* ``specs``        a spec's ``Status`` header and the ``Situação`` column of its module index agree with
                   the folder it lives in (``completed/`` = Concluída, anywhere else = not Concluída).
* ``environment``  every ``_shared`` learning of ``Tipo: ambiente`` is linked from
                   ``skills/environment/SKILL.md``.
* ``codemap``      ``.agent/CODEMAP.md`` only cites paths that exist, and maps every code folder,
                   every ``docs/<module>/`` and every ``specs/<module>/``.
* ``code-readmes`` every important code folder has a ``README.md`` with the required sections,
                   and it names every top-level entry of the folder (drift guard).

Exit code: 0 when clean, 1 when there are findings, 2 on usage errors.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]

# Code folders that must carry a README.md. A trailing `/*` means "each subfolder".
CODE_DIRS = (
    "backend/src/core",
    "backend/src/modules/*",
    "frontend/src/features/*",
    "frontend/src/shared/api",
    "frontend/src/shared/components",
    "frontend/src/shared/composables",
    "frontend/src/shared/layout",
    "frontend/src/shared/utils",
)

# Headings every code README must have (the README itself is written in PT-BR).
REQUIRED_HEADINGS = (
    "## Propósito",
    "## Arquivos",
    "## Dependências",
    "## Testes",
    "## Docs e specs",
)

# Folders a docs module may hold (docs/README.md). Anything else, such as process/ or batch/,
# means the module is split again: keep one flat folder and put each agreement in ACORDO-*.md.
DOC_MODULE_DIRS = {"adr", "anexos", "archive", "claude", "figma", "learn", "previews"}

# A CHANGELOG longer than this costs reading time (the skill `doc` reads only recent entries).
MAX_CHANGELOG_LINES = 200

# Learnings (rules/session-learnings.md §3). The rule's size target is 20 lines; 25 is the limit.
LEARNING_TYPES = {"armadilha", "decisão", "padrão validado", "ambiente"}
LEARNING_SECTIONS = ("## Contexto", "## Aprendizado", "## Como aplicar")
LEARNING_FIELDS = ("Data", "Módulo", "Tipo")
MAX_LEARNING_LINES = 25

# Entries of a code folder that the README does not need to mention.
IGNORED_ENTRIES = {"__pycache__", "__init__.py", "node_modules", ".DS_Store", "README.md"}
TEST_FILE = re.compile(r"(\.test\.ts|\.spec\.ts|\.stories\.ts|^test_.*\.py|_test\.py)$")

LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`[^`\n]*`")


@dataclass(frozen=True)
class Finding:
    check: str
    path: str
    message: str

    def __str__(self) -> str:
        return f"[{self.check}] {self.path}: {self.message}"


def rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def markdown_files(root: Path) -> list[Path]:
    files = sorted((root / ".agent").rglob("*.md"))
    files += [p for p in (root / "CLAUDE.md", root / "README.md") if p.exists()]
    files += [folder / "README.md" for folder in code_dirs(root) if (folder / "README.md").exists()]
    return files


def prose_lines(text: str) -> Iterator[tuple[int, str]]:
    """Yield (line number, line) outside fenced code blocks, with inline code removed."""
    fenced = False
    for number, line in enumerate(text.splitlines(), start=1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        if not fenced:
            yield number, INLINE_CODE.sub("", line)


# --------------------------------------------------------------------------- links


def check_links(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for md in markdown_files(root):
        for number, line in prose_lines(md.read_text(encoding="utf-8")):
            for match in LINK.finditer(line):
                target = match.group(1)
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith(("#", "{{")):
                    continue  # external URL, mailto, in-page anchor, template placeholder
                path_part = unquote(target.split("#", 1)[0].split("?", 1)[0])
                if not path_part:
                    continue
                if not (md.parent / path_part).exists():
                    findings.append(
                        Finding("links", f"{rel(md, root)}:{number}", f"broken link to {target}")
                    )
    return findings


# -------------------------------------------------------------------------- active


def check_active(root: Path) -> list[Finding]:
    active = root / ".agent" / "specs" / "active"
    if not active.is_dir():
        return [Finding("active", rel(active, root), "folder does not exist")]
    specs = sorted(p.name for p in active.glob("*.md") if p.name != "README.md")
    if len(specs) > 1:
        return [
            Finding(
                "active",
                rel(active, root),
                f"{len(specs)} specs in progress, the limit is one: {', '.join(specs)}",
            )
        ]
    return []


# ------------------------------------------------------------------------- indexes


def linked_names(readme: Path) -> set[str]:
    """Names (first path segment after `./`) of everything the README links to."""
    names: set[str] = set()
    for _, line in prose_lines(readme.read_text(encoding="utf-8")):
        for match in LINK.finditer(line):
            target = unquote(match.group(1).split("#", 1)[0])
            if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue
            parts = [p for p in Path(target).parts if p not in (".", "")]
            if parts and parts[0] != "..":
                names.add(parts[0])
    return names


def index_targets(root: Path) -> Iterator[tuple[Path, Path, Iterable[str]]]:
    """Yield (readme, folder, expected entry names) for every indexed folder."""
    agent = root / ".agent"

    rules = agent / "rules"
    yield rules / "README.md", rules, sorted(p.name for p in rules.glob("*.md") if p.name != "README.md")

    skills = agent / "skills"
    yield skills / "README.md", skills, sorted(p.name for p in skills.iterdir() if p.is_dir())

    for learn in sorted((agent / "docs").rglob("learn")):
        if learn.is_dir():
            yield learn / "README.md", learn, sorted(
                p.name for p in learn.glob("*.md") if p.name != "README.md"
            )

    specs = agent / "specs"
    for module in sorted(p for p in specs.iterdir() if p.is_dir() and p.name != "active"):
        names = [p.name for p in module.glob("*.md") if p.name != "README.md"]
        completed = module / "completed"
        if completed.is_dir():
            names += [f"completed/{p.name}" for p in completed.glob("*.md")]
        yield module / "README.md", module, sorted(names)


def check_indexes(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for readme, folder, expected in index_targets(root):
        expected = list(expected)
        if not expected:
            continue  # nothing to index yet (e.g. a learn/ folder holding only .gitkeep)
        if not readme.exists():
            findings.append(Finding("indexes", rel(folder, root), "folder has no README.md index"))
            continue
        text = readme.read_text(encoding="utf-8")
        linked = linked_names(readme)
        linked_paths = {
            unquote(m.group(1).split("#", 1)[0]).removeprefix("./")
            for _, line in prose_lines(text)
            for m in LINK.finditer(line)
        }
        for name in expected:
            first = name.split("/", 1)[0]
            if "/" in name:
                found = name in linked_paths or any(p.endswith(name) for p in linked_paths)
            else:
                found = first in linked
            if not found:
                findings.append(
                    Finding("indexes", rel(readme, root), f"does not link to {name}")
                )
    return findings


# ------------------------------------------------------------------------- modules

MODULE_PATH = re.compile(r"`@/((?:docs|specs)/[A-Za-z0-9_./-]+?)/?`")


def check_modules(root: Path) -> list[Finding]:
    agent_md = root / ".agent" / "AGENT.md"
    findings: list[Finding] = []
    for number, line in enumerate(agent_md.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.startswith("|"):
            continue
        for match in MODULE_PATH.finditer(line):
            if not (root / ".agent" / match.group(1)).exists():
                findings.append(
                    Finding("modules", f".agent/AGENT.md:{number}", f"missing folder @/{match.group(1)}/")
                )
    return findings


# ---------------------------------------------------------------------------- docs


def check_docs(root: Path) -> list[Finding]:
    docs = root / ".agent" / "docs"
    findings: list[Finding] = []
    for module in sorted(p for p in docs.iterdir() if p.is_dir() and not p.name.startswith("_")):
        if not (module / "README.md").exists():
            findings.append(Finding("docs", rel(module, root), "module has no README.md at its root"))
        for folder in sorted(p.name for p in module.iterdir() if p.is_dir()):
            if folder not in DOC_MODULE_DIRS:
                findings.append(
                    Finding(
                        "docs",
                        rel(module, root),
                        f"unexpected folder '{folder}' (allowed: {', '.join(sorted(DOC_MODULE_DIRS))})",
                    )
                )
    return findings


# ------------------------------------------------------------------- code READMEs


def code_dirs(root: Path) -> list[Path]:
    found: list[Path] = []
    for pattern in CODE_DIRS:
        if pattern.endswith("/*"):
            base = root / pattern[:-2]
            if base.is_dir():
                found += sorted(p for p in base.iterdir() if p.is_dir() and p.name != "__pycache__")
        elif (root / pattern).is_dir():
            found.append(root / pattern)
    return found


def expected_entries(folder: Path) -> list[str]:
    return sorted(
        p.name
        for p in folder.iterdir()
        if p.name not in IGNORED_ENTRIES and not TEST_FILE.search(p.name)
    )


def backticked_names(text: str) -> set[str]:
    return {m.strip("/") for m in re.findall(r"`([^`\n]+)`", text)}


def section(text: str, heading: str) -> str:
    """Body of a `## heading` section, up to the next `## ` heading."""
    match = re.search(rf"^{re.escape(heading)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else ""


def check_code_readmes(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for folder in code_dirs(root):
        readme = folder / "README.md"
        where = rel(readme, root)
        if not readme.exists():
            findings.append(Finding("code-readmes", rel(folder, root), "folder has no README.md"))
            continue
        text = readme.read_text(encoding="utf-8")

        for heading in REQUIRED_HEADINGS:
            if not re.search(rf"^{re.escape(heading)}\s*$", text, re.M):
                findings.append(Finding("code-readmes", where, f"missing section '{heading}'"))

        files_section = section(text, "## Arquivos")
        mentioned = backticked_names(files_section)
        for entry in expected_entries(folder):
            if entry not in mentioned:
                findings.append(
                    Finding("code-readmes", where, f"'## Arquivos' does not mention `{entry}`")
                )

        # Stale entries: a backticked name in the first column that no longer exists in the folder.
        for line in files_section.splitlines():
            row = re.match(r"^\|([^|]*)\|", line)
            if not row:
                continue
            for name in re.findall(r"`([^`]+)`", row.group(1)):
                name = name.strip("/")
                if name and not (folder / name).exists():
                    findings.append(
                        Finding("code-readmes", where, f"lists `{name}` but it does not exist")
                    )
    return findings


# ------------------------------------------------------------------------ learnings


def learning_files(root: Path) -> list[Path]:
    docs = root / ".agent" / "docs"
    if not docs.is_dir():
        return []
    return sorted(p for p in docs.rglob("*.md") if "learn" in p.relative_to(docs).parts and p.name != "README.md")


def check_learnings(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    titles: dict[Path, list[tuple[str, set[str]]]] = {}
    docs = root / ".agent" / "docs"

    for path in learning_files(root):
        where = rel(path, root)
        text = path.read_text(encoding="utf-8")
        lines = text.splitlines()

        def add(message: str, where: str = where) -> None:
            findings.append(Finding("learnings", where, message))

        if not lines or not lines[0].startswith("# "):
            add("first line must be the '# ' title")
        fields = dict(re.findall(r"^- \*\*([^:*]+):\*\*\s*(.*)$", text, re.M))
        for name in LEARNING_FIELDS:
            if not fields.get(name, "").strip():
                add(f"missing field '{name}'")
        for heading in LEARNING_SECTIONS:
            if not re.search(rf"^{re.escape(heading)}\s*$", text, re.M):
                add(f"missing section '{heading}'")

        tipo = fields.get("Tipo", "").strip()
        if tipo and tipo not in LEARNING_TYPES:
            add(f"Tipo '{tipo}' is not one of: {', '.join(sorted(LEARNING_TYPES))}")
        date = re.match(r"(\d{4}-\d{2}-\d{2})-", path.name)
        if not date:
            add("file name must start with YYYY-MM-DD-")
        elif fields.get("Data", "").strip() and fields["Data"].strip() != date.group(1):
            add(f"field Data {fields['Data'].strip()} does not match the file name date {date.group(1)}")
        module = path.relative_to(docs).parts[0]
        if fields.get("Módulo", "").strip() and fields["Módulo"].strip() != module:
            add(f"field Módulo '{fields['Módulo'].strip()}' does not match the folder '{module}'")
        if len(lines) > MAX_LEARNING_LINES:
            add(f"{len(lines)} lines, the limit is {MAX_LEARNING_LINES} (target 20)")

        if lines:
            titles.setdefault(path.parent, []).append((path.name, set(re.findall(r"`([^`]+)`", lines[0]))))

    # Two learnings of one folder whose titles share a backticked term are probably the same one.
    for folder, items in titles.items():
        for i, (name_a, terms_a) in enumerate(items):
            for name_b, terms_b in items[i + 1 :]:
                shared = terms_a & terms_b
                if shared:
                    findings.append(
                        Finding(
                            "learnings",
                            rel(folder, root),
                            f"{name_a} and {name_b} share {', '.join(sorted(shared))} in the title: "
                            "merge them (rules/session-learnings.md §4)",
                        )
                    )
    return findings


# ------------------------------------------------------------------------ changelogs


def check_changelogs(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for changelog in sorted((root / ".agent" / "docs").glob("*/CHANGELOG.md")):
        lines = len(changelog.read_text(encoding="utf-8").splitlines())
        if lines > MAX_CHANGELOG_LINES:
            findings.append(
                Finding(
                    "changelogs",
                    rel(changelog, root),
                    f"{lines} lines, the limit is {MAX_CHANGELOG_LINES}: run python3 .agent/tools/rotate_changelogs.py",
                )
            )
    return findings


# ---------------------------------------------------------------------------- specs

STATUS_HEADER = re.compile(r"^\|\s*Status\s*\|\s*(.*?)\s*\|?\s*$", re.M)
SPEC_ROW_LINK = re.compile(r"\]\(([^)\s]*SPEC-[^)\s]+\.md)\)")


def spec_files(root: Path) -> Iterator[tuple[Path, bool]]:
    """Yield (path, in_completed) for every SPEC-*.md under .agent/specs."""
    specs = root / ".agent" / "specs"
    for path in sorted(specs.rglob("SPEC-*.md")):
        yield path, path.parent.name == "completed"


def check_specs(root: Path) -> list[Finding]:
    findings: list[Finding] = []

    for path, completed in spec_files(root):
        header = "\n".join(path.read_text(encoding="utf-8").splitlines()[:20])
        match = STATUS_HEADER.search(header)
        if not match:
            continue  # header without a Status row: not this check's business
        is_done = match.group(1).lower().startswith("conclu")
        if completed and not is_done:
            findings.append(Finding("specs", rel(path, root), f"is in completed/ but its Status is '{match.group(1)}'"))
        if not completed and is_done:
            findings.append(Finding("specs", rel(path, root), "has Status Concluída but is not in completed/"))

    for readme in sorted((root / ".agent" / "specs").glob("*/README.md")):
        column = None
        for number, line in enumerate(readme.read_text(encoding="utf-8").splitlines(), start=1):
            if not line.startswith("|"):
                column = None
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if "Situação" in cells:
                column = cells.index("Situação")
                continue
            link = SPEC_ROW_LINK.search(line)
            if column is None or not link or column >= len(cells):
                continue
            says_done = cells[column].lower().startswith("conclu")
            in_completed = "/completed/" in link.group(1)
            if in_completed and not says_done:
                findings.append(Finding("specs", f"{rel(readme, root)}:{number}", "links a completed spec but Situação is not Concluída"))
            if not in_completed and says_done:
                findings.append(Finding("specs", f"{rel(readme, root)}:{number}", "says Concluída but the spec is not in completed/"))
    return findings


# ----------------------------------------------------------------------- environment

ENVIRONMENT_SKILL = Path(".agent") / "skills" / "environment" / "SKILL.md"


def check_environment(root: Path) -> list[Finding]:
    skill = root / ENVIRONMENT_SKILL
    where = ENVIRONMENT_SKILL.as_posix()
    if not skill.exists():
        return [Finding("environment", where, "file does not exist")]

    linked = {Path(unquote(p)).name for p in re.findall(r"\]\(([^)\s]+\.md)(?:#[^)]*)?\)", skill.read_text(encoding="utf-8"))}
    findings: list[Finding] = []
    for path in learning_files(root):
        if path.relative_to(root / ".agent" / "docs").parts[0] != "_shared":
            continue
        fields = dict(re.findall(r"^- \*\*([^:*]+):\*\*\s*(.*)$", path.read_text(encoding="utf-8"), re.M))
        if fields.get("Tipo", "").strip() == "ambiente" and path.name not in linked:
            findings.append(Finding("environment", where, f"does not link the environment learning {path.name}"))
    return findings


# -------------------------------------------------------------------------- codemap

CODEMAP = Path(".agent") / "CODEMAP.md"
MAPPED_PREFIXES = ("backend/", "frontend/", ".agent/")


def check_codemap(root: Path) -> list[Finding]:
    codemap = root / CODEMAP
    where = CODEMAP.as_posix()
    if not codemap.exists():
        return [Finding("codemap", where, "file does not exist")]

    findings: list[Finding] = []
    mapped = {
        name.strip("/")
        for name in backticked_names(codemap.read_text(encoding="utf-8"))
        if name.startswith(MAPPED_PREFIXES)
    }
    for path in sorted(mapped):
        if not (root / path).exists():
            findings.append(Finding("codemap", where, f"cites `{path}` but it does not exist"))

    def covered(path: str) -> bool:
        return any(m == path or m.startswith(path + "/") for m in mapped)

    required = [rel(folder, root) for folder in code_dirs(root)]
    for kind in ("docs", "specs"):
        base = root / ".agent" / kind
        if base.is_dir():
            required += [
                rel(p, root)
                for p in sorted(base.iterdir())
                if p.is_dir() and not p.name.startswith("_") and p.name != "active"
            ]
    for path in required:
        if not covered(path):
            findings.append(Finding("codemap", where, f"does not map `{path}`"))
    return findings


# ----------------------------------------------------------------------------- cli

CHECKS: dict[str, Callable[[Path], list[Finding]]] = {
    "links": check_links,
    "active": check_active,
    "indexes": check_indexes,
    "modules": check_modules,
    "docs": check_docs,
    "code-readmes": check_code_readmes,
    "codemap": check_codemap,
    "environment": check_environment,
    "specs": check_specs,
    "changelogs": check_changelogs,
    "learnings": check_learnings,
}


def run(root: Path, names: Iterable[str]) -> list[Finding]:
    findings: list[Finding] = []
    for name in names:
        findings += CHECKS[name](root)
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the RistoApp Harness structure.")
    parser.add_argument("--check", action="append", choices=sorted(CHECKS), help="run only this check (repeatable)")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root (default: auto-detected)")
    args = parser.parse_args(argv)

    names = args.check or list(CHECKS)
    findings = run(args.root.resolve(), names)

    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s) in {len(set(f.check for f in findings))} check(s).", file=sys.stderr)
        return 1
    print(f"Harness OK ({', '.join(names)}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
