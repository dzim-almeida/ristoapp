"""What the admin reads before validating (Stock-Count 16 §10, cases 30 to 33)."""

import pytest

from tests.modules.production.conftest import ORDERS_URL, kitchen, open_order  # noqa: F401
from tests.modules.recipes.conftest import make_recipe, make_recipe_category  # noqa: F401
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, error, start_count, unit
from tests.modules.stock_count.test_count_markers_api import item_url, save, submit

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


async def pendings(client, headers, execution):
    return await client.get(f"{EXECUTIONS_URL}/{execution['id']}/pendings", headers=headers)


async def complete(client, headers, order, quantity: str = "15") -> None:
    response = await client.post(f"{ORDERS_URL}/{order['id']}/completion", json={"actual_quantity": quantity}, headers=headers)
    assert response.status_code == 200, response.text


async def submitted(client, headers, item, quantity: str) -> tuple[dict, dict]:
    execution, [row] = await start_count(client, headers, [item])
    assert (await save(client, headers, execution, row, unit(quantity, "kg"))).status_code == 200
    await submit(client, headers, execution)
    return execution, row


def kinds(data: dict) -> list[str]:
    return [warning["kind"] for warning in data["warnings"]]


async def test_orders_around_the_count(client, as_admin, kitchen, open_order):  # noqa: F811
    """Case 30 (count decision 119): open at the cut; completed while measuring."""
    before = await open_order(kitchen["molho"], "3")
    execution, [row] = await start_count(client, as_admin, [kitchen["tomate"]])
    await save(client, as_admin, execution, row, unit("50", "kg"))
    await complete(client, as_admin, before, "3")
    still_open = await open_order(kitchen["molho"], "3")
    await submit(client, as_admin, execution)

    response = await pendings(client, as_admin, execution)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert [(w["kind"], w["order"]["code"], w["order"]["recipe_name"]) for w in data["warnings"]] == [
        ("order_open_at_cut", still_open["code"], "Molho de Tomate Rústico"),
        ("order_completed_while_measuring", before["code"], "Molho de Tomate Rústico"),
    ]  # fmt: skip
    assert data["required"] == [] and data["cut_at"] is not None


@pytest.mark.parametrize(("counted", "warned"), [("20", True), ("10", False)])
async def test_consumption_below_the_estimate(client, as_admin, db_session, kitchen, open_order, counted, warned):  # noqa: F811
    """Case 31 (D6): 15 L of sauce estimate 45 kg of tomato; 30 kg is below 85%, 40 kg is not."""
    order = await open_order(kitchen["molho"], "15")
    await complete(client, as_admin, order)

    execution, row = await submitted(client, as_admin, kitchen["tomate"], counted)

    data = (await pendings(client, as_admin, execution)).json()["data"]
    below = [w for w in data["warnings"] if w["kind"] == "consumption_below_estimate"]
    assert [(w["item"]["id"], w["real"], w["estimated"]) for w in below] == (
        [(row["id"], "30.000", "45.000")] if warned else []
    )  # fmt: skip


async def test_the_estimate_starts_at_the_last_count(client, as_admin, kitchen, open_order):  # noqa: F811
    """Case 31: an order completed before the last validated count is out of the window."""
    order = await open_order(kitchen["molho"], "15")
    await complete(client, as_admin, order)
    first, _ = await submitted(client, as_admin, kitchen["tomate"], "50")
    response = await client.post(f"{EXECUTIONS_URL}/{first['id']}/validate", json={"purchases_attested": True}, headers=as_admin)
    assert response.status_code == 200, response.text

    second, _ = await submitted(client, as_admin, kitchen["tomate"], "45")

    assert "consumption_below_estimate" not in kinds((await pendings(client, as_admin, second)).json()["data"])


async def test_a_recount_after_the_cut_has_no_warning(client, as_admin, kitchen):  # noqa: F811
    """Case 32 (Stock-Count 51: the warning `recounted_after_cut` is gone; the ledger already rolls the measurement to the cut)."""
    execution, row = await submitted(client, as_admin, kitchen["tomate"], "50")
    recount = await client.post(f"{item_url(execution, row)}/recount", json={"version": 2, "reason": "Conferir de novo"}, headers=as_admin)
    assert recount.status_code == 200, recount.text
    await save(client, as_admin, execution, recount.json()["data"], unit("50", "kg"))
    await submit(client, as_admin, execution)

    data = (await pendings(client, as_admin, execution)).json()["data"]

    assert data["warnings"] == []


async def test_who_and_when(client, as_admin, as_stockist, as_admin_b, kitchen):  # noqa: F811
    """Case 33."""
    execution, [row] = await start_count(client, as_admin, [kitchen["tomate"]])
    open_ = await pendings(client, as_admin, execution)
    await save(client, as_admin, execution, row, unit("50", "kg"))
    await submit(client, as_admin, execution)

    answers = [await pendings(client, headers, execution) for headers in (as_stockist, as_admin_b, as_admin)]

    assert (open_.status_code, error(open_)["code"]) == (409, "EXECUTION_STATUS_INVALID")
    assert [answer.status_code for answer in answers] == [403, 404, 200]
    data = answers[2].json()["data"]
    assert set(data) == {"cut_at", "required", "unread_labels", "warnings", "completeness", "missing_items", "missing_at_closing", "closing"}  # no balance
    assert (data["completeness"], data["missing_items"]) == ("partial", 7)
