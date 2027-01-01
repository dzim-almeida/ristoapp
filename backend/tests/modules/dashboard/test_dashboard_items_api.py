"""GET /dashboard/items (Dashboard 03 §10). The days are the ones of `cycle_world.py`."""

import uuid
from decimal import Decimal as D

import pytest

from tests.item_replacement import recorded_statements
from tests.modules.dashboard.conftest import DASHBOARD_URL
from tests.modules.stock_count.cycle_world import confirm_sales_day, day, sales_on, switch_sales

pytestmark = pytest.mark.anyio

ITEMS_URL = f"{DASHBOARD_URL}/items"
AMOUNTS = {"Filé mignon": 400, "Costela": 100, "Acém": 60, "Fraldinha": 60, "Picanha": 30, "Cupim": 20}


@pytest.fixture(autouse=True)
def sales_off(monkeypatch):
    switch_sales(monkeypatch, False)


@pytest.fixture
async def world(items, make_item, write, close):
    """One cycle. Seven items in "Carnes"; the salt was left over (R$ -5) and the sauce made more than it lost."""
    for name in AMOUNTS:
        items[name] = await make_item(name=name, group_id=items["Carne"].group_id)
    await write(*((name, "start", "1000.00", 0) for name in (*AMOUNTS, "Carne", "Sal", "Molho")))
    await close(1)
    await write(
        *((name, "count", f"-{value}.00", 5) for name, value in AMOUNTS.items()), ("Carne", "count", "-10.00", 5),
        ("Costela", "buy", "700.00", 3), ("Sal", "count_surplus", "5.00", 5), ("Molho", "make", "90.00", 4), ("Molho", "read", "-115.00", 6),
    )  # fmt: skip
    await close(8)
    return items


@pytest.fixture
def read(client, as_admin):
    async def factory(**params) -> tuple[list[dict], dict]:
        response = await client.get(ITEMS_URL, params=params, headers=as_admin)
        assert response.status_code == 200, response.text
        return response.json()["data"], response.json()["meta"]

    return factory


def names(rows: list[dict]) -> list[str]:
    return [row["item"]["name"] for row in rows]


async def test_every_item_of_the_period(read, world):
    """Cases 01 and 06: the largest CMV first, a tie by the name and the item left over at the end."""
    rows, meta = await read()

    assert names(rows) == ["Filé mignon", "Costela", "Acém", "Fraldinha", "Picanha", "Molho", "Cupim", "Carne", "Sal"]
    assert (rows[0]["cmv"], rows[0]["cmv_percent"], rows[0]["group"]["name"]) == ("400.00", "57.1", "Carnes")
    assert (rows[-1]["cmv"], rows[-1]["cmv_percent"]) == ("-5.00", "-0.7")
    assert (rows[0]["item"]["id"], meta["total_items"]) == (str(world["Filé mignon"].id), 9)


async def test_the_open_group(get, read, world):
    """Cases 02 and 03, and §9: the items of a group add up to its row in GET /cmv."""
    groups = {row["group"]["name"]: row for row in (await get("/cmv"))["groups"]["rows"]}

    five, meta = await read(group_id=groups["Carnes"]["group"]["id"], page_size=5)
    [sauce], _ = await read(group_id=groups["Preparos"]["group"]["id"])

    assert (len(five), meta["total_items"], groups["Carnes"]["items"]) == (5, 7, 7)
    assert (sauce["produced_value"], sauce["left_value"], sauce["cmv"]) == ("90.00", "115.00", "25.00")
    assert five[0]["produced_value"] is None
    for group in groups.values():
        rows, _ = await read(group_id=group["group"]["id"])
        for field in ("opening_value", "purchases_value", "closing_value", "cmv"):
            assert sum(D(row[field]) for row in rows) == D(group[field])


@pytest.mark.parametrize("search", ["file", "FILÉ", "  mign "])
async def test_the_search(read, world, search):
    """Case 04."""
    rows, meta = await read(search=search)

    assert (names(rows), meta["total_items"]) == (["Filé mignon"], 1)


@pytest.mark.parametrize(
    ("sort", "first", "last"),
    [
        ("cmv", ["Sal", "Carne"], "Filé mignon"),
        ("-closing_value", ["Costela", "Sal"], "Filé mignon"),
        ("-purchases_value", ["Costela", "Acém", "Carne"], "Sal"),
        ("name", ["Acém", "Carne", "Costela"], "Sal"),
    ],
)
async def test_the_order(read, world, sort, first, last):
    """Case 05."""
    rows, _ = await read(sort=sort)

    assert names(rows)[: len(first)] == first
    assert names(rows)[-1] == last


async def test_the_next_page(read, world):
    """Case 07."""
    whole, _ = await read()
    pages = [(await read(page=page, page_size=4))[0] for page in (1, 2, 3)]

    assert [row for page in pages for row in page] == whole
    assert [len(page) for page in pages] == [4, 4, 1]


async def test_without_a_complete_cycle(read, world):
    """Case 08."""
    for params in ({"period": "open"}, {"period": "month", "month": "2020-01"}):
        assert await read(**params) == ([], {"page": 1, "page_size": 20, "total_items": 0, "total_pages": 0})


async def test_the_sales_are_not_read(client, as_admin, db_session, make_posting, read, world, monkeypatch):
    """The list has nothing of the sales: with the comparison on, the same rows and no query of theirs."""
    off = await read()
    switch_sales(monkeypatch, True)
    for closing in (await client.get(f"{DASHBOARD_URL}/periods", headers=as_admin)).json()["data"]["counts"]:
        await confirm_sales_day(client, as_admin, closing, 1 if closing["day"] == day(1).isoformat() else 8)
    await sales_on(db_session, make_posting, 2, 8)

    with recorded_statements() as statements:
        on = await read()

    assert on == off
    assert not [statement for statement in statements if "sale_" in statement]


async def test_another_company_and_the_roles(client, read, world, group_b, as_admin_b, as_stockist, as_cook):
    """Case 09."""
    for unknown in (group_b.id, uuid.uuid4()):
        assert (await read(group_id=str(unknown)))[0] == []
    assert (await client.get(ITEMS_URL, headers=as_admin_b)).json()["data"] == []
    assert [(await client.get(ITEMS_URL, headers=headers)).status_code for headers in (as_stockist, as_cook)] == [403, 403]


@pytest.mark.parametrize("params", [{"sort": "foo"}, {"page_size": 101}, {"group_id": "x"}, {"foo": "1"}])
async def test_a_wrong_parameter(client, as_admin, params):
    """Case 10."""
    assert (await client.get(ITEMS_URL, params=params, headers=as_admin)).status_code == 422
