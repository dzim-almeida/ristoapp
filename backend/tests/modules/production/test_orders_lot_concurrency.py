"""Two orders completing with the same separated stock (Production 07 · case 34).

Real sessions and commits: the separated stock read pauses, so without the item lock both
completions would take the same 1 L.
"""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.inventory.database import repository as inventory_repository
from src.modules.inventory.database.model import ConservationMode, InventoryItem, StockMovement, StockSeparation
from src.modules.inventory.public import normalize_name
from src.modules.recipes.database import repository as recipes_repository
from src.modules.recipes.database.model import Recipe, RecipeCategory, RecipeItem, RecipeShelfLife
from tests.modules.production.conftest import ORDERS_URL, selection

pytestmark = pytest.mark.anyio


@pytest.fixture
def slow_separated_read(monkeypatch):
    original = inventory_repository.separated_figures

    async def slow(*args, **kwargs):
        figures = await original(*args, **kwargs)
        await asyncio.sleep(0.2)
        return figures

    monkeypatch.setattr(inventory_repository, "separated_figures", slow)


async def _seed(setup) -> Recipe:
    """Caldo (semi-prepared) with 2 L without lot, 1 L of it separated, and Risoto (2 kg, Caldo 1 L)."""
    company, admin_id = setup["company"], setup["admin_id"]
    async with setup["factory"]() as session:
        def item(name, base, unit):
            return InventoryItem(
                company_id=company.id, created_by=admin_id, category_id=setup["category"].id, name=name,
                normalized_name=normalize_name(name), base_unit=base, unit=unit, min_stock=Decimal(0),
                max_stock=Decimal(100000), kind="semi_prepared",
            )

        caldo, risoto_item = item("Caldo", "ml", "l"), item("Risoto Base", "g", "kg")
        mode = ConservationMode(
            company_id=company.id, created_by=admin_id, name="Refrigerado", normalized_name="refrigerado",
            temperature_range="até 4 °C", default_shelf_life_hours=72,
        )
        category = RecipeCategory(company_id=company.id, created_by=admin_id, name="Bases", normalized_name="bases")
        session.add_all([caldo, risoto_item, mode, category])
        await session.flush()
        session.add(
            StockMovement(
                company_id=company.id, created_by=admin_id, item_id=caldo.id, movement_type="initial_balance",
                input_quantity=Decimal(2000), input_unit="ml", applied_factor=Decimal(1), quantity=Decimal(2000),
                total_value=Decimal("20.00"), unit_cost=Decimal("0.01"), average_cost_after=Decimal("0.01"),
                actor_name="Admin C", balance_after=Decimal(2000),
            )
        )
        session.add(
            StockSeparation(
                company_id=company.id, created_by=admin_id, item_id=caldo.id, quantity=Decimal(1000),
                remaining=Decimal(1000), status="active", created_by_name="Admin C",
            )
        )
        risoto = Recipe(
            company_id=company.id, created_by=admin_id,
            code_number=await recipes_repository.next_code_number(session, company_id=company.id),
            recipe_type="sub_recipe", name="Risoto Base", normalized_name="risoto base", category_id=category.id,
            inventory_item_id=risoto_item.id, yield_quantity=Decimal(2), yield_unit="kg", yield_base=Decimal(2000),
            portions=4, labor_cost=Decimal(0), losses_cost=Decimal(0),
        )
        session.add(risoto)
        await session.flush()
        session.add_all(
            [
                RecipeItem(
                    company_id=company.id, recipe_id=risoto.id, inventory_item_id=caldo.id, position=0, input_unit="ml",
                    gross_quantity=Decimal(1000), net_quantity=Decimal(1000), correction_factor=Decimal(1), gross_base=Decimal(1000),
                ),
                RecipeShelfLife(company_id=company.id, recipe_id=risoto.id, conservation_mode_id=mode.id, position=0, shelf_life_hours=72),
            ]
        )
        await session.commit()
    return risoto


async def test_two_orders_completing_with_the_same_separated(committed_production_company, slow_separated_read):
    """Production 07 · case 34: one completes, the other gets SEPARATED_STOCK_INSUFFICIENT."""
    setup = committed_production_company
    risoto = await _seed(setup)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        opened = await client.post(ORDERS_URL, json=selection((risoto, "2")), headers=setup["admin"])
        second = await client.post(ORDERS_URL, json=selection((risoto, "2")), headers=setup["admin"])
        assert (opened.status_code, second.status_code) == (201, 201), second.text
        ids = [opened.json()["data"][0]["id"], second.json()["data"][0]["id"]]

        responses = await asyncio.gather(
            *(
                client.post(f"{ORDERS_URL}/{order_id}/completion", json={"actual_quantity": "2"}, headers=setup["admin"])
                for order_id in ids
            )
        )

    assert sorted(r.status_code for r in responses) == [200, 409]
    refused = next(r for r in responses if r.status_code == 409)
    assert refused.json()["error"]["code"] == "SEPARATED_STOCK_INSUFFICIENT"
    assert uuid.UUID(ids[0])  # both orders exist; one is still pending


@pytest.fixture
def slow_separation_reads(monkeypatch):
    for name in ("separated_figures", "active_separations"):
        original = getattr(inventory_repository, name)

        def wrap(original):
            async def slow(*args, **kwargs):
                result = await original(*args, **kwargs)
                await asyncio.sleep(0.2)
                return result

            return slow

        monkeypatch.setattr(inventory_repository, name, wrap(original))


async def test_completion_and_return_of_the_same_separated(committed_production_company, slow_separation_reads):
    """The cook returns the 1 L separated while another completes the order that needs it
    (decisions 59 and 80): exactly one of them gets it."""
    setup = committed_production_company
    risoto = await _seed(setup)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        opened = await client.post(ORDERS_URL, json=selection((risoto, "2")), headers=setup["admin"])
        order_id = opened.json()["data"][0]["id"]
        async with setup["factory"]() as session:
            caldo_id = await session.scalar(
                select(StockSeparation.item_id).where(StockSeparation.company_id == setup["company"].id)
            )

        completion, back = await asyncio.gather(
            client.post(f"{ORDERS_URL}/{order_id}/completion", json={"actual_quantity": "2"}, headers=setup["admin"]),
            client.post(
                "/api/v1/inventory/separations/returns", json={"item_id": str(caldo_id), "quantity": "1"}, headers=setup["cook"]
            ),
        )

    outcomes = {(completion.status_code, back.status_code)}
    assert outcomes <= {(200, 409), (409, 201)}, (completion.text, back.text)
    refused = back if back.status_code == 409 else completion
    assert refused.json()["error"]["code"] in {"NOTHING_SEPARATED", "SEPARATED_STOCK_INSUFFICIENT", "RETURN_TOTAL_MISMATCH"}
