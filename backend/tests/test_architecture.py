"""Architecture rules of rules/backend-architecture.md, checked on the source code."""

import ast
import importlib
from collections.abc import Iterator
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
MODULES = sorted(p.name for p in (SRC / "modules").iterdir() if p.is_dir() and p.name != "__pycache__")


def _python_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.py") if "__pycache__" not in p.parts)


def _imported_modules(path: Path) -> Iterator[tuple[int, str]]:
    """Absolute imports of a file as (line, dotted module path)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.lineno, node.module
            # `from src.modules.auth import public` imports the submodule itself
            for alias in node.names:
                yield node.lineno, f"{node.module}.{alias.name}"


def _where(path: Path, line: int) -> str:
    return f"{path.relative_to(SRC.parent).as_posix()}:{line}"


def test_core_never_imports_modules():
    violations = [
        f"{_where(path, line)} imports {name}"
        for path in _python_files(SRC / "core")
        for line, name in _imported_modules(path)
        if name == "src.modules" or name.startswith("src.modules.")
    ]

    assert violations == []


@pytest.mark.parametrize("module", MODULES)
def test_modules_import_each_other_only_through_public(module):
    violations = []
    for path in _python_files(SRC / "modules" / module):
        for line, name in _imported_modules(path):
            parts = name.split(".")
            if parts[:2] != ["src", "modules"] or len(parts) < 3 or parts[2] == module:
                continue
            # Only the other module's public contract (or names imported from it)
            if len(parts) > 3 and parts[3] != "public":
                violations.append(f"{_where(path, line)} imports {name}")

    assert violations == []


def test_auth_public_contract_exposes_the_security_api():
    public = importlib.import_module("src.modules.auth.public")

    assert set(public.__all__) == {
        "AdminContext",
        "CompanyRole",
        "CurrentContext",
        "SecurityContext",
        "get_security_context",
        "require_roles",
    }
    for name in public.__all__:
        assert getattr(public, name) is not None
