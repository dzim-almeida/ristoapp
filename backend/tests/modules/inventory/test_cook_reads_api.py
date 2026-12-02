"""What a cook reads of the stock, and "Minhas movimentações" (Inventory 33 §10)."""

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event, text, update

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database.model import StockDeclaredLoss, StockMovement
from src.modules.inventory.public import (
    EstimateLine,
    LabelUseRequest,
    LotRequest,
    PortioningKind,
    StockOrigin,
    StockReference,
    list_kitchen_movements,
    post_production_output,
    use_label,
)
from src.core.schemas import PaginationParams
from src.modules.inventory.services import lots as lot_service
from tests.modules.inventory.test_label_return_api import give_back, leftover, used
from tests.modules.inventory.test_label_use_api import portioned, sauce, whole  # noqa: F401

pytestmark = pytest.mark.anyio

LOTS_URL = "/api/v1/inventory/lots"
MINE_URL = "/api/v1/inventory/my-movements"
STOCK_KEYS = {"balance", "initial_quantity", "stored_quantity", "separated_quantity", "stock", "stock_level", "stock_value", "average_cost", "remainder_quantity"}


def _keys(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in _keys(child)}
    if isinstance(value, list):
        return {key for child in value for key in _keys(child)}
    return set()


async def test_a_portioned_lot_for_the_cook(client, as_cook, as_admin, portioned):
    """Case 02: "7 de 10 porções de 0,5 kg"."""
    for number in (1, 2, 3):
        await used(client, as_cook, portioned, number)

    listed = (await client.get(LOTS_URL, headers=as_cook)).json()["data"]
    detail = (await client.get(f"{LOTS_URL}/{portioned.id}", headers=as_cook)).json()["data"]
    by_code = (await client.get(f"{LOTS_URL}/by-code", params={"code": "OP-2026-084"}, headers=as_cook)).json()["data"]
    admin = (await client.get(f"{LOTS_URL}/{portioned.id}", headers=as_admin)).json()["data"]

    [row] = listed
    assert (row["labels_in_stock"], row["portion_count"], row["portion_quantity"], row["label_count"]) == (7, 10, "0.500", 10)
    assert _keys(listed) & STOCK_KEYS == set() and _keys(detail) & STOCK_KEYS == set()
    assert detail == by_code
    assert [(p["number"], p["quantity"], p["status"]) for p in detail["portions"][:4]] == [
        (1, "0.500", "used"), (2, "0.500", "used"), (3, "0.500", "used"), (4, "0.500", "stored"),
    ]  # fmt: skip
    assert admin["balance"] == "3.500"


async def test_a_whole_lot_for_the_cook(client, as_cook, whole):
    """Case 02: no quantity at all."""
    await used(client, as_cook, whole, quantity="2")

    [row] = (await client.get(LOTS_URL, headers=as_cook)).json()["data"]
    detail = (await client.get(f"{LOTS_URL}/{whole.id}", headers=as_cook)).json()["data"]

    assert (row["portioning"], row["labels_in_stock"], row["portion_count"], row["portion_quantity"]) == ("whole", 1, None, None)
    assert [p["quantity"] for p in detail["portions"]] == [None]
    assert _keys(detail) & STOCK_KEYS == set()


async def test_what_is_closed_to_the_cook(client, as_cook, as_stockist, portioned, make_item):
    """Cases 01 and 03."""
    item = await make_item(name="Tomate")

    closed = [
        await client.get(f"{LOTS_URL}/{portioned.id}/movements", headers=as_cook),
        await client.get("/api/v1/inventory/items/summary", headers=as_cook),
        await client.get(f"/api/v1/inventory/items/{item.id}/history", headers=as_cook),
    ]
    inputs = await client.get(f"{LOTS_URL}/{portioned.id}/inputs", headers=as_cook)
    detail = (await client.get(f"/api/v1/inventory/items/{item.id}", headers=as_cook)).json()["data"]

    assert [r.status_code for r in closed] == [403, 403, 403]
    assert inputs.status_code == 200
    assert (await client.get(f"{LOTS_URL}/{portioned.id}/movements", headers=as_stockist)).status_code == 200
    assert (detail["name"], detail["unit"]) == ("Tomate", "kg") and _keys(detail) & STOCK_KEYS == set()


async def test_discarding_answers_the_cook_without_stock(client, as_cook, db_session, sauce, make_lot):
    """Case 05 (the app; the device in the operational tests)."""
    lot = await make_lot(sauce, code="OP-2026-090", quantity=1000, expires_in=-1)

    response = await client.post(f"{LOTS_URL}/{lot.id}/discard", headers=as_cook)

    assert response.status_code == 200, response.text
    assert _keys(response.json()["data"]) & STOCK_KEYS == set()


@pytest.fixture
async def kitchen_day(client, as_cook, as_stockist, db_session, count_ctx, cook_a, sauce, portioned, whole, make_lot, make_item, make_conservation_mode, add_movement):
    """What the cook A did today, and what others did."""
    tomato = await make_item(name="Tomate")
    first = await used(client, as_cook, portioned, 1)
    second = await used(client, as_cook, portioned, 2)
    await give_back(client, as_stockist, first)  # by another person
    await leftover(client, as_cook, second, "0.2")
    await used(client, as_stockist, portioned, 3)  # another person
    reference = StockReference(origin=StockOrigin.PRODUCTION, id=uuid.uuid4(), code="OP-2026-200")
    cook = SecurityContext(user_id=cook_a[0].id, company_id=sauce.company_id, role=CompanyRole.COOK, name="Cozinheiro A")
    await use_label(db_session, cook, LabelUseRequest(lot_id=whole.id, portion_number=1, quantity="1"), reference=reference)
    expired = await make_lot(sauce, code="OP-2026-091", quantity=500, expires_in=-1)
    await lot_service.discard_lot(db_session, cook, expired.id)
    loss = await client.post(
        "/api/v1/inventory/declared-losses",
        json={"item_id": str(tomato.id), "quantity": "0.3", "unit": "kg", "cause": "dropped"},
        headers=as_cook,
    )
    mode = await make_conservation_mode(name="Refrigerado Cozinha")
    made = await make_item(name="Base", kind="semi_prepared")
    await post_production_output(
        db_session, cook, reference, output_item_id=made.id, output_quantity=Decimal(2000),
        estimate=[EstimateLine(item_id=tomato.id, quantity=Decimal(100))], reason=None,
        lot=LotRequest(mode.id, mode.name, mode.temperature_range, 72, PortioningKind.WHOLE, None, None, datetime.now(UTC)),
    )  # fmt: skip
    await used(client, as_cook, portioned, 4)
    gone = await client.post(
        "/api/v1/inventory/declared-losses",
        json={"item_id": str(tomato.id), "quantity": "0.1", "unit": "kg", "cause": "other"},
        headers=as_cook,
    )
    await client.delete(f"/api/v1/inventory/declared-losses/{gone.json()['data']['id']}", headers=as_cook)  # cancelled: out
    await add_movement(tomato, quantity="1000")
    await add_movement(tomato, movement_type="waste", quantity="-100", reason="Quebra")  # an old manual Perda: out
    return {"first": first, "loss": loss.json()["data"]}


async def test_my_movements(client, as_cook, kitchen_day):
    """Case 06: only the cook's own actions, with the quantity of each."""
    rows = (await client.get(MINE_URL, headers=as_cook)).json()["data"]

    # One test transaction: the ledger lines tie on their date, so the order is checked apart
    kinds = sorted((row["kind"], row["quantity"], row["label"] or "", row["reference_code"] or "") for row in rows)
    assert kinds == sorted([
        ("label_use", "0.500", "Porção 4 de 10", ""),
        ("production", "2.000", "", "OP-2026-200"),
        ("declared_loss", "0.300", "", ""),
        ("discard", "0.500", "", ""),
        ("label_use", "1.000", "Lote inteiro", "OP-2026-200"),
        ("label_leftover", "0.200", "Sobra da Porção 2", ""),
        ("label_use", "0.500", "Porção 2 de 10", ""),
        ("label_use", "0.500", "Porção 1 de 10", ""),
    ])
    rows = {row["kind"] + (row["label"] or ""): row for row in rows}
    assert rows["label_usePorção 1 de 10"]["use_id"] == kitchen_day["first"]["id"]
    loss = rows["declared_loss"]
    assert (loss["loss_id"], loss["cause"], loss["can_edit"]) == (kitchen_day["loss"]["id"], "dropped", True)
    assert {row["actor_name"] for row in rows.values()} == {"Cozinheiro A"}
    assert _keys(list(rows.values())) & STOCK_KEYS == set()


async def test_the_returner_sees_the_return(client, as_stockist, kitchen_day):
    """Case 06: a return belongs to who gave it back."""
    rows = (await client.get(MINE_URL, headers=as_stockist)).json()["data"]

    assert sorted((row["kind"], row["label"], row["use_id"] is None) for row in rows) == [
        ("label_return", "Porção 1 de 10", True), ("label_use", "Porção 3 de 10", False),
    ]  # fmt: skip


async def test_the_window_and_the_company(client, as_cook, as_admin_b, db_session, kitchen_day):
    """Case 06: older than 7 days is out; another company sees nothing."""
    old = datetime.now(UTC) - timedelta(days=8)
    await db_session.execute(text("ALTER TABLE stock_movements DISABLE TRIGGER USER"))  # the ledger is append-only
    await db_session.execute(
        StockMovement.__table__.update().where(StockMovement.id.in_(
            [row["id"] for row in (await client.get(MINE_URL, headers=as_cook)).json()["data"] if row["kind"] == "label_use"][:1]
        )).values(created_at=old)
    )
    await db_session.execute(text("ALTER TABLE stock_movements ENABLE TRIGGER USER"))
    await db_session.execute(update(StockDeclaredLoss).values(created_at=old))

    rows = (await client.get(MINE_URL, headers=as_cook)).json()["data"]

    assert sorted(row["kind"] for row in rows) == ["discard", "label_leftover", "label_use", "label_use", "label_use", "production"]
    assert (await client.get(MINE_URL, headers=as_admin_b)).json()["data"] == []


async def test_pages_and_queries(client, as_cook, db_engine, kitchen_day):
    """Case 07."""
    first = (await client.get(MINE_URL, params={"page_size": 3}, headers=as_cook)).json()
    second = (await client.get(MINE_URL, params={"page_size": 3, "page": 2}, headers=as_cook)).json()
    everything = (await client.get(MINE_URL, headers=as_cook)).json()["data"]
    statements = []

    def count(*args):
        statements.append(1)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        await client.get(MINE_URL, params={"page_size": 2}, headers=as_cook)
        few = len(statements)
        statements.clear()
        await client.get(MINE_URL, headers=as_cook)
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)

    assert first["meta"]["total_items"] == 8
    assert [row["id"] for row in first["data"] + second["data"]] == [row["id"] for row in everything][:6]
    # A fixed number of queries, whatever the page: an empty kind skips its own (at most 12)
    assert few <= len(statements) <= 12


async def test_the_contract_by_name(db_session, count_ctx, kitchen_day, admin_b, company_b):
    """Case 08: the device filters the kitchen by name, in a window."""
    page = PaginationParams()
    since = datetime.now(UTC) - timedelta(hours=12)

    by_name, total = await list_kitchen_movements(db_session, count_ctx, since=since, params=page, actor_name="estoquista")
    everyone, every_total = await list_kitchen_movements(db_session, count_ctx, since=since, params=page)
    other = SecurityContext(user_id=admin_b[0].id, company_id=company_b.id, role=CompanyRole.ADMIN, name="Admin B")

    assert (sorted(row.kind for row in by_name), total) == (["label_return", "label_use"], 2)
    assert every_total == 13 and len(everyone) == 13  # with the Entradas of the lots of the fixtures
    assert (await list_kitchen_movements(db_session, other, since=since, params=page)) == ([], 0)
