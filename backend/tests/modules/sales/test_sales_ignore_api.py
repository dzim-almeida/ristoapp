"""Ignore many products at once (Sales 16 §10)."""

import pytest
from sqlalchemy import func, select

from src.modules.sales.database.model import SaleProductLink
from tests.modules.sales import test_sales_pairing_api as pairing_api
from tests.modules.sales.conftest import SALES_URL

pytestmark = pytest.mark.anyio

IGNORE = f"{SALES_URL}/links/ignore"

# The menu and the four rows of Sales 03 §10, shared as fixtures
menu = pairing_api.menu
four_rows = pairing_api.four_rows
a_row = pairing_api.a_row
error = pairing_api.error


def ignore_body(rows: list[dict], *codes: str) -> dict:
    return {"rows": rows, "codes": list(codes)}


async def count_links(db_session) -> int:
    return await db_session.scalar(select(func.count()).select_from(SaleProductLink))


async def test_ignores_the_codes_without_a_link(client, as_admin, four_rows, db_session):
    """Case 01."""
    before = await count_links(db_session)

    response = await client.post(IGNORE, json=ignore_body(four_rows, "30", "40"), headers=as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["applied"] == 2
    counts = data["result"]["counts"]
    assert (counts["ignored"], counts["suggested"], counts["pending"]) == (3, 0, 0)
    assert await count_links(db_session) == before + 2


async def test_linked_codes_stay_as_they_are(client, as_admin, four_rows, menu, db_session):
    """Case 02 (D2)."""
    before = await count_links(db_session)

    response = await client.post(IGNORE, json=ignore_body(four_rows, "10", "20", "40"), headers=as_admin)

    data = response.json()["data"]
    assert data["applied"] == 1
    by_code = {product["code"]: product for product in data["result"]["products"]}
    assert by_code["10"]["status"] == "linked"
    assert by_code["10"]["link"]["recipe"]["id"] == str(menu["recipes"]["Parmegiana de Frango"].id)
    assert await count_links(db_session) == before + 1


async def test_codes_match_by_their_key(client, as_admin, four_rows, db_session):
    """Case 03."""
    response = await client.post(IGNORE, json=ignore_body(four_rows, "0040"), headers=as_admin)

    assert response.json()["data"]["applied"] == 1
    keys = set(await db_session.scalars(select(SaleProductLink.product_key)))
    assert "40" in keys


@pytest.mark.parametrize(
    "body",
    [
        ignore_body([a_row("1", "P")]),
        ignore_body([], "1"),
        ignore_body([a_row("1", "P")], *["1"] * 5001),
    ],
    ids=["no-codes", "no-rows", "too-many-codes"],
)
async def test_invalid_bodies(client, as_admin, body):
    """Case 04."""
    response = await client.post(IGNORE, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_a_code_out_of_the_rows_is_skipped(client, as_admin, db_session):
    """Case 04 (D6)."""
    response = await client.post(IGNORE, json=ignore_body([a_row("1", "P")], "99"), headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["applied"] == 0
    assert await count_links(db_session) == 0


async def test_duplicated_rows(client, as_admin):
    """Case 05."""
    body = ignore_body([a_row("001577", "PIZZA"), a_row("1577", "PIZZA G")], "1577")

    response = await client.post(IGNORE, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "IMPORT_DUPLICATED_CODES")


async def test_all_or_nothing(client, as_admin, four_rows, db_session, monkeypatch):
    """Case 06: the second write fails, the first one is undone."""
    from src.modules.sales import errors as sales_errors
    from src.modules.sales.database import repository

    original = repository.upsert_link
    calls = 0

    async def fails_on_the_second(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise sales_errors.link_target_invalid("code", "forced")
        return await original(*args, **kwargs)

    monkeypatch.setattr(repository, "upsert_link", fails_on_the_second)
    before = await count_links(db_session)

    response = await client.post(IGNORE, json=ignore_body(four_rows, "30", "40"), headers=as_admin)

    assert response.status_code == 422
    assert await count_links(db_session) == before


async def test_roles(client, as_stockist, as_cook):
    """Case 07."""
    body = ignore_body([a_row("1", "P")], "1")
    for headers in (as_stockist, as_cook):
        response = await client.post(IGNORE, json=body, headers=headers)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.post(IGNORE, json=body)).status_code == 401


async def test_tenants_are_isolated(client, as_admin_b, make_link, menu, db_session):
    """Case 08."""
    pizza = menu["recipes"]["Pizza Grande"]
    link_a = await make_link(key="1577", code="1577", target_kind="recipe", recipe_id=pizza.id)

    response = await client.post(IGNORE, json=ignore_body([a_row("1577", "PIZZA")], "1577"), headers=as_admin_b)

    assert response.json()["data"]["applied"] == 1
    await db_session.refresh(link_a)
    assert (link_a.target_kind, link_a.recipe_id) == ("recipe", pizza.id)
