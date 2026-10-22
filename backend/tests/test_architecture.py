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


AUTH_SECURITY_API = {
    "AdminContext",
    "CompanyRole",
    "CurrentContext",
    "SecurityContext",
    "get_security_context",
    "require_roles",
}

# Spec 13 §6.6: what the team module uses to manage members
# Auth 16: reauthentication for sensitive actions (stock reversal)
AUTH_REAUTH_API = {"verify_user_password"}

AUTH_MEMBERS_API = {
    "MemberInfo",
    "IssuedTemporaryPassword",
    "EmailStatus",
    "MemberStatusFilter",
    "MemberFilters",
    "MemberContractError",
    "EmailAlreadyInUseError",
    "MemberAlreadyVerifiedError",
    "get_email_status",
    "create_member_user",
    "get_member",
    "list_members",
    "count_active_members_by_role",
    "lock_active_admins",
    "update_member_role",
    "set_member_active",
    "update_member_profile",
    "reset_temporary_password",
    "delete_pending_member",
    "revoke_member_sessions",
}


def test_auth_public_contract_exposes_the_security_and_members_api():
    """Spec 13 · case 39; Auth 16."""
    public = importlib.import_module("src.modules.auth.public")

    assert set(public.__all__) == AUTH_SECURITY_API | AUTH_MEMBERS_API | AUTH_REAUTH_API
    for name in public.__all__:
        assert getattr(public, name) is not None


def test_auth_public_contract_exposes_no_model_nor_password_function():
    """Spec 13 · case 40: the team module never handles ORM models nor passwords (decision 2)."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.auth.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]
    for forbidden in ("hash_password", "verify_password", "generate_temporary_password"):
        assert forbidden not in public.__all__
        assert not hasattr(public, forbidden)


# Inventory 12 §6.1: what the recipes module reads and writes in the inventory
INVENTORY_PUBLIC_API = {
    "BaseUnit",
    "ItemKind",
    "StockLevel",
    "Unit",
    "clean_name",
    "normalize_name",
    "StockItemInfo",
    "get_stock_items",
    "search_item_ids",
    "InventoryContractError",
    "SemiPreparedNameTakenError",
    "SemiPreparedRequest",
    "create_semi_prepared",
    "rename_semi_prepared",
    "set_semi_prepared_status",
    "base_unit_of",
    "factor_to_base",
    "is_compatible",
    "to_base",
    "to_display",
}


def test_inventory_public_contract_exposes_the_recipes_api_and_no_model():
    """Inventory 12 · case 18."""
    from src.core.database.base import Base

    public = importlib.import_module("src.modules.inventory.public")
    exported = [getattr(public, name) for name in public.__all__]

    assert set(public.__all__) == INVENTORY_PUBLIC_API
    assert len(public.__all__) == len(INVENTORY_PUBLIC_API)
    assert not [obj for obj in exported if isinstance(obj, type) and issubclass(obj, Base)]
