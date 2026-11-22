"""Undo many links at once (Sales 18 §10)."""

import pytest
from sqlalchemy import func, select

from src.modules.sales.database.model import SaleProductLink
from tests.modules.sales import test_sales_pairing_api as pairing_api
from tests.modules.sales.conftest import SALES_URL

pytestmark = pytest.mark.anyio

UNDO = f"{SALES_URL}/links/undo"

# The menu and the four rows of Sales 03 §10, shared as fixtures
menu = pairing_api.menu
four_rows = pairing_api.four_rows
a_row = pairing_api.a_row
error = pairing_api.error


def undo_body(rows: list[dict], *codes: str) -> dict:
    return {"rows": rows, "codes": list(codes)}


async def count_links(db_session) -> int:
    return await db_session.scalar(select(func.count()).select_from(SaleProductLink))


async def test_undoes_linked_and_ignored_codes(client, as_admin, four_rows, db_session):
    """Case 01."""
    response = await client.post(UNDO, json=undo_body(four_rows, "10", "20"), headers=as_admin)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["applied"] == 2
    assert (data["result"]["counts"]["linked"], data["result"]["counts"]["ignored"]) == (0, 0)
    assert await count_links(db_session) == 0


async def test_an_undone_product_gets_its_suggestion_back(client, as_admin, four_rows):
    """Case 02 (D4)."""
    response = await client.post(UNDO, json=undo_body(four_rows, "10"), headers=as_admin)

    by_code = {product["code"]: product for product in response.json()["data"]["result"]["products"]}
    assert by_code["10"]["status"] == "suggested"
    assert by_code["10"]["suggestion"]["kind"] == "recipe"


async def test_codes_without_a_link_are_skipped(client, as_admin, four_rows, db_session):
    """Case 03 (D3)."""
    response = await client.post(UNDO, json=undo_body(four_rows, "30", "40", "99"), headers=as_admin)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["applied"] == 0
    assert await count_links(db_session) == 2


async def test_codes_match_by_their_key(client, as_admin, four_rows):
    """Case 04."""
    response = await client.post(UNDO, json=undo_body(four_rows, "0020"), headers=as_admin)

    assert response.json()["data"]["applied"] == 1


@pytest.mark.parametrize(
    "body",
    [undo_body([a_row("1", "P")]), undo_body([], "1"), undo_body([a_row("1", "P")], *["1"] * 5001)],
    ids=["no-codes", "no-rows", "too-many-codes"],
)
async def test_invalid_bodies(client, as_admin, body):
    """Case 05."""
    response = await client.post(UNDO, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "VALIDATION_ERROR")


async def test_duplicated_rows_undo_nothing(client, as_admin, make_link, db_session):
    """Case 06."""
    await make_link(key="1577", code="1577")
    body = undo_body([a_row("001577", "PIZZA"), a_row("1577", "PIZZA G")], "1577")

    response = await client.post(UNDO, json=body, headers=as_admin)

    assert (response.status_code, error(response)["code"]) == (422, "IMPORT_DUPLICATED_CODES")
    assert await count_links(db_session) == 1


async def test_all_or_nothing(client, as_admin, four_rows, db_session, monkeypatch):
    """Case 07: the second delete fails, the first one is undone."""
    from src.modules.sales import errors as sales_errors
    from src.modules.sales.database import repository

    original = repository.delete_link
    calls = 0

    async def fails_on_the_second(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise sales_errors.link_not_found()
        return await original(*args, **kwargs)

    monkeypatch.setattr(repository, "delete_link", fails_on_the_second)

    response = await client.post(UNDO, json=undo_body(four_rows, "10", "20"), headers=as_admin)

    assert response.status_code == 404
    assert await count_links(db_session) == 2


async def test_roles(client, as_stockist, as_cook):
    """Case 08."""
    body = undo_body([a_row("1", "P")], "1")
    for headers in (as_stockist, as_cook):
        response = await client.post(UNDO, json=body, headers=headers)
        assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
    assert (await client.post(UNDO, json=body)).status_code == 401


async def test_tenants_are_isolated(client, as_admin_b, make_link, db_session):
    """Case 09."""
    await make_link(key="1577", code="1577")

    response = await client.post(UNDO, json=undo_body([a_row("1577", "PIZZA")], "1577"), headers=as_admin_b)

    assert response.json()["data"]["applied"] == 0
    assert await count_links(db_session) == 1
