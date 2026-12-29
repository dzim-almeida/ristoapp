"""Overview of the purchases: period and supplier filters and the cards (Purchasing 12 §10, cases 01 to 26 and 30)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import text

from src.modules.purchasing.services import purchase_reads
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import BASE

pytestmark = pytest.mark.anyio

SUMMARY = f"{BASE}/summary"


def at(day: str, hour: int = 12) -> datetime:
    """UTC instant of `day` (YYYY-MM-DD) at `hour` UTC."""
    return datetime.fromisoformat(day).replace(hour=hour, tzinfo=UTC)


@pytest.fixture
def placed(make_purchase, admin_a):
    """A placed purchase at `when` (UTC)."""

    async def factory(when: datetime, name: str = "Compra", **columns):
        values = {
            "status": "placed", "placed_at": when, "placed_by": admin_a[0].id, "placed_by_name": "Admin A",
            "estimated_total": Decimal("10.00"),
        }  # fmt: skip
        return await make_purchase(name=name, **(values | columns))

    return factory


@pytest.fixture
def completed(placed):
    async def factory(when: datetime, **columns):
        return await placed(when, status="completed", completed_at=when, **columns)

    return factory


@pytest.fixture
def cancelled(placed, admin_a):
    async def factory(when: datetime, **columns):
        return await placed(
            when, status="cancelled", cancelled_at=when, cancelled_by=admin_a[0].id, cancelled_by_name="Admin A",
            cancel_reason="Compra feita por engano", **columns,
        )  # fmt: skip

    return factory


async def names(client, headers, **params) -> list[str]:
    response = await client.get(BASE, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return sorted(row["name"] for row in response.json()["data"])


# --- filters -------------------------------------------------------------------------------------


async def test_the_period_is_inclusive_by_local_day(client, as_admin, placed):
    """Case 01."""
    await placed(at("2026-11-30"), "novembro")
    await placed(at("2026-12-01"), "inicio")
    await placed(at("2026-12-31"), "fim")

    assert await names(client, as_admin, date_from="2026-12-01", date_to="2026-12-31") == ["fim", "inicio"]


async def test_the_local_day_decides_around_midnight(client, as_admin, placed):
    """Case 02: 31/12 23:30 in São Paulo is 01/01 02:30 UTC."""
    await placed(at("2027-01-01", 2).replace(minute=30), "noite")

    assert await names(client, as_admin, date_to="2026-12-31") == ["noite"]
    assert await names(client, as_admin, date_from="2027-01-01") == []


async def test_one_open_end(client, as_admin, placed):
    """Case 03."""
    await placed(at("2026-12-01"), "a")
    await placed(at("2026-12-20"), "b")

    assert await names(client, as_admin, date_from="2026-12-10") == ["b"]
    assert await names(client, as_admin, date_to="2026-12-10") == ["a"]


async def test_date_to_before_date_from(client, as_admin):
    """Case 04."""
    response = await client.get(BASE, params={"date_from": "2026-12-10", "date_to": "2026-12-01"}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    assert [d["field"] for d in error(response)["details"]] == ["date_to"]


async def test_an_invalid_date(client, as_admin):
    """Case 05."""
    assert (await client.get(BASE, params={"date_from": "2026-13-01"}, headers=as_admin)).status_code == 422


async def test_drafts_are_dated_by_creation(client, as_admin, make_purchase):
    """Case 06."""
    await make_purchase(name="velho", created_at=at("2026-11-01"))
    await make_purchase(name="novo", created_at=at("2026-12-05"))

    assert await names(client, as_admin, status="draft", date_from="2026-12-01") == ["novo"]


async def test_expired_is_not_a_status_anymore(client, as_admin):
    """Case 07."""
    response = await client.get(BASE, params={"status": "expired"}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def _line(make_purchase_item, purchase, item, position, supplier):
    return await make_purchase_item(
        purchase, item, position=position, supplier_id=supplier.id if supplier else None,
        supplier_name=supplier.name if supplier else None,
    )  # fmt: skip


async def test_filter_by_supplier(client, as_admin, placed, make_item, make_supplier, make_purchase_item):
    """Case 08: only F; F and G; only G; no supplier."""
    f, g = await make_supplier(name="F"), await make_supplier(name="G")
    items = [await make_item(name=f"Insumo {n}") for n in range(5)]
    cases = {"so F": [f], "F e G": [f, g], "so G": [g], "sem": [None]}
    for name, suppliers in cases.items():
        purchase = await placed(at("2026-12-10"), name)
        for position, supplier in enumerate(suppliers):
            await _line(make_purchase_item, purchase, items[position], position, supplier)

    assert await names(client, as_admin, supplier_id=str(f.id)) == ["F e G", "so F"]


async def test_a_supplier_of_another_company_gives_an_empty_page(
    client, as_admin, placed, make_supplier, company_b
):
    """Case 09."""
    theirs = await make_supplier(company_b, name="Alheio")
    await placed(at("2026-12-10"))

    response = await client.get(BASE, params={"supplier_id": str(theirs.id)}, headers=as_admin)

    assert (response.status_code, response.json()["data"], response.json()["meta"]["total_items"]) == (200, [], 0)


async def test_filters_combine_and_the_total_follows(
    client, as_admin, placed, completed, make_item, make_supplier, make_purchase_item
):
    """Case 10."""
    f = await make_supplier(name="F")
    item = await make_item(name="Farinha")
    hit = await completed(at("2026-12-10"), name="Pão de forma")
    await _line(make_purchase_item, hit, item, 0, f)
    for other in (await placed(at("2026-12-10"), "Pão de queijo"), await completed(at("2026-11-10"), name="Pão velho")):
        await _line(make_purchase_item, other, item, 0, f)
    await completed(at("2026-12-10"), name="Pão sem fornecedor")

    response = await client.get(
        BASE,
        params={"supplier_id": str(f.id), "date_from": "2026-12-01", "date_to": "2026-12-31", "status": "completed", "search": "pao"},
        headers=as_admin,
    )

    assert [row["name"] for row in response.json()["data"]] == ["Pão de forma"]
    assert response.json()["meta"]["total_items"] == 1


async def test_pagination_with_filters(client, as_admin, placed, make_item, make_supplier, make_purchase_item):
    """Case 11."""
    f = await make_supplier(name="F")
    item = await make_item(name="Farinha")
    for number in range(25):
        await _line(make_purchase_item, await placed(at("2026-12-10"), f"C{number:02d}"), item, 0, f)

    response = await client.get(
        BASE, params={"supplier_id": str(f.id), "page": 3, "page_size": 10}, headers=as_admin
    )

    assert (len(response.json()["data"]), response.json()["meta"]["total_pages"], response.json()["meta"]["total_items"]) == (5, 3, 25)


async def test_without_new_filters_nothing_changes(client, as_admin, placed, make_purchase):
    """Case 12."""
    await placed(at("2026-12-10"), "feita")
    await make_purchase(name="rascunho")

    assert await names(client, as_admin) == ["feita"]


async def test_the_page_keeps_its_number_of_queries(client, as_admin, placed, count_queries):
    """Case 23."""
    await placed(at("2026-12-10"))
    with count_queries() as one:
        await client.get(BASE, params={"date_from": "2026-12-01"}, headers=as_admin)
    for number in range(19):
        await placed(at("2026-12-10"), f"C{number}")
    with count_queries() as many:
        await client.get(BASE, params={"date_from": "2026-12-01", "page_size": 20}, headers=as_admin)

    assert len(one) == len(many)


async def test_a_supplier_filter_never_shows_another_company(
    client, as_admin, as_admin_b, placed, make_item, make_supplier, make_purchase_item, make_purchase, company_b, admin_b
):
    """Case 25."""
    f = await make_supplier(name="F")
    item = await make_item(name="Farinha")
    mine = await placed(at("2026-12-10"), "minha")
    await _line(make_purchase_item, mine, item, 0, f)
    theirs_item = await make_item(company_b, name="Farinha")
    theirs_supplier = await make_supplier(company_b, name="F")
    theirs = await make_purchase(
        company_b, user=admin_b, name="dela", status="placed", placed_at=at("2026-12-10"), placed_by=admin_b[0].id,
        placed_by_name="Admin B", estimated_total=Decimal("1.00"),
    )  # fmt: skip
    await make_purchase_item(theirs, theirs_item, supplier_id=theirs_supplier.id, supplier_name="F")

    assert await names(client, as_admin, supplier_id=str(f.id)) == ["minha"]
    assert await names(client, as_admin_b, supplier_id=str(theirs_supplier.id)) == ["dela"]


async def test_the_period_does_not_depend_on_the_session_time_zone(client, as_admin, placed, db_session):
    """Case 30: case 01 with the database session in America/Sao_Paulo."""
    await db_session.execute(text("SET LOCAL TIME ZONE 'America/Sao_Paulo'"))
    await placed(at("2026-11-30"), "novembro")
    await placed(at("2026-12-01"), "inicio")
    await placed(at("2026-12-31"), "fim")

    assert await names(client, as_admin, date_from="2026-12-01", date_to="2026-12-31") == ["fim", "inicio"]


# --- cards ---------------------------------------------------------------------------------------

NOW = datetime(2026, 12, 19, 15, tzinfo=UTC)


async def summary(db_session, count_ctx, now=NOW):  # the service takes `now`; the route reads the clock
    return await purchase_reads.get_summary(db_session, count_ctx, now=now)


async def test_empty_cards(client, as_admin):
    """Case 13."""
    data = (await client.get(SUMMARY, headers=as_admin)).json()["data"]

    assert data["placed_count"] == data["awaiting_receipt_count"] == data["draft_count"] == 0
    assert data["purchased_total"] == "0.00"
    assert data["month"][8:] == "01"


async def test_purchases_of_the_month(db_session, count_ctx, placed, completed, cancelled):
    """Case 14: 2 placed, 1 completed, 1 cancelled, 1 placed in the previous month."""
    await placed(at("2026-12-02"))
    await placed(at("2026-12-10"))
    await completed(at("2026-12-05"))
    await cancelled(at("2026-12-06"))
    await placed(at("2026-11-20"))

    assert (await summary(db_session, count_ctx)).placed_count == 3


@pytest.fixture
async def receive(db_session, placed, make_purchase_item, make_delivery, make_receipt, add_movement, make_item, admin_a):
    """A receipt of `total` at `when`, on a purchase of its own unless `purchase` is given; `reverse=True`
    reverses it (a second Entrada of the ledger carries the reversal)."""

    async def factory(when: datetime, total: str, *, purchase=None, reverse: bool = False, company=None):
        item = await make_item(name=f"Insumo {total} {when:%d%H} {id(when)}")
        purchase = purchase or await placed(at("2026-11-01"), f"origem {total}")
        line = await make_purchase_item(purchase, item)
        delivery = await make_delivery(purchase, received_at=when)
        movement = await add_movement(item, movement_type="purchase", quantity="2000", total_value=Decimal(total))
        receipt = await make_receipt(line, delivery, movement=movement, total_value=Decimal(total), received_at=when)
        if reverse:
            undo = await add_movement(item, movement_type="purchase", quantity="2000", total_value=Decimal(total))
            await db_session.execute(
                type(receipt).__table__.update().where(type(receipt).id == receipt.id).values(
                    status="reversed", reversed_at=when, reversed_by=admin_a[0].id, reversed_by_name="Admin A",
                    reversal_reason="Entrada errada na entrega", reversal_movement_id=undo.id, reversal_movement_code="MV-aaaaaaaa",
                )
            )  # fmt: skip
        return receipt

    return factory


async def test_value_bought_in_the_month_sums_active_receipts(db_session, count_ctx, receive):
    """Case 15: R$ 70,00 and R$ 50,00 of purchases from different months."""
    await receive(at("2026-12-03"), "70.00")
    await receive(at("2026-12-10"), "50.00")

    assert (await summary(db_session, count_ctx)).purchased_total == Decimal("120.00")


async def test_a_reversed_receipt_is_out(db_session, count_ctx, receive):
    """Case 16."""
    await receive(at("2026-12-03"), "70.00")
    await receive(at("2026-12-04"), "50.00", reverse=True)

    assert (await summary(db_session, count_ctx)).purchased_total == Decimal("70.00")


async def test_a_corrected_receipt_counts_the_new_value(db_session, count_ctx, receive, make_receipt, make_delivery, add_movement, make_purchase_item, make_item, placed):
    """Case 17: R$ 70,00 corrected to R$ 64,00 (the old one is reversed, the new one replaces it)."""
    old = await receive(at("2026-12-03"), "70.00", reverse=True)
    purchase = await placed(at("2026-11-01"), "corrigida")
    item = await make_item(name="Corrigido")
    line = await make_purchase_item(purchase, item)
    delivery = await make_delivery(purchase, received_at=at("2026-12-04"))
    movement = await add_movement(item, movement_type="purchase", quantity="2000", total_value=Decimal("64.00"))
    await make_receipt(line, delivery, movement=movement, total_value=Decimal("64.00"), received_at=at("2026-12-04"), replaces_receipt_id=old.id)

    assert (await summary(db_session, count_ctx)).purchased_total == Decimal("64.00")


async def test_a_delivery_at_the_local_month_edge(db_session, count_ctx, receive):
    """Case 18: 30/11 23:30 in São Paulo (01/12 02:30 UTC) is November."""
    await receive(at("2026-12-01", 2).replace(minute=30), "70.00")

    assert (await summary(db_session, count_ctx)).purchased_total == Decimal("0.00")
    november = await summary(db_session, count_ctx, now=datetime(2026, 11, 20, 15, tzinfo=UTC))
    assert november.purchased_total == Decimal("70.00")


async def test_awaiting_receipt_counts_placed_with_or_without_receiving(
    db_session, count_ctx, placed, completed, make_purchase_item, make_item
):
    """Case 19: 2 placed (one Recebendo) and 1 completed, from any month."""
    await placed(at("2026-10-02"))
    receiving = await placed(at("2026-12-02"))
    await make_purchase_item(receiving, await make_item(name="Recebido"), status="received")
    await completed(at("2026-12-03"))

    assert (await summary(db_session, count_ctx)).awaiting_receipt_count == 2


async def test_open_drafts_of_any_month(db_session, count_ctx, make_purchase, placed, cancelled):
    """Case 20."""
    await make_purchase(name="a", created_at=at("2026-09-01"))
    await make_purchase(name="b")
    await placed(at("2026-12-01"))
    await cancelled(at("2026-12-02"))

    assert (await summary(db_session, count_ctx)).draft_count == 2


async def test_the_month_turns_in_sao_paulo(db_session, count_ctx, placed, receive):
    """Case 21: 01/01/2027 01:00 local (04:00 UTC); December falls out of the first two cards."""
    await placed(at("2026-12-10"))
    await receive(at("2026-12-10"), "70.00")

    january = await summary(db_session, count_ctx, now=datetime(2027, 1, 1, 4, tzinfo=UTC))

    assert (january.month.isoformat(), january.placed_count, january.purchased_total) == ("2027-01-01", 0, Decimal("0.00"))


async def test_the_cook_gets_403_on_the_cards(client, as_cook):
    """Case 22."""
    response = await client.get(SUMMARY, headers=as_cook)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_the_cards_never_count_another_company(
    db_session, count_ctx, placed, receive, make_purchase, company_b, admin_b
):
    """Case 24."""
    await make_purchase(company_b, user=admin_b, name="rascunho dela")
    await make_purchase(
        company_b, user=admin_b, name="feita dela", status="placed", placed_at=at("2026-12-10"),
        placed_by=admin_b[0].id, placed_by_name="Admin B", estimated_total=Decimal("1.00"),
    )  # fmt: skip

    data = await summary(db_session, count_ctx)

    assert (data.placed_count, data.awaiting_receipt_count, data.draft_count, data.purchased_total) == (0, 0, 0, Decimal("0.00"))


async def test_the_cards_are_one_query(client, as_admin, placed, count_queries):
    """Case 26."""
    await placed(at("2026-12-10"))
    with count_queries() as statements:
        assert (await client.get(SUMMARY, headers=as_admin)).status_code == 200

    assert len([each for each in statements if "FROM purchases" in each]) == 1
