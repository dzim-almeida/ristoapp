"""The groups and the open counts when the unit of an item changes (Stock-Count 44 §10, cases 1 to 10)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement
from src.modules.stock_count.database.model import StockCountGroup, StockCountGroupItem, StockCountItem
from src.modules.stock_count.public import stock_count_replacement
from tests.item_replacement import assert_references_first, conversion_of, plan_of, recorded_statements, replace
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count, today, unit
from tests.modules.stock_count.test_closings_api import closed, closing_rows, late_counts, measure_all, start_closing, stock  # noqa: F401
from tests.modules.stock_count.test_count_labels_api import read
from tests.modules.stock_count.test_count_markers_api import live, submit
from tests.modules.stock_count.test_reversal_api import REASON, balance_of, counted, counted_at, reverse
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL, measured, portion_id, portioned, sauce, tomato, validate  # noqa: F401

pytestmark = pytest.mark.anyio

HANDLERS = [stock_count_replacement]


async def _stored(session, row: dict) -> StockCountItem:
    return await session.get(StockCountItem, uuid.UUID(row["id"]), populate_existing=True)


async def _items(client, headers, execution) -> dict[str, dict]:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", params={"page_size": 100}, headers=headers)
    assert response.status_code == 200, response.text
    return {row["item"]["name"]: row for row in response.json()["data"]}


async def _plan(session, ctx, item):
    return await plan_of(session, ctx, stock_count_replacement, item, conversion_of(item, "un", 10000, 50))


async def _codes(session, ctx, item) -> list[str]:
    return [block.code for block in (await _plan(session, ctx, item)).blocks]


async def _links(session, group) -> list[uuid.UUID]:
    stmt = select(StockCountGroupItem.item_id).where(StockCountGroupItem.group_id == group.id).order_by(StockCountGroupItem.position)
    return list(await session.scalars(stmt))


async def test_the_groups_keep_the_place_of_the_item(db_session, count_ctx, make_group, stock):  # noqa: F811
    """Case 1."""
    items = [stock["Arroz"], stock["Feijão"], stock["Tomate"], stock["Queijo"]]
    group = await make_group("Secos", items=items)
    before = group.updated_at
    assert (await _plan(db_session, count_ctx, stock["Tomate"])).moved == {"count_groups": 1, "open_counts": 0}
    replaced = await replace(db_session, count_ctx, stock["Tomate"], "un", 10000, 50, handlers=HANDLERS)
    assert await _links(db_session, group) == [items[0].id, items[1].id, replaced.new.id, items[3].id]
    assert await db_session.scalar(select(StockCountGroup.updated_at).where(StockCountGroup.id == group.id)) > before


@pytest.mark.parametrize("started", [False, True])
async def test_a_pending_item_is_counted_in_the_new_unit(client, db_session, count_ctx, as_admin, tomato, started):  # noqa: F811
    """Case 2: a draft and a count in progress."""
    execution, [row] = await start_count(client, as_admin, [tomato], start=started)
    assert (await _plan(db_session, count_ctx, tomato)).moved == {"count_groups": 0, "open_counts": 1}
    replaced = await replace(db_session, count_ctx, tomato, "un", 10000, 50, handlers=HANDLERS)
    if not started:
        response = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/start", headers=as_admin)
        assert response.status_code == 200, response.text
    stored, round_ = await _stored(db_session, row), await live(db_session, row)
    assert (stored.item_id, stored.item_name, stored.unit, stored.base_unit, stored.version) == (
        replaced.new.id, "Tomate", "un", "un", row["version"] + 1,
    )  # fmt: skip
    last = await db_session.scalar(select(func.max(StockMovement.entry_number)).where(StockMovement.item_id == replaced.new.id))
    assert (round_.reference_balance, round_.reference_average_cost, round_.ledger_marker_start) == (50, 4, last)
    stale = await client.patch(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{row['id']}",
        json={"version": row["version"], "measurements": [unit("9", "kg")]}, headers=as_admin,
    )  # fmt: skip
    assert (stale.status_code, error(stale)["code"]) == (409, "ITEM_VERSION_CONFLICT")
    row = (await _items(client, as_admin, execution))["Tomate"]
    await measured(client, as_admin, execution, row, unit("45", "un"))
    await submit(client, as_admin, execution)
    assert (await validate(client, as_admin, execution)).status_code == 200
    line = await db_session.scalar(select(StockMovement).where(StockMovement.movement_type == "count_consumption"))
    assert (line.item_id, line.quantity, line.total_value, line.balance_after) == (replaced.new.id, -5, -20, 45)


async def test_a_closing_goes_on_with_the_new_item(client, db_session, count_ctx, as_admin, stock):  # noqa: F811
    """Case 3."""
    closing, _ = await start_closing(client, as_admin)
    replaced = await replace(db_session, count_ctx, stock["Tomate"], "un", 10000, 50, handlers=HANDLERS)
    rows = await _items(client, as_admin, closing)
    await measured(client, as_admin, closing, rows.pop("Tomate"), unit("50", "un"))
    await measure_all(client, as_admin, closing, rows.values())
    await submit(client, as_admin, closing)
    response = await validate(client, as_admin, closing)
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["kind"], data["completeness"], data["closing_missing_items"]) == ("closing", "complete", 0)
    assert (await closing_rows(db_session, closing))[str(replaced.new.id)] == uuid.UUID(closing["id"])


async def test_an_excluded_item_follows_too(client, db_session, count_ctx, as_admin, stock):  # noqa: F811
    """Case 4."""
    execution, rows = await start_count(client, as_admin, [stock["Tomate"], stock["Arroz"]])
    response = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{rows[0]['id']}/exclude",
        json={"version": rows[0]["version"], "reason": "Fora do estoque hoje"}, headers=as_admin,
    )  # fmt: skip
    assert response.status_code == 200, response.text
    assert await _codes(db_session, count_ctx, stock["Tomate"]) == []
    replaced = await replace(db_session, count_ctx, stock["Tomate"], "un", 10000, 50, handlers=HANDLERS)
    stored = await _stored(db_session, rows[0])
    assert (stored.item_id, stored.unit, stored.status) == (replaced.new.id, "un", "excluded")


async def test_a_measured_item_holds_the_change(client, db_session, count_ctx, as_admin, stock):  # noqa: F811
    """Case 5: counted, asked again (the review still shows the first number), and no longer when cancelled."""
    execution, rows = await start_count(client, as_admin, [stock["Tomate"], stock["Arroz"]])
    for row in rows:
        await measured(client, as_admin, execution, row, unit("9", "kg"))
    code = execution["code"]
    [block] = (await _plan(db_session, count_ctx, stock["Tomate"])).blocks
    assert (block.code, block.message) == (
        "ITEM_IN_OPEN_COUNT",
        f"Este insumo já foi medido na contagem {code}. Valide ou cancele a contagem antes de trocar a unidade.",
    )
    await submit(client, as_admin, execution)
    row = (await _items(client, as_admin, execution))["Tomate"]
    response = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{row['id']}/recount",
        json={"version": row["version"], "reason": "Número estranho demais"}, headers=as_admin,
    )  # fmt: skip
    assert response.status_code in (200, 201), response.text
    assert (await _stored(db_session, row)).status == "pending"
    assert await _codes(db_session, count_ctx, stock["Tomate"]) == ["ITEM_IN_OPEN_COUNT"]
    cancelled = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/cancel", json={"reason": "Motivo qualquer"}, headers=as_admin)
    assert cancelled.status_code == 200, cancelled.text
    assert await _codes(db_session, count_ctx, stock["Tomate"]) == []


async def test_an_item_the_last_closing_misses_holds_the_change(client, db_session, count_ctx, as_admin, stock):  # noqa: F811
    """Case 6."""
    closing, _ = await closed(client, as_admin, exclude=("Tomate",))
    [block] = (await _plan(db_session, count_ctx, stock["Tomate"])).blocks
    assert (block.code, block.message) == (
        "ITEM_MISSING_IN_CLOSING",
        f"Este insumo ficou sem medição no fechamento {closing['code']}. Faça a contagem atrasada antes de trocar a unidade.",
    )
    assert await _codes(db_session, count_ctx, stock["Arroz"]) == []
    # Another closing started: the first one no longer accepts a late count
    await start_closing(client, as_admin)
    assert (await late_counts(client, as_admin, closing)).status_code == 409
    assert await _codes(db_session, count_ctx, stock["Tomate"]) == []


async def test_a_count_made_before_is_not_undone(client, db_session, count_ctx, admin_password, tomato):  # noqa: F811
    """Case 7."""
    headers = admin_password["headers"]
    execution, _ = await counted(client, headers, tomato, "9")
    replaced = await replace(db_session, count_ctx, tomato, "un", 9000, 45, handlers=HANDLERS)
    await db_session.commit()
    lines = select(func.count()).select_from(StockMovement)
    before = await db_session.scalar(lines)
    correction = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/corrections", json={"start": True}, headers=headers)
    for refused in (await reverse(client, headers, execution), correction):
        assert (refused.status_code, error(refused)["code"]) == (409, "COUNT_ITEM_REPLACED"), refused.text
        assert error(refused)["message"] == (
            "Esta contagem não pode mais ser estornada: Tomate teve a unidade trocada depois dela."
            " Corrija com um ajuste no insumo novo."
        )
    assert await db_session.scalar(lines) == before
    detail = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=headers)
    assert detail.json()["data"]["reversed_at"] is None
    assert replaced.new.balance == 45


async def test_undoing_the_first_count_of_the_new_item(client, db_session, count_ctx, admin_password, tomato):  # noqa: F811
    """Case 8: back to the balance of the change and to the date of the last count of the old item."""
    headers = admin_password["headers"]
    await counted(client, headers, tomato, "9")
    before = await counted_at(db_session, tomato)
    replaced = await replace(db_session, count_ctx, tomato, "un", 9000, 45, handlers=HANDLERS)
    execution, [row] = await start_count(client, headers, [replaced.new])
    await measured(client, headers, execution, row, unit("40", "un"))
    await submit(client, headers, execution)
    assert (await validate(client, headers, execution)).status_code == 200
    assert await balance_of(db_session, replaced.new) == 40
    assert await counted_at(db_session, replaced.new) > before
    response = await reverse(client, headers, execution)
    assert response.status_code == 200, response.text
    assert await balance_of(db_session, replaced.new) == 45
    assert await counted_at(db_session, replaced.new) == before


async def test_another_company_is_left_alone(
    db_session, count_ctx, make_group, make_execution, make_item, make_category, company_b, admin_b, tomato  # noqa: F811
):
    """Case 9."""
    foreign = await make_item(company_b, await make_category(company_b, name="Secos B"), name="Tomate")
    group = await make_group("Secos", items=[foreign], company=company_b, created_by=admin_b[0].id)
    assert (await _plan(db_session, count_ctx, tomato)).moved == {"count_groups": 0, "open_counts": 0}
    await replace(db_session, count_ctx, tomato, "un", 10000, 50, handlers=HANDLERS)
    assert await _links(db_session, group) == [foreign.id]


async def test_the_fingerprint_follows_the_groups_and_the_counts(client, db_session, count_ctx, as_admin, make_group, stock):  # noqa: F811
    async def fingerprint() -> str:
        return (await _plan(db_session, count_ctx, stock["Tomate"])).fingerprint

    empty = await fingerprint()
    await make_group("Outros", items=[stock["Arroz"]])
    assert await fingerprint() == empty
    await make_group("Secos", items=[stock["Tomate"]])
    grouped = await fingerprint()
    await start_count(client, as_admin, [stock["Tomate"]])
    assert len({empty, grouped, await fingerprint()}) == 3


async def test_the_lock_of_the_references_comes_first(
    client, db_session, admin_password, make_routine, stock, sauce, portioned  # noqa: F811
):
    """Case 10: every write of §6.3."""
    headers = admin_password["headers"]

    async def first(call):
        with recorded_statements() as statements:
            response = await call
        assert response.status_code in (200, 201, 204), response.text
        assert_references_first(statements)
        return response.json()["data"] if response.content else None

    def post(path: str, **body):
        return client.post(f"{EXECUTIONS_URL}/{path}", json=body, headers=headers)

    rice, tomato_id = stock["Arroz"], str(stock["Tomate"].id)
    group = await first(client.post(f"{STOCK_COUNT_URL}/groups", json={"name": "Secos", "item_ids": [tomato_id]}, headers=headers))
    await first(client.patch(f"{STOCK_COUNT_URL}/groups/{group['id']}", json={"item_ids": [str(rice.id)]}, headers=headers))
    routine = await make_routine("Todos", all_items=True)
    occurrence = await first(
        client.post(f"{STOCK_COUNT_URL}/routines/{routine.id}/occurrences", json={"scheduled_for": today().isoformat()}, headers=headers)
    )
    await first(post(f"{occurrence['id']}/cancel", reason="Motivo qualquer"))
    draft = await first(client.post(EXECUTIONS_URL, json={"scope": "items", "item_ids": [tomato_id, str(rice.id)]}, headers=headers))
    await first(post(f"{draft['id']}/start"))
    rows = await _items(client, headers, draft)
    path = f"{draft['id']}/items/{rows['Tomate']['id']}"
    await first(
        client.patch(f"{EXECUTIONS_URL}/{path}", json={"version": rows["Tomate"]["version"], "measurements": [unit("9", "kg")]}, headers=headers)
    )
    await first(post(f"{draft['id']}/items/{rows['Arroz']['id']}/exclude", version=rows["Arroz"]["version"], reason="Fora do estoque hoje"))
    await submit(client, headers, draft)
    row = (await _items(client, headers, draft))["Tomate"]
    await first(post(f"{path}/recount", version=row["version"], reason="Número estranho demais"))
    row = (await _items(client, headers, draft))["Tomate"]
    await measured(client, headers, draft, row, unit("9", "kg"))
    await submit(client, headers, draft)
    row = (await _items(client, headers, draft))["Tomate"]
    batch = {"items": [{"item_id": row["id"], "version": row["version"]}], "reason": "Número estranho demais"}
    await first(post(f"{draft['id']}/recount", **batch))
    row = (await _items(client, headers, draft))["Tomate"]
    await measured(client, headers, draft, row, unit("9", "kg"))
    await submit(client, headers, draft)
    await first(post(f"{draft['id']}/validate", purchases_attested=True))
    correction = await first(post(f"{draft['id']}/corrections", start=False))
    await first(post(f"{correction['id']}/cancel", reason="Motivo qualquer"))
    await first(post(f"{draft['id']}/reversal", password=ADMIN_PASSWORD, reason=REASON))
    labels, [row] = await start_count(client, headers, [sauce])
    await first(read(client, headers, labels, row, portioned, 1))
    portion = await portion_id(db_session, portioned, 1)
    await first(client.delete(f"{EXECUTIONS_URL}/{labels['id']}/items/{row['id']}/labels/{portion}", headers=headers))
    await first(post(f"{labels['id']}/cancel", reason="Motivo qualquer"))
    closing, _ = await closed(client, headers, exclude=("Queijo", "Molho"))
    await first(late_counts(client, headers, closing))
