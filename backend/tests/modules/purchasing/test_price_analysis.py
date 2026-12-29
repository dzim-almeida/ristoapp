"""Price analysis of a completed purchase (Purchasing 13 §10, cases 01 to 31).

The purchases are built straight in the database, so each case controls the frozen reference, the
quantity and the value of the receipt; a few cases go through the routes."""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal

import pytest
from sqlalchemy import select

from src.modules.purchasing.database.model import Purchase, PurchaseReceipt
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import BASE

pytestmark = pytest.mark.anyio

WHEN = datetime(2026, 12, 15, 14, tzinfo=UTC)


def url(purchase) -> str:
    return f"{BASE}/{purchase.id}/price-analysis"


def money(value) -> Decimal:
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class L:
    """A line of the purchase under test. Quantities in base units; `ref` is R$ per base unit."""

    item: object
    ordered: str = "2000"
    ref: str | None = "0.0329"
    received: str | None = "2000"  # None: not received
    paid: str | None = "70.00"
    supplier: object = None
    receipt_supplier: object = "same"  # "same" | None | a supplier
    cancel: str | None = None  # a reason: the line is cancelled (reversed receipt when `received` is set)
    replaces: bool = False  # the active receipt replaced a reversed one
    receipt_columns: dict = field(default_factory=dict)
    line_columns: dict = field(default_factory=dict)


@pytest.fixture
def build(db_session, make_purchase, make_purchase_item, make_delivery, make_receipt, add_movement, admin_a):
    """`await build(L(...), L(...), status="completed")`: the purchase, its lines and receipts."""

    async def factory(*lines: L, status: str = "completed", **purchase_columns) -> Purchase:
        frozen = [
            money(Decimal(each.ref) * Decimal(each.ordered)) if each.ref is not None else None for each in lines
        ]
        estimated = sum((value for value in frozen if value is not None), Decimal("0.00"))
        purchase = await make_purchase(
            name="Compra analisada", status=status, placed_at=WHEN, placed_by=admin_a[0].id, placed_by_name="Admin A",
            estimated_total=estimated, completed_at=WHEN if status == "completed" else None,
            **purchase_columns,
        )  # fmt: skip
        for position, each in enumerate(lines):
            columns = {
                "quantity": Decimal(each.ordered) / 1000, "quantity_base": Decimal(each.ordered),
                "reference_price": Decimal(each.ref) if each.ref is not None else None,
                "reference_source": "supplier" if each.ref is not None else None,
                "estimated_total": frozen[position],
                "supplier_id": each.supplier.id if each.supplier else None,
                "supplier_name": each.supplier.name if each.supplier else None,
                "status": "received" if each.received is not None and each.cancel is None else "pending",
            }  # fmt: skip
            if each.cancel is not None:
                columns |= {
                    "status": "cancelled", "cancelled_at": WHEN, "cancelled_by": admin_a[0].id,
                    "cancelled_by_name": "Admin A", "cancel_reason": each.cancel,
                }  # fmt: skip
            row = await make_purchase_item(purchase, each.item, position=position, **(columns | each.line_columns))
            if each.received is None:
                continue
            delivery = await make_delivery(purchase, received_at=WHEN)
            supplier = each.supplier if each.receipt_supplier == "same" else each.receipt_supplier
            movement = await add_movement(
                each.item, movement_type="purchase", quantity=each.received, total_value=Decimal(each.paid)
            )
            receipt_columns = {
                "quantity": Decimal(each.received) / 1000, "quantity_base": Decimal(each.received),
                "total_value": Decimal(each.paid), "unit_cost": (Decimal(each.paid) / Decimal(each.received)).quantize(Decimal("0.00000001")),
                "supplier_id": supplier.id if supplier else None, "received_at": WHEN,
            }  # fmt: skip
            if each.replaces:
                old_movement = await add_movement(each.item, movement_type="purchase", quantity=each.received, total_value=Decimal("70.00"))
                undo = await add_movement(each.item, movement_type="purchase", quantity=each.received, total_value=Decimal("70.00"))
                old = await make_receipt(row, delivery, movement=old_movement)
                await db_session.execute(
                    PurchaseReceipt.__table__.update().where(PurchaseReceipt.id == old.id).values(
                        status="reversed", reversed_at=WHEN, reversed_by=admin_a[0].id, reversed_by_name="Admin A",
                        reversal_reason="Valor da nota diferente", reversal_movement_id=undo.id, reversal_movement_code="MV-aaaaaaaa",
                    )
                )  # fmt: skip
                receipt_columns["replaces_receipt_id"] = old.id
            receipt = await make_receipt(row, delivery, movement=movement, **(receipt_columns | each.receipt_columns))
            if each.cancel is not None:  # the receipt was reversed: the line is cancelled
                undo = await add_movement(each.item, movement_type="purchase", quantity=each.received, total_value=Decimal(each.paid))
                await db_session.execute(
                    PurchaseReceipt.__table__.update().where(PurchaseReceipt.id == receipt.id).values(
                        status="reversed", reversed_at=WHEN, reversed_by=admin_a[0].id, reversed_by_name="Admin A",
                        reversal_reason=each.cancel, reversal_movement_id=undo.id, reversal_movement_code="MV-bbbbbbbb",
                    )
                )  # fmt: skip
        return purchase

    return factory


async def analysis(client, headers, purchase) -> dict:
    response = await client.get(url(purchase), headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")


@pytest.fixture
async def sugar(make_item):
    return await make_item(name="Açúcar")


@pytest.fixture
async def salt(make_item):
    return await make_item(name="Sal")


def one(data: dict, name: str | None = None) -> dict:
    return data["items"][0] if name is None else next(each for each in data["items"] if each["item"]["name"] == name)


# --- one line ------------------------------------------------------------------------------------


async def test_a_completed_purchase_with_two_items(client, as_admin, build, flour, sugar):
    """Case 01."""
    purchase = await build(L(flour), L(sugar))

    data = await analysis(client, as_admin, purchase)

    assert [each["item"]["name"] for each in data["items"]] == ["Farinha", "Açúcar"]
    assert (data["code"], data["items_count"], data["purchase_id"]) == (f"CP-{purchase.code_number:04d}", 2, str(purchase.id))
    assert datetime.fromisoformat(data["placed_at"]) == WHEN == datetime.fromisoformat(data["completed_at"])


async def test_paid_above_the_reference(client, as_admin, build, flour):
    """Case 02: R$ 32,90/kg, 2 kg ordered and received for R$ 70,00."""
    line = one(await analysis(client, as_admin, await build(L(flour))))

    assert (line["paid_unit_price"], line["unit_difference"], line["unit_difference_percent"]) == ("35.0000", "2.1000", "6.4")
    assert (line["reference_price"], line["estimated_for_received"], line["paid_total"], line["price_impact"]) == (
        "32.9000", "65.80", "70.00", "4.20",
    )  # fmt: skip


async def test_paid_below_the_reference(client, as_admin, build, flour):
    """Case 03."""
    line = one(await analysis(client, as_admin, await build(L(flour, paid="60.00"))))

    assert (line["unit_difference"], line["price_impact"]) == ("-2.9000", "-5.80")


async def test_paid_equal_to_the_reference(client, as_admin, build, flour):
    """Case 04."""
    line = one(await analysis(client, as_admin, await build(L(flour, paid="65.80"))))

    assert (Decimal(line["unit_difference"]), Decimal(line["price_impact"])) == (0, 0)


async def test_received_less_than_ordered(client, as_admin, build, flour):
    """Case 05."""
    line = one(await analysis(client, as_admin, await build(L(flour, received="1500", paid="52.50"))))

    assert (line["estimated_for_received"], line["price_impact"]) == ("49.35", "3.15")
    assert (line["ordered_quantity_display"], line["received_quantity_display"]) == ("2.000", "1.500")


async def test_received_more_than_ordered(client, as_admin, build, flour):
    """Case 06: 2.5 kg at R$ 35,00/kg."""
    line = one(await analysis(client, as_admin, await build(L(flour, received="2500", paid="87.50"))))

    assert (line["estimated_for_received"], line["price_impact"]) == ("82.25", "5.25")


async def test_received_in_boxes_is_compared_in_the_base_unit(client, as_admin, build, flour):
    """Case 07: ordered in kg, received as 2 boxes of 5 kg for R$ 300,00."""
    columns = {"input_unit": None, "package_id": uuid.uuid4(), "package_name": "Caixa 5 kg", "package_factor": Decimal("5000"), "quantity": Decimal(2)}
    line = one(await analysis(client, as_admin, await build(L(flour, received="10000", paid="300.00", receipt_columns=columns))))

    assert line["paid_unit_price"] == "30.0000"
    assert line["received_quantity_display"] == "10.000"


async def test_an_item_shown_in_grams(client, as_admin, build, make_item):
    """Case 08."""
    grams = await make_item(name="Fermento", unit="g")

    line = one(await analysis(client, as_admin, await build(L(grams, ref="0.0329", paid="70.00"))))

    assert (line["reference_price"], line["paid_unit_price"], line["unit_difference"]) == ("0.0329", "0.0350", "0.0021")


async def test_an_item_in_units(client, as_admin, build, make_item):
    """Case 09: base and display unit un, ordered in a box of 12."""
    tins = await make_item(name="Milho em lata", base_unit="un", unit="un")

    line = one(await analysis(client, as_admin, await build(L(tins, ordered="12", ref="3.5", received="12", paid="48.00"))))

    assert (line["reference_price"], line["paid_unit_price"], line["unit_difference"]) == ("3.5000", "4.0000", "0.5000")


async def test_rounding_is_half_up(client, as_admin, build, flour):
    """Case 10: 0.1 kg at R$ 10,05/kg is R$ 1,005."""
    line = one(await analysis(client, as_admin, await build(L(flour, ordered="100", ref="0.01005", received="100", paid="1.01"))))

    assert line["estimated_for_received"] == "1.01"


async def test_a_reference_from_the_last_purchase(client, as_admin, build, flour):
    """Case 11."""
    line = one(await analysis(client, as_admin, await build(L(flour, line_columns={"reference_source": "last_purchase"}))))

    assert (line["reference_source"], line["unit_difference"]) == ("last_purchase", "2.1000")


async def test_the_frozen_reference_is_used(client, as_admin, build, flour, make_supplier, link_supplier):
    """Case 12: the supplier changed the price after "Feito"."""
    supplier = await make_supplier(name="Alvorada")
    await link_supplier(supplier, flour, Decimal("0.0500"))

    line = one(await analysis(client, as_admin, await build(L(flour, supplier=supplier))))

    assert line["reference_price"] == "32.9000"


# --- special lines -------------------------------------------------------------------------------


async def test_a_reversed_receipt_cancels_the_line(client, as_admin, build, flour, sugar):
    """Case 13."""
    purchase = await build(L(flour, cancel="Entrada lançada por engano"), L(sugar))

    data = await analysis(client, as_admin, purchase)

    line = one(data, "Farinha")
    assert (line["status"], line["cancel_reason"], line["received_quantity_display"], line["price_impact"]) == (
        "cancelled", "Entrada lançada por engano", None, None,
    )  # fmt: skip
    assert (data["totals"]["paid_total"], data["totals"]["estimated_total"], data["cancelled_count"]) == ("70.00", "131.60", 1)


async def test_a_pending_line_cancelled_by_the_closing(client, as_admin, build, flour, sugar):
    """Case 14."""
    purchase = await build(L(flour, received=None, paid=None, cancel="Resto não vem mais nesta compra"), L(sugar))

    data = await analysis(client, as_admin, purchase)

    assert (one(data, "Farinha")["status"], data["totals"]["paid_total"], data["totals"]["estimated_total"]) == ("cancelled", "70.00", "131.60")


async def test_a_received_line_without_a_reference_is_shown_but_not_compared(client, as_admin, build, flour):
    """Case 15."""
    purchase = await build(L(flour, ref=None, paid="20.00"))

    data = await analysis(client, as_admin, purchase)

    line = one(data)
    assert (line["status"], line["paid_total"], line["reference_price"], line["unit_difference"], line["price_impact"], line["estimated_for_received"]) == (
        "received", "20.00", None, None, None, None,
    )  # fmt: skip
    assert (data["without_reference_count"], data["compared_count"], data["totals"]["paid_total"], data["totals"]["compared_paid"]) == (1, 0, "20.00", "0.00")


async def test_a_corrected_receipt_counts_the_new_value(client, as_admin, build, flour):
    """Case 16: R$ 70,00 corrected to R$ 64,00."""
    data = await analysis(client, as_admin, await build(L(flour, paid="64.00", replaces=True)))

    line = one(data)
    assert (line["paid_total"], line["corrected"], data["corrected_count"]) == ("64.00", True, 1)


async def test_a_line_with_a_supplier_received_without_one(client, as_admin, build, flour, make_supplier):
    """Case 17."""
    supplier = await make_supplier(name="Alvorada")

    line = one(await analysis(client, as_admin, await build(L(flour, supplier=supplier, receipt_supplier=None))))

    assert (line["received_without_supplier"], line["supplier"]["name"]) == (True, "Alvorada")


# --- totals --------------------------------------------------------------------------------------


async def test_totals_of_the_purchase(client, as_admin, build, flour, sugar, salt):
    """Case 18: one compared (1.5 of 2 kg), one without reference, one cancelled."""
    purchase = await build(
        L(flour, received="1500", paid="52.50"), L(sugar, ref=None, paid="20.00"), L(salt, cancel="Não veio na entrega")
    )

    totals = (await analysis(client, as_admin, purchase))["totals"]

    assert totals == {
        "estimated_total": "131.60", "paid_total": "72.50", "difference": "-59.10", "compared_estimated": "49.35",
        "compared_paid": "52.50", "price_impact": "3.15", "price_impact_percent": "6.4",
        "quantity_effect": "-16.45", "without_reference_paid": "20.00", "not_received_estimated": "65.80",
    }  # fmt: skip


async def test_totals_by_order(client, as_admin, build, flour, sugar, salt, make_supplier):
    """Case 19: two suppliers and "Sem fornecedor" last."""
    zeta, alpha = await make_supplier(name="Zeta"), await make_supplier(name="Alfa")
    purchase = await build(L(flour, supplier=zeta), L(sugar, supplier=alpha), L(salt, paid="60.00"))

    orders = (await analysis(client, as_admin, purchase))["orders"]

    assert [(each["supplier"] or {}).get("name") for each in orders] == ["Alfa", "Zeta", None]
    assert [each["paid_total"] for each in orders] == ["70.00", "70.00", "60.00"]
    assert orders[2]["price_impact"] == "-5.80"


@pytest.mark.parametrize("status", ["placed", "cancelled"])
async def test_only_a_completed_purchase_has_an_analysis(client, as_admin, build, flour, status, admin_a):
    """Case 20."""
    extra = (
        {"cancelled_at": WHEN, "cancelled_by": admin_a[0].id, "cancelled_by_name": "Admin A", "cancel_reason": "Compra feita por engano"}
        if status == "cancelled"
        else {}
    )
    purchase = await build(L(flour, received=None, paid=None), status=status, **extra)

    response = await client.get(url(purchase), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_NOT_COMPLETED")


async def test_a_draft_and_a_placed_purchase_with_a_receipt_are_refused(client, as_admin, make_purchase, build, flour):
    """Case 20 (draft; placed with a receipt)."""
    draft = await make_purchase(name="rascunho")
    receiving = await build(L(flour), status="placed")

    assert [(await client.get(url(each), headers=as_admin)).status_code for each in (draft, receiving)] == [409, 409]


async def test_a_completed_purchase_cancelled_afterwards(client, as_admin, build, flour, admin_a):
    """Case 21."""
    purchase = await build(
        L(flour, cancel="Entrada lançada por engano"), status="cancelled", cancelled_at=WHEN, cancelled_by=admin_a[0].id,
        cancelled_by_name="Admin A", cancel_reason="Compra feita por engano",
    )  # fmt: skip

    response = await client.get(url(purchase), headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_NOT_COMPLETED")


async def test_the_cook_is_refused(client, as_cook, build, flour):
    """Case 22."""
    response = await client.get(url(await build(L(flour))), headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_a_purchase_of_another_company_is_not_found(client, as_admin_b, build, flour):
    """Case 23."""
    response = await client.get(url(await build(L(flour))), headers=as_admin_b)

    assert (response.status_code, error(response)["code"]) == (404, "PURCHASE_NOT_FOUND")


async def test_the_number_of_queries_is_fixed(client, as_admin, build, make_item, count_queries):
    """Case 24: 1 and 100 lines, three queries on the purchase tables."""
    items = [await make_item(name=f"Insumo {number:03d}") for number in range(100)]
    small = await build(L(items[0]))
    large = await build(*[L(item, paid="70.00") for item in items])

    def purchase_statements(statements):
        return [each for each in statements if "FROM purchase" in each]

    with count_queries() as few:
        assert (await client.get(url(small), headers=as_admin)).status_code == 200
    with count_queries() as many:
        assert (await client.get(url(large), headers=as_admin)).status_code == 200

    assert len(few) == len(many)
    assert len(purchase_statements(many)) == 3


async def test_reading_twice_writes_nothing(client, as_admin, build, flour, db_session):
    """Case 25."""
    purchase = await build(L(flour))
    before = (await db_session.scalar(select(Purchase.updated_at).where(Purchase.id == purchase.id)))

    first = await analysis(client, as_admin, purchase)
    second = await analysis(client, as_admin, purchase)

    assert first == second
    assert await db_session.scalar(select(Purchase.updated_at).where(Purchase.id == purchase.id)) == before


# --- the rest of the difference (Revision 1) ----------------------------------------------------


async def test_nothing_received(client, as_admin, build, flour, sugar):
    """Case 26."""
    purchase = await build(
        L(flour, received=None, paid=None, cancel="Resto não vem mais nesta compra"),
        L(sugar, received=None, paid=None, cancel="Resto não vem mais nesta compra"),
    )

    totals = (await analysis(client, as_admin, purchase))["totals"]

    assert (totals["paid_total"], totals["compared_paid"], totals["compared_estimated"], totals["price_impact"]) == ("0.00",) * 4
    assert totals["price_impact_percent"] is None
    assert (totals["not_received_estimated"], totals["difference"]) == ("131.60", "-131.60")


async def test_a_cancelled_line_keeps_its_frozen_estimate(client, as_admin, build, flour):
    """Case 27."""
    purchase = await build(L(flour, received=None, paid=None, cancel="Resto não vem mais nesta compra"))

    data = await analysis(client, as_admin, purchase)

    assert (one(data)["estimated_total"], data["totals"]["not_received_estimated"], one(data)["paid_total"]) == ("65.80", "65.80", None)
    assert (data["totals"]["compared_estimated"], data["totals"]["compared_paid"]) == ("0.00", "0.00")


async def test_less_than_ordered_gives_a_negative_quantity_effect(client, as_admin, build, flour):
    """Case 28."""
    totals = (await analysis(client, as_admin, await build(L(flour, received="1500", paid="52.50"))))["totals"]

    assert (totals["quantity_effect"], totals["price_impact"], totals["difference"]) == ("-16.45", "3.15", "-13.30")


async def test_without_a_reference_the_line_has_no_frozen_estimate(client, as_admin, build, flour):
    """Case 29."""
    data = await analysis(client, as_admin, await build(L(flour, ref=None, paid="20.00")))

    assert (one(data)["estimated_total"], data["totals"]["without_reference_paid"], data["totals"]["quantity_effect"]) == (None, "20.00", "0.00")


async def test_the_identity_holds_exactly_in_the_purchase_and_in_each_order(
    client, as_admin, build, flour, sugar, salt, make_item, make_supplier
):
    """Case 30."""
    pepper = await make_item(name="Pimenta")
    a, b = await make_supplier(name="Alfa"), await make_supplier(name="Beta")
    purchase = await build(
        L(flour, supplier=a, received="1500", paid="52.50"), L(sugar, supplier=a, ref=None, paid="20.00"),
        L(salt, supplier=b, cancel="Não veio na entrega"), L(pepper, supplier=b, received="2300", paid="81.17"),
    )  # fmt: skip

    data = await analysis(client, as_admin, purchase)

    for totals in [data["totals"], *data["orders"]]:
        parts = [Decimal(totals[key]) for key in ("price_impact", "quantity_effect", "without_reference_paid")]
        assert Decimal(totals["difference"]) == sum(parts) - Decimal(totals["not_received_estimated"])


async def test_everything_as_ordered_leaves_only_the_price(client, as_admin, build, flour, sugar):
    """Case 31."""
    totals = (await analysis(client, as_admin, await build(L(flour), L(sugar, paid="60.00"))))["totals"]

    assert (totals["quantity_effect"], totals["without_reference_paid"], totals["not_received_estimated"]) == ("0.00", "0.00", "0.00")
    assert totals["difference"] == totals["price_impact"]
