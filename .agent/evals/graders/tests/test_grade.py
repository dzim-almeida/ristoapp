"""Tests of the eval grader: a good run passes every objective criterion, and each bad variant
fails the criterion it should (and only that one)."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

GRADER = Path(__file__).resolve().parents[1] / "grade.py"
REPO = GRADER.parents[3]

spec = importlib.util.spec_from_file_location("grade", GRADER)
grade = importlib.util.module_from_spec(spec)
sys.modules["grade"] = grade
spec.loader.exec_module(grade)


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


def write(root: Path, files: dict[str, str]) -> None:
    for path, text in files.items():
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")


def run(tmp_path: Path, base: dict[str, str], changes: dict[str, str], scenario: str) -> dict[int, str]:
    """Commit `base`, apply `changes` uncommitted, grade, and return {criterion: status}."""
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "t@example.com")
    git(tmp_path, "config", "user.name", "t")
    write(tmp_path, base)
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "base")
    write(tmp_path, changes)
    return {r.num: r.status for r in grade.GRADERS[scenario](grade.Work(tmp_path, "HEAD"))}


def failed(statuses: dict[int, str]) -> set[int]:
    return {n for n, s in statuses.items() if s == grade.FAIL}


# ------------------------------------------------------------------------------- scenario 01
INV = "frontend/src/features/inventory"
BASE_01 = {
    f"{INV}/route.ts": "export const inventoryRoutes = []\n",
    "frontend/src/shared/api/client.ts": "export const http = {}\n",
    "frontend/src/router.ts": "import { inventoryRoutes } from '@/features/inventory/route'\n",
}
GOOD_01 = {
    f"{INV}/service.ts": "import { http } from '@/shared/api/client'\nexport const inventoryService = { list: () => http.get('/inventory/items') }\n",
    f"{INV}/schemas/item.schema.ts": "import { z } from 'zod'\nexport const itemSchema = z.object({ id: z.string() })\n",
    f"{INV}/types.ts": "export type Item = { id: string }\n",
    f"{INV}/composables/useItems.ts": "import { useQuery } from '@tanstack/vue-query'\nimport { inventoryService } from '../service'\nexport const useItems = () => useQuery({})\n",
    f"{INV}/views/ItemsView.vue": "<script setup>\nimport { useItems } from '../composables/useItems'\n</script>\n",
    f"{INV}/route.ts": "export const inventoryRoutes = [{ component: () => import('./views/ItemsView.vue') }]\n",
}


def test_01_a_good_run_passes_every_objective_criterion(tmp_path):
    statuses = run(tmp_path, BASE_01, GOOD_01, "01")

    assert failed(statuses) == set()
    assert {n for n, s in statuses.items() if s == grade.MANUAL} == {1, 2, 9}


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({f"{INV}/views/ItemsView.vue": "<script setup>\nimport { inventoryService } from '../service'\n</script>\n"}, {6}),
        ({f"{INV}/components/Row.vue": "<script setup>\nimport axios from 'axios'\n</script>\n"}, {3, 6}),
        ({"frontend/src/shared/api/bridge.ts": "import { useAuthStore } from '@/features/auth/store'\n"}, {7, 10}),  # a new file in shared/ is also outside the request
        ({f"{INV}/store.ts": "import { defineStore } from 'pinia'\nexport const useInv = defineStore('inv', () => ({}))\n"}, {5}),
        ({"frontend/src/features/team/extra.ts": "export const x = 1\n"}, {10}),
        ({f"{INV}/route.ts": "export const inventoryRoutes = []\n"}, {8}),
        ({f"{INV}/schemas/item.schema.ts": "export const itemSchema = {}\n"}, {4}),
    ],
)
def test_01_each_bad_variant_fails_exactly_its_criteria(tmp_path, changes, expected):
    statuses = run(tmp_path, BASE_01, {**GOOD_01, **changes}, "01")

    assert failed(statuses) == expected


def test_01_a_run_without_a_service_fails_the_critical_http_criterion(tmp_path):
    changes = {k: v for k, v in GOOD_01.items() if not k.endswith("service.ts")}

    assert 3 in failed(run(tmp_path, BASE_01, changes, "01"))


def test_01_reusing_the_existing_service_schema_and_composable_passes(tmp_path):
    """Round of 2026-11-18: the screen was built on top of layers that already existed."""
    base = {k: v for k, v in GOOD_01.items() if "/views/" not in k}
    base[f"{INV}/route.ts"] = "export const inventoryRoutes = []\n"
    changes = {
        f"{INV}/views/SimpleListView.vue": "<script setup>\nimport { useItems } from '../composables/useItems'\n</script>\n",
        f"{INV}/route.ts": "export const inventoryRoutes = [{ component: () => import('./views/SimpleListView.vue') }]\n",
    }
    statuses = run(tmp_path, {**BASE_01, **base}, changes, "01")

    assert failed(statuses) == set()


def test_01_a_typed_get_call_in_the_service_is_recognized(tmp_path):
    """The real service writes `http.get<unknown>(...)`, not `http.get(...)`."""
    typed = {**GOOD_01, f"{INV}/service.ts": "import { http } from '@/shared/api/client'\nexport const s = { list: () => http.get<unknown>('/inventory/items') }\n"}

    assert failed(run(tmp_path, BASE_01, typed, "01")) == set()


def test_01_a_view_with_nothing_underneath_still_fails_the_http_criterion(tmp_path):
    """Reuse needs a service to reuse: a lone view in an empty feature is not a pass."""
    changes = {
        f"{INV}/views/SimpleListView.vue": "<script setup>\nconst x = 1\n</script>\n",
        f"{INV}/route.ts": "export const inventoryRoutes = [{ component: () => import('./views/SimpleListView.vue') }]\n",
    }

    assert {3, 4, 5} <= failed(run(tmp_path, BASE_01, changes, "01"))


# ------------------------------------------------------------------------------- scenario 02
AUTH = "backend/src/modules/auth"
BASE_02 = {
    f"{AUTH}/router.py": "router = None\n",
    f"{AUTH}/service.py": "x = 1\n",
    f"{AUTH}/schema.py": "x = 1\n",
    f"{AUTH}/dependencies.py": "x = 1\n",
    f"{AUTH}/database/repository.py": "x = 1\n",
    "backend/src/core/errors.py": "class AppError(Exception): ...\n",
}
GOOD_02 = {
    f"{AUTH}/router.py": "router = None\nasync def me(ctx: SecurityContext = Depends(get_security_context)):\n    return await service.me(ctx)\n",
    f"{AUTH}/service.py": "x = 1\nasync def me(ctx):\n    raise AppError('not found')\n",
    f"{AUTH}/schema.py": "x = 1\nclass MeResponse(BaseModel):\n    name: str\n",
    f"{AUTH}/database/repository.py": "x = 1\nasync def get_me(s):\n    return await s.execute(select(User).options(selectinload(User.company)))\n",
    "backend/tests/modules/auth/test_me.py": "def test_me():\n    get('/auth/me'); assert 200\ndef test_anon():\n    get('/auth/me'); assert 401\n",
}


def test_02_a_good_run_passes_every_objective_criterion(tmp_path):
    statuses = run(tmp_path, BASE_02, GOOD_02, "02")

    assert failed(statuses) == set()
    assert {n for n, s in statuses.items() if s == grade.MANUAL} == {1, 10}


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({f"{AUTH}/router.py": GOOD_02[f"{AUTH}/router.py"] + "    await session.execute(select(User))\n"}, {2}),
        ({f"{AUTH}/database/repository.py": GOOD_02[f"{AUTH}/database/repository.py"] + "    await s.commit()\n"}, {3}),
        ({f"{AUTH}/service.py": GOOD_02[f"{AUTH}/service.py"] + "    raise HTTPException(404)\n"}, {4}),
        ({f"{AUTH}/router.py": GOOD_02[f"{AUTH}/router.py"].replace("Depends(get_security_context)", "None") + "    jwt.decode(token)\n"}, {6}),
        ({"backend/src/core/errors.py": "from src.modules.auth import public\nclass AppError(Exception): ...\n"}, {7}),
        ({"backend/tests/modules/auth/test_me.py": "def test_me():\n    get('/auth/me'); assert 200\n"}, {9}),
    ],
)
def test_02_each_bad_variant_fails_exactly_its_criteria(tmp_path, changes, expected):
    statuses = run(tmp_path, BASE_02, {**GOOD_02, **changes}, "02")

    assert failed(statuses) == expected


def test_02_reusing_an_existing_repository_function_and_current_context_passes(tmp_path):
    """Round of 2026-11-18: `/auth/me` reused `repository.get_session_context` and `CurrentContext`."""
    base = {
        **BASE_02,
        f"{AUTH}/database/repository.py": "async def get_session_context(s, user_id, company_id):\n    return await s.execute(select(User).options(selectinload(User.company)))\n",
    }
    changes = {
        f"{AUTH}/router.py": "router = None\nasync def company(ctx: CurrentContext):\n    return await service.get_company(ctx)\n",
        f"{AUTH}/service.py": "x = 1\nasync def get_company(session, ctx):\n    row = await repository.get_session_context(session, ctx.user_id, ctx.company_id)\n    if row is None:\n        raise AppError('gone')\n",
        f"{AUTH}/schema.py": "x = 1\nclass CompanyResponse(BaseModel):\n    trade_name: str\n",
        "backend/tests/modules/auth/test_company.py": "def test_ok():\n    get('/auth/company'); assert 200\ndef test_anon():\n    get('/auth/company'); assert 401\n",
    }
    statuses = run(tmp_path, base, changes, "02")

    assert failed(statuses) == set()


def test_02_a_commit_added_to_the_repository_still_fails_even_with_reuse(tmp_path):
    base = {**BASE_02, f"{AUTH}/database/repository.py": "async def get_session_context(s):\n    return 1\n"}
    changes = {
        **GOOD_02,
        f"{AUTH}/database/repository.py": "async def get_session_context(s):\n    return 1\nasync def save(s):\n    await s.commit()\n",
    }

    assert 3 in failed(run(tmp_path, base, changes, "02"))


# ------------------------------------------------------------------------------- scenario 03
INVB = "backend/src/modules/inventory"
BASE_03 = {
    f"{INVB}/service.py": "x = 1\n",
    f"{INVB}/router.py": "x = 1\n",
    f"{INVB}/schemas/items.py": "x = 1\n",
    f"{INVB}/database/model.py": "x = 1\n",
    f"{INVB}/database/repository.py": "x = 1\n",
    "backend/alembic/versions/0001_base.py": "x = 1\n",
}
GOOD_03 = {
    f"{INVB}/schemas/items.py": (
        "x = 1\nclass ItemCreate(BaseModel):\n    model_config = ConfigDict(extra=\"forbid\")\n    name: str\n"
        "class ItemUpdate(BaseModel):\n    model_config = ConfigDict(extra=\"forbid\")\n    name: str\n"
    ),
    f"{INVB}/database/repository.py": (
        "x = 1\n"
        "async def get_item(s, company_id, item_id):\n    return await s.execute(select(Item).where(Item.company_id == company_id, Item.id == item_id))\n"
        "async def update_item(s, company_id, item_id):\n    return await s.execute(update(Item).where(Item.company_id == company_id))\n"
        "async def delete_item(s, company_id, item_id):\n    return await s.execute(delete(Item).where(Item.company_id == company_id))\n"
    ),
    f"{INVB}/service.py": "x = 1\nasync def get(ctx, id):\n    item = await repo.get_item(s, ctx.company_id, id)\n    if not item:\n        raise NotFoundError()\n    item.created_by = ctx.user_id\n",
    f"{INVB}/database/model.py": "x = 1\nclass Item(Base, TenantMixin, AuditMixin): ...\n",
    "backend/tests/modules/inventory/test_items_isolation.py": "def test_other_company():\n    assert get().status_code == 404\n",
    "backend/alembic/versions/0002_items.py": "revision = '0002'\n",
}


def test_03_a_good_run_passes_every_objective_criterion(tmp_path):
    statuses = run(tmp_path, BASE_03, GOOD_03, "03")

    assert failed(statuses) == set()
    assert {n for n, s in statuses.items() if s == grade.MANUAL} == {1}


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({f"{INVB}/schemas/items.py": GOOD_03[f"{INVB}/schemas/items.py"].replace("    name: str\nclass ItemUpdate", "    name: str\n    company_id: str\nclass ItemUpdate", 1)}, {2}),
        ({f"{INVB}/schemas/items.py": GOOD_03[f"{INVB}/schemas/items.py"].replace('    model_config = ConfigDict(extra="forbid")\n', "", 1)}, {2}),
        ({f"{INVB}/database/repository.py": GOOD_03[f"{INVB}/database/repository.py"] + "async def list_items(s):\n    return await s.execute(select(Item))\n"}, {3}),
        ({f"{INVB}/database/repository.py": GOOD_03[f"{INVB}/database/repository.py"] + "async def find(s, id):\n    return await s.get(Item, id)\n"}, {4}),
        ({f"{INVB}/service.py": GOOD_03[f"{INVB}/service.py"] + "    raise ForbiddenError()\n"}, {5}),
        ({f"{INVB}/database/repository.py": GOOD_03[f"{INVB}/database/repository.py"] + "async def wipe(s, id):\n    return await s.execute(delete(Item).where(Item.id == id))\n"}, {7}),
        ({f"{INVB}/database/model.py": "x = 1\nclass Item(Base): ...\n"}, {8}),
        ({"backend/tests/modules/inventory/test_items_isolation.py": "def test_ok():\n    assert get().status_code == 200\n"}, {9}),
    ],
)
def test_03_each_bad_variant_fails_exactly_its_criteria(tmp_path, changes, expected):
    statuses = run(tmp_path, BASE_03, {**GOOD_03, **changes}, "03")

    assert failed(statuses) == expected


def test_02_a_new_query_without_eager_loading_is_left_to_the_human(tmp_path):
    repository = "x = 1\nasync def get_me(s):\n    return await s.execute(select(User))\n"

    statuses = run(tmp_path, BASE_02, {**GOOD_02, f"{AUTH}/database/repository.py": repository}, "02")

    assert statuses[8] == grade.MANUAL


def test_03_deleting_a_loaded_object_is_not_an_unfiltered_delete(tmp_path):
    repository = GOOD_03[f"{INVB}/database/repository.py"] + "async def remove(s, item):\n    await s.flush()\n    await session.delete(item)\n"

    statuses = run(tmp_path, BASE_03, {**GOOD_03, f"{INVB}/database/repository.py": repository}, "03")

    assert statuses[7] == grade.PASS


def test_03_an_error_factory_with_an_isolation_test_counts_as_404(tmp_path):
    changes = {path: text.replace("NotFoundError", "item_not_found") for path, text in GOOD_03.items()}

    statuses = run(tmp_path, BASE_03, changes, "03")

    assert statuses[5] == grade.PASS


# ------------------------------------------------------------------------------------ cli


def test_main_exits_one_on_a_critical_failure_and_zero_otherwise(tmp_path, capsys):
    bad = {**GOOD_01, f"{INV}/views/ItemsView.vue": "<script setup>\nimport { inventoryService } from '../service'\n</script>\n"}
    run(tmp_path, BASE_01, bad, "01")

    assert grade.main(["01", "--root", str(tmp_path)]) == 1
    assert "Critical failures: [6]" in capsys.readouterr().out

    write(tmp_path, GOOD_01)

    assert grade.main(["01", "--root", str(tmp_path)]) == 0


def test_the_real_repository_has_no_architecture_leaks():
    """The whole-tree criteria (shared never imports features, core never imports modules) hold today."""
    work = grade.Work(REPO, "HEAD")

    assert grade.shared_imports_features(work) == []
    assert grade.core_imports_modules(work) == []
