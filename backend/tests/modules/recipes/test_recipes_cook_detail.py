"""The recipe a cook reads has no stock information (Tech-spec 18; count decisions 122 and 137)."""

import uuid
from dataclasses import dataclass

import pytest

from src.modules.recipes import public
from src.modules.recipes.schemas.recipes import RecipeCookOut, RecipeOut
from tests.modules.recipes.conftest import RECIPES_URL, error, sauce_body
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio


@dataclass(frozen=True)
class Device:
    """A context without user (CORE-02)."""

    company_id: uuid.UUID
    role: str


def _keys(value) -> set[str]:
    """Every key of a JSON value, at any depth."""
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in _keys(child)}
    if isinstance(value, list):
        return {key for child in value for key in _keys(child)}
    return set()


async def test_cook_reads_the_recipe_without_the_stock_level(client, as_cook, created_pizza):
    """Tech-spec 18 · case 01: a dish with a semi-prepared and a raw item."""
    response = await client.get(f"{RECIPES_URL}/{created_pizza['id']}", headers=as_cook)

    assert response.status_code == 200
    assert "stock_level" not in _keys(response.json())
    data = response.json()["data"]
    assert {line["inventory_item"]["kind"] for line in data["items"]} == {"raw", "semi_prepared"}
    assert set(data["items"][0]["inventory_item"]) == {"id", "name", "kind", "unit", "is_active", "sub_recipe_id"}


async def test_admin_and_stockist_still_read_the_stock_level(client, as_admin, as_stockist, created_pizza):
    """Tech-spec 18 · case 02."""
    for headers in (as_admin, as_stockist):
        data = (await client.get(f"{RECIPES_URL}/{created_pizza['id']}", headers=headers)).json()["data"]

        assert data["items"]
        assert all("stock_level" in line["inventory_item"] for line in data["items"])


async def test_writes_answer_with_the_stock_level(client, as_stockist, recipe_category, ingredients):
    """Tech-spec 18 · case 03."""
    created = await client.post(RECIPES_URL, json=sauce_body(recipe_category.id, ingredients), headers=as_stockist)
    url = f"{RECIPES_URL}/{created.json()['data']['id']}"
    updated = await client.patch(url, json={"description": "Novo"}, headers=as_stockist)
    status = await client.patch(f"{url}/status", json={"is_active": False}, headers=as_stockist)

    for response in (created, updated, status):
        assert response.status_code in (200, 201), response.text
        assert all("stock_level" in line["inventory_item"] for line in response.json()["data"]["items"])


async def test_cook_context_gets_the_cook_schema(db_session, created_sauce, company_a):
    """Tech-spec 18 · case 04: the device reads with a context of role cook."""
    out = await public.get_recipe_out(db_session, Device(company_a.id, "cook"), uuid.UUID(created_sauce["id"]))

    assert type(out) is RecipeCookOut
    assert not isinstance(out, RecipeOut)


async def test_cook_of_another_company_gets_404(client, db_session, company_b, created_sauce):
    """Tech-spec 18 · case 05."""
    cook, _ = await create_member(db_session, company_b, name="Cozinheiro B", role="cook")

    response = await client.get(f"{RECIPES_URL}/{created_sauce['id']}", headers=bearer(cook, company_b, "cook"))

    assert response.status_code == 404
    assert error(response)["code"] == "RECIPE_NOT_FOUND"
