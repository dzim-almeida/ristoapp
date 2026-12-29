"""Deliveries of a Pedido (Purchasing 04 §10, cases 01 to 21)."""

import uuid
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import func, select, update

from src.modules.inventory.database.model import StockMovement
from src.modules.inventory.database.supplier_model import SupplierItem
from src.modules.purchasing.database.model import Purchase, PurchaseDelivery, PurchaseReceipt
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import came, created, deliver, fields_of, get, line, line_of

pytestmark = pytest.mark.anyio


async def _entries(db_session) -> list[StockMovement]:
    rows = await db_session.scalars(
        select(StockMovement).where(StockMovement.origin == "purchasing").order_by(StockMovement.entry_number)
    )
    return list(rows)


async def _count(db_session, model) -> int:
    return await db_session.scalar(select(func.count()).select_from(model))


async def _nothing_recorded(db_session) -> None:
    assert await _entries(db_session) == []
    assert (await _count(db_session, PurchaseDelivery), await _count(db_session, PurchaseReceipt)) == (0, 0)


def _default_received(placed, world):
    flour, tins = line_of(placed, "Farinha"), line_of(placed, "Milho em lata")
    return flour, tins, [
        came(flour["id"], "2", "kg", "70.00"),
        came(tins["id"], "1", None, "50.00", package_id=str(world.box.id)),
    ]


async def test_the_delivery_writes_an_entrada_per_received_line(client, as_admin, db_session, order_world, admin_a):
    """Case 01."""
    placed = await order_world.place_default()
    flour, tins, received = _default_received(placed, order_world)

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received)

    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert [each["status"] for each in data["items"]] == ["received", "received"]
    receipts = [each["receipt"] for each in data["items"]]
    assert receipts[0]["delivery_id"] == receipts[1]["delivery_id"]
    [order] = data["orders"]
    assert [(each["id"], each["received_by_name"]) for each in order["deliveries"]] == [(receipts[0]["delivery_id"], admin_a[0].name)]
    entries = await _entries(db_session)
    assert len(entries) == 2
    assert {(entry.movement_type, entry.origin, entry.reference_code, entry.supplier_id) for entry in entries} == {
        ("purchase", "purchasing", "CP-0001", order_world.supplier.id)
    }
    assert entries[0].effective_at == entries[1].effective_at


async def test_the_price_of_the_supplier_follows_the_entrada(client, as_admin, db_session, order_world):
    """Case 02."""
    placed = await order_world.place_default()
    _, _, received = _default_received(placed, order_world)

    await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received)

    prices = {
        link.item_id: (link.price, link.price_source)
        for link in await db_session.scalars(select(SupplierItem).where(SupplierItem.supplier_id == order_world.supplier.id))
    }
    assert prices[order_world.flour.id] == (Decimal("0.03500000"), "entry")  # R$ 35.00/kg
    assert prices[order_world.tins.id][0] == (Decimal("50.00") / 12).quantize(Decimal("0.00000001"))


async def test_a_line_marked_as_not_come_stays_pending(client, as_admin, db_session, order_world):
    """Case 03."""
    placed = await order_world.place_default()
    flour, tins, received = _default_received(placed, order_world)

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received[:1], missed=[tins["id"]])

    data = response.json()["data"]
    assert response.status_code == 201
    pending = line_of(data, "Milho em lata")
    assert (line_of(data, "Farinha")["status"], pending["status"]) == ("received", "pending")
    assert pending["missed_delivery"]["id"] == line_of(data, "Farinha")["receipt"]["delivery_id"]
    assert (data["orders"][0]["status"], data["status"], data["receiving"]) == ("partial", "placed", True)
    assert len(await _entries(db_session)) == 1


async def test_the_second_delivery_completes_the_pedido_and_the_purchase(client, as_admin, order_world):
    """Case 04."""
    placed = await order_world.place_default()
    flour, tins, received = _default_received(placed, order_world)
    await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received[:1], missed=[tins["id"]])

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received[1:])

    data = response.json()["data"]
    assert response.status_code == 201
    assert (line_of(data, "Milho em lata")["status"], line_of(data, "Milho em lata")["missed_delivery"]) == ("received", None)
    assert (data["status"], data["completed_at"] is not None, data["orders"][0]["status"], len(data["orders"][0]["deliveries"])) == ("completed", True, "delivered", 2)


async def test_marking_not_come_again_points_to_the_second_delivery(client, as_admin, order_world, make_item, make_supplier, link_supplier):
    """Case 05."""
    sugar = await make_item(name="Açúcar")
    await link_supplier(order_world.supplier, sugar, Decimal("0.01"))
    placed = await order_world.place(
        line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id)),
        line(order_world.tins, "1", None, package_id=str(order_world.box.id), supplier_id=str(order_world.supplier.id)),
        line(sugar, "1", "kg", supplier_id=str(order_world.supplier.id)),
    )
    flour, tins, sugar_line = line_of(placed, "Farinha"), line_of(placed, "Milho em lata"), line_of(placed, "Açúcar")
    await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(flour["id"])], missed=[tins["id"], sugar_line["id"]])

    second = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(sugar_line["id"], "1", "kg", "10.00")], missed=[tins["id"]])

    data = second.json()["data"]
    delivery_ids = [each["id"] for each in data["orders"][0]["deliveries"]]
    assert line_of(data, "Milho em lata")["missed_delivery"]["id"] == delivery_ids[1] != delivery_ids[0]


async def test_a_pedido_without_supplier(client, as_admin, db_session, order_world):
    """Case 06."""
    placed = await order_world.place(line(order_world.flour, "2", "kg"), name="Sem fornecedor")
    flour = line_of(placed, "Farinha")

    response = await deliver(client, as_admin, placed, supplier=None, received=[came(flour["id"])])

    assert response.status_code == 201
    [entry] = await _entries(db_session)
    assert entry.supplier_id is None
    link = await db_session.scalar(select(SupplierItem).where(SupplierItem.item_id == order_world.flour.id))
    assert link.price == Decimal("0.0329")  # untouched
    assert (await db_session.scalar(select(PurchaseDelivery.supplier_id))) is None


async def test_a_package_other_than_the_ordered_one(client, as_admin, order_world, make_package):
    """Case 07: ordered in kg, received by the sack."""
    sack = await make_package(order_world.flour, name="Saco 25 kg", factor="25000")
    placed = await order_world.place(line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id)))

    response = await deliver(
        client, as_admin, placed, supplier=order_world.supplier,
        received=[came(line_of(placed, "Farinha")["id"], "1", None, "600.00", package_id=str(sack.id))],
    )  # fmt: skip

    receipt = line_of(response.json()["data"], "Farinha")["receipt"]
    assert response.status_code == 201
    assert (receipt["quantity_display"], receipt["package"]["name"], receipt["unit"]) == ("25.000", "Saco 25 kg", None)


@pytest.mark.parametrize(("quantity", "difference"), [("1.5", "0.500"), ("2.5", "-0.500")])
async def test_less_or_more_than_ordered_is_received_with_the_difference(client, as_admin, order_world, quantity, difference):
    """Case 08."""
    placed = await order_world.place(line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id)))

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(line_of(placed, "Farinha")["id"], quantity, "kg", "50.00")])

    item = line_of(response.json()["data"], "Farinha")
    assert (item["status"], item["difference_display"], item["received_quantity_display"]) == ("received", difference, f"{Decimal(quantity):.3f}")


async def test_received_at_is_the_date_of_the_fact(client, as_admin, db_session, order_world):
    """Case 09."""
    placed = await order_world.place_default()
    flour, tins, received = _default_received(placed, order_world)
    yesterday = (datetime.now(UTC) - timedelta(days=1)).astimezone(timezone(timedelta(hours=-3))).replace(hour=23, minute=0, second=0, microsecond=0)

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received[:1], missed=[tins["id"]], received_at=yesterday.isoformat())

    receipt = line_of(response.json()["data"], "Farinha")["receipt"]
    assert datetime.fromisoformat(receipt["received_at"]) == yesterday
    [entry] = await _entries(db_session)
    assert entry.effective_at == yesterday
    now_response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received[1:])
    second = line_of(now_response.json()["data"], "Milho em lata")["receipt"]
    assert abs(datetime.fromisoformat(second["received_at"]) - datetime.now(UTC)) < timedelta(minutes=1)


async def test_the_last_pending_completes_the_purchase_and_another_pedido_keeps_it_placed(
    client, as_admin, order_world, make_item, make_supplier, link_supplier
):
    """Case 10."""
    other = await make_supplier(name="Beta")
    salt = await make_item(name="Sal")
    await link_supplier(other, salt, Decimal("0.005"))
    placed = await order_world.place(
        line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id)),
        line(salt, "1", "kg", supplier_id=str(other.id)),
    )
    first = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(line_of(placed, "Farinha")["id"])])
    assert first.json()["data"]["status"] == "placed" and first.json()["data"]["receiving"] is True

    last = await deliver(client, as_admin, placed, supplier=other, received=[came(line_of(placed, "Sal")["id"], "1", "kg", "5.00")])

    assert (last.json()["data"]["status"], last.json()["data"]["completed_at"] is not None, last.json()["data"]["receiving"]) == ("completed", True, False)


async def test_the_totals_of_the_pedido_and_of_the_purchase(client, as_admin, order_world):
    """Case 11."""
    placed = await order_world.place_default()
    flour, tins, received = _default_received(placed, order_world)
    await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received[:1], missed=[tins["id"]])

    data = (await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received[1:])).json()["data"]

    [order] = data["orders"]
    assert (data["received_total"], order["received_total"], data["active_receipts"]) == ("120.00", "120.00", 2)
    assert [(each["received_count"], each["received_total"]) for each in order["deliveries"]] == [(1, "70.00"), (1, "50.00")]


async def test_received_and_missed_must_cover_exactly_the_pending_lines(client, as_admin, db_session, order_world, make_item, make_supplier, link_supplier):
    """Case 12."""
    other = await make_supplier(name="Beta")
    salt = await make_item(name="Sal")
    await link_supplier(other, salt, Decimal("0.005"))
    placed = await order_world.place(
        line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id)),
        line(order_world.tins, "1", None, package_id=str(order_world.box.id), supplier_id=str(order_world.supplier.id)),
        line(salt, "1", "kg", supplier_id=str(other.id)),
    )
    flour, tins, salt_line = line_of(placed, "Farinha"), line_of(placed, "Milho em lata"), line_of(placed, "Sal")

    missing = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(flour["id"])])
    foreign = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(flour["id"]), came(salt_line["id"], "1", "kg", "5.00")], missed=[tins["id"]])
    await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(flour["id"])], missed=[tins["id"]])
    again = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(flour["id"]), came(tins["id"], "1", None, "50.00", package_id=str(order_world.box.id))])

    for response in (missing, foreign, again):
        assert (response.status_code, error(response)["code"]) == (409, "DELIVERY_ITEMS_MISMATCH")
    assert len(await _entries(db_session)) == 1  # only the valid one of the third call


async def test_a_delivery_with_everything_missed_is_empty(client, as_admin, db_session, order_world):
    """Case 13."""
    placed = await order_world.place_default()
    ids = [each["id"] for each in placed["items"]]

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[], missed=ids)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "DELIVERY_EMPTY", "received")
    await _nothing_recorded(db_session)


@pytest.mark.parametrize(
    ("mutate", "field"),
    [
        (lambda row: row.pop("total_value"), "received.0.total_value"),
        (lambda row: row.update(total_value="0"), "received.0.total_value"),
        (lambda row: row.update(total_value="-1.00"), "received.0.total_value"),
        (lambda row: row.update(quantity="0"), "received.0.quantity"),
        (lambda row: row.update(unit_price="3.50"), "received.0.unit_price"),
    ],
)
async def test_the_body_of_a_delivery_is_validated(client, as_admin, order_world, mutate, field):
    """Case 14."""
    placed = await order_world.place_default()
    flour = line_of(placed, "Farinha")
    row = came(flour["id"])
    mutate(row)

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[row])

    assert response.status_code == 422 and field in fields_of(response)


async def test_the_same_line_cannot_come_and_miss(client, as_admin, order_world):
    """Case 14 (the repeated line)."""
    placed = await order_world.place_default()
    flour = line_of(placed, "Farinha")

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[came(flour["id"])], missed=[flour["id"]])

    assert response.status_code == 422


@pytest.mark.parametrize("state", ["draft", "cancelled", "completed"])
async def test_only_a_placed_purchase_receives(client, as_admin, db_session, order_world, state):
    """Case 15."""
    placed = await order_world.place_default()
    flour, _, received = _default_received(placed, order_world)
    if state == "draft":
        draft = await created(client, as_admin, line(order_world.flour, "2", "kg"))
        placed, received = draft, [came(uuid.uuid4())]
    else:
        values = {"status": state, "completed_at": datetime.now(UTC)} if state == "completed" else {
            "status": state, "cancelled_at": datetime.now(UTC), "cancelled_by": await db_session.scalar(select(Purchase.created_by)),
            "cancelled_by_name": "Admin", "cancel_reason": "Compra errada",
        }
        await db_session.execute(update(Purchase).values(**values))

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received)

    assert (response.status_code, error(response)["code"]) == (409, "PURCHASE_NOT_PLACED")


async def test_a_second_delivery_of_a_delivered_pedido_is_refused(client, as_admin, db_session, order_world):
    """Case 16."""
    placed = await order_world.place(
        line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id)),
        line(order_world.tins, "1", None, package_id=str(order_world.box.id)),  # another Pedido: the purchase stays placed
    )
    received = [came(line_of(placed, "Farinha")["id"])]
    await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received)

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received)

    assert (response.status_code, error(response)["code"]) == (409, "DELIVERY_ITEMS_MISMATCH")
    assert len(await _entries(db_session)) == 1


async def test_an_inactive_supplier_is_refused_unless_received_without_supplier(client, as_admin, db_session, order_world):
    """Case 17."""
    placed = await order_world.place_default()
    _, _, received = _default_received(placed, order_world)
    order_world.supplier.is_active = False
    await db_session.flush()

    refused = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received)
    assert (refused.status_code, error(refused)["code"], error(refused)["field"]) == (409, "SUPPLIER_INACTIVE", "supplier_id")
    await _nothing_recorded(db_session)

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received, without_supplier=True)

    data = response.json()["data"]
    assert response.status_code == 201
    assert {entry.supplier_id for entry in await _entries(db_session)} == {None}
    assert all(each["receipt"]["supplier"] is None and each["supplier"]["id"] == str(order_world.supplier.id) for each in data["items"])
    assert (await db_session.scalar(select(PurchaseDelivery.supplier_id))) == order_world.supplier.id
    flour_link = await db_session.scalar(select(SupplierItem).where(SupplierItem.item_id == order_world.flour.id))
    assert flour_link.price == Decimal("0.0329")


async def test_a_supplier_unlinked_from_one_item_refuses_the_whole_delivery(client, as_admin, db_session, order_world):
    """Case 18."""
    placed = await order_world.place_default()
    flour, tins, received = _default_received(placed, order_world)
    received.reverse()  # tins first, flour second
    await db_session.execute(SupplierItem.__table__.delete().where(SupplierItem.item_id == order_world.flour.id))

    refused = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received)

    assert refused.status_code == 422
    assert (error(refused)["code"], error(refused)["field"]) == ("SUPPLIER_NOT_LINKED", "received.1.purchase_item_id")
    await _nothing_recorded(db_session)
    again = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received, without_supplier=True)
    assert again.status_code == 201


@pytest.mark.parametrize("case", ["item_inactive", "future", "unit", "package"])
async def test_the_refusals_of_the_inventory_carry_the_field_of_this_route(client, as_admin, db_session, order_world, make_package, case):
    """Case 19."""
    placed = await order_world.place(line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id)))
    row = came(line_of(placed, "Farinha")["id"])
    extra = {}
    expected = {
        "item_inactive": (409, "ITEM_INACTIVE", "received.0.purchase_item_id"),
        "future": (422, "RECEIVED_AT_IN_FUTURE", "received_at"),
        "unit": (422, "UNIT_NOT_ALLOWED", "received.0.unit"),
        "package": (409, "PACKAGE_INACTIVE", "received.0.package_id"),
    }[case]
    if case == "item_inactive":
        order_world.flour.is_active = False
        await db_session.flush()
    elif case == "future":
        extra["received_at"] = (datetime.now(UTC) + timedelta(days=2)).isoformat()
    elif case == "unit":
        row["unit"] = "ml"
    else:
        old = await make_package(order_world.flour, name="Antigo", factor="5000", is_active=False)
        row.pop("unit")
        row["package_id"] = str(old.id)

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=[row], **extra)

    assert (response.status_code, error(response)["code"], error(response)["field"]) == expected
    await _nothing_recorded(db_session)


async def test_an_error_on_the_third_line_records_nothing(client, as_admin, db_session, order_world, make_item, link_supplier):
    """Case 20."""
    sugar = await make_item(name="Açúcar")
    await link_supplier(order_world.supplier, sugar, Decimal("0.01"))
    placed = await order_world.place(
        line(order_world.flour, "2", "kg", supplier_id=str(order_world.supplier.id)),
        line(order_world.tins, "1", None, package_id=str(order_world.box.id), supplier_id=str(order_world.supplier.id)),
        line(sugar, "1", "kg", supplier_id=str(order_world.supplier.id)),
    )
    flour, tins, sugar_line = line_of(placed, "Farinha"), line_of(placed, "Milho em lata"), line_of(placed, "Açúcar")
    received = [came(flour["id"]), came(tins["id"], "1", None, "50.00", package_id=str(order_world.box.id)), came(sugar_line["id"], "1", "ml", "10.00")]

    response = await deliver(client, as_admin, placed, supplier=order_world.supplier, received=received)

    assert (response.status_code, error(response)["field"]) == (422, "received.2.unit")
    await _nothing_recorded(db_session)
    shown = (await get(client, as_admin, placed["id"])).json()["data"]
    assert [each["status"] for each in shown["items"]] == ["pending"] * 3 and shown["status"] == "placed"


async def test_the_cook_and_another_company(client, as_cook, as_admin, as_admin_b, order_world):
    """Case 21."""
    placed = await order_world.place_default()
    _, _, received = _default_received(placed, order_world)

    cook = await deliver(client, as_cook, placed, supplier=order_world.supplier, received=received)
    foreign = await deliver(client, as_admin_b, placed, supplier=order_world.supplier, received=received)

    assert (cook.status_code, error(cook)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (foreign.status_code, error(foreign)["code"]) == (404, "PURCHASE_NOT_FOUND")
