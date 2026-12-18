"""Calls and fixtures shared by the purchase route tests (Purchasing 02)."""

BASE = "/api/v1/purchasing/purchases"


def line(item, quantity: str = "2", unit: str | None = "kg", **extra) -> dict:
    """A line of the body: `unit` None leaves it out (a package line passes package_id)."""
    body = {"item_id": str(item.id), "quantity": quantity, **extra}
    if unit is not None:
        body["unit"] = unit
    return body


async def create(client, headers, *items, name: str = "Compra da semana", **extra):
    body = {"name": name, **extra}
    if items:
        body["items"] = list(items)
    return await client.post(BASE, json=body, headers=headers)


async def created(client, headers, *items, **extra) -> dict:
    response = await create(client, headers, *items, **extra)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def get(client, headers, purchase_id):
    return await client.get(f"{BASE}/{purchase_id}", headers=headers)


async def patch(client, headers, purchase, **body):
    """PATCH with the token of `purchase` (the dict of a previous response) unless the body brings one."""
    body.setdefault("expected_updated_at", purchase["updated_at"])
    return await client.patch(f"{BASE}/{purchase['id']}", json=body, headers=headers)


async def confirm(client, headers, purchase):
    return await client.post(
        f"{BASE}/{purchase['id']}/confirm", json={"expected_updated_at": purchase["updated_at"]}, headers=headers
    )


async def cancel(client, headers, purchase_id, reason: str = "Compra feita por engano"):
    return await client.post(f"{BASE}/{purchase_id}/cancel", json={"reason": reason}, headers=headers)


def fields_of(response) -> list[str | None]:
    return [detail["field"] for detail in response.json()["error"]["details"]]
