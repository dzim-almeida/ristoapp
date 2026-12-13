"""Recipe category groups under real concurrency (Tech-spec 20 §6.1; cases 22, 23, 24, 30 and 42).

Real sessions and commits; the first request keeps its critical read open for 0.3 s, so the
second one always arrives while the first transaction is still open.
"""

import asyncio
import io
import json

import pytest
from httpx import ASGITransport, AsyncClient
from openpyxl import load_workbook
from sqlalchemy import delete, func, select

from src.main import app
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import (
    Recipe,
    RecipeCategory,
    RecipeCategoryGroup,
)
from src.modules.recipes.services.imports import template
from tests.modules.recipes.conftest import RECIPES_URL, error, pizza_body
from tests.modules.recipes.test_recipes_concurrency import _flour_line, _setup

pytestmark = pytest.mark.anyio

BASE = "/api/v1/recipes/categories"


def _slow(monkeypatch, name: str) -> None:
    """slow_first_call of the inventory tests, on the recipes repository."""
    original = getattr(repository, name)
    calls = 0

    async def slow(*args, **kwargs):
        nonlocal calls
        result = await original(*args, **kwargs)
        calls += 1
        if calls == 1:
            await asyncio.sleep(0.3)
        return result

    monkeypatch.setattr(repository, name, slow)


async def _race(first, second):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        one = asyncio.create_task(first(client))
        await asyncio.sleep(0.1)
        two = asyncio.create_task(second(client))
        return await asyncio.wait_for(asyncio.gather(one, two), timeout=30)


async def _fill(company, group: str, count: int, prefix: str = "Cat") -> list[RecipeCategory]:
    created = []
    async with company["factory"]() as session:
        for index in range(count):
            category = RecipeCategory(
                company_id=company["company"].id, created_by=company["admin_id"],
                name=f"{prefix} {index:02d}", normalized_name=f"{prefix.lower()} {index:02d}",
            )  # fmt: skip
            session.add(category)
            await session.flush()
            if group:
                session.add(RecipeCategoryGroup(
                    company_id=category.company_id, created_by=category.created_by, category_id=category.id, recipe_group=group,
                ))  # fmt: skip
            created.append(category)
        await session.commit()
    return created


async def _links(company, group: str) -> int:
    async with company["factory"]() as session:
        return await session.scalar(
            select(func.count()).select_from(RecipeCategoryGroup).where(
                RecipeCategoryGroup.company_id == company["company"].id, RecipeCategoryGroup.recipe_group == group
            )
        )


async def test_two_creations_with_fourteen_in_pratos(committed_recipes_company, monkeypatch):
    """Tech-spec 20 · case 22."""
    company = committed_recipes_company
    await _fill(company, "dish", 14)
    _slow(monkeypatch, "count_group_links")

    def create(name):
        return lambda client: client.post(BASE, json={"name": name, "group": "dish"}, headers=company["admin"])

    responses = await _race(create("Saladas"), create("Sopas"))

    assert sorted(response.status_code for response in responses) == [201, 409]
    assert "RECIPE_GROUP_CATEGORY_LIMIT_REACHED" in [error(r)["code"] for r in responses if r.status_code == 409]
    assert await _links(company, "dish") == 15


async def test_two_links_with_fourteen_in_producao(committed_recipes_company, monkeypatch):
    """Tech-spec 20 · case 23."""
    company = committed_recipes_company
    await _fill(company, "production", 14)
    free = await _fill(company, "", 2, prefix="Livre")
    _slow(monkeypatch, "count_group_links")

    def link(category):
        return lambda client: client.post(f"{BASE}/{category.id}/groups", json={"group": "production"}, headers=company["admin"])

    responses = await _race(link(free[0]), link(free[1]))

    assert sorted(response.status_code for response in responses) == [201, 409]
    assert await _links(company, "production") == 15


async def test_suggested_and_a_creation_at_once(committed_recipes_company, monkeypatch):
    """Tech-spec 20 · case 24: both groups locked in a fixed order; no group passes 15."""
    company = committed_recipes_company
    await _fill(company, "dish", 10)
    _slow(monkeypatch, "count_group_links")

    responses = await _race(
        lambda client: client.post(f"{BASE}/suggested", headers=company["admin"]),
        lambda client: client.post(BASE, json={"name": "Saladas", "group": "dish"}, headers=company["admin"]),
    )

    assert sorted(response.status_code for response in responses) in ([200, 409], [201, 409])
    assert await _links(company, "dish") <= 15
    assert await _links(company, "production") <= 15


async def test_unlink_waits_for_a_recipe_written_with_the_link(committed_recipes_company, monkeypatch):
    """Tech-spec 20 · case 30: the recipe holds the link FOR SHARE; the unlink deletes it, waits,
    then counts the recipe and answers 409."""
    company = committed_recipes_company
    category, flour, _ = await _setup(company)
    _slow(monkeypatch, "is_linked_for_share")
    body = pizza_body(category.id, flour.id, flour.id, name="Pão", items=[_flour_line(flour)])

    created, unlinked = await _race(
        lambda client: client.post(RECIPES_URL, json=body, headers=company["admin"]),
        lambda client: client.delete(f"{BASE}/{category.id}/groups/dish", headers=company["admin"]),
    )

    assert created.status_code == 201, created.text
    assert (unlinked.status_code, error(unlinked)["code"]) == (409, "CATEGORY_IN_USE_IN_RECIPE_GROUP")
    async with company["factory"]() as session:
        assert await repository.is_linked_for_share(
            session, company_id=company["company"].id, category_id=category.id, group="dish"
        )


async def test_import_confirm_after_the_category_left_pratos(committed_recipes_company, monkeypatch):
    """Tech-spec 20 · case 42: the link goes away after the confirmation re-reads the sheet and
    before the recipe is written; the recipe rules refuse it and nothing is created."""
    from src.modules.recipes.services import imports

    company = committed_recipes_company
    category, flour, _ = await _setup(company)
    book = load_workbook(io.BytesIO(template()))
    sheet = book.active
    sheet["B1"] = "Pão"
    sheet["B3"] = "Massas"  # the category of _setup, in both groups
    sheet["A12"] = "Matéria-prima"
    sheet["A13"] = "Farinha"  # the template's example row, with the ingredient of _setup
    sheet.insert_rows(14)
    for column, value in enumerate(["Farinha", None, "g", 100, 100], 1):
        sheet.cell(14, column, value)
    output = io.BytesIO()
    book.save(output)
    files = {"file": ("fichas.xlsx", output.getvalue())}
    mapping = {"mapping": json.dumps({"ingredient": "Matéria-prima"})}
    url = "/api/v1/recipes/recipes/import"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        preview = (await client.post(f"{url}/preview", headers=company["admin"], files=files, data=mapping)).json()["data"]
        assert [row["status"] for row in preview["rows"]] == ["valid"], [row["errors"] for row in preview["rows"]]
        original = imports.preview

        async def then_unlink(*args, **kwargs):
            result = await original(*args, **kwargs)
            async with company["factory"]() as other:
                await other.execute(delete(RecipeCategoryGroup).where(RecipeCategoryGroup.category_id == category.id))
                await other.commit()
            return result

        monkeypatch.setattr(imports, "preview", then_unlink)
        confirmed = await client.post(
            f"{url}/confirm", headers=company["admin"], files=files,
            data={"mapping": json.dumps(preview["mapping"]), "file_hash": preview["file_hash"], "ids": "[1]"},
        )  # fmt: skip

    assert (confirmed.status_code, error(confirmed)["code"]) == (422, "CATEGORY_NOT_IN_RECIPE_GROUP")
    async with company["factory"]() as session:
        count = await session.scalar(select(func.count()).select_from(Recipe).where(Recipe.company_id == company["company"].id))
    assert count == 0
