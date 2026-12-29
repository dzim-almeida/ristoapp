"""Calls shared by the purchase list route tests (Purchasing 10)."""

import uuid
from datetime import date, timedelta

from src.modules.purchasing.services.purchase_list_calendar import local_today

LISTS = "/api/v1/purchasing/purchase-lists"


def today() -> date:
    return local_today("America/Sao_Paulo")


def body(*items, name: str = "Compra de hortifruti", frequency: str = "daily", **extra) -> dict:
    return {"name": name, "frequency": frequency, "item_ids": [str(item.id) for item in items], **extra}


async def create(client, headers, *items, **extra):
    return await client.post(LISTS, json=body(*items, **extra), headers=headers)


async def created(client, headers, *items, **extra) -> dict:
    response = await create(client, headers, *items, **extra)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def get(client, headers, list_id):
    return await client.get(f"{LISTS}/{list_id}", headers=headers)


async def patch(client, headers, purchase_list: dict, **fields):
    """PATCH with the token of `purchase_list` (a response `data`) unless the body brings one."""
    fields.setdefault("expected_updated_at", purchase_list["updated_at"])
    return await client.patch(f"{LISTS}/{purchase_list['id']}", json=fields, headers=headers)


def fields_of(response) -> list[str | None]:
    return [detail["field"] for detail in response.json()["error"]["details"]]


def ids(*items) -> list[str]:
    return [str(item.id) for item in items]


def tomorrow() -> date:
    return today() + timedelta(days=1)


def new_id() -> str:
    return str(uuid.uuid4())
