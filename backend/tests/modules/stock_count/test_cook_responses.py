"""What the cook never receives (Stock-Count 50 §10, cases 28 to 32): the JSON keys of his responses are
collected and checked, not only the fields of the schema."""

import pytest

from src.modules.stock_count.schemas.executions import ExecutionOut
from src.modules.stock_count.schemas.items import ItemOut
from tests.modules.stock_count.conftest import STOCK_COUNT_URL, start_count
from tests.modules.stock_count.test_cmv_complete_count_api import complete_count
from tests.modules.stock_count.test_card_access_api import (  # noqa: F401
    cards,
    drinks,
    items_of,
    measure,
    pantry,
)
from tests.modules.stock_count.test_card_submit_api import measure_card_a, submit_url

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def keys_of(value) -> set[str]:
    """Every key of every object of a JSON value, at any depth."""
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in keys_of(child)}
    if isinstance(value, list):
        return {key for child in value for key in keys_of(child)}
    return set()


COOK_LIST_KEYS = {"id", "code", "name", "display_name", "status", "started_at", "cards"}
CARD_KEYS = {"id", "name", "position", "total", "counted", "excluded", "submitted_at", "submitted_by_name"}


async def test_the_list_of_the_cook_has_no_value_and_no_responsible(client, as_cook, cards):
    """Case 28."""
    response = await client.get(EXECUTIONS_URL, headers=as_cook)

    keys = keys_of(response.json()["data"])
    assert response.status_code == 200
    assert keys == COOK_LIST_KEYS | CARD_KEYS
    assert not keys & {"responsible", "routine", "accuracy", "progress", "moved_count", "closing"}


async def test_the_detail_of_the_cook_has_only_his_cards(client, as_cook, cards):
    """Case 29."""
    response = await client.get(f"{EXECUTIONS_URL}/{cards['execution']['id']}", headers=as_cook)

    data = response.json()["data"]
    assert set(data) == COOK_LIST_KEYS | {"instructions"}
    assert [card["id"] for card in data["cards"]] == [cards["a"]]
    assert cards["b"] not in response.text


async def test_the_items_of_the_cook_have_no_expected_and_no_other_counts(
    client, as_cook, as_admin, drinks, card_of, cook_a, pantry  # noqa: F811
):
    """Case 30: not even in an open count, with another count open on the same supply."""
    execution = (await complete_count(client, as_admin, modality="open")).json()["data"]
    await card_of(execution, "Secos", cook_a)
    await start_count(client, as_admin, [pantry["rice"]])  # another count of the same supply

    for_cook = await items_of(client, as_cook, execution)
    for_admin = await items_of(client, as_admin, execution)

    assert {row["item"]["name"] for row in for_cook} == {"Arroz", "Feijão"}
    assert not keys_of(for_cook) & {"expected", "other_executions"}
    rice = next(row for row in for_admin if row["item"]["name"] == "Arroz")
    assert "expected" in rice and rice["other_executions"]  # the overlap exists: the cook just does not see it


async def test_the_submission_answers_by_role(client, as_cook, as_admin, cards):
    """Case 31."""
    await measure_card_a(client, as_cook, cards)

    by_cook = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_cook)
    by_admin = await client.post(submit_url(cards["execution"], cards["a"]), headers=as_admin)

    assert set(by_cook.json()["data"]) == COOK_LIST_KEYS | {"instructions"}
    assert set(by_admin.json()["data"]) == set(ExecutionOut.model_fields)


async def test_the_stockist_keeps_the_same_keys(client, as_stockist, cards):
    """Case 32: regression of ExecutionOut and ItemOut."""
    detail = await client.get(f"{EXECUTIONS_URL}/{cards['execution']['id']}", headers=as_stockist)
    rows = await items_of(client, as_stockist, cards["execution"])

    assert set(detail.json()["data"]) == set(ExecutionOut.model_fields)
    assert all(set(row) == set(ItemOut.model_fields) for row in rows)
