"""Closing cycles and late counts (Stock-Count 29 §10, cases 01 to 20 and 23 to 25)."""

import asyncio
import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from src.main import app
from src.modules.stock_count.database.model import StockCountClosingItem
from tests.modules.inventory.conftest import ADMIN_PASSWORD, admin_password  # noqa: F401
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, committed_item, error, start_count, today, unit
from tests.modules.stock_count.test_count_markers_api import submit
from tests.modules.stock_count.test_occurrences_api import start as start_occurrence
from tests.modules.stock_count.write_off_helpers import EXECUTIONS_URL, count_lines, measured, pendings, validate

pytestmark = pytest.mark.anyio

REASON = "Contagem lançada errada"


@pytest.fixture
async def stock(make_item, with_cost):
    """Three items of 10 kg at R$ 20.00/kg, and a cheese of 58 kg (the planning example, §12.2)."""
    items = {}
    for name, kilos in (("Arroz", 10), ("Feijão", 10), ("Tomate", 10), ("Queijo", 58)):
        items[name] = await make_item(name=name)
        await with_cost(items[name], kilos * 1000, "0.02")
    return items


async def get(client, headers, execution) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def start_closing(client, headers) -> tuple[dict, list[dict]]:
    response = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "start": True}, headers=headers)
    assert response.status_code == 201, response.text
    execution = response.json()["data"]
    listed = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", params={"page_size": 100}, headers=headers)
    return execution, listed.json()["data"]


async def measure_all(client, headers, execution, rows, *, exclude=(), short=None) -> None:
    """Every row at 10 kg (Queijo at 58), the excluded ones left out; `short` {name: kilos} overrides."""
    for row in rows:
        name = row["item"]["name"]
        if name in exclude:
            response = await client.post(
                f"{EXECUTIONS_URL}/{execution['id']}/items/{row['id']}/exclude",
                json={"version": row["version"], "reason": "Fora do estoque hoje"},
                headers=headers,
            )
            assert response.status_code == 200, response.text
            continue
        kilos = (short or {}).get(name, "58" if name == "Queijo" else "10")
        await measured(client, headers, execution, row, unit(kilos, "kg"))


async def closed(client, headers, *, exclude=(), short=None) -> tuple[dict, list[dict]]:
    """A closing validated, the `exclude` items left unmeasured."""
    execution, rows = await start_closing(client, headers)
    await measure_all(client, headers, execution, rows, exclude=exclude, short=short)
    await submit(client, headers, execution)
    response = await validate(client, headers, execution)
    assert response.status_code == 200, response.text
    return response.json()["data"], rows


def late_counts(client, headers, closing, **body):
    return client.post(f"{EXECUTIONS_URL}/{closing['id']}/late-counts", json={"name": "Contagem tardia", **body}, headers=headers)


async def late_validated(client, headers, closing, kilos: str, name: str = "Queijo") -> dict:
    response = await late_counts(client, headers, closing, start=True)
    assert response.status_code == 201, response.text
    late = response.json()["data"]
    listed = await client.get(f"{EXECUTIONS_URL}/{late['id']}/items", params={"page_size": 100}, headers=headers)
    [row] = [row for row in listed.json()["data"] if row["item"]["name"] == name]
    await measured(client, headers, late, row, unit(kilos, "kg"))
    await submit(client, headers, late)
    assert (await validate(client, headers, late)).status_code == 200
    return late


async def closing_rows(db_session, closing) -> dict[str, uuid.UUID | None]:
    stmt = select(StockCountClosingItem).where(StockCountClosingItem.closing_execution_id == uuid.UUID(closing["id"]))
    rows = await db_session.scalars(stmt.execution_options(populate_existing=True))
    return {str(row.item_id): row.measured_by_execution_id for row in rows}


# --- kind (D1) --------------------------------------------------------------------------------


async def test_a_count_of_every_item_is_a_closing(client, as_admin, stock):
    """Case 01."""
    execution, _ = await start_closing(client, as_admin)

    assert (execution["kind"], execution["closing"], execution["closing_missing_items"]) == ("closing", None, None)


async def test_a_partial_or_corrective_count_is_regular(client, as_admin, make_group, make_item, stock, category_a):
    """Case 02."""
    group = await make_group(items=[stock["Arroz"]])
    by_group = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "groups", "group_ids": [str(group.id)], "start": True}, headers=as_admin)
    by_category = await client.post(
        EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "categories", "category_ids": [str(category_a.id)]}, headers=as_admin
    )  # a draft: the kind is set on start, so it is not a closing yet
    by_items, _ = await start_count(client, as_admin, [stock["Feijão"]])
    assert all(answer.status_code == 201 for answer in (by_group, by_category))
    await client.post(f"{EXECUTIONS_URL}/{by_group.json()['data']['id']}/cancel", json={"reason": "Motivo qualquer"}, headers=as_admin)
    await client.post(f"{EXECUTIONS_URL}/{by_items['id']}/cancel", json={"reason": "Motivo qualquer"}, headers=as_admin)
    # Correct part of a completed closing: the correction is regular
    closing, rows = await closed(client, as_admin)
    correction = await client.post(
        f"{EXECUTIONS_URL}/{closing['id']}/corrections", json={"name": "Corretiva", "item_ids": [rows[0]["id"]], "start": True}, headers=as_admin
    )

    assert by_group.json()["data"]["kind"] == "regular"
    assert by_items["kind"] == "regular"
    assert correction.status_code == 201 and correction.json()["data"]["kind"] == "regular"


async def test_routine_occurrences(client, as_admin, make_routine, make_group, stock):
    """Case 03."""
    every = await make_routine("Todos os insumos", all_items=True)
    some = await make_routine("Só arroz", groups=[await make_group(items=[stock["Arroz"]])])

    closing = await start_occurrence(client, as_admin, every)
    regular = await start_occurrence(client, as_admin, some)

    assert (closing.status_code, closing.json()["data"]["kind"]) == (201, "closing")
    assert (regular.status_code, regular.json()["data"]["kind"]) == (201, "regular")


# --- one closing at a time (D4) ---------------------------------------------------------------


async def test_a_second_closing_while_one_is_open(client, as_admin, stock):
    """Case 04."""
    first, _ = await start_closing(client, as_admin)

    second = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "start": True}, headers=as_admin)

    assert (second.status_code, error(second)["code"]) == (409, "CLOSING_ALREADY_OPEN")
    assert first["code"] in error(second)["message"]
    draft = await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all"}, headers=as_admin)
    assert draft.status_code == 201  # a draft is not a closing yet
    started = await client.post(f"{EXECUTIONS_URL}/{draft.json()['data']['id']}/start", headers=as_admin)
    assert (started.status_code, error(started)["code"]) == (409, "CLOSING_ALREADY_OPEN")


async def test_two_closings_started_at_the_same_time(committed_stock_count_company):
    """Case 05: the unique index decides."""
    company = committed_stock_count_company
    await committed_item(company, "Arroz")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        answers = await asyncio.wait_for(
            asyncio.gather(*(client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all", "start": True}, headers=company["admin"]) for _ in range(2))),
            timeout=30,
        )

    assert sorted(answer.status_code for answer in answers) == [201, 409]
    refused = next(answer for answer in answers if answer.status_code == 409)
    assert error(refused)["code"] == "CLOSING_ALREADY_OPEN"


# --- what a closing requires and who measured it (D2) -----------------------------------------


async def test_the_validation_records_the_required_items(client, as_admin, db_session, stock):
    """Case 06."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",))

    rows = await closing_rows(db_session, closing)

    assert len(rows) == 4 and list(rows.values()).count(None) == 1
    assert {value for value in rows.values() if value} == {uuid.UUID(closing["id"])}
    assert closing["closing_missing_items"] == 1
    assert (await get(client, as_admin, closing))["closing_missing_items"] == 1


async def test_the_unmeasured_item_is_a_pendency_that_never_blocks(client, as_admin, stock):
    """Case 07."""
    execution, rows = await start_closing(client, as_admin)
    await measure_all(client, as_admin, execution, rows, exclude=("Queijo",))
    await submit(client, as_admin, execution)

    data = await pendings(client, as_admin, execution)

    assert [ref["name"] for ref in data["missing_at_closing"]] == ["Queijo"]
    assert (data["required"], data["closing"]) == ([], None)
    assert (await validate(client, as_admin, execution)).status_code == 200


# --- the late count (§6.5) --------------------------------------------------------------------


async def test_a_late_count_of_what_the_closing_missed(client, as_admin, stock):
    """Case 08."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo", "Tomate"))

    response = await late_counts(client, as_admin, closing)

    data = response.json()["data"]
    assert response.status_code == 201
    assert (data["kind"], data["scope"], data["closing"]["id"], data["closing"]["code"]) == ("late", "items", closing["id"], closing["code"])
    assert (data["progress"]["total"], data["status"]) == (2, "draft")
    listed = await client.get(f"{EXECUTIONS_URL}/{data['id']}/items", params={"page_size": 100}, headers=as_admin)
    assert sorted(row["item"]["name"] for row in listed.json()["data"]) == ["Queijo", "Tomate"]
    assert (await get(client, as_admin, closing))["closing_missing_items"] == 2


async def test_a_late_count_of_an_item_the_closing_measured(client, as_admin, stock):
    """Case 09."""
    closing, rows = await closed(client, as_admin, exclude=("Queijo",))
    measured_row = next(row for row in rows if row["item"]["name"] == "Arroz")

    response = await late_counts(client, as_admin, closing, item_ids=[measured_row["id"]])

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "SELECTION_INVALID", "item_ids")


async def test_a_late_count_needs_a_completed_closing(client, as_admin, stock):
    """Case 10."""
    execution, rows = await start_closing(client, as_admin)
    await measure_all(client, as_admin, execution, rows, exclude=("Queijo",))
    await submit(client, as_admin, execution)
    awaiting = await late_counts(client, as_admin, execution)
    await validate(client, as_admin, execution)
    partial, [row] = await start_count(client, as_admin, [stock["Arroz"]])
    await measured(client, as_admin, partial, row, unit("10", "kg"))
    await submit(client, as_admin, partial)
    await validate(client, as_admin, partial)

    of_regular = await late_counts(client, as_admin, partial)

    assert [(a.status_code, error(a)["code"]) for a in (awaiting, of_regular)] == [(409, "LATE_COUNT_NOT_ALLOWED")] * 2


async def test_a_late_count_after_another_closing_started(client, as_admin, stock):
    """Case 11."""
    first, _ = await closed(client, as_admin, exclude=("Queijo",))
    await start_closing(client, as_admin)

    response = await late_counts(client, as_admin, first)

    assert (response.status_code, error(response)["code"]) == (409, "LATE_COUNT_NOT_ALLOWED")


async def test_one_late_count_open_per_closing(client, as_admin, stock):
    """Case 12."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",))
    first = await late_counts(client, as_admin, closing)

    second = await late_counts(client, as_admin, closing)

    assert (second.status_code, error(second)["code"]) == (409, "LATE_COUNT_ALREADY_OPEN")
    assert first.json()["data"]["code"] in error(second)["message"]


# --- dates (D7, decision 145) -----------------------------------------------------------------


async def test_a_partial_count_is_dated_at_its_own_cut(client, as_admin, db_session, stock):
    """Case 13."""
    execution, [row] = await start_count(client, as_admin, [stock["Arroz"]])
    await measured(client, as_admin, execution, row, unit("7", "kg"))
    await submit(client, as_admin, execution)

    data = (await validate(client, as_admin, execution)).json()["data"]

    [line] = await count_lines(db_session, stock["Arroz"])
    assert (data["kind"], line.effective_at.isoformat()) == ("regular", data["cut_at"].replace("Z", "+00:00"))


async def test_the_planning_example_of_the_late_cheese(client, as_admin, db_session, stock):
    """Case 14: the cheese missed by the closing of day 8, counted on day 9 at 50 kg."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",))

    late = await late_validated(client, as_admin, closing, "50")

    [line] = await count_lines(db_session, stock["Queijo"])
    assert (line.quantity, line.total_value) == (Decimal(-8000), Decimal("-160.00"))
    assert line.effective_at.isoformat() == closing["cut_at"].replace("Z", "+00:00")
    assert (await get(client, as_admin, closing))["closing_missing_items"] == 0
    assert (await get(client, as_admin, late))["status"] == "completed"


async def test_an_item_counted_after_the_closing(client, as_admin, stock):
    """Case 15: on creation and on validation."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo", "Tomate"))
    open_late = (await late_counts(client, as_admin, closing, item_ids=None, start=True)).json()["data"]
    listed = await client.get(f"{EXECUTIONS_URL}/{open_late['id']}/items", params={"page_size": 100}, headers=as_admin)
    for row in listed.json()["data"]:
        await measured(client, as_admin, open_late, row, unit("10" if row["item"]["name"] == "Tomate" else "58", "kg"))
    await submit(client, as_admin, open_late)
    partial, [row] = await start_count(client, as_admin, [stock["Tomate"]])
    await measured(client, as_admin, partial, row, unit("10", "kg"))
    await submit(client, as_admin, partial)
    assert (await validate(client, as_admin, partial)).status_code == 200

    on_validation = await validate(client, as_admin, open_late)
    await client.post(f"{EXECUTIONS_URL}/{open_late['id']}/cancel", json={"reason": "Motivo qualquer"}, headers=as_admin)
    on_creation = await late_counts(client, as_admin, closing)

    assert [(a.status_code, error(a)["code"]) for a in (on_validation, on_creation)] == [(409, "LATE_ITEM_COUNTED_AFTER")] * 2
    assert [d["message"] for d in error(on_creation)["details"]] == ["Tomate"]


async def test_a_closing_started_before_the_late_count_is_validated(client, as_admin, db_session, stock):
    """Case 16."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",))
    late = (await late_counts(client, as_admin, closing, start=True)).json()["data"]
    [row] = (await client.get(f"{EXECUTIONS_URL}/{late['id']}/items", headers=as_admin)).json()["data"]
    await measured(client, as_admin, late, row, unit("50", "kg"))
    await submit(client, as_admin, late)
    await start_closing(client, as_admin)

    response = await validate(client, as_admin, late)

    assert (response.status_code, error(response)["code"]) == (409, "LATE_COUNT_NOT_ALLOWED")
    assert await count_lines(db_session, stock["Queijo"]) == []
    assert (await get(client, as_admin, late))["status"] == "awaiting_validation"


# --- reversal (§6.7, D5) ----------------------------------------------------------------------


def reverse(client, headers, execution):
    return client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/reversal", json={"password": ADMIN_PASSWORD, "reason": REASON}, headers=headers
    )


async def test_reversing_a_closing(client, as_admin, admin_password, db_session, stock):  # noqa: F811
    """Case 17."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",), short={"Arroz": "7"})

    response = await reverse(client, admin_password["headers"], closing)

    assert response.status_code == 200, response.text
    assert set((await closing_rows(db_session, closing)).values()) == {None}
    detail = await get(client, as_admin, closing)
    assert (detail["kind"], detail["closing_missing_items"], detail["reversed_at"] is not None) == ("closing", 4, True)


async def test_reversing_a_late_count(client, as_admin, admin_password, db_session, stock):  # noqa: F811
    """Case 18."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",))
    late = await late_validated(client, as_admin, closing, "50")

    response = await reverse(client, admin_password["headers"], late)

    assert response.status_code == 200, response.text
    assert (await get(client, as_admin, closing))["closing_missing_items"] == 1
    rows = await closing_rows(db_session, closing)
    assert rows[str(stock["Queijo"].id)] is None and rows[str(stock["Arroz"].id)] == uuid.UUID(closing["id"])


async def test_reversing_a_closing_with_a_validated_late_count(client, as_admin, admin_password, db_session, stock):  # noqa: F811
    """Case 19."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",), short={"Arroz": "7"})
    late = await late_validated(client, as_admin, closing, "50")

    response = await reverse(client, admin_password["headers"], closing)

    assert response.status_code == 200, response.text
    rows = await closing_rows(db_session, closing)
    assert rows.pop(str(stock["Queijo"].id)) == uuid.UUID(late["id"])
    assert set(rows.values()) == {None}
    assert (await get(client, as_admin, closing))["closing_missing_items"] == 3
    assert len(await count_lines(db_session, stock["Queijo"])) == 1


# --- roles and tenants ------------------------------------------------------------------------


async def test_roles_and_tenants(client, as_admin, as_stockist, as_admin_b, stock):
    """Case 20."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",))

    answers = [await late_counts(client, headers, closing) for headers in (as_stockist, as_admin_b)]

    assert [answer.status_code for answer in answers] == [403, 404]
    assert error(answers[1])["code"] == "EXECUTION_NOT_FOUND"
    assert (await get(client, as_admin, closing))["closing_missing_items"] == 1


async def test_the_list_filters_by_kind(client, as_admin, stock):
    """The `kind` filter of §4."""
    closing, _ = await closed(client, as_admin, exclude=("Queijo",))
    late = (await late_counts(client, as_admin, closing)).json()["data"]

    def ids(response):
        return {row["id"] for row in response.json()["data"]}

    assert ids(await client.get(EXECUTIONS_URL, params={"kind": "late"}, headers=as_admin)) == {late["id"]}
    assert ids(await client.get(EXECUTIONS_URL, params={"kind": "closing"}, headers=as_admin)) == {closing["id"]}


# --- covering every countable item (Q1A) ------------------------------------------------------


async def test_groups_that_together_cover_every_item_make_a_closing(client, as_admin, make_group, make_item, stock):
    """Case 23, on any day. Divergence: a group never brings an inactive item (decision 16), so the
    countable set here has no inactive item with a balance; see the revision note of the spec."""
    first = await make_group("Secos", items=[stock["Arroz"], stock["Feijão"]])
    second = await make_group("Frescos", items=[stock["Tomate"], stock["Queijo"]])
    body = {"scope": "groups", "group_ids": [str(first.id), str(second.id)]}

    preview = await client.post(f"{EXECUTIONS_URL}/preview", json=body, headers=as_admin)
    started = await client.post(EXECUTIONS_URL, json=body | {"name": "Contagem de teste", "start": True}, headers=as_admin)

    assert preview.json()["data"]["closing"] is True
    assert started.json()["data"]["kind"] == "closing"


async def test_groups_that_leave_out_an_inactive_item_with_balance(client, as_admin, make_group, make_item, with_cost, stock):
    """Case 24: the same groups, with an inactive item that still has a balance."""
    inactive = await make_item(name="Descontinuado", is_active=False)
    await with_cost(inactive, 3000, "0.02")
    first = await make_group("Secos", items=[stock["Arroz"], stock["Feijão"]])
    second = await make_group("Frescos", items=[stock["Tomate"], stock["Queijo"]])
    body = {"scope": "groups", "group_ids": [str(first.id), str(second.id)]}

    preview = await client.post(f"{EXECUTIONS_URL}/preview", json=body, headers=as_admin)
    started = await client.post(EXECUTIONS_URL, json=body | {"name": "Contagem de teste", "start": True}, headers=as_admin)
    everything = await client.post(f"{EXECUTIONS_URL}/preview", json={"scope": "all"}, headers=as_admin)

    assert preview.json()["data"]["closing"] is False
    assert started.json()["data"]["kind"] == "regular"
    assert everything.json()["data"]["closing"] is True
    # Decision 169 (rule 150): the closing requires the inactive item that still has a balance
    closing, rows = await start_closing(client, as_admin)
    assert closing["kind"] == "closing" and "Descontinuado" in {row["item"]["name"] for row in rows}


async def test_an_item_created_after_the_draft(client, as_admin, make_item, stock):
    """Case 25: the kind is set on start, against what is countable then."""
    draft = (await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "all"}, headers=as_admin)).json()["data"]
    await make_item(name="Recém-criado")

    started = await client.post(f"{EXECUTIONS_URL}/{draft['id']}/start", headers=as_admin)

    assert (draft["kind"], started.status_code, started.json()["data"]["kind"]) == ("regular", 200, "regular")
