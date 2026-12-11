"""Helpers and fixtures of the routine tests (Stock-Count 03), also used by the all-items routines."""

import pytest

from tests.modules.stock_count.conftest import STOCK_COUNT_URL


ROUTINES_URL = f"{STOCK_COUNT_URL}/routines"


def routine_body(groups, responsible, name: str = "Contagem diária", **extra) -> dict:
    return {
        "name": name,
        "default_responsible_id": str(responsible[0].id),
        "frequency": "daily",
        "scheduled_time": "08:00",
        "group_ids": [str(group.id) for group in groups],
        **extra,
    }


async def create(client, headers, payload) -> dict:
    response = await client.post(ROUTINES_URL, json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["data"]


@pytest.fixture
async def two_groups(make_group):
    return [await make_group("Câmara fria"), await make_group("Secos")]
