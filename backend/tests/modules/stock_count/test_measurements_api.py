"""Measurements of the count items (Stock-Count 05 §10, cases 01 to 30)."""

import asyncio
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from src.modules.stock_count.database.model import StockCountExecution, StockCountMeasurement, StockCountRound
from tests.modules.stock_count.conftest import (
    STOCK_COUNT_URL,
    cancelled,
    committed_item,
    completed,
    error,
    package,
    start_count,
    unit,
)
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def item_url(execution: dict, item: dict) -> str:
    return f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}"


async def save(client, headers, execution, item, *measurements, version: int | None = None):
    return await client.patch(
        item_url(execution, item),
        json={"version": version or item["version"], "measurements": list(measurements)},
        headers=headers,
    )


def keys_of(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in keys_of(child)}
    if isinstance(value, list):
        return {key for child in value for key in keys_of(child)}
    return set()


@pytest.fixture
async def rice(make_item, with_cost):
    item = await make_item(name="Arroz")
    await with_cost(item, 12000, "0.010")
    return item


async def test_one_part_in_kg(client, as_admin, rice):
    """Case 01."""
    execution, [item] = await start_count(client, as_admin, [rice])

    response = await save(client, as_admin, execution, item, unit("2.5", "kg"))

    data = response.json()["data"]
    assert response.status_code == 200
    assert (data["status"], data["version"], data["total"]) == ("counted", 2, "2.500")
    [part] = data["measurements"]
    assert (part["quantity"], part["unit"], part["applied_factor"], part["package"]) == ("2.500", "kg", "1000.0000", None)


async def test_two_parts(client, as_admin, rice, make_package):
    """Case 02."""
    box = await make_package(rice, name="Caixa", factor="5000")
    execution, [item] = await start_count(client, as_admin, [rice])

    data = (await save(client, as_admin, execution, item, package("2", box.id), unit("500", "g"))).json()["data"]

    assert data["total"] == "10.500"
    assert [part["position"] for part in data["measurements"]] == [0, 1]


async def test_a_package_part(client, as_admin, rice, make_package):
    """Case 03."""
    can = await make_package(rice, name="Lata", factor="1200")
    execution, [item] = await start_count(client, as_admin, [rice])

    [part] = (await save(client, as_admin, execution, item, package("3", can.id))).json()["data"]["measurements"]

    assert part["package"] == {"id": str(can.id), "name": "Lata"}
    assert (part["applied_factor"], part["unit"]) == ("1200.0000", None)


async def test_explicit_zero(client, as_admin, rice):
    """Case 04."""
    execution, [item] = await start_count(client, as_admin, [rice])

    data = (await save(client, as_admin, execution, item, unit("0", "kg"))).json()["data"]

    assert (data["status"], data["total"]) == ("counted", "0.000")


async def test_unit_or_package(client, as_admin, rice, make_package):
    """Case 05."""
    box = await make_package(rice, name="Caixa", factor="5000")
    execution, [item] = await start_count(client, as_admin, [rice])

    both = await save(client, as_admin, execution, item, {"quantity": "1", "unit": "kg", "package_id": str(box.id)})
    neither = await save(client, as_admin, execution, item, {"quantity": "1"})

    for response in (both, neither):
        assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_incompatible_unit(client, as_admin, rice):
    """Case 06."""
    execution, [item] = await start_count(client, as_admin, [rice])

    response = await save(client, as_admin, execution, item, unit("1", "l"))

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        422, "MEASUREMENT_INVALID", "measurements.0.unit",
    )  # fmt: skip
    assert error(response)["message"] == "A unidade L não combina com o insumo (g)."


async def test_foreign_or_unknown_package(client, as_admin, rice, make_item, make_package):
    """Case 07."""
    other = await make_package(await make_item(name="Feijão"), name="Saco", factor="1000")
    execution, [item] = await start_count(client, as_admin, [rice])

    for package_id in (other.id, uuid.uuid4()):
        response = await save(client, as_admin, execution, item, unit("1", "kg"), package("1", package_id))
        assert (response.status_code, error(response)["code"], error(response)["field"]) == (
            422, "MEASUREMENT_INVALID", "measurements.1.package_id",
        )  # fmt: skip
        assert error(response)["message"] == "Fardo inválido."


async def test_inactive_package(client, as_admin, rice, make_package):
    """Case 08."""
    old = await make_package(rice, name="Antiga", factor="1000", is_active=False)
    execution, [item] = await start_count(client, as_admin, [rice])

    response = await save(client, as_admin, execution, item, package("1", old.id))

    assert (response.status_code, error(response)["message"]) == (422, "Fardo inativo.")


async def test_half_a_gram(client, as_admin, rice):
    """Case 09: 0.0005 kg has four places (VALIDATION_ERROR by the schema of §5); 0.5 g is the
    quantity the stock cannot represent."""
    execution, [item] = await start_count(client, as_admin, [rice])

    response = await save(client, as_admin, execution, item, unit("0.0005", "kg"))

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
    almost = await save(client, as_admin, execution, item, unit("0.5", "g"))
    assert (almost.status_code, error(almost)["code"]) == (422, "MEASUREMENT_INVALID")
    assert error(almost)["message"] == "Use gramas ou mililitros inteiros."


async def test_units_with_three_places(client, as_admin, make_item):
    """Case 10."""
    cans = await make_item(name="Lata de tomate", base_unit="un", unit="un")
    execution, [item] = await start_count(client, as_admin, [cans])

    ok = await save(client, as_admin, execution, item, unit("1.25", "un"))
    too_many = await save(client, as_admin, execution, item, unit("1.2345", "un"), version=2)

    assert (ok.status_code, ok.json()["data"]["total"]) == (200, "1.250")
    assert (too_many.status_code, error(too_many)["code"]) == (422, "VALIDATION_ERROR")


async def test_negative_and_json_numbers(client, as_admin, rice):
    """Case 11."""
    execution, [item] = await start_count(client, as_admin, [rice])

    negative = await save(client, as_admin, execution, item, unit("-1", "kg"))
    number = await save(client, as_admin, execution, item, {"quantity": 1, "unit": "kg"})

    for response in (negative, number):
        assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_list_size(client, as_admin, rice):
    """Case 12."""
    execution, [item] = await start_count(client, as_admin, [rice])

    empty = await save(client, as_admin, execution, item)
    many = await save(client, as_admin, execution, item, *[unit("1", "kg")] * 21)

    # An empty list is for a semi-prepared item only (Stock-Count 15 §6.3)
    assert [(r.status_code, error(r)["code"]) for r in (empty, many)] == [(422, "MEASUREMENT_INVALID"), (422, "VALIDATION_ERROR")]


async def test_stale_version(client, as_admin, rice, db_session):
    """Case 13."""
    execution, [item] = await start_count(client, as_admin, [rice])
    await save(client, as_admin, execution, item, unit("1", "kg"))

    response = await save(client, as_admin, execution, item, unit("9", "kg"), version=1)

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_VERSION_CONFLICT")
    assert error(response)["message"] == "Este item foi alterado por outra pessoa. Recarregue para ver o valor atual."
    current = (await client.get(item_url(execution, item), headers=as_admin)).json()["data"]
    assert (current["total"], current["version"]) == ("1.000", 2)


async def test_two_simultaneous_writes(committed_stock_count_company):
    """Case 14."""
    from httpx import ASGITransport, AsyncClient

    from src.main import app

    company = committed_stock_count_company
    rice = await committed_item(company, "Arroz")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        execution, [item] = await start_count(client, company["admin"], [rice])
        answers = await asyncio.gather(
            save(client, company["admin"], execution, item, unit("1", "kg")),
            save(client, company["admin"], execution, item, unit("2", "kg")),
        )
        current = (await client.get(item_url(execution, item), headers=company["admin"])).json()["data"]

    assert sorted(answer.status_code for answer in answers) == [200, 409]
    winner = next(answer for answer in answers if answer.status_code == 200).json()["data"]
    assert (current["total"], current["version"]) == (winner["total"], 2)


async def test_two_tabs_of_the_same_user(client, as_admin, rice):
    """Case 15."""
    execution, [item] = await start_count(client, as_admin, [rice])

    first = await save(client, as_admin, execution, item, unit("3", "kg"))
    second = await save(client, as_admin, execution, item, unit("4", "kg"))
    reread = (await client.get(item_url(execution, item), headers=as_admin)).json()["data"]

    assert (first.status_code, second.status_code) == (200, 409)
    assert reread["total"] == "3.000"


async def test_the_admin_who_is_not_responsible(client, as_admin, stockist_a, rice):
    """Case 16."""
    execution, [item] = await start_count(client, as_admin, [rice], responsible_id=str(stockist_a[0].id))

    response = await save(client, as_admin, execution, item, unit("1", "kg"))

    assert (response.status_code, error(response)["code"]) == (403, "CARD_NOT_YOURS")  # the card is the stockist's


async def test_the_admin_measures_after_assuming(client, as_admin, as_stockist, admin_a, stockist_a, rice, db_session):
    """Case 17."""
    execution, [item] = await start_count(client, as_admin, [rice], responsible_id=str(stockist_a[0].id))
    by_stockist = (await save(client, as_stockist, execution, item, unit("1", "kg"))).json()["data"]
    [card] = execution["groups"]
    assumed = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/cards/{card['id']}/assign", json={"responsible_id": str(admin_a[0].id)}, headers=as_admin
    )
    assert assumed.status_code == 200, assumed.text

    response = await save(client, as_admin, execution, item, unit("2", "kg"), version=by_stockist["version"])

    assert response.status_code == 200
    assert [part["created_by_name"] for part in response.json()["data"]["measurements"]] == ["Admin A"]
    assert by_stockist["measurements"][0]["created_by_name"] == "Estoquista A"


async def test_another_stockist(client, as_admin, rice, db_session, company_a):
    """Case 18."""
    other, _ = await create_member(db_session, company_a, name="Outro", role="stockist")
    execution, [item] = await start_count(client, as_admin, [rice])

    response = await save(client, bearer(other, company_a, "stockist"), execution, item, unit("1", "kg"))

    assert (response.status_code, error(response)["code"]) == (403, "CARD_NOT_YOURS")


async def test_closed_or_not_started_executions(make_item, client, as_admin, admin_a, rice, db_session):
    """Case 19."""
    await make_item(name="Outro insumo")  # a count of the only item would be a closing (one open at a time)
    draft = (await client.post(EXECUTIONS_URL, json={"name": "Contagem de teste", "scope": "items", "item_ids": [str(rice.id)]}, headers=as_admin)).json()["data"]
    [draft_item] = (await client.get(f"{EXECUTIONS_URL}/{draft['id']}/items", headers=as_admin)).json()["data"]
    assert (await save(client, as_admin, draft, draft_item, unit("1", "kg"))).status_code == 409

    for columns in (
        {"status": "awaiting_validation", "submitted_at": datetime.now(UTC)},
        completed(admin_a),
        cancelled(admin_a),
    ):
        execution, [item] = await start_count(client, as_admin, [rice])
        stored = await db_session.get(StockCountExecution, uuid.UUID(execution["id"]))
        for column, value in columns.items():
            setattr(stored, column, value)
        await db_session.flush()
        response = await save(client, as_admin, execution, item, unit("1", "kg"))
        assert (response.status_code, error(response)["code"]) == (409, "EXECUTION_STATUS_INVALID")


async def test_an_excluded_item(client, as_admin, rice):
    """Case 20."""
    execution, [item] = await start_count(client, as_admin, [rice])
    excluded = await client.post(
        f"{item_url(execution, item)}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin
    )

    response = await save(client, as_admin, execution, item, unit("1", "kg"), version=excluded.json()["data"]["version"])

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_EXCLUDED")


async def test_a_submitted_round_is_not_editable(client, as_admin, rice, db_session):
    """Case 21."""
    execution, [item] = await start_count(client, as_admin, [rice])
    round_ = await db_session.scalar(select(StockCountRound).where(StockCountRound.count_item_id == uuid.UUID(item["id"])))
    round_.status, round_.submitted_at = "submitted", datetime.now(UTC)
    await db_session.flush()

    response = await save(client, as_admin, execution, item, unit("1", "kg"))

    assert (response.status_code, error(response)["code"]) == (409, "ITEM_NOT_EDITABLE")


async def test_parts_are_replaced(client, as_admin, rice, db_session):
    """Case 22."""
    execution, [item] = await start_count(client, as_admin, [rice])
    await save(client, as_admin, execution, item, unit("1", "kg"), unit("2", "kg"))

    data = (await save(client, as_admin, execution, item, unit("5", "kg"), version=2)).json()["data"]

    assert [part["quantity"] for part in data["measurements"]] == ["5.000"]
    rounds = await db_session.scalar(select(func.count()).select_from(StockCountRound).where(StockCountRound.count_item_id == uuid.UUID(item["id"])))
    parts = await db_session.scalar(select(func.count()).select_from(StockCountMeasurement))
    assert (rounds, parts) == (1, 1)


async def test_another_execution_s_or_company_s_item(client, as_admin, as_admin_b, rice, make_item):
    """Case 23."""
    first, [first_item] = await start_count(client, as_admin, [rice])
    second, [second_item] = await start_count(client, as_admin, [await make_item(name="Feijão")])

    wrong_execution = await client.get(item_url(first, second_item), headers=as_admin)
    other_company = await client.get(item_url(first, first_item), headers=as_admin_b)

    assert (wrong_execution.status_code, error(wrong_execution)["code"]) == (404, "ITEM_NOT_FOUND")
    assert other_company.status_code == 404


async def test_the_blind_count_has_no_expected(client, as_admin, rice):
    """Case 24."""
    execution, items = await start_count(client, as_admin, [rice])

    listed = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", headers=as_admin)).json()
    one = (await client.get(item_url(execution, items[0]), headers=as_admin)).json()

    forbidden = {"expected", "balance", "reference_balance", "average_cost", "cost", "difference"}
    assert not keys_of(listed) & forbidden and not keys_of(one) & forbidden
    assert "12" not in str(one["data"].get("total"))


async def test_the_open_count_shows_the_expected(client, as_admin, rice):
    """Case 25."""
    execution, [item] = await start_count(client, as_admin, [rice], modality="open")

    assert item["expected"] == "12.000"


async def test_filters(client, as_admin, make_item, make_item_group, make_category, db_session):
    """Case 26: the card is the frozen item group."""
    sweets, dry_group = await make_item_group(name="Doces"), await make_item_group(name="Secos")
    category = await make_category(name="Geral")
    await make_item(name="Açúcar", sku="ACU-01", group=sweets, category=category)
    await make_item(name="Feijão", group=dry_group, category=category)
    data = (
        await client.post(
            EXECUTIONS_URL,
            json={"name": "Contagem de teste", "scope": "item_groups", "item_group_ids": [str(sweets.id), str(dry_group.id)], "start": True},
            headers=as_admin,
        )
    ).json()["data"]
    url = f"{EXECUTIONS_URL}/{data['id']}/items"
    frozen_sweet = next(card["id"] for card in data["groups"] if card["name"] == "Doces")
    items = (await client.get(url, headers=as_admin)).json()["data"]
    assert [row["item"]["name"] for row in items] == ["Açúcar", "Feijão"]
    await save(client, as_admin, data, items[0], unit("1", "kg"))
    round_ = await db_session.scalar(select(StockCountRound).where(StockCountRound.count_item_id == uuid.UUID(items[1]["id"])))
    round_.moved_during_count = True
    await db_session.flush()

    async def names(**params) -> list[str]:
        return [row["item"]["name"] for row in (await client.get(url, params=params, headers=as_admin)).json()["data"]]

    assert await names(group_id=frozen_sweet) == ["Açúcar"]
    assert await names(status="counted") == ["Açúcar"]
    assert await names(search="acucar") == ["Açúcar"]
    assert await names(search="ACU-01") == ["Açúcar"]
    assert await names(moved="true") == ["Feijão"]
    assert items[0]["groups"] == [{"id": frozen_sweet, "name": "Doces"}]


async def test_the_item_in_another_open_count(make_item, client, as_admin, rice):
    """Case 27."""
    await make_item(name="Outro insumo")  # a count of the only item would be a closing (one open at a time)
    other, _ = await start_count(client, as_admin, [rice])
    execution, [item] = await start_count(client, as_admin, [rice])

    assert item["other_executions"] == [{"id": other["id"], "code": other["code"], "status": "in_progress"}]


async def test_the_frozen_name(client, as_admin, rice, db_session):
    """Case 28."""
    execution, [item] = await start_count(client, as_admin, [rice])
    rice.name = "Arroz Agulhinha"
    await db_session.flush()

    current = (await client.get(item_url(execution, item), headers=as_admin)).json()["data"]

    assert current["item"]["name"] == "Arroz"


async def test_the_cook(client, as_admin, as_cook, rice):
    """Case 29."""
    execution, [item] = await start_count(client, as_admin, [rice])

    closed = [
        await client.post(f"{item_url(execution, item)}/exclude", json={"version": 1, "reason": "Motivo qualquer"}, headers=as_cook),
        await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_cook),
    ]
    # A count by items has no card, so the cook does not reach it (Stock-Count 50 D2)
    hidden = [
        await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", headers=as_cook),
        await client.get(item_url(execution, item), headers=as_cook),
        await save(client, as_cook, execution, item, unit("1", "kg")),
    ]

    assert {(answer.status_code, error(answer)["code"]) for answer in closed} == {(403, "FORBIDDEN_ROLE")}
    assert {(answer.status_code, error(answer)["code"]) for answer in hidden} == {(404, "EXECUTION_NOT_FOUND")}


async def test_isolation(client, as_admin, as_admin_b, rice):
    """Case 30."""
    execution, [item] = await start_count(client, as_admin, [rice])

    answers = [
        await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", headers=as_admin_b),
        await save(client, as_admin_b, execution, item, unit("1", "kg")),
        await client.post(f"{EXECUTIONS_URL}/{execution['id']}/submit", headers=as_admin_b),
    ]

    assert [answer.status_code for answer in answers] == [404, 404, 404]
