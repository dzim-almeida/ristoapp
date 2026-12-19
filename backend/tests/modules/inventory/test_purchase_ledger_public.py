"""post_purchase_entry and reverse_purchase_entry of the public contract (Inventory 54 §6.5, cases 17 to 30)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.core.errors import AppError
from src.modules.inventory.database.model import MovementType, StockMovement, StockOrigin
from src.modules.inventory.database.supplier_model import SupplierItem, SupplierPriceHistory
from src.modules.inventory.public import (
    InventoryContractError,
    PurchaseRequest,
    StockReference,
    post_purchase_entry,
    reverse_purchase_entry,
)
from src.modules.inventory.schemas.movements import InitialCostRequest, WasteRequest
from src.modules.inventory.services.movements import stage_movement
from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"
REASON = "Pedido recebido com erro"


@pytest.fixture(autouse=True)
def never_commit(db_session, monkeypatch):
    """The contract never commits: the receipt of the caller owns the transaction."""

    async def refuse():
        raise AssertionError("the contract committed")

    monkeypatch.setattr(db_session, "commit", refuse)


@pytest.fixture
def order() -> StockReference:
    return StockReference(origin=StockOrigin.PURCHASING, id=uuid.uuid4(), code="PD-0001")


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")


def entry(item, **fields) -> PurchaseRequest:
    body = {
        "movement_type": "purchase", "item_id": str(item.id), "quantity": "2", "unit": "kg",
        "cost": {"total_value": "70.00"},
    } | fields  # fmt: skip
    return PurchaseRequest.model_validate(body)


async def test_post_writes_a_purchasing_line_with_the_reference(db_session, count_ctx, flour, order):
    """Inventory 54 · case 17."""
    posted = await post_purchase_entry(db_session, count_ctx, entry(flour), reference=order)

    line = await db_session.get(StockMovement, posted.movement_id)
    assert (line.movement_type, line.origin, line.reference_id, line.reference_code) == (
        MovementType.PURCHASE, StockOrigin.PURCHASING, order.id, "PD-0001",
    )  # fmt: skip
    assert (posted.item_id, posted.quantity, posted.total_value, posted.unit_cost, posted.supplier_id) == (
        flour.id, Decimal("2000.0000"), Decimal("70.00"), Decimal("0.03500000"), None,
    )  # fmt: skip
    assert posted.code.startswith("MV-")


async def test_post_refuses_a_reference_of_another_origin(db_session, count_ctx, flour):
    """Inventory 54 · case 18."""
    other = StockReference(origin=StockOrigin.SALES, id=uuid.uuid4(), code="VD-0001")

    with pytest.raises(InventoryContractError):
        await post_purchase_entry(db_session, count_ctx, entry(flour), reference=other)


async def test_post_with_a_linked_supplier_updates_the_price_in_the_same_transaction(
    db_session, count_ctx, flour, order, make_supplier, link_supplier
):
    """Inventory 54 · case 19."""
    supplier = await make_supplier(name="Alvorada")
    link = await link_supplier(supplier, flour)

    posted = await post_purchase_entry(db_session, count_ctx, entry(flour, supplier_id=str(supplier.id)), reference=order)

    await db_session.flush()
    await db_session.refresh(link)
    assert (link.price, link.price_source, link.price_movement_id) == (Decimal("0.03500000"), "entry", posted.movement_id)
    assert posted.supplier_id == supplier.id


async def test_post_refuses_with_the_inventory_errors(
    db_session, count_ctx, flour, order, make_item, make_supplier
):
    """Inventory 54 · case 20."""
    produced = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    inactive = await make_item(name="Inativo", is_active=False)
    supplier = await make_supplier(name="Alvorada")
    future = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    cases = [
        (entry(produced, unit="l"), "SEMI_PREPARED_PURCHASE_NOT_ALLOWED"),
        (entry(inactive), "ITEM_INACTIVE"),
        (entry(flour, supplier_id=str(supplier.id)), "SUPPLIER_NOT_LINKED"),
        (entry(flour, received_at=future), "RECEIVED_AT_IN_FUTURE"),
    ]

    for payload, code in cases:
        with pytest.raises(AppError) as raised:
            await post_purchase_entry(db_session, count_ctx, payload, reference=order)
        assert raised.value.code == code


async def test_post_accepts_a_request_built_with_model_construct(db_session, count_ctx, flour, order):
    """Inventory 54 · case 21."""
    request = PurchaseRequest.model_construct(
        movement_type="purchase", item_id=flour.id, quantity=Decimal("2"), unit="kg", package_id=None,
        cost=InitialCostRequest.model_construct(total_value=Decimal("70.00"), unit_price=None),
        notes=None, reason=None, received_at=None, supplier_id=None,
    )  # fmt: skip

    posted = await post_purchase_entry(db_session, count_ctx, request, reference=order)

    assert posted.total_value == Decimal("70.00")


async def test_the_origin_filter_finds_only_purchasing_lines(
    client, as_admin, db_session, count_ctx, flour, order, add_movement
):
    """Inventory 54 · case 22."""
    posted = await post_purchase_entry(db_session, count_ctx, entry(flour), reference=order)
    await add_movement(flour, movement_type="purchase", quantity="1000")  # a manual Entrada: no origin

    rows = (await client.get(URL, params={"origin": "purchasing"}, headers=as_admin)).json()["data"]

    assert [row["id"] for row in rows] == [str(posted.movement_id)]
    assert rows[0]["reference"]["code"] == "PD-0001"


async def test_a_reference_on_an_exit_is_a_contract_error(db_session, count_ctx, flour, order):
    """Inventory 54 · case 23."""
    payload = WasteRequest.model_validate(
        {"movement_type": "waste", "item_id": str(flour.id), "quantity": "1", "unit": "kg", "reason": "Perda de teste"}
    )

    with pytest.raises(InventoryContractError):
        await stage_movement(db_session, count_ctx, payload, reference=order)


async def test_reverse_writes_a_reversal_with_the_same_origin_and_reference(
    db_session, count_ctx, flour, order
):
    """Inventory 54 · case 24."""
    posted = await post_purchase_entry(db_session, count_ctx, entry(flour), reference=order)

    reversed_ = await reverse_purchase_entry(db_session, count_ctx, posted.movement_id, reference=order, reason=REASON)

    line = await db_session.get(StockMovement, reversed_.reversal_id)
    assert (line.movement_type, line.origin, line.reference_id, line.reversal_of_id) == (
        MovementType.REVERSAL, StockOrigin.PURCHASING, order.id, posted.movement_id,
    )  # fmt: skip
    assert (reversed_.movement_id, line.balance_after, line.average_cost_after) == (posted.movement_id, Decimal(0), None)


async def test_reversing_twice_is_refused(db_session, count_ctx, flour, order):
    """Inventory 54 · case 25."""
    posted = await post_purchase_entry(db_session, count_ctx, entry(flour), reference=order)
    await reverse_purchase_entry(db_session, count_ctx, posted.movement_id, reference=order, reason=REASON)

    with pytest.raises(AppError) as raised:
        await reverse_purchase_entry(db_session, count_ctx, posted.movement_id, reference=order, reason=REASON)

    assert raised.value.code == "MOVEMENT_ALREADY_REVERSED"


async def test_reverse_refuses_lines_that_are_not_this_references_entrada(
    db_session, count_ctx, flour, order, add_movement
):
    """Inventory 54 · case 26."""
    manual = await add_movement(flour, movement_type="purchase", quantity="1000")
    posted = await post_purchase_entry(db_session, count_ctx, entry(flour), reference=order)
    other = StockReference(origin=StockOrigin.PURCHASING, id=uuid.uuid4(), code="PD-0002")
    reversal = await reverse_purchase_entry(db_session, count_ctx, posted.movement_id, reference=order, reason=REASON)

    for movement_id, reference in ((manual.id, order), (posted.movement_id, other), (reversal.reversal_id, order)):
        with pytest.raises(InventoryContractError):
            await reverse_purchase_entry(db_session, count_ctx, movement_id, reference=reference, reason=REASON)


async def test_reverse_of_another_company_is_not_found(
    db_session, count_ctx, company_b, make_item, order, add_movement
):
    """Inventory 54 · case 27."""
    foreign = await make_item(company_b, name="Da B")
    line = await add_movement(foreign, movement_type="purchase", quantity="1000")

    with pytest.raises(AppError) as raised:
        await reverse_purchase_entry(db_session, count_ctx, line.id, reference=order, reason=REASON)

    assert raised.value.code == "MOVEMENT_NOT_FOUND"


async def test_reverse_refuses_when_the_balance_is_already_spent(db_session, count_ctx, flour, order, add_movement):
    """Inventory 54 · case 28."""
    posted = await post_purchase_entry(db_session, count_ctx, entry(flour), reference=order)
    await add_movement(flour, movement_type="waste", quantity="-1500", input_unit="g")

    with pytest.raises(AppError) as raised:
        await reverse_purchase_entry(db_session, count_ctx, posted.movement_id, reference=order, reason=REASON)

    assert raised.value.code == "INSUFFICIENT_STOCK"


async def test_reverse_refuses_a_short_reason(db_session, count_ctx, flour, order):
    """Inventory 54 · case 29."""
    posted = await post_purchase_entry(db_session, count_ctx, entry(flour), reference=order)

    with pytest.raises(InventoryContractError):
        await reverse_purchase_entry(db_session, count_ctx, posted.movement_id, reference=order, reason="   curta   ")


async def test_reversing_the_entry_that_set_the_price_brings_the_previous_one_back(
    db_session, count_ctx, flour, order, make_supplier, link_supplier
):
    """Inventory 54 · case 30."""
    supplier = await make_supplier(name="Alvorada")
    link = await link_supplier(supplier, flour)
    posted = await post_purchase_entry(db_session, count_ctx, entry(flour, supplier_id=str(supplier.id)), reference=order)

    reversed_ = await reverse_purchase_entry(db_session, count_ctx, posted.movement_id, reference=order, reason=REASON)

    await db_session.flush()
    await db_session.refresh(link)
    assert (link.price, link.price_source) == (None, "reversal")
    rows = list(
        await db_session.scalars(
            select(SupplierPriceHistory).where(SupplierPriceHistory.supplier_id == supplier.id).order_by(SupplierPriceHistory.created_at)
        )
    )
    assert [(row.price, row.source) for row in rows] == [(Decimal("0.03500000"), "entry"), (None, "reversal")]
    assert rows[-1].movement_id == reversed_.reversal_id


async def test_an_entrada_with_the_same_cost_owns_the_price_and_the_older_reversal_leaves_it(
    db_session, count_ctx, flour, order, make_supplier, link_supplier
):
    """Inventory 54 Revision 1 · case 38 (done in Purchasing 04): no new history, the older Entrada's reversal keeps the price."""
    supplier = await make_supplier(name="Alvorada")
    link = await link_supplier(supplier, flour)
    first = await post_purchase_entry(db_session, count_ctx, entry(flour, supplier_id=str(supplier.id)), reference=order)
    second = await post_purchase_entry(db_session, count_ctx, entry(flour, supplier_id=str(supplier.id)), reference=order)
    await db_session.flush()
    history = await db_session.scalar(select(func.count()).select_from(SupplierPriceHistory))

    await reverse_purchase_entry(db_session, count_ctx, first.movement_id, reference=order, reason=REASON)

    await db_session.flush()
    await db_session.refresh(link)
    assert (link.price, link.price_movement_id) == (Decimal("0.03500000"), second.movement_id)
    assert await db_session.scalar(select(func.count()).select_from(SupplierPriceHistory)) == history
