"""The kind of the item in the movements (Inventory 36 §10)."""

import uuid
from decimal import Decimal

import pytest

from tests.modules.inventory.conftest import error

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/movements"
COUNT = {"origin": "stock_count", "reference_code": "CT-0001"}


@pytest.fixture
async def two_kinds(make_item, add_movement):
    rice = await make_item(name="Arroz")
    sauce = await make_item(name="Molho", kind="semi_prepared")
    for item in (rice, sauce):
        await add_movement(item, quantity="1000")  # initial balance
        await add_movement(
            item, movement_type="count_consumption", quantity="-500", total_value=Decimal(-5),
            reference_id=uuid.uuid4(), **COUNT,
        )  # fmt: skip
    return rice, sauce


async def test_the_kind_of_each_line(client, as_admin, two_kinds):
    """Case 01."""
    rows = (await client.get(URL, params={"page_size": 100}, headers=as_admin)).json()["data"]

    assert {row["item"]["name"]: row["item"]["kind"] for row in rows} == {"Arroz": "raw", "Molho": "semi_prepared"}
    assert len(rows) == 4


async def test_by_kind(client, as_admin, two_kinds):
    """Case 02."""
    params = {"movement_type": "count_consumption", "item_kind": "semi_prepared"}

    rows = (await client.get(URL, params=params, headers=as_admin)).json()["data"]
    raw = (await client.get(URL, params={"item_kind": "raw"}, headers=as_admin)).json()["data"]
    assert len(raw) == 2

    assert [row["item"]["name"] for row in rows] == ["Molho"]
    assert {row["item"]["name"] for row in raw} == {"Arroz"}


async def test_an_unknown_kind(client, as_admin):
    """Case 03."""
    response = await client.get(URL, params={"item_kind": "outro"}, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")
