"""What a cook reads of the stock (Inventory 33 §10). "Minhas movimentações" and the cook discarding
in the app left with Inventory 39 (count decision 159)."""

import pytest

from tests.modules.inventory.label_helpers import used
from tests.modules.inventory.test_label_use_api import portioned, sauce, whole  # noqa: F401

pytestmark = pytest.mark.anyio

LOTS_URL = "/api/v1/inventory/lots"
STOCK_KEYS = {"balance", "initial_quantity", "stock", "stock_level", "stock_value", "average_cost", "remainder_quantity"}


def _keys(value) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for child in value.values() for key in _keys(child)}
    if isinstance(value, list):
        return {key for child in value for key in _keys(child)}
    return set()


async def test_a_portioned_lot_for_the_cook(client, as_cook, as_admin, portioned):
    """Case 02: "7 de 10 porções de 0,5 kg"."""
    for number in (1, 2, 3):
        await used(client, as_admin, portioned, number)

    listed = (await client.get(LOTS_URL, headers=as_cook)).json()["data"]
    detail = (await client.get(f"{LOTS_URL}/{portioned.id}", headers=as_cook)).json()["data"]
    # The typed lot code is the admin's (decision 168, Inventory 42 Revision 3): the cook gets 403, the admin the lot
    refused = await client.get(f"{LOTS_URL}/by-code", params={"code": "OP-2026-084"}, headers=as_cook)
    admin = (await client.get(f"{LOTS_URL}/{portioned.id}", headers=as_admin)).json()["data"]
    admin_by_code = (await client.get(f"{LOTS_URL}/by-code", params={"code": "OP-2026-084"}, headers=as_admin)).json()["data"]

    [row] = listed
    assert (row["labels_in_stock"], row["portion_count"], row["portion_quantity"], row["label_count"]) == (7, 10, "0.500", 10)
    assert _keys(listed) & STOCK_KEYS == set() and _keys(detail) & STOCK_KEYS == set()
    assert refused.status_code == 403
    assert admin_by_code == admin
    assert [(p["number"], p["quantity"], p["status"]) for p in detail["portions"][:4]] == [
        (1, "0.500", "used"), (2, "0.500", "used"), (3, "0.500", "used"), (4, "0.500", "stored"),
    ]  # fmt: skip
    assert admin["balance"] == "3.500"


async def test_a_whole_lot_for_the_cook(client, as_cook, whole):
    """Case 02: no quantity at all."""
    [row] = (await client.get(LOTS_URL, headers=as_cook)).json()["data"]
    detail = (await client.get(f"{LOTS_URL}/{whole.id}", headers=as_cook)).json()["data"]

    assert (row["portioning"], row["labels_in_stock"], row["portion_count"], row["portion_quantity"]) == ("whole", 1, None, None)
    assert [p["quantity"] for p in detail["portions"]] == [None]
    assert _keys(detail) & STOCK_KEYS == set()


async def test_what_is_closed_to_the_cook(client, as_cook, as_stockist, portioned, make_item):
    """Cases 01 and 03."""
    item = await make_item(name="Tomate")

    closed = [
        await client.get(f"{LOTS_URL}/{portioned.id}/movements", headers=as_cook),
        await client.get("/api/v1/inventory/items/summary", headers=as_cook),
        await client.get(f"/api/v1/inventory/items/{item.id}/history", headers=as_cook),
    ]
    inputs = await client.get(f"{LOTS_URL}/{portioned.id}/inputs", headers=as_cook)
    detail = (await client.get(f"/api/v1/inventory/items/{item.id}", headers=as_cook)).json()["data"]

    assert [r.status_code for r in closed] == [403, 403, 403]
    assert inputs.status_code == 200
    assert (await client.get(f"{LOTS_URL}/{portioned.id}/movements", headers=as_stockist)).status_code == 200
    assert (detail["name"], detail["unit"]) == ("Tomate", "kg") and _keys(detail) & STOCK_KEYS == set()
