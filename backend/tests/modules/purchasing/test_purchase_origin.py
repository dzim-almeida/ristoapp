"""The origin of a purchase: the list it came from (Purchasing 11 §10, cases 01 to 14)."""

import asyncio
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from src.main import app
from src.modules.purchasing.database.model import Purchase, PurchaseCounter
from tests.modules.inventory.conftest import error
from tests.modules.purchasing.purchase_helpers import BASE, create, created, get, line, patch
from tests.modules.purchasing.purchase_list_helpers import LISTS
from tests.modules.stock_count.conftest import committed_item

pytestmark = pytest.mark.anyio


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")


async def test_create_with_the_origin_copies_the_name_of_the_list(client, as_admin, make_purchase_list):
    """Case 01."""
    purchase_list = await make_purchase_list(name="Hortifruti")

    data = await created(client, as_admin, source_list_id=str(purchase_list.id))

    assert data["source_list"] == {"id": str(purchase_list.id), "name": "Hortifruti"}


async def test_create_without_the_origin_has_none(client, as_admin):
    """Case 02."""
    assert (await created(client, as_admin))["source_list"] is None


async def test_create_with_origin_and_lines(client, as_admin, flour, make_purchase_list):
    """Case 03."""
    purchase_list = await make_purchase_list(items=[flour])

    data = await created(client, as_admin, line(flour), source_list_id=str(purchase_list.id))

    assert (len(data["items"]), data["source_list"]["name"]) == (1, purchase_list.name)


async def test_an_unknown_list_is_refused_and_nothing_is_written(client, as_admin, db_session):
    """Case 04."""
    response = await create(client, as_admin, source_list_id=str(uuid.uuid4()))

    assert response.status_code == 404
    assert (error(response)["code"], error(response)["field"]) == ("PURCHASE_LIST_NOT_FOUND", "source_list_id")
    assert await db_session.scalar(select(func.count()).select_from(Purchase)) == 0
    assert await db_session.scalar(select(func.count()).select_from(PurchaseCounter)) == 0
    assert (await created(client, as_admin))["code"] == "CP-0001"


async def test_a_list_of_another_company_is_refused_the_same_way(client, as_admin, make_purchase_list, company_b, admin_b):
    """Case 05."""
    theirs = await make_purchase_list(company_b, user=admin_b, name="Dela")

    response = await create(client, as_admin, source_list_id=str(theirs.id))

    assert (response.status_code, error(response)["code"], error(response)["field"]) == (
        404, "PURCHASE_LIST_NOT_FOUND", "source_list_id",
    )  # fmt: skip


async def test_an_inactive_list_can_be_the_origin(client, as_admin, make_purchase_list):
    """Case 06."""
    purchase_list = await make_purchase_list(status="inactive")

    response = await create(client, as_admin, source_list_id=str(purchase_list.id))

    assert response.status_code == 201


async def test_patch_does_not_take_the_origin(client, as_admin, make_purchase_list):
    """Case 07."""
    purchase_list = await make_purchase_list()
    other = await make_purchase_list(name="Outra")
    data = await created(client, as_admin, source_list_id=str(purchase_list.id))

    response = await patch(client, as_admin, data, source_list_id=str(other.id))

    assert response.status_code == 422
    assert (await get(client, as_admin, data["id"])).json()["data"]["source_list"]["id"] == str(purchase_list.id)


async def test_detail_and_page_show_the_same_origin(client, as_admin, make_purchase_list):
    """Case 08."""
    purchase_list = await make_purchase_list(name="Hortifruti")
    data = await created(client, as_admin, source_list_id=str(purchase_list.id))
    await created(client, as_admin)

    page = (await client.get(BASE, params={"status": "draft"}, headers=as_admin)).json()["data"]
    by_id = {row["id"]: row for row in page}

    assert by_id[data["id"]]["source_list"] == data["source_list"] == {"id": str(purchase_list.id), "name": "Hortifruti"}
    assert sorted(str(row["source_list"]) for row in page).count("None") == 1


async def test_renaming_the_list_keeps_the_copied_name(client, as_admin, make_purchase_list, db_session):
    """Case 09."""
    purchase_list = await make_purchase_list(name="Hortifruti")
    data = await created(client, as_admin, source_list_id=str(purchase_list.id))
    purchase_list.name = "Renomeada"
    await db_session.flush()

    assert (await get(client, as_admin, data["id"])).json()["data"]["source_list"]["name"] == "Hortifruti"


async def test_deleting_the_list_leaves_the_name_without_id(client, as_admin, make_purchase_list):
    """Case 10."""
    purchase_list = await make_purchase_list(name="Hortifruti")
    data = await created(client, as_admin, source_list_id=str(purchase_list.id))

    assert (await client.delete(f"{LISTS}/{purchase_list.id}", headers=as_admin)).status_code == 204

    detail = (await get(client, as_admin, data["id"])).json()["data"]
    page = (await client.get(BASE, params={"status": "draft"}, headers=as_admin)).json()["data"]
    assert detail["source_list"] == {"id": None, "name": "Hortifruti"}
    assert page[0]["source_list"] == {"id": None, "name": "Hortifruti"}


async def test_one_list_originates_several_purchases(client, as_admin, make_purchase_list):
    """Case 11."""
    purchase_list = await make_purchase_list()

    first = await created(client, as_admin, source_list_id=str(purchase_list.id))
    second = await created(client, as_admin, source_list_id=str(purchase_list.id))

    assert (first["code"], second["code"]) == ("CP-0001", "CP-0002")


async def test_the_page_keeps_its_number_of_queries(client, as_admin, make_purchase_list, count_queries):
    """Case 12: 1 and 20 purchases, with and without origin."""
    purchase_list = await make_purchase_list()
    await created(client, as_admin, source_list_id=str(purchase_list.id))
    with count_queries() as one:
        assert len((await client.get(BASE, params={"status": "draft"}, headers=as_admin)).json()["data"]) == 1
    for number in range(19):
        await created(client, as_admin, **({"source_list_id": str(purchase_list.id)} if number % 2 else {}))
    with count_queries() as twenty:
        assert len((await client.get(BASE, params={"status": "draft", "page_size": 20}, headers=as_admin)).json()["data"]) == 20

    assert len(one) == len(twenty)


async def test_creating_while_the_list_is_deleted_never_gives_500(committed_purchasing_company):
    """Case 13: either the purchase is born and the deletion clears its origin, or the POST answers 404."""
    company = committed_purchasing_company
    item = await committed_item(company, "Farinha origem")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        made = await client.post(
            LISTS,
            json={"name": "Corrida", "frequency": "daily", "item_ids": [str(item.id)]},
            headers=company["admin"],
        )
        list_id = made.json()["data"]["id"]

        post, delete = await asyncio.gather(
            client.post(BASE, json={"name": "Compra", "source_list_id": list_id}, headers=company["admin"]),
            client.delete(f"{LISTS}/{list_id}", headers=company["admin"]),
        )

    assert delete.status_code == 204
    assert post.status_code in (201, 404), post.text
    if post.status_code == 201:
        assert post.json()["data"]["source_list"]["id"] is None or post.json()["data"]["source_list"]["name"] == "Corrida"


async def test_the_cook_cannot_create_a_purchase(client, as_cook):
    """Case 14."""
    response = await create(client, as_cook)

    assert (response.status_code, error(response)["code"]) == (403, "FORBIDDEN_ROLE")
