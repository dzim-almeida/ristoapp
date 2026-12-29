"""Result, lots, rounds and the trail (Stock-Count 06 §10, cases 15 to 34)."""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import StockMovement
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, package, start_count, submit_count, unit

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def keys_of(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in keys_of(child)}
    if isinstance(value, list):
        return {key for child in value for key in keys_of(child)}
    return set()


async def save(client, headers, execution, item, *parts):
    response = await client.patch(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}",
        json={"version": item["version"], "measurements": list(parts)},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


async def counted(client, headers, plan, **body) -> tuple[dict, list[dict]]:
    """Start a count of the items of `plan` [(item, [parts])], measure and submit it."""
    execution, items = await start_count(client, headers, [item for item, _ in plan], **body)
    for row, (_, parts) in zip(items, plan, strict=True):
        if parts is not None:
            await save(client, headers, execution, row, *parts)
    submitted = await submit_count(client, headers, execution)
    assert submitted.status_code == 200, submitted.text
    return execution, items


@pytest.fixture
async def pantry(make_item, with_cost, add_movement):
    meat = await make_item(name="Carne")
    cheese = await make_item(name="Queijo")
    rice = await make_item(name="Arroz")
    salt = await make_item(name="Sal")
    yeast = await make_item(name="Fermento")
    await with_cost(meat, 10000, "0.08")
    await with_cost(cheese, 12000, "0.04")
    await with_cost(rice, 5000, "0.005")
    await add_movement(salt, quantity="2000")  # a balance without any cost
    return {"meat": meat, "cheese": cheese, "rice": rice, "salt": salt, "yeast": yeast}


@pytest.fixture
async def reviewed(client, as_admin, pantry):
    """Carne counted 8 kg, Queijo 13 kg, Arroz 5 kg, Sal 2 kg, Fermento 0.5 kg."""
    plan = [
        (pantry["meat"], [unit("8", "kg")]),
        (pantry["cheese"], [unit("13", "kg")]),
        (pantry["rice"], [unit("5", "kg")]),
        (pantry["salt"], [unit("2", "kg")]),
        (pantry["yeast"], [unit("500", "g")]),
    ]
    execution, items = await counted(client, as_admin, plan)
    return {"execution": execution, "items": items}


async def result(client, headers, execution, **params) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


async def summary(client, headers, execution) -> dict:
    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result/summary", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def by_name(rows: list[dict]) -> dict[str, dict]:
    return {row["item"]["name"]: row for row in rows}


async def test_no_result_while_counting(client, as_admin, pantry):
    """Case 15."""
    execution, _ = await start_count(client, as_admin, [pantry["meat"]])

    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result", headers=as_admin)
    totals = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/result/summary", headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (409, "RESULT_NOT_AVAILABLE")
    assert error(response)["message"] == "O resultado só aparece depois que a contagem é enviada."
    assert (totals.status_code, error(totals)["code"]) == (409, "RESULT_NOT_AVAILABLE")


async def test_admin_and_stockist_see_the_same_items(client, as_admin, as_stockist, reviewed):
    """Case 16."""
    admin = by_name((await result(client, as_admin, reviewed["execution"]))["data"])
    stockist = by_name((await result(client, as_stockist, reviewed["execution"]))["data"])

    assert admin.keys() == stockist.keys()
    for name in admin:
        for field in ("expected", "physical", "difference", "percent"):
            assert admin[name][field] == stockist[name][field]
    assert "estimated_value" in admin["Carne"] and "estimated_value" not in stockist["Carne"]


async def test_a_shortage(client, as_admin, reviewed):
    """Case 17."""
    meat = by_name((await result(client, as_admin, reviewed["execution"]))["data"])["Carne"]

    assert (meat["expected"], meat["physical"], meat["difference"]) == ("10.000", "8.000", "-2.000")
    assert (meat["percent"], meat["estimated_value"], meat["cost_missing"]) == ("-20.00", "-160.00", False)


async def test_nothing_expected(client, as_admin, reviewed):
    """Case 18."""
    yeast = by_name((await result(client, as_admin, reviewed["execution"]))["data"])["Fermento"]

    assert (yeast["expected"], yeast["physical"], yeast["percent"]) == ("0.000", "0.500", None)
    assert (yeast["estimated_value"], yeast["cost_missing"]) == (None, True)


async def test_an_item_without_cost(client, as_admin, reviewed):
    """Case 19."""
    salt = by_name((await result(client, as_admin, reviewed["execution"]))["data"])["Sal"]

    assert (salt["cost_missing"], salt["estimated_value"], salt["difference"]) == (True, None, "0.000")


async def test_an_excluded_item_stays_out(client, as_admin, pantry):
    """Case 20 (Revision 1 (4): the result lists counted items only; the excluded come from the
    items list)."""
    execution, items = await start_count(client, as_admin, [pantry["meat"], pantry["rice"]])
    await save(client, as_admin, execution, items[0], unit("8", "kg"))
    await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{items[1]['id']}/exclude",
        json={"version": 1, "reason": "Fora do estoque hoje"},
        headers=as_admin,
    )
    await submit_count(client, as_admin, execution)

    rows = (await result(client, as_admin, execution))["data"]
    excluded = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", params={"status": "excluded"}, headers=as_admin)).json()["data"]

    assert [row["item"]["name"] for row in rows] == ["Carne"]
    assert [row["item"]["name"] for row in excluded] == ["Arroz"] and excluded[0]["excluded"]["reason"] == "Fora do estoque hoje"


async def test_the_summary(client, as_admin, reviewed):
    """Case 21."""
    data = await summary(client, as_admin, reviewed["execution"])

    assert (data["items_total"], data["items_counted"], data["items_excluded"]) == (5, 5, 0)
    assert (data["items_with_difference"], data["shortage_count"], data["surplus_count"]) == (3, 1, 2)
    assert (data["shortage_value"], data["surplus_value"], data["net_value"]) == ("-160.00", "40.00", "-120.00")
    assert data["accuracy"] == "40.00"


async def test_items_without_cost_stay_out_of_the_sums(client, as_admin, reviewed):
    """Case 22."""
    data = await summary(client, as_admin, reviewed["execution"])

    assert data["items_without_cost"] == 2  # Sal and Fermento
    assert data["net_value"] == "-120.00"


async def test_filters(client, as_admin, reviewed, db_session):
    """Case 23."""
    from src.modules.stock_count.database.model import StockCountRound

    round_ = await db_session.scalar(
        select(StockCountRound).where(StockCountRound.count_item_id == uuid.UUID(reviewed["items"][2]["id"]))
    )
    round_.moved_during_count = True
    await db_session.flush()

    async def names(**params) -> list[str]:
        return [row["item"]["name"] for row in (await result(client, as_admin, reviewed["execution"], **params))["data"]]

    assert await names(divergence="shortage") == ["Carne"]
    assert await names(divergence="surplus") == ["Queijo", "Fermento"]
    assert await names(divergence="zero") == ["Arroz", "Sal"]
    assert await names(divergence="moved") == ["Arroz"]
    assert await names(divergence="no_cost") == ["Sal", "Fermento"]
    assert await names(search="queij") == ["Queijo"]


async def test_group_filter(client, as_admin, make_item, make_item_group, make_category):
    """Case 23 (group): the card is the frozen item group."""
    meats, dry = await make_item_group(name="Açougue"), await make_item_group(name="Secos")
    category = await make_category(name="Geral")
    await make_item(name="Carne", group=meats, category=category)
    await make_item(name="Arroz", group=dry, category=category)
    data = (
        await client.post(
            EXECUTIONS_URL,
            json={"name": "Contagem de teste", "scope": "item_groups", "item_group_ids": [str(meats.id), str(dry.id)], "start": True},
            headers=as_admin,
        )
    ).json()["data"]
    items = (await client.get(f"{EXECUTIONS_URL}/{data['id']}/items", headers=as_admin)).json()["data"]
    for row in items:
        await save(client, as_admin, data, row, unit("1", "kg"))
    await submit_count(client, as_admin, data)
    dry_card = next(card for card in data["groups"] if card["name"] == "Secos")

    rows = (await result(client, as_admin, data, group_id=dry_card["id"]))["data"]

    assert [row["item"]["name"] for row in rows] == ["Arroz"]
    assert rows[0]["groups"] == [{"id": dry_card["id"], "name": "Secos"}]


async def test_quantities_in_the_display_unit(client, as_admin, reviewed):
    """Case 24."""
    cheese = by_name((await result(client, as_admin, reviewed["execution"]))["data"])["Queijo"]

    assert (cheese["expected"], cheese["physical"], cheese["difference"], cheese["percent"]) == ("12.000", "13.000", "1.000", "8.33")


async def test_a_package_part(client, as_admin, pantry, make_package):
    """Case 25."""
    box = await make_package(pantry["meat"], name="Caixa", factor="2500")
    execution, _ = await counted(client, as_admin, [(pantry["meat"], [package("3", box.id), unit("500", "g")])])

    [row] = (await result(client, as_admin, execution))["data"]

    assert (row["physical"], row["difference"]) == ("8.000", "-2.000")


async def test_the_result_uses_the_recount_reference(client, as_admin, pantry, add_movement):
    """Case 26."""
    execution, items = await counted(client, as_admin, [(pantry["meat"], [unit("8", "kg")])])
    await add_movement(pantry["meat"], movement_type="stock_adjustment", reason="Perda", quantity="-1000", input_unit="g")
    recount = await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{items[0]['id']}/recount",
        json={"version": 2, "reason": "Conferir de novo"},
        headers=as_admin,
    )
    await save(client, as_admin, execution, recount.json()["data"], unit("8", "kg"))
    await submit_count(client, as_admin, execution)

    [row] = (await result(client, as_admin, execution))["data"]

    assert (row["expected"], row["difference"], row["round_number"], row["recount_count"]) == ("9.000", "-1.000", 2, 1)


async def test_lots_of_a_semi_prepared_item(client, as_admin, make_item, make_lot):
    """Case 27."""
    sauce = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    later = await make_lot(sauce, code="OP-2026-002", quantity=1000, expires_in=96)
    sooner = await make_lot(sauce, code="OP-2026-001", quantity=1000, expires_in=24)
    execution, items = await start_count(client, as_admin, [sauce])

    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items/{items[0]['id']}/lots", headers=as_admin)

    assert [lot["code"] for lot in response.json()["data"]] == [sooner.code, later.code]


async def test_lots_without_the_depleted(client, as_admin, make_item, make_lot, db_session):
    """Stock-Count 14 cases 2 and 3: a depleted lot is gone; an expired one with balance stays."""
    sauce = await make_item(name="Molho", kind="semi_prepared", base_unit="ml", unit="l")
    depleted = await make_lot(sauce, code="OP-2026-001", quantity=1000, expires_in=12)
    expired = await make_lot(sauce, code="OP-2026-002", quantity=1000, expires_in=-24, produced_ago=96)
    valid = await make_lot(sauce, code="OP-2026-003", quantity=1000, expires_in=96)
    depleted.balance = Decimal(0)
    await db_session.flush()
    execution, items = await start_count(client, as_admin, [sauce])

    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items/{items[0]['id']}/lots", headers=as_admin)

    lots = response.json()["data"]
    assert [lot["code"] for lot in lots] == [expired.code, valid.code]
    assert "depleted" not in {lot["status"] for lot in lots}


async def test_lots_of_a_raw_item(client, as_admin, pantry):
    """Case 28."""
    execution, items = await start_count(client, as_admin, [pantry["meat"]])

    response = await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items/{items[0]['id']}/lots", headers=as_admin)

    assert (response.status_code, response.json()["data"]) == (200, [])


async def test_rounds(client, as_admin, as_stockist, pantry):
    """Case 29."""
    execution, items = await counted(client, as_admin, [(pantry["meat"], [unit("8", "kg")])])
    await client.post(
        f"{EXECUTIONS_URL}/{execution['id']}/items/{items[0]['id']}/recount",
        json={"version": 2, "reason": "Conferir de novo"},
        headers=as_admin,
    )
    url = f"{EXECUTIONS_URL}/{execution['id']}/items/{items[0]['id']}/rounds"

    admin = await client.get(url, headers=as_admin)
    stockist = await client.get(url, headers=as_stockist)

    rounds = admin.json()["data"]
    assert [(r["number"], r["kind"], r["status"]) for r in rounds] == [(2, "recount", "open"), (1, "initial", "superseded")]
    assert [part["quantity"] for part in rounds[1]["measurements"]] == ["8.000"]
    assert (rounds[0]["request_reason"], rounds[1]["reference_balance"]) == ("Conferir de novo", "10.000")
    assert (stockist.status_code, error(stockist)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_events(client, as_admin, reviewed):
    """Case 30."""
    response = await client.get(f"{EXECUTIONS_URL}/{reviewed['execution']['id']}/events", params={"page_size": 1}, headers=as_admin)

    data = response.json()
    assert data["meta"]["total_items"] == 3  # started, the card sent and the finalization
    [event] = data["data"]
    assert (event["event_type"], event["actor_name"], event["item"]) == ("submitted", "Admin A", None)


async def test_the_blind_count_before_and_after_submitting(client, as_admin, pantry):
    """Case 31."""
    execution, items = await start_count(client, as_admin, [pantry["meat"]])
    during = (await client.get(f"{EXECUTIONS_URL}/{execution['id']}/items", headers=as_admin)).json()
    await save(client, as_admin, execution, items[0], unit("8", "kg"))
    await submit_count(client, as_admin, execution)

    after = (await result(client, as_admin, execution))["data"][0]

    assert not keys_of(during) & {"expected", "difference", "estimated_value"}
    assert (after["expected"], after["difference"]) == ("10.000", "-2.000")


async def test_the_cook(client, as_cook, reviewed):
    """Case 32."""
    execution, item = reviewed["execution"], reviewed["items"][0]
    urls = [
        f"{EXECUTIONS_URL}/{execution['id']}/result",
        f"{EXECUTIONS_URL}/{execution['id']}/result/summary",
        f"{EXECUTIONS_URL}/{execution['id']}/events",
        f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}/lots",
        f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}/rounds",
    ]
    for url in urls:
        response = await client.get(url, headers=as_cook)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")


async def test_isolation(client, as_admin_b, reviewed):
    """Case 33."""
    execution, item = reviewed["execution"], reviewed["items"][0]
    urls = [
        f"{EXECUTIONS_URL}/{execution['id']}/result",
        f"{EXECUTIONS_URL}/{execution['id']}/result/summary",
        f"{EXECUTIONS_URL}/{execution['id']}/events",
        f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}/lots",
        f"{EXECUTIONS_URL}/{execution['id']}/items/{item['id']}/rounds",
    ]
    for url in urls:
        assert (await client.get(url, headers=as_admin_b)).status_code == 404


async def test_only_the_validation_writes_the_ledger(client, as_admin, admin_a, pantry, db_session):
    """Case 34, revised by Stock-Count 16: from the start to the correction, only the validation
    writes, one line per item with a difference."""
    lines = select(func.count()).select_from(StockMovement)
    before = await db_session.scalar(lines)

    execution, items = await counted(client, as_admin, [(pantry["meat"], [unit("8", "kg")]), (pantry["rice"], [unit("5", "kg")])])
    url = f"{EXECUTIONS_URL}/{execution['id']}"
    await client.get(f"{url}/result", headers=as_admin)
    await client.get(f"{url}/result/summary", headers=as_admin)
    recount = await client.post(f"{url}/items/{items[0]['id']}/recount", json={"version": 2, "reason": "Conferir de novo"}, headers=as_admin)
    await save(client, as_admin, execution, recount.json()["data"], unit("9", "kg"))
    await submit_count(client, as_admin, execution)
    unwritten = await db_session.scalar(lines)
    body = {"purchases_attested": True, "causes": [{"item_id": items[0]["id"], "cause": "waste"}]}
    validated = await client.post(f"{url}/validate", json=body, headers=as_admin)
    correction = await client.post(f"{url}/corrections", json={"name": "Corretiva"}, headers=as_admin)
    await client.get(f"{url}/events", headers=as_admin)

    assert (validated.status_code, correction.status_code) == (200, 201)
    assert unwritten == before
    assert await db_session.scalar(lines) == before + 1  # Carne: 10 kg, counted 9 kg
