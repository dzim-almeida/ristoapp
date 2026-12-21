"""Lists, details, item options and the Pedidos of the purchases (Purchasing 02 §10, cases 47 to 58 and 63 to 75)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.purchasing.services import stock_projection
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import BASE, created, get, line

pytestmark = pytest.mark.anyio


async def _list(client, headers, **params):
    response = await client.get(BASE, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _ids(body) -> list[str]:
    return [row["id"] for row in body["data"]]


@pytest.fixture
def placed(placed_columns):
    return placed_columns


# --- list ----------------------------------------------------------------------------------------


async def test_the_list_without_status_leaves_the_drafts_out(client, as_admin, make_purchase, placed_columns, admin_a):
    """Case 47."""
    base = datetime.now(UTC)
    cancelled = {"cancelled_at": base, "cancelled_by": admin_a[0].id, "cancelled_by_name": "Admin A", "cancel_reason": "Compra errada"}
    await make_purchase(name="Rascunho", created_at=base)
    first = await make_purchase(name="Feita", created_at=base - timedelta(days=3), **placed_columns)
    second = await make_purchase(name="Concluída", created_at=base - timedelta(days=2), **placed_columns | {"status": "completed", "completed_at": base})
    third = await make_purchase(name="Cancelada", created_at=base - timedelta(days=1), status="cancelled", **cancelled)

    body = await _list(client, as_admin)

    assert _ids(body) == [str(third.id), str(second.id), str(first.id)]


async def test_the_draft_filter_orders_by_the_last_edit(client, as_admin, make_purchase):
    """Case 48."""
    base = datetime.now(UTC)
    old = await make_purchase(name="Esquecido", updated_at=base - timedelta(days=9))
    recent = await make_purchase(name="Recente", updated_at=base)
    middle = await make_purchase(name="Do meio", updated_at=base - timedelta(days=2))
    await make_purchase(name="Feita", status="cancelled", cancelled_at=base, cancelled_by=old.created_by, cancelled_by_name="x", cancel_reason="Compra errada")

    body = await _list(client, as_admin, status="draft")

    assert _ids(body) == [str(recent.id), str(middle.id), str(old.id)]
    assert all("updated_at" in row for row in body["data"])


@pytest.mark.parametrize("term", ["cp-0042", "42", "0042", "CP0042"])
async def test_search_finds_by_code(client, as_admin, make_purchase, placed_columns, term):
    """Case 49 (code)."""
    target = await make_purchase(name="Outra", code_number=42, **placed_columns)
    await make_purchase(name="Mais uma", code_number=43, **placed_columns)

    assert _ids(await _list(client, as_admin, search=term)) == [str(target.id)]


async def test_search_finds_by_name_without_accents(client, as_admin, make_purchase, placed_columns):
    """Case 49 (name)."""
    target = await make_purchase(name="Pão francês", **placed_columns)
    await make_purchase(name="Verduras", **placed_columns)

    assert _ids(await _list(client, as_admin, search="pao")) == [str(target.id)]


async def test_pagination(client, as_admin, make_purchase, placed_columns):
    """Case 50."""
    for index in range(5):
        await make_purchase(name=f"Compra {index}", **placed_columns)

    body = await _list(client, as_admin, page=2, page_size=2)
    refused = await client.get(BASE, params={"page_size": 101}, headers=as_admin)

    assert (len(body["data"]), body["meta"]["total_items"], body["meta"]["total_pages"], body["meta"]["page"]) == (2, 5, 3, 2)
    assert refused.status_code == 422


async def test_the_purchases_of_another_company_stay_out(client, as_admin, make_purchase, placed_columns, company_b, admin_b):
    """Case 51."""
    await make_purchase(company_b, user=admin_b, name="De B", **placed_columns)

    assert (await _list(client, as_admin))["data"] == []


async def test_the_list_names_three_suppliers_and_counts_them_all(
    client, as_admin, make_purchase, make_purchase_item, make_item, make_supplier, placed_columns
):
    """Case 52."""
    purchase = await make_purchase(**placed_columns)
    for position, name in enumerate(["Delta", "Alfa", "Charlie", "Bravo"]):
        supplier = await make_supplier(name=name)
        item = await make_item(name=f"Insumo {name}")
        await make_purchase_item(purchase, item, position=position, supplier_id=supplier.id, supplier_name=name)

    [row] = (await _list(client, as_admin))["data"]

    assert (row["supplier_names"], row["suppliers_count"], row["items_count"]) == (["Alfa", "Bravo", "Charlie"], 4, 4)
    assert (row["code"], row["status"], row["receiving"], row["estimated_total"]) == ("CP-0001", "placed", False, "10.00")


async def test_the_number_of_queries_is_fixed(
    client, as_admin, make_purchase, make_purchase_item, make_item, placed_columns, count_queries
):
    """Case 53."""
    async def count(url: str) -> int:
        with count_queries() as statements:
            assert (await client.get(url, headers=as_admin)).status_code == 200
        return len(statements)

    for _ in range(3):
        await make_purchase(**placed_columns)
    few = await count(BASE)
    for _ in range(27):
        await make_purchase(**placed_columns)
    many = await count(BASE)

    one = await make_purchase(**placed_columns)
    await make_purchase_item(one, await make_item(name="Único"))
    big = await make_purchase(**placed_columns)
    for position in range(100):
        await make_purchase_item(big, await make_item(name=f"Insumo {position}"), position=position)
    assert few == many
    assert await count(f"{BASE}/{one.id}") == await count(f"{BASE}/{big.id}")


# --- item options --------------------------------------------------------------------------------


async def test_item_options_list_raw_active_items_by_name_up_to_twenty(client, as_admin, make_item):
    """Case 54."""
    for index in range(22):
        await make_item(name=f"Farinha {index:02d}")
    await make_item(name="Farinha inativa", is_active=False)
    await make_item(name="Farinha produzida", kind="semi_prepared")
    await make_item(name="Açúcar")

    response = await client.get(f"{BASE}/item-options", params={"search": "  farinha "}, headers=as_admin)

    names = [option["item"]["name"] for option in response.json()["data"]]
    assert response.status_code == 200 and names == [f"Farinha {index:02d}" for index in range(20)]


async def test_the_option_suggests_the_supplier_of_the_last_purchase(
    client, as_admin, make_item, make_supplier, link_supplier, add_movement
):
    """Case 55."""
    flour = await make_item(name="Farinha")
    alfa, beta = await make_supplier(name="Alfa"), await make_supplier(name="Beta")
    await link_supplier(alfa, flour, Decimal("0.0200"))
    await link_supplier(beta, flour, Decimal("0.0400"))
    await add_movement(flour, movement_type="purchase", quantity="1000", unit_cost=Decimal("0.03"), total_value=Decimal("30.00"), supplier_id=beta.id)

    [option] = (await client.get(f"{BASE}/item-options", params={"search": "far"}, headers=as_admin)).json()["data"]

    assert option["suggested_supplier"] == {"id": str(beta.id), "name": "Beta"}
    assert (option["suggested_supplier_source"], option["reference_price"], option["reference_source"]) == ("last_purchase", "40.0000", "supplier")
    assert option["last_purchase_price"] == "30.0000"
    assert option["last_purchase"]["quantity_display"] == "1.000" and option["last_purchase"]["unit_price"] == "30.0000"
    assert option["last_purchase"]["date"]


async def test_the_option_carries_the_projection_of_the_consumption(client, as_admin, make_item, add_movement, count_world):
    """An item picked in the search already shows its daily use and its forecast, as a saved line does."""
    await _stocked_flour(make_item, add_movement, count_world)

    [option] = (await client.get(f"{BASE}/item-options", params={"search": "far"}, headers=as_admin)).json()["data"]

    assert (option["projected_balance"], option["daily_consumption"], option["coverage_days"]) == ("4.000", "1.000", "4.0")


async def test_an_option_without_a_cycle_has_no_projection(client, as_admin, make_item, add_movement):
    flour = await make_item(name="Farinha")
    await add_movement(flour, quantity="6000")

    [option] = (await client.get(f"{BASE}/item-options", params={"search": "far"}, headers=as_admin)).json()["data"]

    assert (option["projected_balance"], option["daily_consumption"], option["coverage_days"]) == (None, None, None)
    assert option["balance"] == "6.000" and option["last_purchase"] is None


async def test_an_inactive_last_supplier_falls_to_the_lowest_price(
    client, as_admin, make_item, make_supplier, link_supplier, add_movement
):
    """Case 56."""
    flour = await make_item(name="Farinha")
    off = await make_supplier(name="Parado", is_active=False)
    cheap, dear = await make_supplier(name="Barato"), await make_supplier(name="Caro")
    for supplier, price in ((off, "0.0100"), (cheap, "0.0200"), (dear, "0.0400")):
        await link_supplier(supplier, flour, Decimal(price))
    await add_movement(flour, movement_type="purchase", quantity="1000", unit_cost=Decimal("0.01"), total_value=Decimal("10.00"), supplier_id=off.id)

    [option] = (await client.get(f"{BASE}/item-options", params={"search": "far"}, headers=as_admin)).json()["data"]

    assert (option["suggested_supplier"]["name"], option["suggested_supplier_source"]) == ("Barato", "lowest_price")


async def test_without_history_one_unpriced_link_is_suggested_and_two_are_not(
    client, as_admin, make_item, make_supplier, link_supplier
):
    """Case 57."""
    solo, pair = await make_item(name="Farinha solo"), await make_item(name="Farinha par")
    await link_supplier(await make_supplier(name="Único"), solo)
    await link_supplier(await make_supplier(name="Um"), pair)
    await link_supplier(await make_supplier(name="Dois"), pair)

    options = {
        option["item"]["name"]: option
        for option in (await client.get(f"{BASE}/item-options", params={"search": "farinha"}, headers=as_admin)).json()["data"]
    }

    assert options["Farinha solo"]["suggested_supplier_source"] == "only_link"
    assert (options["Farinha par"]["suggested_supplier"], options["Farinha par"]["suggested_supplier_source"]) == (None, None)


async def test_the_number_of_queries_of_the_options_is_fixed(client, as_admin, make_item, make_supplier, link_supplier, count_queries):
    """Case 58."""
    supplier = await make_supplier(name="Alfa")

    async def count() -> int:
        with count_queries() as statements:
            assert (await client.get(f"{BASE}/item-options", params={"search": "farinha"}, headers=as_admin)).status_code == 200
        return len(statements)

    for index in range(3):
        await link_supplier(supplier, await make_item(name=f"Farinha {index}"))
    few = await count()
    for index in range(3, 20):
        await link_supplier(supplier, await make_item(name=f"Farinha {index}"))

    assert few == await count()


# --- the Pedidos (Revision 1) --------------------------------------------------------------------


async def _order_lines(make_purchase, make_purchase_item, make_item, make_supplier, placed_columns, plan):
    """A placed purchase with a line per (supplier or None, status) of the plan."""
    purchase = await make_purchase(**placed_columns)
    suppliers: dict[str, object] = {}
    for position, (name, status) in enumerate(plan):
        extra = {}
        if name is not None:
            if name not in suppliers:
                suppliers[name] = await make_supplier(name=name)
            extra = {"supplier_id": suppliers[name].id, "supplier_name": name}
        if status == "cancelled":
            extra |= {"cancelled_at": datetime.now(UTC), "cancelled_by": purchase.created_by, "cancelled_by_name": "Admin A", "cancel_reason": "Não veio mais"}
        await make_purchase_item(
            purchase, await make_item(name=f"Insumo {position}"), position=position, status=status,
            reference_price=Decimal("0.01"), reference_source="supplier", estimated_total=Decimal("10.00"), **extra,
        )  # fmt: skip
    return purchase, suppliers


async def test_the_pedidos_are_the_lines_by_supplier(
    client, as_admin, make_purchase, make_purchase_item, make_item, make_supplier, placed_columns
):
    """Case 63."""
    purchase, _ = await _order_lines(
        make_purchase, make_purchase_item, make_item, make_supplier, placed_columns,
        [("Fornecedor G", "pending"), (None, "pending"), ("Fornecedor F", "pending"), ("Fornecedor F", "pending")],
    )  # fmt: skip

    data = (await get(client, as_admin, purchase.id)).json()["data"]

    names = [order["supplier"]["name"] if order["supplier"] else None for order in data["orders"]]
    assert names == ["Fornecedor F", "Fornecedor G", None]
    by_id = {item["id"]: item["position"] for item in data["items"]}
    first = data["orders"][0]
    assert [by_id[each] for each in first["item_ids"]] == [2, 3]
    assert (first["items_count"], first["pending_count"], first["estimated_total"]) == (2, 2, "20.00")
    assert data["orders"][2]["estimated_total"] == "10.00"


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        (["pending", "pending"], "awaiting"),
        (["received", "pending"], "partial"),
        (["received", "received"], "delivered"),
        (["cancelled", "cancelled"], "cancelled"),
        (["received", "cancelled"], "delivered"),
    ],
)
async def test_the_status_of_a_pedido_is_derived(
    client, as_admin, make_purchase, make_purchase_item, make_item, make_supplier, placed_columns, statuses, expected
):
    """Case 64."""
    purchase, _ = await _order_lines(
        make_purchase, make_purchase_item, make_item, make_supplier, placed_columns, [("Fornecedor F", status) for status in statuses]
    )

    data = (await get(client, as_admin, purchase.id)).json()["data"]

    assert data["orders"][0]["status"] == expected
    assert data["receiving"] is any(status == "received" for status in statuses)


async def test_the_pedido_carries_the_primary_vendor_and_the_situation_of_now(
    client, as_admin, db_session, make_purchase, make_purchase_item, make_item, make_supplier, make_vendor, placed_columns
):
    """Case 65."""
    purchase, suppliers = await _order_lines(
        make_purchase, make_purchase_item, make_item, make_supplier, placed_columns,
        [("Com vendedor", "pending"), ("Sem vendedor", "pending"), ("Depois inativado", "pending")],
    )  # fmt: skip
    await make_vendor(suppliers["Com vendedor"], name="José Santos", phone="11984321120", is_primary=True)
    suppliers["Depois inativado"].is_active = False
    await db_session.flush()

    orders = {order["supplier"]["name"]: order["supplier"] for order in (await get(client, as_admin, purchase.id)).json()["data"]["orders"]}

    assert orders["Com vendedor"]["primary_vendor"] == {"name": "José Santos", "phone": "11984321120"}
    assert (orders["Sem vendedor"]["primary_vendor"], orders["Sem vendedor"]["is_active"]) == (None, True)
    assert orders["Depois inativado"]["is_active"] is False


async def test_a_draft_has_no_pedidos(client, as_admin, make_item):
    """Case 66."""
    data = await created(client, as_admin, line(await make_item(name="Farinha")))

    assert data["orders"] == []


# --- the stock context of a draft line (Revision 2) ----------------------------------------------


async def _stocked_flour(make_item, add_movement, count_world, *, consumed: int = 14000):
    """Farinha with 6 kg of balance and `consumed` g in a cycle of 14 days that closed 2 days ago, last bought at R$ 30/kg."""
    flour = await make_item(name="Farinha")
    await add_movement(flour, quantity=str(6000 + consumed - 6000), movement_type="initial_balance")
    await add_movement(flour, movement_type="purchase", quantity="6000", unit_cost=Decimal("0.03"), total_value=Decimal("180.00"))
    await count_world.count([flour], -16)
    await count_world.line(flour, "count_consumption", -consumed)
    await count_world.count([flour], -2)
    return flour


async def test_a_draft_line_shows_the_stock_context(client, as_admin, make_item, make_package, add_movement, count_world):
    """Case 67."""
    flour = await _stocked_flour(make_item, add_movement, count_world)
    await make_package(flour, name="Saco 25 kg", factor="25000")

    data = await created(client, as_admin, line(flour))

    [item] = (await get(client, as_admin, data["id"])).json()["data"]["items"]
    assert item["stock"] == {"balance": "6.000", "daily_consumption": "1.000", "projected_balance": "4.000", "coverage_days": "4.0"}
    assert item["category"] and [package["name"] for package in item["packages"]] == ["Saco 25 kg"]
    assert item["last_purchase"]["unit_price"] == "30.0000" and item["last_purchase"]["date"]


async def test_an_item_without_a_cycle_shows_only_the_balance(client, as_admin, make_item, add_movement):
    """Case 68."""
    flour = await make_item(name="Farinha")
    await add_movement(flour, quantity="6000")

    [item] = (await created(client, as_admin, line(flour)))["items"]

    assert item["stock"] == {"balance": "6.000", "projected_balance": None, "daily_consumption": None, "coverage_days": None}


async def test_a_net_surplus_has_no_coverage(client, as_admin, make_item, add_movement, count_world):
    """Case 69."""
    flour = await make_item(name="Farinha")
    await add_movement(flour, quantity="6000")
    await count_world.count([flour], -16)
    await count_world.line(flour, "count_surplus", 2000)
    await count_world.count([flour], -2)

    [item] = (await created(client, as_admin, line(flour)))["items"]

    stock = item["stock"]
    assert stock["coverage_days"] is None
    assert Decimal(stock["daily_consumption"]) < 0 and Decimal(stock["projected_balance"]) > Decimal(stock["balance"])


async def test_a_never_bought_item_and_an_inactive_package(client, as_admin, make_item, make_package):
    """Case 70."""
    flour = await make_item(name="Farinha")
    await make_package(flour, name="Ativa", factor="1000")
    await make_package(flour, name="Antiga", factor="2000", is_active=False)

    [item] = (await created(client, as_admin, line(flour)))["items"]

    assert item["last_purchase"] is None
    assert [package["name"] for package in item["packages"]] == ["Ativa"]


async def test_the_draft_detail_has_a_fixed_number_of_queries(client, as_admin, make_item, add_movement, count_queries):
    """Case 71."""
    async def count(items: int) -> int:
        made = [await make_item(name=f"Insumo {items}-{index}") for index in range(items)]
        for item in made:
            await add_movement(item, quantity="6000")
        data = await created(client, as_admin, *[line(item) for item in made])
        with count_queries() as statements:
            assert (await get(client, as_admin, data["id"])).status_code == 200
        return len(statements)

    assert await count(1) == await count(100)


async def test_a_placed_purchase_has_no_stock_context(client, as_admin, make_item, add_movement, make_purchase, make_purchase_item, placed_columns):
    """Case 72: placed, completed and cancelled."""
    flour = await make_item(name="Farinha")
    await add_movement(flour, quantity="6000")
    states = {
        "placed": placed_columns,
        "completed": placed_columns | {"status": "completed", "completed_at": datetime.now(UTC)},
        "cancelled": placed_columns | {"status": "cancelled", "cancelled_at": datetime.now(UTC), "cancelled_by": placed_columns["placed_by"], "cancelled_by_name": "Admin A", "cancel_reason": "Compra errada"},
    }
    for state, columns in states.items():
        purchase = await make_purchase(name=state, **columns)
        await make_purchase_item(purchase, flour)

        [item] = (await get(client, as_admin, purchase.id)).json()["data"]["items"]

        assert (item["category"], item["stock"], item["last_purchase"], item["packages"]) == (None, None, None, None), state


async def test_quantities_come_in_the_display_unit(client, as_admin, make_item, add_movement):
    """Case 73: an item shown in g and one counted in un."""
    spice = await make_item(name="Cominho", unit="g")
    cans = await make_item(name="Lata", base_unit="un", unit="un")
    await add_movement(spice, quantity="1500")
    await add_movement(spice, movement_type="purchase", quantity="500", unit_cost=Decimal("0.05"), total_value=Decimal("25.00"))
    await add_movement(cans, quantity="12")

    items = (await created(client, as_admin, line(spice, "100", "g"), line(cans, "3", "un")))["items"]

    assert (items[0]["stock"]["balance"], items[0]["last_purchase"]["unit_price"]) == ("2000.000", "0.0500")
    assert (items[1]["stock"]["balance"], items[1]["quantity_display"]) == ("12.000", "3.000")


async def test_another_company_gets_nothing_of_the_stock(client, as_admin, as_admin_b, make_item, add_movement):
    """Case 74."""
    flour = await make_item(name="Farinha")
    await add_movement(flour, quantity="6000")
    data = await created(client, as_admin, line(flour))

    response = await get(client, as_admin_b, data["id"])

    assert (response.status_code, error(response)["code"]) == (404, "PURCHASE_NOT_FOUND")
    assert "6.000" not in response.text


def test_the_projection_never_divides_by_zero():
    """Case 75."""
    balance, elapsed = Decimal(6000), Decimal(2)

    for daily in (Decimal(0), Decimal(-500)):
        projected = stock_projection.projected_balance(balance, daily, elapsed)
        assert stock_projection.coverage_days(projected, daily) is None
    assert stock_projection.projected_balance(balance, Decimal(0), elapsed) == Decimal(6000)
    assert stock_projection.projected_balance(balance, Decimal(-500), elapsed) == Decimal(7000)
    assert stock_projection.projected_balance(balance, Decimal(5000), elapsed) == Decimal(0)  # max(0, ...)
    assert stock_projection.coverage_days(Decimal(4000), Decimal(1000)) == Decimal(4)
