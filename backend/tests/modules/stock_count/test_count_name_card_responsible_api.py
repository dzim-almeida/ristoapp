"""The name of a count, the responsible of each card and the archive mark of a routine (Stock-Count 49 §10,
cases 01 to 14). "Card" is the group frozen in the execution (remodeling decision 189)."""

import uuid

import pytest
from sqlalchemy import select

from src.modules.stock_count.database.model import StockCountEvent, StockCountExecution
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count, submit_count, unit
from tests.modules.stock_count.test_cmv_complete_count_api import (
    complete_count,
    pantry,  # noqa: F401
)

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


@pytest.fixture
async def drinks(pantry, make_item_group, make_item, make_category):  # noqa: F811
    """A second marked group, "Bebidas", with one item, besides Secos (Arroz and Feijão)."""
    group = await make_item_group(name="Bebidas")
    category = await make_category(name="Líquidos")
    return await make_item(name="Suco", group=group, category=category)


async def create(client, headers, **body):
    return await client.post(EXECUTIONS_URL, json={"scope": "all"} | body, headers=headers)


async def detail_of(client, headers, execution) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def events_of(db_session, execution_id) -> list[StockCountEvent]:
    stmt = (
        select(StockCountEvent)
        .where(StockCountEvent.execution_id == uuid.UUID(str(execution_id)))
        .order_by(StockCountEvent.created_at, StockCountEvent.id)
    )
    return list(await db_session.scalars(stmt))


async def test_the_name_is_trimmed_and_shown_twice(client, as_admin, pantry):
    """Case 01."""
    response = await create(client, as_admin, name="  Câmara fria  ")

    data = response.json()["data"]
    assert response.status_code == 201, response.text
    assert (data["name"], data["display_name"]) == ("Câmara fria", "Câmara fria")


async def test_a_count_without_a_name_is_refused_and_writes_nothing(client, as_admin, pantry, db_session):
    """Case 02: the CT counter does not move."""
    before = await create(client, as_admin, name="Primeira")
    refused = await create(client, as_admin)
    after = await create(client, as_admin, name="Segunda")

    assert refused.status_code == 422
    assert [d["field"] for d in error(refused)["details"]] == ["name"]
    codes = [before.json()["data"]["code"], after.json()["data"]["code"]]
    assert codes == ["CT-0001", "CT-0002"]


async def test_a_blank_name_is_refused(client, as_admin, pantry):
    """Case 03."""
    response = await create(client, as_admin, name="   ")

    assert response.status_code == 422
    assert [d["field"] for d in error(response)["details"]] == ["name"]


async def test_the_name_limit_is_80_characters(client, as_admin, pantry):
    """Case 04."""
    fits = await create(client, as_admin, name="a" * 80)
    long = await create(client, as_admin, name="a" * 81)

    assert fits.status_code == 201
    assert long.status_code == 422
    assert [d["field"] for d in error(long)["details"]] == ["name"]


async def test_the_name_is_not_unique(client, as_admin, pantry):
    """Case 05."""
    first = await create(client, as_admin, name="Semanal")
    second = await create(client, as_admin, name="Semanal")

    assert (first.status_code, second.status_code) == (201, 201)


async def test_a_stockist_names_the_count_too(client, as_stockist, pantry):
    """Case 06."""
    without = await create(client, as_stockist)
    named = await create(client, as_stockist, name="Do estoquista")

    assert without.status_code == 422
    assert named.status_code == 201
    assert named.json()["data"]["name"] == "Do estoquista"


async def test_a_correction_asks_for_a_name(client, as_admin, pantry, make_item_group):
    """Case 07: a correction is born from a validated count; the name is checked before anything else."""
    execution, _ = await start_count(client, as_admin, [pantry["rice"]])

    without = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/corrections", json={}, headers=as_admin)

    assert without.status_code == 422
    assert [d["field"] for d in error(without)["details"]] == ["name"]


async def test_a_late_count_asks_for_a_name(client, as_admin, pantry):
    """Case 08."""
    execution, _ = await start_count(client, as_admin, [pantry["rice"]])

    without = await client.post(f"{EXECUTIONS_URL}/{execution['id']}/late-counts", json={}, headers=as_admin)

    assert without.status_code == 422
    assert [d["field"] for d in error(without)["details"]] == ["name"]


async def test_an_occurrence_of_a_routine_has_no_name(client, as_admin, make_execution):
    """Case 09: the count without a name shows its code."""
    execution = await make_execution()

    data = await detail_of(client, as_admin, {"id": str(execution.id)})

    assert data["name"] is None
    assert data["display_name"] == data["code"]


async def test_an_old_count_lists_and_shows_its_code(client, as_admin, make_execution):
    """Case 10."""
    execution = await make_execution()

    listed = await client.get(EXECUTIONS_URL, headers=as_admin)
    row = next(row for row in listed.json()["data"] if row["id"] == str(execution.id))

    assert (row["name"], row["display_name"]) == (None, row["code"])
    assert row["code"].startswith("CT-")


async def test_the_search_finds_the_count_by_name_and_only_in_the_company(
    client, as_admin, as_admin_b, pantry, make_execution, company_b
):
    """Case 11."""
    mine = (await create(client, as_admin, name="Câmara fria")).json()["data"]
    theirs = await make_execution(company_b, name="Câmara fria")

    found = await client.get(EXECUTIONS_URL, params={"search": "camara"}, headers=as_admin)

    assert [row["id"] for row in found.json()["data"]] == [mine["id"]]
    assert str(theirs.id) not in [row["id"] for row in found.json()["data"]]


async def test_every_card_of_a_complete_count_starts_with_the_responsible_of_the_execution(
    client, as_admin, drinks, admin_a
):
    """Case 12."""
    created = (await complete_count(client, as_admin, name="Fechamento")).json()["data"]

    data = await detail_of(client, as_admin, created)

    assert len(data["groups"]) == 2
    for card in data["groups"]:
        assert card["responsible"] == {"id": str(admin_a[0].id), "name": "Admin A"}
        assert (card["submitted_at"], card["submitted_by_name"]) == (None, None)


async def test_assigning_the_execution_leaves_the_cards_alone_with_one_event(client, as_admin, drinks, stockist_a, db_session):
    """Case 13 (revised by Stock-Count 51: the cards no longer follow the execution); the same responsible writes no event."""
    created = (await complete_count(client, as_admin, name="Fechamento")).json()["data"]
    url = f"{EXECUTIONS_URL}/{created['id']}/assign"

    same = await client.post(url, json={"responsible_id": created["responsible"]["id"]}, headers=as_admin)
    moved = await client.post(url, json={"responsible_id": str(stockist_a[0].id)}, headers=as_admin)

    assert same.status_code == 200
    cards = (await detail_of(client, as_admin, created))["groups"]
    assert {card["responsible"]["name"] for card in cards} == {"Admin A"}
    assert moved.status_code == 200
    events = [event for event in await events_of(db_session, created["id"]) if event.event_type == "assigned"]
    assert len(events) == 1


async def test_a_recount_with_another_responsible_moves_only_the_card_of_the_item(client, as_admin, drinks, stockist_a, db_session):
    """Case 14 (revised by Stock-Count 51: the recount reassigns the card of the item, not the execution)."""
    created = (await complete_count(client, as_admin, name="Fechamento")).json()["data"]
    listed = await client.get(f"{EXECUTIONS_URL}/{created['id']}/items", params={"page_size": 100}, headers=as_admin)
    for row in listed.json()["data"]:
        saved = await client.patch(
            f"{EXECUTIONS_URL}/{created['id']}/items/{row['id']}",
            json={"version": row["version"], "measurements": [unit("5", row["item"]["unit"])]},
            headers=as_admin,
        )
        assert saved.status_code == 200, saved.text
    submitted = await submit_count(client, as_admin, created)
    assert submitted.status_code == 200, submitted.text
    row = (await client.get(f"{EXECUTIONS_URL}/{created['id']}/items", params={"page_size": 100}, headers=as_admin)).json()["data"][0]

    asked = await client.post(
        f"{EXECUTIONS_URL}/{created['id']}/items/{row['id']}/recount",
        json={"version": row["version"], "reason": "Conferir de novo", "responsible_id": str(stockist_a[0].id)},
        headers=as_admin,
    )

    assert asked.status_code == 200, asked.text
    cards = (await detail_of(client, as_admin, created))["groups"]
    assert sorted(card["responsible"]["name"] for card in cards) == ["Admin A", "Estoquista A"]  # only the card of the item
    assert (await db_session.scalar(select(StockCountExecution).where(StockCountExecution.id == uuid.UUID(created["id"])))).responsible_name == "Admin A"
