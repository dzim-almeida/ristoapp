"""Helpers and fixtures of the group tests (Stock-Count 02)."""

import pytest

from tests.modules.stock_count.conftest import STOCK_COUNT_URL


GROUPS_URL = f"{STOCK_COUNT_URL}/groups"


@pytest.fixture
async def items(make_item):
    """Three active items of company A, in name order."""
    return [await make_item(name=name) for name in ("Arroz", "Feijão", "Milho")]


def body(items, name: str = "Câmara fria", **extra) -> dict:
    return {"name": name, "item_ids": [str(item.id) for item in items], **extra}


async def create(client, headers, payload) -> dict:
    response = await client.post(GROUPS_URL, json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]
