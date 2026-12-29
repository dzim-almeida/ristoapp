"""Reads for the purchasing module (Inventory 55 §10, cases 01 to 18)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.inventory.database.model import StockOrigin
from src.modules.inventory.public import (
    PurchaseRequest,
    StockReference,
    get_item_supplier_links,
    get_last_purchases,
    get_stock_items,
    get_supplier_summaries,
    post_purchase_entry,
)

pytestmark = pytest.mark.anyio

T0 = datetime(2026, 12, 1, 12, tzinfo=UTC)


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")


@pytest.fixture
def queries(db_session):
    """The statements the session runs inside the block."""
    engine = db_session.sync_session.get_bind()
    statements: list[str] = []

    def record(conn, cursor, statement, *args):
        statements.append(statement)

    class Spy:
        log = statements

        def __enter__(self):
            statements.clear()
            event.listen(engine, "before_cursor_execute", record)
            return statements

        def __exit__(self, *exc):
            event.remove(engine, "before_cursor_execute", record)

    return Spy()


async def buy(add_movement, item, cost: str, *, days: int = 0, supplier=None, grams: str = "1000"):
    """An Entrada straight in the ledger: `cost` R$ per base unit."""
    fields = {
        "movement_type": "purchase", "quantity": grams, "unit_cost": Decimal(cost),
        "total_value": Decimal(cost) * Decimal(grams), "effective_at": T0 + timedelta(days=days),
    }  # fmt: skip
    if supplier is not None:
        fields["supplier_id"] = supplier.id
    return await add_movement(item, **fields)


async def test_links_by_supplier_name_with_price(db_session, count_ctx, flour, make_supplier, link_supplier):
    """Case 01."""
    zeta = await make_supplier(name="Zeta Atacado")
    alfa = await make_supplier(name="Alfa Distribuidora")
    await link_supplier(zeta, flour)
    await link_supplier(alfa, flour, Decimal("0.03290000"))

    links = (await get_item_supplier_links(db_session, count_ctx, [flour.id]))[flour.id]

    assert [(link.supplier_name, link.price) for link in links] == [
        ("Alfa Distribuidora", Decimal("0.03290000")),
        ("Zeta Atacado", None),
    ]
    assert links[0].price_updated_at is not None and links[1].price_updated_at is None
    assert links[0].supplier_id == alfa.id and links[0].item_id == flour.id


async def test_inactive_supplier_comes_flagged(db_session, count_ctx, flour, make_supplier, link_supplier):
    """Case 02."""
    await link_supplier(await make_supplier(name="Fora de linha", is_active=False), flour)

    [link] = (await get_item_supplier_links(db_session, count_ctx, [flour.id]))[flour.id]

    assert link.supplier_is_active is False


async def test_item_without_links_maps_to_empty(db_session, count_ctx, flour):
    """Case 03."""
    assert await get_item_supplier_links(db_session, count_ctx, [flour.id]) == {flour.id: []}


async def test_item_of_another_company_is_absent(
    db_session, count_ctx, make_item, make_category, make_supplier, link_supplier, company_b
):
    """Case 04."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))
    await link_supplier(await make_supplier(company_b, name="Fornecedor B"), other)

    assert await get_item_supplier_links(db_session, count_ctx, [other.id]) == {}


async def test_reads_take_no_locks(db_session, count_ctx, flour, make_supplier, link_supplier, add_movement, queries):
    """Case 05: nothing is written or locked (no FOR UPDATE/SHARE in any statement; the supplier lock of
    an Entrada belongs to the receipt, not to the read)."""
    supplier = await make_supplier(name="Alfa")
    await link_supplier(supplier, flour)
    await buy(add_movement, flour, "0.03", supplier=supplier)

    with queries as statements:
        await get_item_supplier_links(db_session, count_ctx, [flour.id])
        await get_last_purchases(db_session, count_ctx, [flour.id])
        await get_supplier_summaries(db_session, count_ctx, [supplier.id])

    assert statements and not [sql for sql in statements if " FOR " in sql.upper()]
    assert not [sql for sql in statements if sql.lstrip().upper().startswith(("INSERT", "UPDATE", "DELETE"))]


async def test_item_never_bought_is_absent(db_session, count_ctx, flour):
    """Case 06."""
    assert await get_last_purchases(db_session, count_ctx, [flour.id]) == {}


async def test_last_purchase_is_the_latest_entrada(db_session, count_ctx, flour, add_movement):
    """Case 07: R$ 30/kg then R$ 35/kg."""
    await buy(add_movement, flour, "0.03000000", days=0)
    await buy(add_movement, flour, "0.03500000", days=1)

    last = (await get_last_purchases(db_session, count_ctx, [flour.id]))[flour.id]

    assert (last.unit_cost, last.received_at, last.item_id) == (Decimal("0.03500000"), T0 + timedelta(days=1), flour.id)


async def test_last_purchase_follows_the_ledger_order_not_the_date(db_session, count_ctx, flour, add_movement):
    """Case 08: the second Entrada has an earlier date of the fact."""
    await buy(add_movement, flour, "0.03000000", days=5)
    await buy(add_movement, flour, "0.03500000", days=1)

    last = (await get_last_purchases(db_session, count_ctx, [flour.id]))[flour.id]

    assert (last.unit_cost, last.received_at) == (Decimal("0.03500000"), T0 + timedelta(days=1))


async def test_reversed_entrada_is_skipped(db_session, count_ctx, flour, add_movement):
    """Case 09."""
    await buy(add_movement, flour, "0.03000000", days=0)
    second = await buy(add_movement, flour, "0.03500000", days=1)
    await add_movement(
        flour, movement_type="reversal", reversal_of_id=second.id, quantity="-1000", reason="Errada",
        total_value=Decimal("-35.00"), effective_at=T0 + timedelta(days=2),
    )  # fmt: skip

    last = (await get_last_purchases(db_session, count_ctx, [flour.id]))[flour.id]

    assert last.unit_cost == Decimal("0.03000000")


async def test_supplier_of_the_latest_entrada_that_had_one(db_session, count_ctx, flour, make_supplier, add_movement):
    """Case 10."""
    supplier = await make_supplier(name="Alfa")
    await buy(add_movement, flour, "0.03000000", days=0, supplier=supplier)
    await buy(add_movement, flour, "0.03500000", days=1)

    last = (await get_last_purchases(db_session, count_ctx, [flour.id]))[flour.id]

    assert (last.unit_cost, last.supplier_id) == (Decimal("0.03500000"), supplier.id)


async def test_entrada_of_a_purchase_counts(db_session, count_ctx, flour):
    """Case 11: the Entrada written by post_purchase_entry (origin purchasing)."""
    reference = StockReference(origin=StockOrigin.PURCHASING, id=uuid.uuid4(), code="CP-0001")
    request = PurchaseRequest.model_validate(
        {"movement_type": "purchase", "item_id": str(flour.id), "quantity": "2", "unit": "kg", "cost": {"total_value": "70.00"}}
    )
    posted = await post_purchase_entry(db_session, count_ctx, request, reference=reference)

    last = (await get_last_purchases(db_session, count_ctx, [flour.id]))[flour.id]

    assert last.unit_cost == posted.unit_cost == Decimal("0.03500000")


async def test_last_purchase_carries_the_quantity_in_base_units(db_session, count_ctx, flour, add_movement):
    """Case 16 (Revision 3): the latest Entrada was 5 kg of an item in grams."""
    await buy(add_movement, flour, "0.03000000", days=0, grams="5000")

    last = (await get_last_purchases(db_session, count_ctx, [flour.id]))[flour.id]

    assert last.quantity_base == Decimal("5000")


async def test_quantity_comes_from_the_entrada_that_is_not_reversed(db_session, count_ctx, flour, add_movement):
    """Case 17 (Revision 3): the latest Entrada was reversed; the earlier one had 2 kg."""
    await buy(add_movement, flour, "0.03000000", days=0, grams="2000")
    second = await buy(add_movement, flour, "0.03500000", days=1, grams="7000")
    await add_movement(
        flour, movement_type="reversal", reversal_of_id=second.id, quantity="-7000", reason="Errada",
        total_value=Decimal("-245.00"), effective_at=T0 + timedelta(days=2),
    )  # fmt: skip

    last = (await get_last_purchases(db_session, count_ctx, [flour.id]))[flour.id]

    assert (last.quantity_base, last.unit_cost, last.received_at) == (Decimal("2000"), Decimal("0.03000000"), T0)


async def test_quantity_is_the_latest_entrada_even_without_supplier(
    db_session, count_ctx, flour, make_supplier, add_movement
):
    """Case 18 (Revision 3): the latest Entrada (3 kg) has no supplier; the earlier one (1 kg) has F."""
    supplier = await make_supplier(name="Alfa")
    await buy(add_movement, flour, "0.03000000", days=0, supplier=supplier, grams="1000")
    await buy(add_movement, flour, "0.03500000", days=1, grams="3000")

    last = (await get_last_purchases(db_session, count_ctx, [flour.id]))[flour.id]

    assert (last.quantity_base, last.supplier_id) == (Decimal("3000"), supplier.id)


async def test_another_company_has_no_last_purchase_here(
    db_session, count_ctx, make_item, make_category, add_movement, company_b
):
    """Case 12."""
    other = await make_item(company_b, await make_category(company_b, name="Secos B"))
    await buy(add_movement, other, "0.03")

    assert await get_last_purchases(db_session, count_ctx, [other.id]) == {}


async def test_stock_items_carry_the_maximum(db_session, count_ctx, make_item):
    """Case 13: 5 kg of maximum, in the base unit; none stays None."""
    with_max = await make_item(name="Com máximo", min_stock=Decimal(1000), max_stock=Decimal(5000))
    without = await make_item(name="Sem máximo", min_stock=Decimal(1000), max_stock=None)

    items = await get_stock_items(db_session, count_ctx, [with_max.id, without.id])

    assert (items[with_max.id].max_stock, items[without.id].max_stock) == (Decimal(5000), None)


async def test_number_of_queries_does_not_grow(
    db_session, count_ctx, make_item, make_supplier, link_supplier, add_movement, queries
):
    """Case 14: 3 and 40 items, one query for the links and two for the last purchases."""
    supplier = await make_supplier(name="Alfa")
    items = []
    for index in range(40):
        item = await make_item(name=f"Insumo {index}")
        await link_supplier(supplier, item)
        await buy(add_movement, item, "0.03", supplier=supplier)
        items.append(item)

    async def count(read, subset):
        with queries as statements:
            await read(db_session, count_ctx, [item.id for item in subset])
        return len(statements)

    assert await count(get_item_supplier_links, items[:3]) == await count(get_item_supplier_links, items) == 1
    assert await count(get_last_purchases, items[:3]) == await count(get_last_purchases, items) == 2


async def test_supplier_summaries(
    db_session, count_ctx, make_supplier, make_vendor, company_b, queries
):
    """Case 15."""
    with_vendors = await make_supplier(name="Com vendedores")
    await make_vendor(with_vendors, name="José Santos", phone="11984321120", is_primary=True)
    await make_vendor(with_vendors, name="Outro", phone="11999990000")
    alone = await make_supplier(name="Sem vendedor")
    inactive = await make_supplier(name="Inativo", is_active=False)
    foreign = await make_supplier(company_b, name="De outra empresa")

    result = await get_supplier_summaries(db_session, count_ctx, [with_vendors.id, alone.id, inactive.id, foreign.id])

    assert foreign.id not in result
    assert (result[with_vendors.id].primary_vendor_name, result[with_vendors.id].primary_vendor_phone) == ("José Santos", "11984321120")
    assert (result[alone.id].primary_vendor_name, result[alone.id].primary_vendor_phone) == (None, None)
    assert result[inactive.id].is_active is False and result[with_vendors.id].name == "Com vendedores"

    many = [(await make_supplier(name=f"Fornecedor {index}")).id for index in range(30)]
    sizes = []
    for ids in ([with_vendors.id, alone.id], many):
        with queries as statements:
            await get_supplier_summaries(db_session, count_ctx, ids)
        sizes.append(len(statements))
    assert sizes == [1, 1]
