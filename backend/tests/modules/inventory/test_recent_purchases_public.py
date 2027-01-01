"""The two latest purchases of each item, for who never made a complete count (Inventory 72 §10)."""

from decimal import Decimal as D

import pytest

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.public import get_recent_purchases
from tests.modules.inventory.conftest import make_supplier, replace_item  # noqa: F401
from tests.modules.inventory.test_purchase_totals_public import B0, B1, B2, DAY, buy, flour, statements_of, undo  # noqa: F401

pytestmark = pytest.mark.anyio


async def costs(session, ctx, item) -> list[D]:
    """R$ per base unit, the latest first."""
    return [each.unit_cost for each in (await get_recent_purchases(session, ctx)).get(item.id, ())]


async def test_the_two_latest_of_three(db_session, count_ctx, flour, buy, make_supplier):  # noqa: F811
    """Case 02: whatever the supplier."""
    await buy(flour, "10.00", "1000", B0)
    await buy(flour, "20.00", "1000", B1, await make_supplier(name="Norte"))
    await buy(flour, "60.00", "2000", B2)

    latest, before = (await get_recent_purchases(db_session, count_ctx))[flour.id]

    assert (latest.unit_cost, latest.quantity_base, latest.received_at) == (D("0.03"), 2000, B2)
    assert (before.unit_cost, before.received_at) == (D("0.02"), B1)


async def test_a_single_purchase_and_none(db_session, count_ctx, flour, buy, make_item):  # noqa: F811
    """Case 03."""
    rice = await make_item(name="Arroz")
    await buy(flour, "10.00", "1000", B0)

    assert await costs(db_session, count_ctx, flour) == [D("0.01")]
    assert rice.id not in await get_recent_purchases(db_session, count_ctx)


async def test_a_reversed_purchase_gives_no_price(db_session, count_ctx, flour, buy, undo):  # noqa: F811
    """Case 04."""
    await buy(flour, "10.00", "1000", B0)
    await buy(flour, "20.00", "1000", B1)
    await undo(flour, await buy(flour, "90.00", "1000", B2))

    assert await costs(db_session, count_ctx, flour) == [D("0.02"), D("0.01")]


async def test_the_date_of_the_fact_decides(db_session, count_ctx, flour, buy):  # noqa: F811
    """Case 05: an old note posted later is still older; on the same date, the last one posted wins."""
    await buy(flour, "30.00", "1000", B2)
    await buy(flour, "10.00", "1000", B0)
    await buy(flour, "20.00", "1000", B1)
    await buy(flour, "25.00", "1000", B1)

    assert await costs(db_session, count_ctx, flour) == [D("0.03"), D("0.025")]


async def test_a_changed_unit(db_session, count_ctx, flour, buy, replace_item):  # noqa: F811
    """Case 06: 10 kg are 50 un, so R$ 0.02 per gram is R$ 4.00 per unit."""
    await buy(flour, "80.00", "4000", B0)
    units = await replace_item(flour, "un", "10000", "50")
    await buy(units, "45.00", "10", B1)

    latest, before = (await get_recent_purchases(db_session, count_ctx))[units.id]

    assert (latest.unit_cost, before.unit_cost, before.quantity_base) == (D("4.5"), 4, 20)
    assert flour.id not in await get_recent_purchases(db_session, count_ctx)


async def test_another_company_is_out(db_session, count_ctx, admin_b, company_b, flour, buy):  # noqa: F811
    """Case 07."""
    await buy(flour, "10.00", "1000", B0)
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    assert await get_recent_purchases(db_session, other) == {}


async def test_the_number_of_queries_is_fixed(db_session, count_ctx, buy, make_item):  # noqa: F811
    """Case 08: 3 and 40 items, none with a lock."""

    async def cost(total: int) -> int:
        for n in range(total):
            item = await make_item(name=f"Insumo {total}-{n}")
            await buy(item, "10.00", "1000", B0 - DAY)
            await buy(item, "11.00", "1000", B0)
        with statements_of(db_session) as statements:
            await get_recent_purchases(db_session, count_ctx)
        assert not any("FOR UPDATE" in statement or "FOR SHARE" in statement for statement in statements)
        return len(statements)

    assert (await cost(3), await cost(40)) == (2, 2)
