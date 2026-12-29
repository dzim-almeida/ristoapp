"""Models, constraints and the code counter of the purchasing module (Purchasing 01 §10, cases 01 to 14 and 17 to 22)."""

import asyncio
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from src.modules.purchasing.constants import format_code
from src.modules.purchasing.database import repository
from src.modules.purchasing.database.model import Purchase, PurchaseItem, PurchaseReceipt

pytestmark = pytest.mark.anyio


async def _fails(db_session, factory) -> str:
    """The constraint that refused the write, inside a savepoint so the test goes on."""
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            await factory()
    return exc_info.value.orig.diag.constraint_name


async def _passes(db_session, factory):
    async with db_session.begin_nested():
        return await factory()


def _now() -> datetime:
    return datetime.now(UTC)


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")


@pytest.fixture
async def entrada(add_movement, flour):
    """An Entrada of the ledger, for a receipt to point to."""
    return await add_movement(flour, movement_type="purchase", quantity="2000", total_value=Decimal("70.00"))


def test_format_code():
    """Case 01 (format)."""
    assert [format_code(1), format_code(42), format_code(10000)] == ["CP-0001", "CP-0042", "CP-10000"]


async def test_the_counter_is_per_company(db_session, company_a, company_b):
    """Case 01."""
    numbers = [await repository.next_code_number(db_session, company_id=company_a.id) for _ in range(3)]
    other = await repository.next_code_number(db_session, company_id=company_b.id)

    assert (numbers, other) == ([1, 2, 3], 1)


async def test_a_rolled_back_creation_gives_the_number_back(db_session, company_a):
    """Case 02."""
    await repository.next_code_number(db_session, company_id=company_a.id)
    savepoint = await db_session.begin_nested()
    assert await repository.next_code_number(db_session, company_id=company_a.id) == 2
    await savepoint.rollback()

    assert await repository.next_code_number(db_session, company_id=company_a.id) == 2


async def test_a_draft_cannot_carry_the_placed_columns(db_session, make_purchase, admin_a):
    """Case 03."""
    name = await _fails(
        db_session,
        lambda: make_purchase(placed_at=_now(), placed_by=admin_a[0].id, placed_by_name="Admin A"),
    )

    assert name == "ck_purchases_status_columns"


async def test_placed_needs_its_date_author_and_estimated_total(db_session, make_purchase, admin_a):
    """Case 04."""
    columns = {"status": "placed", "placed_at": _now(), "placed_by": admin_a[0].id, "placed_by_name": "Admin A"}

    assert await _fails(db_session, lambda: make_purchase(**columns)) == "ck_purchases_status_columns"
    assert await _fails(
        db_session, lambda: make_purchase(**(columns | {"estimated_total": Decimal("10.00"), "placed_at": None}))
    ) == "ck_purchases_status_columns"
    assert (await _passes(db_session, lambda: make_purchase(**(columns | {"estimated_total": Decimal("10.00")})))).status == "placed"


async def test_cancelled_needs_the_reason(db_session, make_purchase, admin_a):
    """Case 05."""
    columns = {"status": "cancelled", "cancelled_at": _now(), "cancelled_by": admin_a[0].id, "cancelled_by_name": "Admin A"}

    assert await _fails(db_session, lambda: make_purchase(**columns)) == "ck_purchases_status_columns"
    assert (await _passes(db_session, lambda: make_purchase(**(columns | {"cancel_reason": "Compra duplicada"})))).status == "cancelled"


async def test_there_is_no_expired_status_and_deleting_a_purchase_deletes_its_lines(
    db_session, make_purchase, make_purchase_item, flour
):
    """Case 06."""
    # Postgres names the first check that fails; the value is outside both the list and the column rules
    assert await _fails(db_session, lambda: make_purchase(status="expired")) in {"ck_purchases_status_valid", "ck_purchases_status_columns"}
    purchase = await make_purchase()
    await make_purchase_item(purchase, flour)

    await db_session.execute(delete(Purchase).where(Purchase.id == purchase.id))

    assert await db_session.scalar(select(func.count()).select_from(PurchaseItem).where(PurchaseItem.purchase_id == purchase.id)) == 0


async def test_a_line_has_a_unit_or_a_package(db_session, make_purchase, make_purchase_item, flour):
    """Case 07."""
    purchase = await make_purchase()
    package = {"package_id": uuid.uuid4(), "package_name": "Saco 25 kg", "package_factor": Decimal("25000")}

    assert await _fails(db_session, lambda: make_purchase_item(purchase, flour, **package)) == "ck_purchase_items_unit_or_package"
    assert await _fails(db_session, lambda: make_purchase_item(purchase, flour, input_unit=None)) == "ck_purchase_items_unit_or_package"
    line = await _passes(db_session, lambda: make_purchase_item(purchase, flour, input_unit=None, **package))
    assert line.package_name == "Saco 25 kg"


async def test_a_reference_price_comes_with_its_source_and_total(db_session, make_purchase, make_purchase_item, flour):
    """Case 08."""
    purchase = await make_purchase()

    assert await _fails(db_session, lambda: make_purchase_item(purchase, flour, reference_price=Decimal("0.035"))) == "ck_purchase_items_reference"
    full = {"reference_price": Decimal("0.035"), "reference_source": "supplier", "estimated_total": Decimal("70.00")}
    assert await _fails(db_session, lambda: make_purchase_item(purchase, flour, **(full | {"reference_source": "guess"}))) == "ck_purchase_items_reference_source_valid"
    assert (await _passes(db_session, lambda: make_purchase_item(purchase, flour, **full))).reference_source == "supplier"


async def test_an_item_enters_a_purchase_once(db_session, make_purchase, make_purchase_item, flour):
    """Case 09."""
    purchase = await make_purchase()
    await make_purchase_item(purchase, flour)

    assert await _fails(db_session, lambda: make_purchase_item(purchase, flour, position=1)) == "uq_purchase_items_purchase_item"


async def test_a_cancelled_line_needs_the_reason(db_session, make_purchase, make_purchase_item, flour, admin_a):
    """Case 10."""
    purchase = await make_purchase()
    columns = {"status": "cancelled", "cancelled_at": _now(), "cancelled_by": admin_a[0].id, "cancelled_by_name": "Admin A"}

    assert await _fails(db_session, lambda: make_purchase_item(purchase, flour, **columns)) == "ck_purchase_items_cancel_columns"
    assert (await _passes(db_session, lambda: make_purchase_item(purchase, flour, **(columns | {"cancel_reason": "Não veio mais"})))).status == "cancelled"


async def test_one_active_receipt_per_line(db_session, make_purchase, make_purchase_item, make_delivery, make_receipt, add_movement, flour):
    """Case 11."""
    purchase = await make_purchase()
    line = await make_purchase_item(purchase, flour)
    delivery = await make_delivery(purchase)
    first = await add_movement(flour, movement_type="purchase", quantity="2000", total_value=Decimal("70.00"))
    second = await add_movement(flour, movement_type="purchase", quantity="2000", total_value=Decimal("70.00"))
    await make_receipt(line, delivery, movement=first)

    assert await _fails(db_session, lambda: make_receipt(line, delivery, movement=second)) == "uq_purchase_receipts_active_item"


async def test_a_reversed_receipt_needs_its_reversal(
    db_session, make_purchase, make_purchase_item, make_delivery, make_receipt, entrada, flour, admin_a
):
    """Case 12."""
    purchase = await make_purchase()
    line = await make_purchase_item(purchase, flour)
    delivery = await make_delivery(purchase)
    columns = {
        "status": "reversed", "reversed_at": _now(), "reversed_by": admin_a[0].id, "reversed_by_name": "Admin A",
        "reversal_reason": "Entrada errada na entrega",
    }  # fmt: skip

    assert await _fails(db_session, lambda: make_receipt(line, delivery, movement=entrada, **columns)) == "ck_purchase_receipts_reversal_columns"


async def test_concurrent_creations_get_distinct_consecutive_numbers(committed_purchasing_company):
    """Case 13."""
    factory, company = committed_purchasing_company["factory"], committed_purchasing_company["company"]

    async def take() -> int:
        async with factory() as session:
            number = await repository.next_code_number(session, company_id=company.id)
            await asyncio.sleep(0.05)  # keeps the transaction open while the other one waits for the row
            await session.commit()
            return number

    numbers = await asyncio.gather(*(take() for _ in range(4)))

    assert sorted(numbers) == [1, 2, 3, 4]


async def test_a_line_cannot_point_to_an_item_or_a_supplier_of_another_company(
    db_session, make_purchase, make_purchase_item, make_item, make_category, make_supplier, company_b, flour
):
    """Case 14."""
    purchase = await make_purchase()
    foreign_item = await make_item(company_b, await make_category(company_b, name="Secos B"))
    foreign_supplier = await make_supplier(company_b, name="Fornecedor B")

    assert await _fails(db_session, lambda: make_purchase_item(purchase, foreign_item)) == "fk_purchase_items_item_inventory_items"
    assert await _fails(
        db_session, lambda: make_purchase_item(purchase, flour, supplier_id=foreign_supplier.id, supplier_name="Fornecedor B")
    ) == "fk_purchase_items_supplier_suppliers"


async def test_a_delivery_has_its_supplier_and_the_copy_of_its_name(db_session, make_purchase, make_delivery, make_supplier):
    """Case 17."""
    purchase = await make_purchase()
    supplier = await make_supplier(name="Alvorada")

    assert await _fails(db_session, lambda: make_delivery(purchase, supplier_id=supplier.id)) == "ck_purchase_deliveries_supplier_name"
    assert await _fails(db_session, lambda: make_delivery(purchase, supplier_name="Alvorada")) == "ck_purchase_deliveries_supplier_name"
    assert (await _passes(db_session, lambda: make_delivery(purchase, supplier_id=supplier.id, supplier_name="Alvorada"))).supplier_name == "Alvorada"
    assert (await _passes(db_session, lambda: make_delivery(purchase))).supplier_id is None  # "Sem fornecedor"


async def test_a_delivery_of_another_company_cannot_be_pointed_to(
    db_session, make_purchase, make_purchase_item, make_delivery, make_receipt, make_item, make_category, company_b, admin_b, entrada, flour
):
    """Case 18: the composite key (company_id, delivery_id) keeps the company. That the delivery belongs to
    the same purchase is a rule of the receipt (Purchasing 04), not of this key (see Revision 2)."""
    purchase_b = await make_purchase(company_b, user=admin_b)
    delivery_b = await make_delivery(purchase_b, company_id=company_b.id, created_by=admin_b[0].id)
    sugar = await make_item(name="Açúcar")
    purchase = await make_purchase()
    line = await make_purchase_item(purchase, flour)
    own_delivery = await make_delivery(purchase)

    assert await _fails(
        db_session, lambda: make_receipt(line, delivery_b, movement=entrada)
    ) == "fk_purchase_receipts_delivery_purchase_deliveries"
    assert await _fails(
        db_session, lambda: make_purchase_item(purchase, sugar, position=1, missed_delivery_id=delivery_b.id)
    ) == "fk_purchase_items_missed_delivery_purchase_deliveries"
    assert (await _passes(db_session, lambda: make_receipt(line, own_delivery, movement=entrada))).delivery_id == own_delivery.id


async def test_a_receipt_needs_a_delivery(db_session, make_purchase, make_purchase_item, make_delivery, make_receipt, entrada, flour):
    """Case 19."""
    purchase = await make_purchase()
    line = await make_purchase_item(purchase, flour)
    delivery = await make_delivery(purchase)

    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            await make_receipt(line, delivery, movement=entrada, delivery_id=None)

    assert exc_info.value.orig.diag.column_name == "delivery_id"


async def test_only_a_pending_line_remembers_the_delivery_it_missed(
    db_session, make_purchase, make_purchase_item, make_delivery, flour, admin_a
):
    """Case 20."""
    purchase = await make_purchase()
    delivery = await make_delivery(purchase)
    cancelled = {"cancelled_at": _now(), "cancelled_by": admin_a[0].id, "cancelled_by_name": "Admin A", "cancel_reason": "Não veio mais"}

    assert await _fails(db_session, lambda: make_purchase_item(purchase, flour, status="received", missed_delivery_id=delivery.id)) == "ck_purchase_items_missed_pending"
    assert await _fails(db_session, lambda: make_purchase_item(purchase, flour, status="cancelled", missed_delivery_id=delivery.id, **cancelled)) == "ck_purchase_items_missed_pending"
    assert (await _passes(db_session, lambda: make_purchase_item(purchase, flour, missed_delivery_id=delivery.id))).missed_delivery_id == delivery.id


async def test_a_purchase_with_a_delivery_cannot_be_deleted(db_session, make_purchase, make_purchase_item, make_delivery, flour):
    """Case 21."""
    purchase = await make_purchase()
    draft = await make_purchase(name="Rascunho")
    await make_purchase_item(draft, flour)
    await make_delivery(purchase)

    assert await _fails(db_session, lambda: db_session.execute(delete(Purchase).where(Purchase.id == purchase.id))) == "fk_purchase_deliveries_purchase_purchases"
    await db_session.execute(delete(Purchase).where(Purchase.id == draft.id))
    assert await db_session.scalar(select(func.count()).select_from(PurchaseItem).where(PurchaseItem.purchase_id == draft.id)) == 0


async def test_receipts_share_a_delivery_and_a_line_may_have_a_reversed_and_an_active_one(
    db_session, make_purchase, make_purchase_item, make_delivery, make_receipt, add_movement, make_item, flour, admin_a
):
    """Case 22."""
    sugar = await make_item(name="Açúcar")
    purchase = await make_purchase()
    flour_line = await make_purchase_item(purchase, flour)
    sugar_line = await make_purchase_item(purchase, sugar, position=1)
    delivery = await make_delivery(purchase)
    entries = [await add_movement(item, movement_type="purchase", quantity="2000", total_value=Decimal("70.00")) for item in (flour, sugar, flour)]

    first = await make_receipt(flour_line, delivery, movement=entries[0])
    await make_receipt(sugar_line, delivery, movement=entries[1])
    await db_session.execute(
        PurchaseReceipt.__table__.update()
        .where(PurchaseReceipt.id == first.id)
        .values(
            status="reversed", reversed_at=_now(), reversed_by=admin_a[0].id, reversed_by_name="Admin A",
            reversal_reason="Entrada errada na entrega", reversal_movement_id=entries[2].id, reversal_movement_code="MV-aaaaaaaa",
        )
    )  # fmt: skip
    second_delivery = await make_delivery(purchase)
    third = await add_movement(flour, movement_type="purchase", quantity="2000", total_value=Decimal("70.00"))
    replacement = await _passes(db_session, lambda: make_receipt(flour_line, second_delivery, movement=third, replaces_receipt_id=first.id))

    assert replacement.replaces_receipt_id == first.id
