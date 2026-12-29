"""Category routes of the recipes module (Tech-spec 01 §4)."""

import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from src.modules.recipes.database.model import RecipeCategory
from tests.modules.recipes.conftest import error

pytestmark = pytest.mark.anyio

BASE = "/api/v1/recipes/categories"
SUGGESTED = ["Entradas", "Pratos Principais", "Massas", "Sobremesas", "Bebidas", "Bases, Molhos & Caldos"]
LONG_AGO = datetime(2026, 1, 1, tzinfo=UTC)


async def _count_categories(db_session, company) -> int:
    return await db_session.scalar(
        select(func.count()).select_from(RecipeCategory).where(RecipeCategory.company_id == company.id)
    )


async def _make_many(make_recipe_category, count: int, prefix: str = "Categoria") -> None:
    for index in range(count):
        await make_recipe_category(name=f"{prefix} {index:03d}")


async def _age(db_session, category: RecipeCategory) -> RecipeCategory:
    """Move updated_at to the past: now() is frozen inside the test transaction."""
    category.updated_at = LONG_AGO
    await db_session.flush()
    return category


# --- access ----------------------------------------------------------------------------------


async def test_list_without_token_returns_401(client):
    """Tech-spec 01 · case 01."""
    response = await client.get(BASE)

    assert response.status_code == 401


@pytest.mark.parametrize("role", ["admin", "stockist", "cook"])
async def test_reads_are_allowed_for_every_role(client, headers_of, role):
    """Tech-spec 01 · case 02."""
    headers = headers_of[role]

    assert (await client.get(BASE, headers=headers)).status_code == 200
    assert (await client.get(f"{BASE}/options", headers=headers)).status_code == 200


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_writes_are_refused_for_stockist_and_cook(
    client, headers_of, db_session, company_a, make_recipe_category, role
):
    """Tech-spec 01 · case 03."""
    headers = headers_of[role]
    category = await make_recipe_category(name="Massas")
    calls = [
        client.post(BASE, json={"name": "Entradas", "group": "dish"}, headers=headers),
        client.post(f"{BASE}/suggested", headers=headers),
        client.patch(f"{BASE}/{category.id}", json={"name": "Outra"}, headers=headers),
        client.patch(f"{BASE}/{category.id}/status", json={"is_active": False}, headers=headers),
        client.delete(f"{BASE}/{category.id}", headers=headers),
    ]

    for call in calls:
        response = await call
        assert response.status_code == 403
        assert error(response)["code"] == "FORBIDDEN_ROLE"
    assert await _count_categories(db_session, company_a) == 1
    await db_session.refresh(category)
    assert (category.name, category.is_active) == ("Massas", True)


# --- GET /categories -------------------------------------------------------------------------


async def test_list_returns_only_the_company_categories(client, as_admin, company_b, make_recipe_category):
    """Tech-spec 01 · case 04."""
    await make_recipe_category(name="Massas")
    await make_recipe_category(company_b, name="Bebidas")

    response = await client.get(BASE, headers=as_admin)

    data = response.json()["data"]
    assert [item["name"] for item in data] == ["Massas"]
    assert set(data[0]) == {"id", "name", "is_active", "recipe_count", "groups", "created_at", "updated_at"}


async def test_list_puts_active_first_then_name(client, as_admin, make_recipe_category):
    """Tech-spec 01 · case 05."""
    await make_recipe_category(name="Massas", is_active=False)
    await make_recipe_category(name="Sobremesas")
    await make_recipe_category(name="Entradas")

    response = await client.get(BASE, headers=as_admin)

    assert [item["name"] for item in response.json()["data"]] == ["Entradas", "Sobremesas", "Massas"]


@pytest.mark.parametrize(
    ("search", "expected"),
    [("sobremesa", ["Sobremesas"]), ("SOBREMÊSA", ["Sobremesas"]), ("%", []), ("_", [])],
)
async def test_list_search_is_normalized_and_literal(client, as_admin, make_recipe_category, search, expected):
    """Tech-spec 01 · case 06."""
    await make_recipe_category(name="Sobremesas")
    await make_recipe_category(name="Massas")

    response = await client.get(BASE, params={"search": search}, headers=as_admin)

    assert [item["name"] for item in response.json()["data"]] == expected


async def test_list_filters_by_status_and_refuses_unknown_params(client, as_admin, make_recipe_category):
    """Tech-spec 01 · case 07."""
    await make_recipe_category(name="Massas", is_active=False)
    await make_recipe_category(name="Entradas")

    inactive = await client.get(BASE, params={"status": "inactive"}, headers=as_admin)
    other = await client.get(BASE, params={"status": "other"}, headers=as_admin)
    unknown = await client.get(BASE, params={"color": "red"}, headers=as_admin)

    assert [item["name"] for item in inactive.json()["data"]] == ["Massas"]
    assert (other.status_code, unknown.status_code) == (422, 422)


async def test_list_paginates(client, as_admin, make_recipe_category):
    """Tech-spec 01 · case 08."""
    await _make_many(make_recipe_category, 25)

    response = await client.get(BASE, params={"page_size": 10, "page": 3}, headers=as_admin)

    body = response.json()
    assert len(body["data"]) == 5
    assert (body["meta"]["total_items"], body["meta"]["total_pages"]) == (25, 3)


async def test_options_returns_active_categories_by_name(client, as_admin, company_b, make_recipe_category):
    """Tech-spec 01 · case 09."""
    await make_recipe_category(name="Sobremesas")
    await make_recipe_category(name="Entradas")
    await make_recipe_category(name="Massas", is_active=False)
    await make_recipe_category(company_b, name="Bebidas")

    response = await client.get(f"{BASE}/options", headers=as_admin)

    data = response.json()["data"]
    assert [item["name"] for item in data] == ["Entradas", "Sobremesas"]
    assert set(data[0]) == {"id", "name"}


# --- POST /categories ------------------------------------------------------------------------


async def test_create_cleans_the_name(client, as_admin, db_session, admin_a):
    """Tech-spec 01 · case 10."""
    response = await client.post(BASE, json={"name": "  Bases,   Molhos & Caldos  ", "group": "dish"}, headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["name"] == "Bases, Molhos & Caldos"
    stored = await db_session.get(RecipeCategory, uuid.UUID(data["id"]))
    assert stored.created_by == admin_a[0].id


@pytest.mark.parametrize("body", [{"name": "   "}, {"name": "x" * 81}, {"name": "Massas", "extra": 1}])
async def test_create_refuses_invalid_bodies(client, as_admin, body):
    """Tech-spec 01 · case 11."""
    response = await client.post(BASE, json=body, headers=as_admin)

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("is_active", "message"),
    [
        (True, "Já existe uma categoria com este nome."),
        (False, "Já existe uma categoria inativa com este nome. Reative-a na lista de categorias."),
    ],
)
async def test_create_with_a_taken_name_returns_409(client, as_admin, make_recipe_category, is_active, message):
    """Tech-spec 01 · case 12."""
    await make_recipe_category(name="Massas", is_active=is_active)

    response = await client.post(BASE, json={"name": "massas", "group": "dish"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response) | {"details": None} == {
        "code": "CATEGORY_ALREADY_EXISTS",
        "message": message,
        "field": "name",
        "details": None,
    }


async def test_create_with_a_name_of_another_company(client, as_admin, company_b, make_recipe_category):
    """Tech-spec 01 · case 13."""
    await make_recipe_category(company_b, name="Massas")

    response = await client.post(BASE, json={"name": "Massas", "group": "dish"}, headers=as_admin)

    assert response.status_code == 201


async def test_create_over_the_limit_returns_409(client, as_admin, make_recipe_category):
    """Tech-spec 01 · case 14."""
    await _make_many(make_recipe_category, 200)

    response = await client.post(BASE, json={"name": "Nova", "group": "dish"}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_LIMIT_REACHED"
    assert error(response)["message"] == (
        "Limite de 200 categorias atingido. Exclua ou reaproveite uma categoria existente."
    )


# --- POST /categories/suggested --------------------------------------------------------------


async def test_suggested_creates_the_missing_ones_in_order(client, as_admin):
    """Tech-spec 01 · case 15 (empty company, then again)."""
    first = await client.post(f"{BASE}/suggested", headers=as_admin)
    second = await client.post(f"{BASE}/suggested", headers=as_admin)

    assert first.status_code == 200
    assert [item["name"] for item in first.json()["data"]["created"]] == SUGGESTED
    assert first.json()["data"]["skipped"] == []
    assert second.json()["data"] == {"created": [], "skipped": SUGGESTED}


async def test_suggested_skips_an_existing_one(client, as_admin, make_recipe_category):
    """Tech-spec 01 · case 15 (with "Massas" already there)."""
    await make_recipe_category(name="massas")

    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    data = response.json()["data"]
    assert [item["name"] for item in data["created"]] == [name for name in SUGGESTED if name != "Massas"]
    assert data["skipped"] == ["Massas"]


async def test_suggested_is_all_or_nothing_against_the_limit(client, as_admin, db_session, company_a, make_recipe_category):
    """Tech-spec 01 · case 16."""
    await _make_many(make_recipe_category, 197)

    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_LIMIT_REACHED"
    assert await _count_categories(db_session, company_a) == 197


# --- PATCH /categories/{category_id} ---------------------------------------------------------


async def test_rename(client, as_admin, db_session, make_recipe_category):
    """Tech-spec 01 · case 17."""
    category = await _age(db_session, await make_recipe_category(name="Massas"))
    await make_recipe_category(name="Sobremesas")

    renamed = await client.patch(f"{BASE}/{category.id}", json={"name": "Massas Frescas"}, headers=as_admin)
    recased = await client.patch(f"{BASE}/{category.id}", json={"name": "massas frescas"}, headers=as_admin)
    taken = await client.patch(f"{BASE}/{category.id}", json={"name": "SOBREMESAS"}, headers=as_admin)

    assert renamed.status_code == 200
    assert renamed.json()["data"]["name"] == "Massas Frescas"
    assert datetime.fromisoformat(renamed.json()["data"]["updated_at"]) > LONG_AGO
    assert recased.status_code == 200
    assert recased.json()["data"]["name"] == "massas frescas"
    assert taken.status_code == 409
    assert error(taken)["code"] == "CATEGORY_ALREADY_EXISTS"


# --- PATCH /categories/{category_id}/status --------------------------------------------------


async def test_status_deactivate_reactivate_and_current(client, as_admin, db_session, make_recipe_category):
    """Tech-spec 01 · case 18."""
    category = await make_recipe_category(name="Massas")
    url = f"{BASE}/{category.id}/status"

    off = await client.patch(url, json={"is_active": False}, headers=as_admin)
    on = await client.patch(url, json={"is_active": True}, headers=as_admin)
    await _age(db_session, category)
    same = await client.patch(url, json={"is_active": True}, headers=as_admin)

    assert (off.status_code, on.status_code, same.status_code) == (200, 200, 200)
    assert (off.json()["data"]["is_active"], on.json()["data"]["is_active"]) == (False, True)
    assert datetime.fromisoformat(same.json()["data"]["updated_at"]) == LONG_AGO


async def test_status_refuses_non_boolean(client, as_admin, make_recipe_category):
    """Tech-spec 01 · case 19."""
    category = await make_recipe_category(name="Massas")

    response = await client.patch(f"{BASE}/{category.id}/status", json={"is_active": "false"}, headers=as_admin)

    assert response.status_code == 422


# --- DELETE /categories/{category_id} --------------------------------------------------------


async def test_delete(client, as_admin, make_recipe_category):
    """Tech-spec 01 · case 20."""
    category = await make_recipe_category(name="Massas")

    response = await client.delete(f"{BASE}/{category.id}", headers=as_admin)

    assert response.status_code == 204
    assert response.content == b""
    assert (await client.get(BASE, headers=as_admin)).json()["data"] == []


# --- other company, unknown and invalid ids --------------------------------------------------


async def test_writes_on_another_company_or_unknown_category_return_404(
    client, as_admin, db_session, company_b, make_recipe_category
):
    """Tech-spec 01 · case 21."""
    other = await make_recipe_category(company_b, name="Massas")
    for category_id in (other.id, uuid.uuid4()):
        calls = [
            client.patch(f"{BASE}/{category_id}", json={"name": "Outra"}, headers=as_admin),
            client.patch(f"{BASE}/{category_id}/status", json={"is_active": False}, headers=as_admin),
            client.delete(f"{BASE}/{category_id}", headers=as_admin),
        ]
        for call in calls:
            response = await call
            assert response.status_code == 404
            assert error(response) | {"details": None} == {
                "code": "CATEGORY_NOT_FOUND",
                "message": "Categoria não encontrada.",
                "field": None,
                "details": None,
            }
    await db_session.refresh(other)
    assert (other.name, other.is_active) == ("Massas", True)

    invalid = await client.patch(f"{BASE}/not-a-uuid", json={"name": "Outra"}, headers=as_admin)
    assert invalid.status_code == 422


async def test_recipes_responses_are_never_cached(client, as_admin, as_cook):
    """Tech-spec 01 · case 22."""
    ok = await client.get(BASE, headers=as_admin)
    forbidden = await client.post(BASE, json={"name": "X", "group": "dish"}, headers=as_cook)
    not_found = await client.delete(f"{BASE}/{uuid.uuid4()}", headers=as_admin)
    unauthorized = await client.get(BASE)

    for response in (ok, forbidden, not_found, unauthorized):
        assert response.headers["cache-control"] == "no-store"


# --- recipe_count and CATEGORY_IN_USE (Tech-spec 02 §6.8) ------------------------------------


async def test_recipe_count(client, as_admin, make_recipe_category, make_recipe):
    """Tech-spec 02 · case 33."""
    pasta = await make_recipe_category(name="Massas")
    await make_recipe_category(name="Entradas")
    await make_recipe("Lasanha", category=pasta)
    await make_recipe("Nhoque", category=pasta, is_active=False)

    response = await client.get(BASE, headers=as_admin)

    counts = {item["name"]: item["recipe_count"] for item in response.json()["data"]}
    assert counts == {"Entradas": 0, "Massas": 2}


async def test_delete_a_category_with_recipes_returns_409(client, as_admin, make_recipe_category, make_recipe):
    """Tech-spec 02 · case 34."""
    pasta = await make_recipe_category(name="Massas")
    await make_recipe("Lasanha", category=pasta)

    response = await client.delete(f"{BASE}/{pasta.id}", headers=as_admin)

    assert response.status_code == 409
    assert error(response) | {"details": None} == {
        "code": "CATEGORY_IN_USE",
        "message": "Esta categoria tem fichas vinculadas e não pode ser excluída. Inative-a.",
        "field": None,
        "details": None,
    }
    assert [item["name"] for item in (await client.get(BASE, headers=as_admin)).json()["data"]] == ["Massas"]


async def test_a_recipe_created_after_the_count_hits_the_foreign_key(
    client, as_admin, make_recipe_category, make_recipe, monkeypatch
):
    """Tech-spec 02 · case 35."""
    from src.modules.recipes.database import repository

    pasta = await make_recipe_category(name="Massas")

    async def no_recipes_yet(*args, **kwargs):
        # The count saw nothing; the recipe arrives right after it
        await make_recipe("Lasanha", category=pasta)
        return {}

    monkeypatch.setattr(repository, "count_recipes_by_category", no_recipes_yet)

    response = await client.delete(f"{BASE}/{pasta.id}", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CATEGORY_IN_USE"
