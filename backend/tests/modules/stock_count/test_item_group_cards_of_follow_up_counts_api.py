"""The corrective and the late counts get cards by item group (Stock-Count 52 §10, cases 15 and 16)."""

import pytest

from tests.modules.stock_count.conftest import STOCK_COUNT_URL
from tests.modules.stock_count.test_closings_api import closed, late_counts, stock  # noqa: F401

pytestmark = pytest.mark.anyio

EXECUTIONS_URL = f"{STOCK_COUNT_URL}/executions"


def cards_of(execution: dict) -> list[tuple[str, int, str]]:
    return [(card["name"], card["total"], card["responsible"]["name"]) for card in execution["groups"]]


async def test_a_corrective_count_has_a_card_per_item_group_of_its_items(client, as_admin, stock):  # noqa: F811
    """Case 15: the responsible of the card is the one of the corrective count."""
    closing, rows = await closed(client, as_admin)

    response = await client.post(
        f"{EXECUTIONS_URL}/{closing['id']}/corrections",
        json={"name": "Corretiva", "item_ids": [rows[0]["id"], rows[1]["id"]], "start": True},
        headers=as_admin,
    )

    assert response.status_code == 201, response.text
    assert cards_of(response.json()["data"]) == [("Mercearia", 2, "Admin A")]


async def test_a_late_count_has_a_card_per_item_group_of_the_missing_items(client, as_admin, stock):  # noqa: F811
    """Case 16."""
    closing, _ = await closed(client, as_admin, exclude=("Feijão", "Queijo"))

    response = await late_counts(client, as_admin, closing, start=True)

    assert response.status_code == 201, response.text
    assert cards_of(response.json()["data"]) == [("Mercearia", 2, "Admin A")]
