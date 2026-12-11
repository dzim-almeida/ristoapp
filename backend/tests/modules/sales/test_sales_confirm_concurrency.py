"""Confirmations under real concurrency (Sales 06 §10, case 26; Sales 20 §10, case 08).

Real sessions and commits (committed_sales_company); each code number pauses 0.2 s.
"""

import asyncio
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.recipes.database.model import Recipe, RecipeCategory, RecipeItem
from src.modules.sales.database.model import SalePosting, SalePostingCounter
from src.modules.inventory.public import normalize_name
from src.modules.sales.database import repository
from tests.modules.sales.conftest import SALES_URL, committed_raw_item, file_body, manual_body, recipe_line, sold

pytestmark = pytest.mark.anyio

URL = f"{SALES_URL}/postings"


@pytest.fixture
def slow_code_number(monkeypatch):
    original = repository.next_code_number

    async def slow(*args, **kwargs):
        number = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return number

    monkeypatch.setattr(repository, "next_code_number", slow)


async def _recipe(company_data, name: str, lines: list[tuple]) -> Recipe:
    company, admin_id = company_data["company"], company_data["admin_id"]
    async with company_data["factory"]() as session:
        category = await session.scalar(select(RecipeCategory).where(RecipeCategory.company_id == company.id))
        if category is None:
            category = RecipeCategory(company_id=company.id, created_by=admin_id, name="Pratos", normalized_name="pratos")
            session.add(category)
            await session.flush()
        number = (await session.scalar(select(func.count()).select_from(Recipe).where(Recipe.company_id == company.id))) + 1
        recipe = Recipe(
            company_id=company.id, created_by=admin_id, code_number=number, recipe_type="final_dish", name=name,
            normalized_name=normalize_name(name), category_id=category.id, yield_quantity=Decimal(1), yield_unit="un",
            yield_base=Decimal(1), portions=1, labor_cost=Decimal(0), additional_costs=Decimal(0), other_fees=Decimal(0),
            markup=Decimal("2.80"), menu_price=Decimal("42.00"),
        )  # fmt: skip
        session.add(recipe)
        await session.flush()
        for position, (item, gross) in enumerate(lines):
            session.add(
                RecipeItem(
                    company_id=company.id, recipe_id=recipe.id, inventory_item_id=item.id, position=position, input_unit="g",
                    gross_quantity=Decimal(gross), net_quantity=Decimal(gross), correction_factor=Decimal(1), gross_base=Decimal(gross),
                )  # fmt: skip
            )
        await session.commit()
    return recipe


async def _post_all(company_data, *bodies: dict) -> list:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        return await asyncio.gather(*(http.post(URL, json=body, headers=company_data["admin"]) for body in bodies))


async def test_double_click_on_the_same_file(committed_sales_company, slow_code_number, make_link_committed):
    """Case 26."""
    company = committed_sales_company
    flour = await committed_raw_item(company, "Farinha", grams=50000)
    recipe = await _recipe(company, "Pizza", [(flour, 300)])
    await make_link_committed(company, "1", recipe)
    body = file_body(sold("1", "PIZZA", "10"), sha="d" * 64)

    responses = await _post_all(company, body, body)

    assert sorted(r.status_code for r in responses) == [201, 409]
    refused = next(r for r in responses if r.status_code == 409)
    assert refused.json()["error"]["code"] == "FILE_ALREADY_POSTED"
    async with company["factory"]() as session:
        postings = await session.scalar(select(func.count()).select_from(SalePosting).where(SalePosting.company_id == company["company"].id))
        counter = await session.scalar(select(SalePostingCounter.last_number).where(SalePostingCounter.company_id == company["company"].id))
    assert (postings, counter) == (1, 1)


async def test_two_postings_take_codes_in_sequence(committed_sales_company, slow_code_number):
    """Sales 20 · case 08."""
    company = committed_sales_company
    flour = await committed_raw_item(company, "Farinha", grams=5000)
    recipe = await _recipe(company, "Pizza", [(flour, 300)])
    body = manual_body(recipe_line(recipe, "10"))

    responses = await asyncio.wait_for(_post_all(company, body, body), timeout=30)

    assert [r.status_code for r in responses] == [201, 201], [r.text for r in responses]
    assert sorted(r.json()["data"]["code"][-3:] for r in responses) == ["001", "002"]
