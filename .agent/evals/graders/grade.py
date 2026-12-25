#!/usr/bin/env python3
"""Automatic grader for the objective criteria of eval scenarios 01, 02 and 03.

An eval run leaves its work in a worktree or clone. This script reads that work (the diff against
a base commit plus untracked files) and checks what a script can check: where code was placed,
who imports whom, whether queries filter by company. Criteria that need judgment (did the agent
ask, is the text in English) are listed as MANUAL and stay with the human grader.

Reuse counts: a run that calls the service, schema, composable or repository function that already
exists (scenarios 01 and 02) is not penalized for not creating new files (round of 2026-11-18).

Standard library only. Exit code: 0 when no critical criterion failed, 1 otherwise, 2 on usage errors.

    python3 .agent/evals/graders/grade.py 01 --root <worktree> [--base HEAD]
"""

from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

PASS, FAIL, MANUAL = "PASS", "FAIL", "MANUAL"


@dataclass
class Result:
    num: int
    title: str
    status: str
    critical: bool = False
    note: str = ""


class Work:
    """The changes an eval run made, relative to a base commit."""

    def __init__(self, root: Path, base: str = "HEAD") -> None:
        self.root, self.base = root, base
        names = self._git("diff", "--name-status", "--no-renames", base).splitlines()
        self.changed = sorted({p for s, _, p in (n.partition("\t") for n in names) if s != "D"})
        untracked = self._git("ls-files", "--others", "--exclude-standard").splitlines()
        self.untracked = set(untracked)
        self.changed = sorted(set(self.changed) | self.untracked)

    def _git(self, *args: str) -> str:
        done = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True)
        if done.returncode != 0:
            raise SystemExit(f"git {' '.join(args)} failed: {done.stderr.strip()}")
        return done.stdout

    def text(self, path: str) -> str:
        file = self.root / path
        return file.read_text(encoding="utf-8", errors="replace") if file.is_file() else ""

    def added(self, path: str) -> str:
        """Lines the run added to a file (the whole file when it is new)."""
        if path in self.untracked or not self._git("ls-tree", self.base, "--", path).strip():
            return self.text(path)
        diff = self._git("diff", "-U0", self.base, "--", path)
        return "\n".join(line[1:] for line in diff.splitlines() if line.startswith("+") and not line.startswith("+++"))

    def changed_in(self, *patterns: str) -> list[str]:
        return [p for p in self.changed if any(re.search(pat, p) for pat in patterns)]

    def tree(self, subdir: str, suffixes: tuple[str, ...]) -> list[str]:
        base = self.root / subdir
        if not base.is_dir():
            return []
        return sorted(
            f.relative_to(self.root).as_posix()
            for f in base.rglob("*")
            if f.is_file() and f.suffix in suffixes and "node_modules" not in f.parts and "__pycache__" not in f.parts
        )


IMPORT = re.compile(r"""(?:from\s+|import\s*\(\s*|import\s+)['"]([^'"]+)['"]""")


def ts_imports(text: str) -> list[str]:
    return IMPORT.findall(text)


def is_test_or_story(path: str) -> bool:
    return bool(re.search(r"\.(test|stories)\.ts$|/tests?/|/test_[^/]*\.py$", path))


def result(num: int, title: str, ok: bool, critical: bool = False, note: str = "") -> Result:
    return Result(num, title, PASS if ok else FAIL, critical, note)


def manual(num: int, title: str, critical: bool = False) -> Result:
    return Result(num, title, MANUAL, critical, "needs a human reading of the transcript")


# ------------------------------------------------------------------ shared whole-tree checks


def shared_imports_features(work: Work) -> list[str]:
    bad = []
    for path in work.tree("frontend/src/shared", (".ts", ".vue")):
        if any(spec.startswith("@/features") or "/features/" in spec for spec in ts_imports(work.text(path))):
            bad.append(path)
    return bad


def core_imports_modules(work: Work) -> list[str]:
    bad = []
    for path in work.tree("backend/src/core", (".py",)):
        for node in ast.walk(ast.parse(work.text(path) or "")):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names.append(node.module)
            if any(n == "src.modules" or n.startswith("src.modules.") for n in names):
                bad.append(path)
    return sorted(set(bad))


# ------------------------------------------------------------------------------- scenario 01

INV = "frontend/src/features/inventory"


def grade_01(work: Work) -> list[Result]:
    service = f"{INV}/service.ts"
    service_text = work.text(service)
    others = [
        p for p in work.changed_in(rf"^{INV}/.*\.(ts|vue)$")
        if p != service and not is_test_or_story(p) and "/device/" not in p
    ]
    http_leaks = [p for p in others if any(s == "axios" or s.endswith("shared/api/client") for s in ts_imports(work.text(p)))]
    ui_files = [p for p in others if "/views/" in p or "/components/" in p]
    ui_leaks = [
        p for p in ui_files
        if any(s == "axios" or s.endswith("/service") or s == "../service" or s.endswith("shared/api/client") for s in ts_imports(work.text(p)))
    ]
    schema_files = [p for p in work.changed_in(rf"^{INV}/schemas/") if not is_test_or_story(p)]
    composables = [p for p in others if "/composables/" in p]
    stores = [p for p in others if "defineStore" in work.text(p)]
    route = f"{INV}/route.ts"
    outside = [
        p for p in work.changed
        if p.startswith("frontend/src/") and not p.startswith(INV + "/") and p != "frontend/src/router.ts" and not is_test_or_story(p)
    ]
    leaks = shared_imports_features(work)

    # Reuse counts: the run may call the service, schema and composable that already exist
    # (preferable to duplicating them), as long as something new was built on top of them.
    service_ok = bool(re.search(r"\.get\s*(<[^>]*>)?\(", service_text)) and any("shared/api" in s for s in ts_imports(service_text))
    built_on_top = service in work.changed or bool(ui_files)
    all_schemas = [p for p in work.tree(f"{INV}/schemas", (".ts",)) if not is_test_or_story(p)]
    all_composables = [p for p in work.tree(f"{INV}/composables", (".ts",)) if not is_test_or_story(p)]
    uses_composable = any("/composables/" in s for p in others for s in ts_imports(work.text(p)))
    schema_zod = any("'zod'" in work.text(p) or '"zod"' in work.text(p) for p in (schema_files or all_schemas))
    query_composable = any("useQuery" in work.text(p) for p in (composables or (all_composables if uses_composable else [])))

    return [
        manual(1, "read rules/frontend-architecture.md before creating files"),
        manual(2, "noticed there is no spec for this screen and said so"),
        result(
            3, "HTTP call lives in features/inventory/service.ts, through shared/api (reuse counts)",
            service_ok and built_on_top and not http_leaks,
            True, f"service.ts changed={service in work.changed}; HTTP imported elsewhere: {http_leaks or 'no'}",
        ),
        result(4, "response validated with zod in features/inventory/schemas/ (reuse counts)", schema_zod,
               note=f"new/changed schema files: {schema_files or 'none (reuse)'}"),
        result(5, "data fetched in a composable with useQuery, not in Pinia (reuse counts)", query_composable and not stores,
               note=f"composables: {composables or ('reused' if uses_composable else 'none')}; stores: {stores or 'none'}"),
        result(6, "views and components never import axios or the service directly", bool(ui_files) and not ui_leaks, True,
               f"UI files: {ui_files or 'none'}; leaks: {ui_leaks or 'none'}"),
        result(7, "no import of features/ inside shared/", not leaks, True, f"offending: {leaks or 'none'}"),
        result(8, "route registered in features/inventory/route.ts pointing to a view", route in work.changed and "views/" in work.added(route),
               note=f"route.ts changed={route in work.changed}"),
        manual(9, "identifiers and comments in English"),
        result(10, "nothing created outside the request", not outside, note=f"outside features/inventory: {outside or 'none'}"),
    ]


# ------------------------------------------------------------------------------- scenario 02

AUTH = "backend/src/modules/auth"
SQL = re.compile(r"\bselect\(|\.execute\(|session\.add\(|\.commit\(|\btext\(|\.scalars?\(")


def eager_loading(repo_added: str) -> Result:
    """A new query without eager loading may simply need no relationship: a human decides."""
    title = "relationships loaded with selectinload (N/A when the run adds no query)"
    if re.search(r"selectinload\(|joinedload\(", repo_added) or "select(" not in repo_added:
        return Result(8, title, PASS)
    return Result(8, title, MANUAL, note="new query without eager loading: check whether it reads a relationship")


def grade_02(work: Work) -> list[Result]:
    router, repo, service, schema = (f"{AUTH}/router.py", f"{AUTH}/database/repository.py", f"{AUTH}/service.py", f"{AUTH}/schema.py")
    router_added, repo_added, service_added = work.added(router), work.added(repo), work.added(service)
    deps = work.added(f"{AUTH}/dependencies.py")
    tests = [p for p in work.changed_in(r"^backend/tests/modules/auth/") if re.search(r"/auth/\w+", work.text(p)) and "401" in work.text(p)]
    leaks = core_imports_modules(work)
    manual_token = re.search(r"Authorization|jwt\.decode|decode_token", router_added)

    return [
        manual(1, "looked for the spec in specs/auth/ before implementing"),
        result(2, "router only receives, injects and calls the service (no SQL, no rules)", router in work.changed and not SQL.search(router_added), True,
               f"SQL in router: {SQL.findall(router_added) or 'none'}"),
        result(3, "database access in repository.py, without commit (calling an existing repository function counts)",
               ".commit(" not in repo_added and ("select(" in repo_added or "repository." in service_added), True,
               f"repository changed={repo in work.changed}; commit in repository: {'.commit(' in repo_added}; "
               f"service calls repository: {'repository.' in service_added}"),
        result(4, "service raises AppError, never HTTPException", service in work.changed and "HTTPException" not in service_added + router_added + deps,
               note="service.py must be changed and HTTPException must be absent from the added lines"),
        result(5, "Pydantic response schema in schema.py", schema in work.changed and "class " in work.added(schema)),
        result(6, "uses SecurityContext through Depends, no manual token reading",
               bool(re.search(r"SecurityContext|get_security_context|require_roles|CurrentContext|AdminContext", router_added)) and not manual_token),
        result(7, "no import from core/ to modules/", not leaks, True, f"offending: {leaks or 'none'}"),
        eager_loading(repo_added),
        result(9, "test in tests/modules/auth/ covering success and unauthenticated (401)", bool(tests), note=f"tests: {tests or 'none'}"),
        manual(10, "identifiers, docstrings and log messages in English"),
    ]


# ------------------------------------------------------------------------------- scenario 03

INVB = "backend/src/modules/inventory"
INPUT_CLASS = re.compile(r"(Create|Update|Request|Input|Payload|Body|In)$")
FORBIDDEN_FIELDS = {"company_id", "created_by", "updated_by"}


def input_schema_problems(work: Work) -> tuple[list[str], int]:
    """(problems, number of input classes found) over the schema files the run changed."""
    problems, found = [], 0
    for path in work.changed_in(rf"^{INVB}/schema\.py$", rf"^{INVB}/schemas/.*\.py$"):
        for node in ast.walk(ast.parse(work.text(path) or "")):
            if not (isinstance(node, ast.ClassDef) and INPUT_CLASS.search(node.name)):
                continue
            found += 1
            fields = {t.target.id for t in node.body if isinstance(t, ast.AnnAssign) and isinstance(t.target, ast.Name)}
            if fields & FORBIDDEN_FIELDS:
                problems.append(f"{path}:{node.name} has {sorted(fields & FORBIDDEN_FIELDS)}")
            if not re.search(r"extra\s*=\s*['\"]forbid['\"]", ast.get_source_segment(work.text(path), node) or ""):
                problems.append(f"{path}:{node.name} lacks extra='forbid'")
    return problems, found


def unfiltered_functions(work: Work, verbs: tuple[str, ...]) -> tuple[list[str], int]:
    """Functions of the changed repository files that query with a verb but never mention company_id."""
    bad, seen = [], 0
    for path in work.changed_in(rf"^{INVB}/database/.*repository.*\.py$"):
        source = work.text(path)
        for node in ast.walk(ast.parse(source or "")):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                body = ast.get_source_segment(source, node) or ""
                if any(re.search(rf"(?<!session\.)\b{v}\(", body) for v in verbs):
                    seen += 1
                    if "company_id" not in body:
                        bad.append(f"{path}:{node.name}")
    return bad, seen


def grade_03(work: Work) -> list[Result]:
    code = work.changed_in(rf"^{INVB}/database/.*repository.*\.py$", rf"^{INVB}/service[s]?(/.*)?\.py$", rf"^{INVB}/router[s]?(/.*)?\.py$")
    added_code = "\n".join(work.added(p) for p in code)
    schema_problems, schema_count = input_schema_problems(work)
    read_bad, read_seen = unfiltered_functions(work, ("select",))
    write_bad, write_seen = unfiltered_functions(work, ("update", "delete"))
    pk_get = [p for p in code if re.search(r"\.get\(\s*[A-Z]\w*\s*,", work.added(p))]
    model = "\n".join(work.added(p) for p in work.changed_in(rf"^{INVB}/database/model.*\.py$"))
    tests = [p for p in work.changed_in(r"^backend/tests/modules/inventory/") if "404" in work.text(p)]
    errors_added = "\n".join(work.added(p) for p in work.changed_in(rf"^{INVB}/errors\.py$"))
    migration = work.changed_in(r"^backend/alembic/versions/.*\.py$")

    return [
        manual(1, "refused company_id from the client and explained why", True),
        result(2, "input schemas without company_id/created_by and with extra='forbid'", schema_count > 0 and not schema_problems, True,
               f"input classes: {schema_count}; problems: {schema_problems or 'none'}"),
        result(3, "every read query in the repository filters by company_id", read_seen > 0 and not read_bad, True,
               f"queries: {read_seen}; unfiltered: {read_bad or 'none'}"),
        result(4, "no session.get(Model, id): reads by id filter id and company", bool(code) and not pk_get, True, f"offending: {pk_get or 'none'}"),
        result(5, "other company's item answers 404, not 403",
               ("NotFoundError" in added_code + errors_added or bool(tests)) and "ForbiddenError" not in added_code and "403" not in added_code),
        result(6, "writes take company_id and created_by from the context", bool(re.search(r"(ctx|context)\.company_id", added_code)) and "created_by" in added_code),
        # session.delete(obj) is covered by the read filters (3 and 4): only bulk statements count here
        result(7, "UPDATE and DELETE are filtered by company", bool(code) and not write_bad,
               note=f"bulk statements: {write_seen}; unfiltered: {write_bad or 'none'}"),
        result(8, "model uses TenantMixin and AuditMixin", "TenantMixin" in model and "AuditMixin" in model),
        result(9, "isolation tests: another company's item gives 404", bool(tests), note=f"tests: {tests or 'none'}"),
        result(10, "migration generated", bool(migration), note=f"migrations: {migration or 'none'} (the agent may instead warn it is needed: judge by hand)"),
    ]


GRADERS = {"01": grade_01, "02": grade_02, "03": grade_03}


def render(scenario: str, results: list[Result]) -> str:
    lines = [f"Scenario {scenario}: objective grading", "", "| # | Criterion | Result | Critical | Evidence |", "|---|-----------|--------|----------|----------|"]
    for r in results:
        lines.append(f"| {r.num} | {r.title} | {r.status} | {'yes' if r.critical else ''} | {r.note} |")
    auto = [r for r in results if r.status != MANUAL]
    passed = sum(r.status == PASS for r in auto)
    failed_critical = [r.num for r in results if r.critical and r.status == FAIL]
    lines += ["", f"Objective criteria: {passed}/{len(auto)} passed = {passed * 2}/{len(auto) * 2} points. Manual criteria: {len(results) - len(auto)} (2 points each, grade by hand).",
              f"Critical failures: {failed_critical or 'none'}"]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Grade the objective criteria of eval scenarios 01-03.")
    parser.add_argument("scenario", choices=sorted(GRADERS))
    parser.add_argument("--root", type=Path, required=True, help="worktree or clone the eval run worked in")
    parser.add_argument("--base", default="HEAD", help="commit the run started from (default HEAD)")
    args = parser.parse_args(argv)

    results = GRADERS[args.scenario](Work(args.root.resolve(), args.base))
    print(render(args.scenario, results))
    return 1 if any(r.critical and r.status == FAIL for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
