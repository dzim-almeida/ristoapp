"""Purchase lists: register, edit, inactivate, delete and read (Purchasing 10 §10, cases 13 to 45 and 56 to 63)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.purchasing.database.model import Purchase, PurchaseList, PurchaseListItem
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_list_helpers import (
    LISTS,
    body,
    create,
    created,
    fields_of,
    get,
    ids,
    new_id,
    patch,
    today,
    tomorrow,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")  # base g, shown in kg


@pytest.fixture
async def tomato(make_item):
    return await make_item(name="Tomate")


@pytest.fixture
async def rice(make_item):
    return await make_item(name="Arroz")


async def _bought(add_movement, item, cost: str, *, grams: str = "10000", days: int = 0, supplier=None, **fields):
    """An Entrada in the ledger at R$ `cost` per base unit: the last purchase of the item."""
    if supplier is not None:
        fields["supplier_id"] = supplier.id
    return await add_movement(
        item, movement_type="purchase", quantity=grams, unit_cost=Decimal(cost), total_value=Decimal(cost) * Decimal(grams),
        effective_at=datetime.now(UTC) + timedelta(days=days), **fields,
    )  # fmt: skip


async def _count(db_session, model) -> int:
    return await db_session.scalar(select(func.count()).select_from(model))


# --- create --------------------------------------------------------------------------------------


async def test_register_a_weekly_list_with_two_items(client, as_admin, flour, tomato):
    """Case 13."""
    response = await create(client, as_admin, flour, tomato, name="Hortifruti", frequency="weekly", weekdays=[4, 1])

    assert response.status_code == 201
    data = response.json()["data"]
    assert (data["status"], data["weekdays"], data["month_day"], data["frequency"]) == ("active", [1, 4], None, "weekly")
    assert [item["item"]["name"] for item in data["items"]] == ["Farinha", "Tomate"]
    assert len(data["next_dates"]) == 2
    assert all(datetime.fromisoformat(each).isoweekday() in {1, 4} for each in data["next_dates"])
    assert all(datetime.fromisoformat(each).date() >= today() for each in data["next_dates"])
    assert (data["items_count"], data["created_by_name"], data["updated_by_name"]) == (2, "Admin A", "Admin A")


@pytest.mark.parametrize(
    ("extra", "field"),
    [
        ({"name": "A"}, "name"),
        ({"name": "A" * 121}, "name"),
        ({"name": "   "}, "name"),
        ({"description": "d" * 501}, "description"),
        ({"item_ids": []}, "item_ids"),
        ({"item_ids": [new_id() for _ in range(101)]}, "item_ids"),
        ({"item_ids": ["same", "same"]}, "item_ids"),
    ],
)
async def test_format_rules_answer_422_with_the_field(client, as_admin, flour, extra, field):
    """Case 14: an item repeated is sent as the same real id."""
    payload = body(flour) | extra
    if payload["item_ids"] == ["same", "same"]:
        payload["item_ids"] = [str(flour.id)] * 2

    response = await client.post(LISTS, json=payload, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert fields_of(response)[0].split(".")[0] == field


@pytest.mark.parametrize(
    ("extra", "field"),
    [
        ({"frequency": "weekly"}, "weekdays"),
        ({"frequency": "daily", "weekdays": [1]}, "weekdays"),
        ({"frequency": "monthly"}, "month_day"),
        ({"frequency": "monthly", "month_day": 32}, "month_day"),
        ({"frequency": "weekly", "weekdays": [0]}, "weekdays"),
        ({"frequency": "weekly", "weekdays": [1, 1]}, "weekdays"),
        ({"frequency": "weekly", "weekdays": [1], "month_day": 5}, "month_day"),
    ],
)
async def test_an_incoherent_calendar_names_the_field(client, as_admin, flour, extra, field):
    """Case 15."""
    response = await client.post(LISTS, json=body(flour) | extra, headers=as_admin)

    assert response.status_code == 422
    assert fields_of(response)[0].split(".")[0] == field


async def test_starts_on_in_the_past_is_refused(client, as_admin, flour, db_session):
    """Case 16."""
    response = await create(client, as_admin, flour, starts_on=str(today() - timedelta(days=1)))

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == ("PURCHASE_LIST_STARTS_IN_PAST", "starts_on")
    assert await _count(db_session, PurchaseList) == 0


async def test_a_daily_list_registered_today_is_due_today(client, as_admin, flour):
    """Case 17."""
    data = await created(client, as_admin, flour)

    assert data["starts_on"] == str(today())
    assert data["next_dates"] == [str(today()), str(tomorrow())]
    assert data["due_today"] is True


async def test_a_monthly_list_whose_day_is_not_today_waits(client, as_admin, flour):
    """Case 18: the day after today (day 1 when today is past the 27th, which every month has)."""
    day = today().day + 1 if today().day < 27 else 1
    data = await created(client, as_admin, flour, frequency="monthly", month_day=day)

    assert data["due_today"] is False
    assert len(data["next_dates"]) == 2 and data["next_dates"][0] > str(today())
    assert all(int(each[-2:]) == day for each in data["next_dates"])


async def test_items_are_refused_when_missing_foreign_inactive_or_produced(
    client, as_admin, flour, make_item, company_b, db_session
):
    """Case 19: the field names the position of the item in `item_ids`."""
    foreign = await make_item(company_b, name="Alheio")
    inactive = await make_item(name="Antigo", is_active=False)
    produced = await make_item(name="Molho", kind="semi_prepared")

    missing = await create(client, as_admin, flour, foreign)
    off = await create(client, as_admin, flour, inactive)
    semi = await create(client, as_admin, flour, produced)

    assert (missing.status_code, error(missing)["code"], error(missing)["field"]) == (404, "ITEM_NOT_FOUND", "item_ids.1")
    assert (off.status_code, error(off)["code"], error(off)["field"]) == (409, "ITEM_INACTIVE", "item_ids.1")
    assert (semi.status_code, error(semi)["code"], error(semi)["field"]) == (
        409, "SEMI_PREPARED_PURCHASE_NOT_ALLOWED", "item_ids.1",
    )  # fmt: skip
    assert await _count(db_session, PurchaseList) == 0


async def test_positions_follow_the_order_sent(client, as_admin, flour, tomato, rice, db_session):
    """Case 20."""
    data = await created(client, as_admin, rice, flour, tomato)

    assert [(item["position"], item["item"]["name"]) for item in data["items"]] == [
        (0, "Arroz"), (1, "Farinha"), (2, "Tomate"),
    ]  # fmt: skip


async def test_the_same_name_with_other_case_and_accents_is_taken(client, as_admin, flour, db_session):
    """Case 21."""
    await created(client, as_admin, flour, name="Hortifrúti da semana")

    response = await create(client, as_admin, flour, name="HORTIFRUTI da SEMANA")

    assert response.status_code == 409
    assert (error(response)["code"], error(response)["field"]) == ("PURCHASE_LIST_NAME_TAKEN", "name")
    assert await _count(db_session, PurchaseList) == 1
    assert await _count(db_session, PurchaseListItem) == 1


async def test_the_same_name_in_another_company_is_accepted(client, as_admin, as_admin_b, flour, make_item, company_b):
    """Case 22."""
    await created(client, as_admin, flour, name="Hortifruti")
    other_item = await make_item(company_b, name="Farinha")

    response = await create(client, as_admin_b, other_item, name="Hortifruti")

    assert response.status_code == 201


async def test_the_fifty_first_list_is_refused(client, as_admin, flour, make_purchase_list):
    """Case 23."""
    for number in range(50):
        await make_purchase_list(name=f"Lista {number:02d}", items=[flour])

    response = await create(client, as_admin, flour, name="Mais uma")

    assert response.status_code == 409
    assert error(response)["code"] == "PURCHASE_LIST_LIMIT_REACHED"
    assert "50" in error(response)["message"]


# --- edit ----------------------------------------------------------------------------------------


async def test_patch_with_only_the_name(client, as_admin, as_stockist, stockist_a, flour):
    """Case 24."""
    data = await created(client, as_admin, flour, frequency="weekly", weekdays=[2])

    response = await patch(client, as_stockist, data, name="Outro nome")

    assert response.status_code == 200
    out = response.json()["data"]
    assert out["name"] == "Outro nome"
    assert out["updated_at"] != data["updated_at"]
    assert (out["updated_by_name"], out["created_by_name"]) == (stockist_a[0].name, "Admin A")
    assert (out["frequency"], out["weekdays"], out["next_dates"]) == ("weekly", [2], data["next_dates"])


async def test_patch_equal_to_what_is_stored_writes_nothing(client, as_admin, flour):
    """Case 25."""
    data = await created(client, as_admin, flour, description="Toda segunda")

    response = await patch(client, as_admin, data, name=data["name"], description="Toda segunda", status="active")

    assert response.status_code == 200
    assert response.json()["data"]["updated_at"] == data["updated_at"]


async def test_patch_with_an_old_token_is_a_conflict(client, as_admin, flour):
    """Case 26."""
    data = await created(client, as_admin, flour)
    await patch(client, as_admin, data, name="Primeira edição")

    response = await patch(client, as_admin, data, name="Segunda edição")

    assert response.status_code == 409
    assert error(response)["code"] == "PURCHASE_LIST_CHANGED"


async def test_patch_swaps_weekly_for_monthly(client, as_admin, flour):
    """Case 27."""
    data = await created(client, as_admin, flour, frequency="weekly", weekdays=[1, 3])

    response = await patch(client, as_admin, data, frequency="monthly", month_day=5)

    out = response.json()["data"]
    assert (response.status_code, out["frequency"], out["weekdays"], out["month_day"]) == (200, "monthly", None, 5)
    assert all(int(each[-2:]) == 5 for each in out["next_dates"])


async def test_patch_to_weekly_without_weekdays_names_the_field(client, as_admin, flour):
    """Case 28."""
    data = await created(client, as_admin, flour, frequency="monthly", month_day=10)

    response = await patch(client, as_admin, data, frequency="weekly")

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert fields_of(response) == ["weekdays"]


@pytest.mark.parametrize("field", ["name", "frequency", "starts_on", "status", "item_ids"])
async def test_patch_with_a_null_required_field_is_refused(client, as_admin, flour, field):
    data = await created(client, as_admin, flour)

    response = await patch(client, as_admin, data, **{field: None})

    assert response.status_code == 422
    assert fields_of(response) == [field]


async def test_patch_inactivates_a_list_and_the_same_status_again_writes_nothing(client, as_admin, flour):
    """Case 29."""
    data = await created(client, as_admin, flour)

    first = await patch(client, as_admin, data, status="inactive")
    out = first.json()["data"]
    again = await patch(client, as_admin, out, status="inactive")

    assert (first.status_code, out["status"], out["next_dates"], out["due_today"]) == (200, "inactive", [], False)
    assert (again.status_code, again.json()["data"]["updated_at"]) == (200, out["updated_at"])


async def test_reactivating_gives_the_dates_from_today_on(client, as_admin, flour):
    """Case 30: nothing is recovered, the calendar only looks ahead."""
    data = await created(client, as_admin, flour)
    inactive = (await patch(client, as_admin, data, status="inactive")).json()["data"]

    response = await patch(client, as_admin, inactive, status="active")

    out = response.json()["data"]
    assert (out["status"], out["next_dates"]) == ("active", [str(today()), str(tomorrow())])


async def test_patch_replaces_reorders_and_trims_the_items(client, as_admin, flour, tomato, rice):
    """Case 31."""
    data = await created(client, as_admin, flour, tomato)

    response = await patch(client, as_admin, data, item_ids=ids(rice, flour))

    out = response.json()["data"]
    assert [(item["position"], item["item"]["name"]) for item in out["items"]] == [(0, "Arroz"), (1, "Farinha")]
    assert out["items_count"] == 2


async def test_patch_only_checks_the_items_that_enter(client, as_admin, flour, tomato, rice, make_item):
    """Cases 19 and 36: an item inactivated after it entered does not lock the list; a new one is checked."""
    data = await created(client, as_admin, flour, tomato)
    pepper = await make_item(name="Pimentão", is_active=False)
    flour.is_active = False  # inactivated in the stock after it entered the list

    kept = await patch(client, as_admin, data, item_ids=ids(flour, tomato, rice))
    refused = await patch(client, as_admin, kept.json()["data"], item_ids=ids(flour, tomato, rice, pepper))

    assert kept.status_code == 200
    assert (refused.status_code, error(refused)["code"], error(refused)["field"]) == (409, "ITEM_INACTIVE", "item_ids.3")


async def test_patch_to_a_taken_name_is_a_conflict(client, as_admin, flour):
    await created(client, as_admin, flour, name="Hortifruti")
    other = await created(client, as_admin, flour, name="Secos")

    response = await patch(client, as_admin, other, name="hortifruti")

    assert response.status_code == 409
    assert error(response)["code"] == "PURCHASE_LIST_NAME_TAKEN"


async def test_patch_starts_on_in_the_past_is_refused_unless_it_is_unchanged(client, as_admin, flour):
    data = await created(client, as_admin, flour)

    past = await patch(client, as_admin, data, starts_on=str(today() - timedelta(days=1)))
    future = await patch(client, as_admin, data, starts_on=str(today() + timedelta(days=5)))

    assert (past.status_code, error(past)["code"]) == (422, "PURCHASE_LIST_STARTS_IN_PAST")
    assert (future.status_code, future.json()["data"]["next_dates"][0]) == (200, str(today() + timedelta(days=5)))


async def test_patch_description_null_clears_it(client, as_admin, flour):
    data = await created(client, as_admin, flour, description="Toda segunda")

    response = await patch(client, as_admin, data, description=None)

    assert response.json()["data"]["description"] is None


# --- read ----------------------------------------------------------------------------------------


async def test_detail_shows_the_supplier_of_the_last_purchase_and_its_price(
    client, as_admin, flour, make_supplier, link_supplier, add_movement
):
    """Case 32: Alvorada, active and linked at R$ 32,90/kg, sold 5 kg the last time."""
    supplier = await make_supplier(name="Alvorada")
    await link_supplier(supplier, flour, Decimal("0.0329"))
    last = await _bought(add_movement, flour, "0.03500000", grams="5000", supplier=supplier)
    data = await created(client, as_admin, flour)

    item = data["items"][0]

    assert item["supplier"]["name"] == "Alvorada" and item["supplier"]["is_active"] is True
    assert (item["supplier_source"], item["reference_price"], item["reference_source"]) == ("last_purchase", "32.9000", "supplier")
    assert item["last_purchase"]["quantity_display"] == "5.000"
    assert item["last_purchase"]["unit_price"] == "35.0000"
    assert datetime.fromisoformat(item["last_purchase"]["date"]) == last.effective_at
    assert item["problem"] is None


async def test_detail_items_carry_the_projection_of_the_consumption(client, as_admin, make_item, add_movement, count_world):
    """Daily use, projected balance and forecast come with each item, so "Fazer compra" shows them before saving."""
    wheat = await make_item(name="Trigo")
    await add_movement(wheat, quantity="14000", movement_type="initial_balance")
    await count_world.count([wheat], -16)
    await count_world.line(wheat, "count_consumption", -14000)
    await count_world.count([wheat], -2)
    plain = await make_item(name="Sal")
    await add_movement(plain, quantity="500")

    data = await created(client, as_admin, wheat, plain)

    by_name = {item["item"]["name"]: item for item in data["items"]}
    assert by_name["Trigo"]["daily_consumption"] == "1.000"
    assert Decimal(by_name["Trigo"]["projected_balance"]) <= Decimal(by_name["Trigo"]["balance"])
    assert by_name["Trigo"]["coverage_days"] is not None
    assert (by_name["Sal"]["projected_balance"], by_name["Sal"]["daily_consumption"], by_name["Sal"]["coverage_days"]) == (None, None, None)


async def test_without_a_last_purchase_the_cheapest_active_link_is_shown(
    client, as_admin, flour, make_supplier, link_supplier
):
    """Case 33."""
    dear = await make_supplier(name="Cara")
    cheap = await make_supplier(name="Barata")
    await link_supplier(dear, flour, Decimal("0.04"))
    await link_supplier(cheap, flour, Decimal("0.03"))

    item = (await created(client, as_admin, flour))["items"][0]

    assert (item["supplier"]["name"], item["supplier_source"], item["reference_price"]) == ("Barata", "lowest_price", "30.0000")
    assert item["last_purchase"] is None


async def test_an_inactive_last_supplier_is_still_shown_with_a_problem(
    client, as_admin, flour, make_supplier, link_supplier, add_movement
):
    """Case 34."""
    supplier = await make_supplier(name="Parado", is_active=False)
    await link_supplier(supplier, flour, Decimal("0.0329"))
    await _bought(add_movement, flour, "0.03500000", supplier=supplier)

    data = await created(client, as_admin, flour)

    item = data["items"][0]
    assert (item["supplier"]["name"], item["supplier"]["is_active"], item["problem"]) == ("Parado", False, "supplier_unavailable")
    assert (item["reference_source"], item["reference_price"]) == ("last_purchase", "35.0000")
    assert data["items_with_problem"] == 1


async def test_an_unlinked_last_supplier_is_still_shown_with_a_problem(
    client, as_admin, flour, make_supplier, add_movement
):
    """Case 35."""
    supplier = await make_supplier(name="Desvinculado")
    await _bought(add_movement, flour, "0.03500000", supplier=supplier)

    item = (await created(client, as_admin, flour))["items"][0]

    assert (item["supplier"]["name"], item["problem"], item["reference_source"]) == (
        "Desvinculado", "supplier_unavailable", "last_purchase",
    )  # fmt: skip


async def test_an_item_inactivated_later_is_flagged_and_the_list_still_saves(client, as_admin, flour, tomato):
    """Case 36."""
    data = await created(client, as_admin, flour, tomato)
    flour.is_active = False

    detail = (await get(client, as_admin, data["id"])).json()["data"]
    saved = await patch(client, as_admin, detail, name="Renomeada")

    assert [item["problem"] for item in detail["items"]] == ["item_inactive", None]
    assert detail["items_with_problem"] == 1
    assert saved.status_code == 200


async def test_a_never_bought_item_with_one_link_without_price(client, as_admin, flour, make_supplier, link_supplier):
    """Case 37."""
    await link_supplier(await make_supplier(name="Unico"), flour, None)

    item = (await created(client, as_admin, flour))["items"][0]

    assert item["last_purchase"] is None
    assert (item["supplier"]["name"], item["supplier_source"], item["reference_price"], item["reference_source"]) == (
        "Unico", "only_link", None, None,
    )  # fmt: skip


async def test_only_the_active_packages_come_by_name(client, as_admin, flour, make_package):
    """Case 38."""
    await make_package(flour, name="Saco 5 kg", factor="5000")
    await make_package(flour, name="Caixa", factor="10000")
    await make_package(flour, name="Antiga", factor="1000", is_active=False)

    item = (await created(client, as_admin, flour))["items"][0]

    assert [package["name"] for package in item["packages"]] == ["Caixa", "Saco 5 kg"]


async def test_deleting_a_list_without_purchases(client, as_admin, flour, db_session):
    """Case 39."""
    data = await created(client, as_admin, flour)

    response = await client.delete(f"{LISTS}/{data['id']}", headers=as_admin)

    assert response.status_code == 204
    assert (await get(client, as_admin, data["id"])).status_code == 404
    assert await _count(db_session, PurchaseListItem) == 0


async def test_deleting_a_list_keeps_the_purchases_made_from_it(
    client, as_admin, flour, make_purchase, placed_columns, db_session
):
    """Case 40."""
    data = await created(client, as_admin, flour, name="Hortifruti")
    first = await make_purchase(source_list_id=uuid.UUID(data["id"]), source_list_name="Hortifruti")
    second = await make_purchase(
        source_list_id=uuid.UUID(data["id"]), source_list_name="Hortifruti", **placed_columns
    )

    response = await client.delete(f"{LISTS}/{data['id']}", headers=as_admin)

    assert response.status_code == 204
    for purchase in (first, second):
        await db_session.refresh(purchase)
        assert (purchase.source_list_id, purchase.source_list_name) == (None, "Hortifruti")


async def test_the_page_filters_searches_orders_and_counts(client, as_admin, flour, tomato):
    """Case 41."""
    await created(client, as_admin, flour, tomato, name="Hortifrúti")
    other = await created(client, as_admin, flour, name="Secos")
    await created(client, as_admin, flour, name="Bebidas")
    await patch(client, as_admin, other, status="inactive")

    everything = (await client.get(LISTS, headers=as_admin)).json()
    inactive = (await client.get(LISTS, params={"status": "inactive"}, headers=as_admin)).json()
    searched = (await client.get(LISTS, params={"search": "HORTIFRUTI"}, headers=as_admin)).json()
    paged = (await client.get(LISTS, params={"page": 2, "page_size": 2}, headers=as_admin)).json()

    assert [row["name"] for row in everything["data"]] == ["Bebidas", "Hortifrúti", "Secos"]
    assert everything["meta"]["total_items"] == 3
    assert [row["name"] for row in inactive["data"]] == ["Secos"]
    assert [(row["name"], row["items_count"]) for row in searched["data"]] == [("Hortifrúti", 2)]
    assert [row["name"] for row in paged["data"]] == ["Secos"]
    row = everything["data"][0]
    assert (row["next_dates"], row["due_today"]) == ([str(today()), str(tomorrow())], True)
    assert [each["next_dates"] for each in inactive["data"]] == [[]]


@pytest.mark.parametrize("role", ["cook"])
async def test_the_cook_is_refused_on_every_route(client, headers_of, flour, make_purchase_list, role):
    """Case 42."""
    purchase_list = await make_purchase_list(items=[flour])
    url = f"{LISTS}/{purchase_list.id}"
    stamp = {"expected_updated_at": datetime.now(UTC).isoformat()}

    responses = [
        await client.get(LISTS, headers=headers_of[role]),
        await client.post(LISTS, json=body(flour), headers=headers_of[role]),
        await client.get(url, headers=headers_of[role]),
        await client.patch(url, json=stamp | {"name": "Outro"}, headers=headers_of[role]),
        await client.delete(url, headers=headers_of[role]),
    ]

    assert [(response.status_code, error(response)["code"]) for response in responses] == [(403, "FORBIDDEN_ROLE")] * 5


async def test_the_stockist_works_with_lists(client, as_stockist, flour):
    assert (await create(client, as_stockist, flour)).status_code == 201


async def test_a_list_of_another_company_is_not_found_on_every_route(
    client, as_admin, as_admin_b, make_item, company_b
):
    """Case 43."""
    other_item = await make_item(company_b, name="Farinha")
    theirs = await created(client, as_admin_b, other_item)
    url = f"{LISTS}/{theirs['id']}"

    responses = [
        await client.get(url, headers=as_admin),
        await client.patch(url, json={"expected_updated_at": theirs["updated_at"], "name": "Roubada"}, headers=as_admin),
        await client.delete(url, headers=as_admin),
    ]

    assert [(response.status_code, error(response)["code"]) for response in responses] == [(404, "PURCHASE_LIST_NOT_FOUND")] * 3
    assert [row["name"] for row in (await client.get(LISTS, headers=as_admin)).json()["data"]] == []


async def test_the_number_of_queries_does_not_grow_with_the_items_or_the_lists(
    client, as_admin, make_item, make_purchase_list, count_queries, make_supplier, link_supplier, add_movement
):
    """Case 44: detail with 2 and 100 items, page with 1 and 20 lists. Both details hold an item that was never
    bought: only then the last cost of the item it came from is looked for (Inventory 62 §6.6)."""
    supplier = await make_supplier(name="Alvorada")
    many = [await make_item(name=f"Insumo {number:03d}") for number in range(100)]
    for item in many[:10]:
        await link_supplier(supplier, item, Decimal("0.03"))
        await _bought(add_movement, item, "0.03", supplier=supplier)
    small = await make_purchase_list(name="Pequena", items=[many[0], many[-1]])
    large = await make_purchase_list(name="Grande", items=many)

    with count_queries() as two_items:
        assert (await get(client, as_admin, small.id)).status_code == 200
    with count_queries() as hundred_items:
        assert (await get(client, as_admin, large.id)).status_code == 200
    with count_queries() as one_list:
        assert (await client.get(LISTS, params={"search": "Pequena"}, headers=as_admin)).status_code == 200
    for number in range(19):
        await make_purchase_list(name=f"Mais {number:02d}", items=many[number : number + 5])
    with count_queries() as twenty_lists:
        response = await client.get(LISTS, params={"page_size": 20}, headers=as_admin)
        assert len(response.json()["data"]) == 20

    assert len(two_items) == len(hundred_items)
    assert len(one_list) == len(twenty_lists)


# --- Revision 2: the last purchase of the list and its suppliers ----------------------------------


async def test_a_list_without_purchases_has_no_last_purchase(client, as_admin, flour):
    """Case 56."""
    data = await created(client, as_admin, flour)

    row = (await client.get(LISTS, headers=as_admin)).json()["data"][0]
    detail = (await get(client, as_admin, data["id"])).json()["data"]

    assert (row["last_purchase"], detail["last_purchase"]) == (None, None)


async def test_the_last_purchase_is_the_newest_that_is_not_a_draft(
    client, as_admin, flour, make_purchase_list, make_purchase, placed_columns, admin_a
):
    """Case 57: Concluída on 12/12, Feita on 18/12 and a newer draft."""
    purchase_list = await make_purchase_list(items=[flour])
    link = {"source_list_id": purchase_list.id, "source_list_name": purchase_list.name}
    done = {**placed_columns, "placed_at": datetime(2026, 12, 12, 10, tzinfo=UTC), "completed_at": datetime(2026, 12, 13, tzinfo=UTC), "status": "completed"}
    await make_purchase(name="Concluída", **link, **done)
    placed = await make_purchase(name="Feita", **link, **{**placed_columns, "placed_at": datetime(2026, 12, 18, 10, tzinfo=UTC)})
    await make_purchase(name="Rascunho", **link)  # newest by creation, but a draft

    row = (await client.get(LISTS, headers=as_admin)).json()["data"][0]
    detail = (await get(client, as_admin, purchase_list.id)).json()["data"]

    for last in (row["last_purchase"], detail["last_purchase"]):
        assert last["id"] == str(placed.id)
        assert (last["code"], last["status"], last["receiving"]) == (f"CP-{placed.code_number:04d}", "placed", False)
        assert datetime.fromisoformat(last["date"]) == datetime(2026, 12, 18, 10, tzinfo=UTC)


async def test_a_placed_purchase_with_a_received_item_is_receiving(
    client, as_admin, flour, make_purchase_list, make_purchase, make_purchase_item, placed_columns
):
    """Case 58."""
    purchase_list = await make_purchase_list(items=[flour])
    purchase = await make_purchase(source_list_id=purchase_list.id, source_list_name=purchase_list.name, **placed_columns)
    await make_purchase_item(purchase, flour, status="received")

    last = (await get(client, as_admin, purchase_list.id)).json()["data"]["last_purchase"]

    assert (last["status"], last["receiving"]) == ("placed", True)


async def test_a_cancelled_purchase_still_counts(
    client, as_admin, flour, make_purchase_list, make_purchase, admin_a
):
    """Case 59."""
    purchase_list = await make_purchase_list(items=[flour])
    await make_purchase(
        source_list_id=purchase_list.id, source_list_name=purchase_list.name, status="cancelled",
        placed_at=datetime(2026, 12, 18, tzinfo=UTC), cancelled_at=datetime(2026, 12, 19, tzinfo=UTC),
        cancelled_by=admin_a[0].id, cancelled_by_name="Admin A", cancel_reason="Compra feita por engano",
    )  # fmt: skip

    last = (await get(client, as_admin, purchase_list.id)).json()["data"]["last_purchase"]

    assert (last["status"], last["receiving"]) == ("cancelled", False)


async def test_purchases_of_other_lists_and_companies_never_become_the_last_purchase(
    client, as_admin, flour, make_purchase_list, make_purchase, placed_columns, company_b, admin_b, make_item
):
    """Case 60."""
    mine = await make_purchase_list(name="Minha", items=[flour])
    other = await make_purchase_list(name="Outra", items=[flour])
    await make_purchase(source_list_id=other.id, source_list_name="Outra", **placed_columns)
    their_item = await make_item(company_b, name="Alheio")
    theirs = await make_purchase_list(company_b, user=admin_b, name="Dela", items=[their_item])
    await make_purchase(
        company_b, user=admin_b, source_list_id=theirs.id, source_list_name="Dela",
        **{**placed_columns, "placed_by": admin_b[0].id, "placed_by_name": admin_b[0].name},
    )  # fmt: skip

    rows = {row["name"]: row for row in (await client.get(LISTS, headers=as_admin)).json()["data"]}

    assert rows["Minha"]["last_purchase"] is None
    assert rows["Outra"]["last_purchase"] is not None
    assert mine.id != other.id


async def test_the_row_lists_the_suppliers_of_the_items_without_problem(
    client, as_admin, make_item, make_supplier, link_supplier, add_movement
):
    """Case 61: two items sold by A (last purchase) and one whose supplier is inactive."""
    alpha = await make_supplier(name="A")
    parked = await make_supplier(name="Parado", is_active=False)
    one, two, three = [await make_item(name=name) for name in ("Um", "Dois", "Tres")]
    for item in (one, two):
        await link_supplier(alpha, item, Decimal("0.03"))
        await _bought(add_movement, item, "0.03", supplier=alpha)
    await link_supplier(parked, three, Decimal("0.03"))
    await _bought(add_movement, three, "0.03", supplier=parked)
    await created(client, as_admin, one, two, three)

    row = (await client.get(LISTS, headers=as_admin)).json()["data"][0]

    assert (row["supplier_names"], row["suppliers_count"]) == (["A"], 1)


async def test_the_row_shows_three_names_in_order_and_counts_them_all(
    client, as_admin, make_item, make_supplier, link_supplier, add_movement
):
    """Case 62."""
    items = []
    for name in ("Echo", "Delta", "Charlie", "Bravo", "Alpha"):
        item = await make_item(name=f"Insumo {name}")
        supplier = await make_supplier(name=name)
        await link_supplier(supplier, item, Decimal("0.03"))
        await _bought(add_movement, item, "0.03", supplier=supplier)
        items.append(item)
    await created(client, as_admin, *items)

    row = (await client.get(LISTS, headers=as_admin)).json()["data"][0]

    assert (row["supplier_names"], row["suppliers_count"]) == (["Alpha", "Bravo", "Charlie"], 5)


async def test_the_page_with_the_last_purchase_and_suppliers_keeps_a_fixed_number_of_queries(
    client, as_admin, make_item, make_purchase_list, make_purchase, placed_columns, make_supplier, link_supplier,
    add_movement, count_queries,
):
    """Case 63: 1 list and 20 lists, each with up to 100 items."""
    supplier = await make_supplier(name="Alvorada")
    many = [await make_item(name=f"Insumo {number:03d}") for number in range(100)]
    for item in many[:10]:
        await link_supplier(supplier, item, Decimal("0.03"))
        await _bought(add_movement, item, "0.03", supplier=supplier)
    first = await make_purchase_list(name="Lista 00", items=many)
    await make_purchase(source_list_id=first.id, source_list_name=first.name, **placed_columns)

    with count_queries() as one_list:
        assert len((await client.get(LISTS, headers=as_admin)).json()["data"]) == 1
    for number in range(1, 20):
        each = await make_purchase_list(name=f"Lista {number:02d}", items=many[number:])
        await make_purchase(source_list_id=each.id, source_list_name=each.name, **placed_columns)
    with count_queries() as twenty_lists:
        assert len((await client.get(LISTS, params={"page_size": 20}, headers=as_admin)).json()["data"]) == 20

    assert len(one_list) == len(twenty_lists)
