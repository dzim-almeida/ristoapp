"""An item sold at the register when its unit changes (Sales 22 §10)."""

import asyncio
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository as inventory_repository
from src.modules.inventory.database.model import InventoryItem, InventoryItemReplacement
from src.modules.inventory.public import InventoryContractError
from src.modules.inventory.services.references import claim_item_references
from src.modules.sales.database.model import SaleProductLink
from src.modules.sales.public import sales_replacement
from tests.item_replacement import assert_references_first, conversion_of, plan_of, recorded_statements, replace
from tests.modules.inventory.conftest import error
from tests.modules.sales.conftest import SALES_URL, committed_raw_item, manual_body, resale_line
from tests.modules.sales.test_sales_pairing_api import a_row, four_rows, menu  # noqa: F401

pytestmark = pytest.mark.anyio

HANDLERS = [sales_replacement]


async def _plan(session, ctx, item):
    return await plan_of(session, ctx, sales_replacement, item, conversion_of(item, "kg", 40, 20000))


def _message(sold_as: str) -> str:
    return f"Este insumo é vendido no caixa como {sold_as}. Desfaça essa ligação em Vendas antes de trocar a unidade."


async def test_a_linked_item_holds_the_change(db_session, count_ctx, kitchen, make_link):
    """Case 1: one product, then five."""
    coke = kitchen["coca"]
    free = await _plan(db_session, count_ctx, coke)
    assert free.blocks == ()
    await make_link(key="1", name="COCA LATA", target_kind="resale_item", item_id=coke.id)
    [block] = (await _plan(db_session, count_ctx, coke)).blocks
    assert (block.code, block.message) == ("ITEM_LINKED_TO_REGISTER", _message("COCA LATA"))
    for index in range(4):
        await make_link(key=f"1{index}", name=f"COMBO {index}", target_kind="resale_item", item_id=coke.id)
    many = await _plan(db_session, count_ctx, coke)
    assert many.blocks[0].message == _message("COCA LATA, COMBO 0, COMBO 1 e mais 2")
    assert many.fingerprint != free.fingerprint


async def test_a_link_nobody_saw_undoes_the_change(db_session, count_ctx, kitchen, make_link):
    """§6: the second defence, if someone writes a link without the lock."""
    await make_link(key="1", target_kind="resale_item", item_id=kitchen["coca"].id)
    with pytest.raises(InventoryContractError):
        async with db_session.begin_nested():
            await replace(db_session, count_ctx, kitchen["coca"], "kg", 40, 20000, handlers=HANDLERS)


async def test_an_old_posting_stays_and_the_mark_leaves(client, as_admin, db_session, count_ctx, kitchen):
    """Cases 2 and 3."""
    response = await client.post(f"{SALES_URL}/postings", json=manual_body(resale_line(kitchen["coca"], "3")), headers=as_admin)
    assert response.status_code == 201, response.text
    url = f"{SALES_URL}/postings/{response.json()['data']['id']}"
    before = (await client.get(url, headers=as_admin)).json()["data"]
    replaced = await replace(db_session, count_ctx, kitchen["coca"], "kg", 40, 20000, handlers=HANDLERS)
    assert (await client.get(url, headers=as_admin)).json()["data"] == before
    new = await db_session.get(InventoryItem, replaced.new.id)
    assert (new.is_resale, new.name, new.unit) == (False, "Coca Lata", "kg")


async def test_a_link_of_another_company_does_not_matter(
    db_session, count_ctx, company_b, make_category, make_item, make_link, kitchen
):
    """Case 4."""
    foreign = await make_item(
        company_b, await make_category(company_b, name="Bebidas"), name="Coca Lata", base_unit="un", unit="un", is_resale=True
    )
    await make_link(company_b, key="1", target_kind="resale_item", item_id=foreign.id)
    assert (await _plan(db_session, count_ctx, kitchen["coca"])).blocks == ()


async def test_the_lock_of_the_references_comes_first(client, as_admin, make_item, four_rows):  # noqa: F811
    """Case 5."""

    async def first(call):
        with recorded_statements() as statements:
            response = await call
        assert response.status_code in (200, 201, 204), response.text
        assert_references_first(statements)
        return response.json()["data"] if response.content else None

    water = await make_item(name="Água", base_unit="un", unit="un")
    coke = await make_item(name="Refrigerante", base_unit="un", unit="un", is_resale=True)
    await first(client.post(f"{SALES_URL}/options/items/{water.id}/resale", headers=as_admin))
    body = {"code": "77", "name": "COCA", "target_kind": "resale_item", "item_id": str(coke.id)}
    link = await first(client.post(f"{SALES_URL}/links", json=body, headers=as_admin))
    await first(client.delete(f"{SALES_URL}/links/{link['id']}", headers=as_admin))
    await first(client.post(f"{SALES_URL}/links/accept-suggestions", json={"rows": four_rows}, headers=as_admin))
    await first(client.post(f"{SALES_URL}/links/undo", json={"rows": four_rows, "codes": ["10"]}, headers=as_admin))
    await first(client.post(f"{SALES_URL}/postings", json=manual_body(resale_line(coke, "1")), headers=as_admin))


@pytest.mark.parametrize("link_first", [True, False])
async def test_a_link_made_during_the_change(committed_sales_company, link_first):
    """Case 6, with real commits: whoever is second sees what the first one did."""
    company = committed_sales_company
    item = await committed_raw_item(company, "Queijo", grams=10000)
    async with company["factory"]() as session:
        stored = await session.get(InventoryItem, item.id)
        # In units, to be linked: 10 000 of them
        stored.base_unit, stored.unit, stored.min_stock, stored.max_stock = "un", "un", Decimal(1), None
        await session.commit()
    ctx = SecurityContext(
        user_id=company["admin_id"], company_id=company["company"].id, role=CompanyRole.ADMIN, name="Admin C"
    )  # fmt: skip
    body = {"code": "1", "name": "QUEIJO", "target_kind": "resale_item", "item_id": str(item.id), "mark_as_resale": True}

    async def link(http):
        return await http.post(f"{SALES_URL}/links", json=body, headers=company["admin"])

    async with company["factory"]() as session, AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        if link_first:
            assert (await link(http)).status_code == 200
        await claim_item_references(session, ctx)
        locked = await inventory_repository.get_item(session, company_id=ctx.company_id, item_id=item.id, for_update=True)
        plan = await plan_of(session, ctx, sales_replacement, locked, conversion_of(locked, "kg", 10000, 5000))
        if link_first:
            assert [block.code for block in plan.blocks] == ["ITEM_LINKED_TO_REGISTER"]
            await session.rollback()
        else:
            assert plan.blocks == ()
            waiting = asyncio.create_task(link(http))
            await asyncio.sleep(0.3)
            assert not waiting.done()  # behind the change
            await replace(session, ctx, locked, "kg", 10000, 5000, handlers=HANDLERS)
            await session.commit()
            refused = await waiting
            assert (refused.status_code, error(refused)["code"]) == (422, "LINK_TARGET_INVALID"), refused.text
    async with company["factory"]() as session:
        links = await session.scalar(select(SaleProductLink.item_id).where(SaleProductLink.company_id == ctx.company_id))
        replaced = select(InventoryItemReplacement.id).where(InventoryItemReplacement.old_item_id == item.id)
        assert links == (item.id if link_first else None)
        assert (await session.scalar(replaced) is None) == link_first


