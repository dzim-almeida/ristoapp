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


async def deliver(client, headers, purchase, *, supplier=None, received=(), missed=(), **extra):
    """POST a delivery of the Pedido of `supplier` (a dict/obj with `id`, or None = "Sem fornecedor")."""
    body = {
        "supplier_id": str(supplier.id) if supplier is not None else None,
        "received": list(received),
        "missed": [str(each) for each in missed],
        **extra,
    }
    return await client.post(f"{BASE}/{purchase['id']}/deliveries", json=body, headers=headers)


def came(line_id, quantity: str = "2", unit: str | None = "kg", total: str = "70.00", **extra) -> dict:
    """A line of `received`: `unit` None leaves it out (a package line passes package_id)."""
    body = {"purchase_item_id": str(line_id), "quantity": quantity, "total_value": total, **extra}
    if unit is not None:
        body["unit"] = unit
    return body


def line_of(purchase: dict, name: str) -> dict:
    return next(each for each in purchase["items"] if each["item"]["name"] == name)


async def cancel_receipt(client, headers, purchase, line, *, reason="Entrada lançada por engano", password="Senha@2026"):
    return await client.post(
        f"{BASE}/{purchase['id']}/items/{line['id']}/cancel-receipt", json={"reason": reason, "password": password}, headers=headers
    )


async def correct(client, headers, purchase, line, *, quantity="2", unit="kg", total="64.00", reason="Valor da nota diferente", password="Senha@2026", **extra):
    body = {"quantity": quantity, "total_value": total, "reason": reason, "password": password, **extra}
    if unit is not None:
        body["unit"] = unit
    return await client.post(f"{BASE}/{purchase['id']}/items/{line['id']}/correct", json=body, headers=headers)


async def close(client, headers, purchase, reason="Resto não vem mais nesta compra"):
    return await client.post(f"{BASE}/{purchase['id']}/close", json={"reason": reason}, headers=headers)
