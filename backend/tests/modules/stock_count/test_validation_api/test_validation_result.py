"""Correction, the stockist's result, the trail and the accepted surplus in the trail
(Stock-Count 06 §10 and Stock-Count 28)."""

import pytest

from tests.modules.stock_count.conftest import counted, error, save_parts, start_count, submit_count, unit
from tests.modules.stock_count.test_validation_api.helpers import (  # noqa: F401
    EXECUTIONS_URL,
    accept_cheese,
    item_url,
    keys_of,
    moved,
    pantry,
    recount,
    submitted,
    validate,
)


pytestmark = pytest.mark.anyio


async def test_a_correction(client, as_admin, submitted, db_session):
    """Case 59."""
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))

    response = await client.post(f"{EXECUTIONS_URL}/{submitted['execution']['id']}/corrections", json={"name": "Corretiva"}, headers=as_admin)

    data = response.json()["data"]
    assert (response.status_code, data["status"], data["scope"], data["origin"]) == (201, "draft", "items", "correction")
    assert data["corrects"] == {"id": submitted["execution"]["id"], "code": submitted["execution"]["code"]}
    assert data["progress"]["total"] == 3
    original = (await client.get(f"{EXECUTIONS_URL}/{submitted['execution']['id']}", headers=as_admin)).json()["data"]
    assert (original["status"], original["corrected_by"]) == ("completed", {"id": data["id"], "code": data["code"]})


async def test_a_partial_correction(client, as_admin, submitted, pantry):
    """Case 60."""
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))
    url = f"{EXECUTIONS_URL}/{submitted['execution']['id']}/corrections"
    other, other_items = await start_count(client, as_admin, [pantry["meat"]])

    foreign = await client.post(url, json={"name": "Corretiva", "item_ids": [other_items[0]["id"]]}, headers=as_admin)
    subset = await client.post(url, json={"name": "Corretiva", "item_ids": [submitted["items"][1]["id"]]}, headers=as_admin)

    assert subset.json()["data"]["progress"]["total"] == 1
    assert (foreign.status_code, error(foreign)["code"]) == (422, "SELECTION_INVALID")


async def test_one_active_correction(client, as_admin, submitted):
    """Case 61."""
    await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))
    url = f"{EXECUTIONS_URL}/{submitted['execution']['id']}/corrections"
    first = (await client.post(url, json={"name": "Corretiva"}, headers=as_admin)).json()["data"]

    second = await client.post(url, json={"name": "Corretiva"}, headers=as_admin)
    await client.post(f"{EXECUTIONS_URL}/{first['id']}/cancel", json={"reason": "Aberta por engano"}, headers=as_admin)
    third = await client.post(url, json={"name": "Corretiva"}, headers=as_admin)

    assert (second.status_code, error(second)["code"]) == (409, "ALREADY_CORRECTED")
    assert error(second)["message"] == f"Esta contagem já foi corrigida por {first['code']}."
    assert third.status_code == 201


async def test_correcting_a_count_awaiting_validation(client, as_admin, submitted):
    """Case 62."""
    response = await client.post(f"{EXECUTIONS_URL}/{submitted['execution']['id']}/corrections", json={"name": "Corretiva"}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "CORRECTION_NOT_ALLOWED")


MONEY_FIELDS = {"estimated_value", "cost_missing", "shortage_value", "surplus_value", "net_value", "items_without_cost"}


async def test_the_stockist_sees_no_money(client, as_admin, as_stockist, submitted):
    """Case 63."""
    url = f"{EXECUTIONS_URL}/{submitted['execution']['id']}"
    stockist = [(await client.get(f"{url}/result", headers=as_stockist)).json(), (await client.get(f"{url}/result/summary", headers=as_stockist)).json()]
    admin = [(await client.get(f"{url}/result", headers=as_admin)).json(), (await client.get(f"{url}/result/summary", headers=as_admin)).json()]

    assert not keys_of(stockist) & MONEY_FIELDS
    assert MONEY_FIELDS <= keys_of(admin)


async def test_the_stockist_sees_the_counts(client, as_admin, as_stockist, submitted):
    """Case 64."""
    url = f"{EXECUTIONS_URL}/{submitted['execution']['id']}/result/summary"
    stockist = (await client.get(url, headers=as_stockist)).json()["data"]
    admin = (await client.get(url, headers=as_admin)).json()["data"]

    for field in ("accuracy", "shortage_count", "surplus_count", "items_with_difference"):
        assert stockist[field] == admin[field]


async def test_the_stockist_cannot_filter_by_cost(client, as_stockist, submitted):
    """Case 65."""
    response = await client.get(
        f"{EXECUTIONS_URL}/{submitted['execution']['id']}/result", params={"divergence": "no_cost"}, headers=as_stockist
    )

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (422, "RESULT_FILTER_NOT_ALLOWED", "divergence")
    assert error(response)["message"] == "Este filtro não está disponível para o seu perfil."


async def test_the_summary_of_fifteen_items(client, as_admin, make_item, with_cost):
    """Case 66: 2 shortages, 1 surplus and 11 without difference in 14 counted, 1 excluded."""
    items = [await make_item(name=f"Insumo {n:02d}") for n in range(15)]
    for item in items:
        await with_cost(item, 1000, "0.01")
    execution, rows = await start_count(client, as_admin, items)
    quantities = ["900", "800", "1100"] + ["1000"] * 11
    for row, quantity in zip(rows[:14], quantities, strict=True):
        await save_parts(client, as_admin, execution, row, unit(quantity, "g"))
    await client.post(f"{item_url(execution, rows[14])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await submit_count(client, as_admin, execution)

    data = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result/summary", headers=as_admin)).json()["data"]

    assert (data["shortage_count"], data["surplus_count"], data["items_counted"], data["items_excluded"]) == (2, 1, 14, 1)
    assert (data["items_total"], data["accuracy"]) == (15, "78.57")


async def test_the_result_lists_counted_items_only(client, as_admin, make_item):
    """Case 67."""
    items = [await make_item(name=f"Insumo {n:02d}") for n in range(15)]
    execution, rows = await start_count(client, as_admin, items)
    for row in rows[:14]:
        await save_parts(client, as_admin, execution, row, unit("1", "kg"))
    await client.post(f"{item_url(execution, rows[14])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await submit_count(client, as_admin, execution)

    response = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=as_admin)).json()
    excluded = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", params={"status": "excluded"}, headers=as_admin)).json()

    assert response["meta"]["total_items"] == 14
    assert [row["item"]["name"] for row in excluded["data"]] == ["Insumo 14"]


async def test_accuracy_in_the_list(client, as_admin, as_stockist, submitted, pantry):
    """Case 68."""
    awaiting = submitted["execution"]
    done, _ = await counted(client, as_admin, [(pantry["rice"], [unit("5", "kg")])])
    await validate(client, as_admin, done)
    working, _ = await start_count(client, as_admin, [pantry["cheese"]])

    async def accuracies(headers) -> dict[str, str | None]:
        rows = (await client.get(EXECUTIONS_URL, headers=headers)).json()["data"]
        return {row["id"]: row["accuracy"] for row in rows}

    admin, stockist = await accuracies(as_admin), await accuracies(as_stockist)
    assert (admin[awaiting["id"]], admin[done["id"]], admin[working["id"]]) == ("33.33", "100.00", None)
    assert admin == stockist


async def test_the_trail(client, as_admin, pantry):
    """Case 69."""
    execution, items = await start_count(client, as_admin, [pantry["meat"], pantry["rice"]])
    await save_parts(client, as_admin, execution, items[0], unit("8", "kg"))
    await client.post(f"{item_url(execution, items[1])}/exclude", json={"version": 1, "reason": "Fora do estoque hoje"}, headers=as_admin)
    await submit_count(client, as_admin, execution)
    item = (await recount(client, as_admin, execution, items[0])).json()["data"]
    await save_parts(client, as_admin, execution, item, unit("8", "kg"))
    await submit_count(client, as_admin, execution)
    await validate(client, as_admin, execution)

    every = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/events", headers=as_admin)).json()["data"]
    data = [event for event in every if "card" not in (event["details"] or {})]  # the sending of a card is another event

    assert [event["event_type"] for event in data] == [
        "validated", "submitted", "recount_requested", "submitted", "item_excluded", "started",
    ]  # fmt: skip
    assert data[-1]["details"] == {"scope": "items", "modality": "blind", "items": 2, "responsible": "Admin A"}
    assert data[3]["details"] == {"items": 1, "excluded": 1, "cards": 1}
    assert data[2]["item"] == {"id": items[0]["id"], "name": "Carne"}


async def test_the_cause_in_the_result(client, as_admin, submitted):
    """Case 70."""
    await validate(client, as_admin, submitted["execution"], causes=[{"item_id": submitted["items"][0]["id"], "cause": "unlogged_consumption"}], **accept_cheese(submitted))

    rows = (await client.get(f"{EXECUTIONS_URL}/{submitted['execution']['id']}/result", headers=as_admin)).json()["data"]

    assert [row["cause"] for row in rows] == ["unlogged_consumption", None, None]


async def test_the_stockist_before_the_submission(client, as_admin, as_stockist, pantry):
    """Case 71."""
    execution, _ = await start_count(client, as_admin, [pantry["meat"]])

    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=as_stockist)

    assert (response.status_code, error(response)["code"]) == (409, "RESULT_NOT_AVAILABLE")


async def test_messages(client, as_admin, moved):
    """Case 72."""
    response = await validate(client, as_admin, moved["execution"])

    assert error(response)["message"] == "Há pendências a resolver antes de validar."


async def trail(client, headers, execution) -> list[dict]:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/events", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def test_sc28_an_accepted_surplus_in_the_trail(client, as_admin, submitted):
    """Stock-Count 28, case 07 (the surplus part; the returned label is in test_write_off_api)."""
    assert (await validate(client, as_admin, submitted["execution"], **accept_cheese(submitted))).status_code == 200

    data = await trail(client, as_admin, submitted["execution"])

    assert [event["event_type"] for event in data[:3]] == ["validated", "surplus_accepted", "submitted"]
    accepted = data[1]
    assert accepted["item"] == {"id": submitted["items"][1]["id"], "name": "Queijo"}
    assert (accepted["reason"], accepted["actor_name"]) == ("Sobra conferida na prateleira", "Admin A")
    assert accepted["details"]["unit"] == "kg" and accepted["details"]["difference"] == "1.000"
    assert set(accepted["details"]) == {"difference", "tolerance", "unit"}
    assert accepted["created_at"] <= data[0]["created_at"]


async def test_sc28_nothing_to_record(client, as_admin, pantry):
    """Stock-Count 28, case 08: no accepted surplus and no found label."""
    plan = [(pantry["meat"], [unit("8", "kg")]), (pantry["rice"], [unit("5", "kg")])]
    execution, _ = await counted(client, as_admin, plan)
    assert (await validate(client, as_admin, execution)).status_code == 200

    types = [event["event_type"] for event in await trail(client, as_admin, execution)]

    assert "surplus_accepted" not in types and "label_returned" not in types
    assert types[0] == "validated"
