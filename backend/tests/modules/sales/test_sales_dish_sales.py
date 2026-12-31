"""How much each dish sold inside a window of days, as the dashboard reads it (Sales 44 §10). The week of 9 to
15/11/2026, as in `test_sales_expected.py`; no case compares with today."""

from datetime import UTC, datetime
from decimal import Decimal as D

import pytest

from src.modules.sales.database.model import SalePostingProduct
from src.modules.sales.public import SalesWindow, get_dish_sales, get_posted_days
from tests.modules.sales.test_sales_expected import (  # noqa: F401
    WEEK,
    add_posting,
    close_day,
    day,
    declare,
    statements,
    window,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
async def pizza(make_recipe):
    return await make_recipe("Pizza")


@pytest.fixture
async def soda(make_item):
    return await make_item(name="Refrigerante", base_unit="un", unit="un", is_resale=True)


@pytest.fixture
def sell(db_session, add_posting):  # noqa: F811
    """A posting of days [start, end] with products: (target, quantity, {columns})."""

    async def factory(start: int, end: int, *products, company=None, **columns):
        posting = await add_posting(start, end, company=company, **columns)
        for position, (target, quantity, fields) in enumerate(products):
            kind = {"target_kind": "ignore"}
            if target is not None:
                is_item = hasattr(target, "is_resale")
                kind = {"target_kind": "resale_item", "item_id": target.id} if is_item else {"target_kind": "recipe", "recipe_id": target.id}
            values = {"product_name": getattr(target, "name", "Combo"), "quantity": D(quantity)} | kind | fields
            db_session.add(SalePostingProduct(company_id=posting.company_id, posting_id=posting.id, position=position, **values))
        await db_session.flush()
        return posting

    return factory


def cost(unit: str, menu: str | None = "50.00", *, missing: bool = False) -> dict:
    return {"unit_cost": D(unit), "menu_price": D(menu) if menu else None, "missing_cost": missing}


@pytest.fixture
def read(db_session, ctx):
    async def summary(of: SalesWindow = WEEK):
        return (await get_dish_sales(db_session, ctx, {"one": of}))["one"]

    return summary


async def test_a_dish_in_two_postings(read, sell, pizza):
    """Case 01."""
    await sell(0, 3, (pizza, "2", cost("10.00")))
    await sell(4, 6, (pizza, "3", cost("12.00", "60.00")))

    [dish] = (await read()).dishes

    assert (dish.recipe_id, dish.item_id, dish.sold) == (pizza.id, None, 5)
    assert (dish.costed_units, dish.cost_value, dish.menu_value) == (5, 56, 280)


async def test_a_dish_and_a_resale_item(read, sell, pizza, soda):
    """Case 02."""
    await sell(0, 6, (pizza, "1", cost("10.00")), (soda, "4", cost("3.45678912", None) | {"revenue": D("32.00")}))

    found = {dish.recipe_id or dish.item_id: dish for dish in (await read()).dishes}

    drink = found[soda.id]
    assert set(found) == {pizza.id, soda.id}
    assert (drink.recipe_id, drink.item_id, drink.sold, drink.menu_value) == (None, soda.id, 4, 0)
    assert (drink.cost_value, drink.priced_units, drink.revenue) == (D("13.82715648"), 4, 32)


async def test_the_same_week_twice(read, sell, pizza, declare):  # noqa: F811
    """Case 03: nothing until the pair is declared; then both."""
    first = await sell(0, 6, (pizza, "2", cost("10.00")))
    second = await sell(0, 6, (pizza, "2", cost("10.00")))
    pending = await read()
    await declare(first, second)

    assert pending.dishes is None
    assert [dish.sold for dish in (await read()).dishes] == [4]


@pytest.mark.parametrize("days", [(0, 5), (3, 9), None], ids=["a missing day", "a posting that crosses", "an empty window"])
async def test_days_that_cannot_be_compared(read, sell, pizza, days):
    """Case 04."""
    await sell(*(days or (0, 6)), (pizza, "2", cost("10.00")))

    found = await read(window(3, 2) if days is None else WEEK)

    assert (found.dishes, found.ignored_products, found.missing_cost_products) == (None, 0, 0)


async def test_a_day_without_sales(read, sell, pizza, close_day):  # noqa: F811
    """Case 05."""
    await sell(0, 5, (pizza, "2", cost("10.00")))
    await close_day(6)

    assert [dish.sold for dish in (await read()).dishes] == [2]


async def test_products_without_value(read, sell, pizza):
    """Case 06: the quantity counts; the revenue is only of the ones that have it."""
    await sell(0, 3, (pizza, "2", cost("10.00")))
    await sell(4, 6, (pizza, "1", cost("10.00") | {"revenue": D("45.00")}), revenue="45.00")

    [dish] = (await read()).dishes

    assert (dish.sold, dish.priced_units, dish.revenue) == (3, 1, 45)


async def test_a_sale_from_before_the_recorded_cost(read, sell, pizza):
    """Case 07."""
    await sell(0, 3, (pizza, "2", {}))
    await sell(4, 6, (pizza, "3", cost("12.00")))

    [dish] = (await read()).dishes

    assert (dish.sold, dish.costed_units, dish.cost_value, dish.menu_value) == (5, 3, 36, 150)


async def test_a_cost_with_something_missing(read, sell, pizza, soda):
    """Case 08: it is not a cost; each dish counts once."""
    await sell(0, 3, (pizza, "2", cost("4.00", missing=True)), (soda, "1", cost("0", None, missing=True)))
    await sell(4, 6, (pizza, "1", cost("4.00", missing=True)))

    found = await read()

    assert found.missing_cost_products == 2
    assert {(dish.costed_units, dish.cost_value, dish.menu_value) for dish in found.dishes} == {(0, 0, 0)}


async def test_ignored_products(read, sell, pizza):
    """Case 09: by the code of the register or, without one, by the name."""
    combo = (None, "1", {"product_code": "77", "product_key": "77"})
    await sell(0, 3, combo, (None, "1", {"product_name": "Taxa"}), (pizza, "1", cost("10.00")))
    await sell(4, 6, combo)

    found = await read()

    assert (found.ignored_products, len(found.dishes)) == (2, 1)


async def test_each_posting_in_its_window(db_session, ctx, sell, pizza):
    """Case 10."""
    await sell(0, 2, (pizza, "2", cost("10.00")))
    await sell(3, 6, (pizza, "5", cost("10.00")))

    found = await get_dish_sales(db_session, ctx, {"first": window(0, 2), "second": window(3, 6), "all": WEEK})

    assert {key: each.dishes[0].sold for key, each in found.items()} == {"first": 2, "second": 5, "all": 7}


async def test_a_cancelled_posting(read, sell, pizza, admin_a):
    """Case 11."""
    await sell(0, 6, (pizza, "2", cost("10.00")))
    await sell(
        0, 6, (pizza, "9", cost("10.00")), status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id,
        reversal_reason="Lançada duas vezes",
    )  # fmt: skip

    assert [dish.sold for dish in (await read()).dishes] == [2]


async def test_the_posted_days(db_session, ctx, sell, admin_a):
    """Case 12."""
    none = await get_posted_days(db_session, ctx)
    gone = {"status": "reversed", "reversed_at": datetime.now(UTC), "reversed_by": admin_a[0].id, "reversal_reason": "Errada"}
    await sell(0, 6, **gone)
    only_cancelled = await get_posted_days(db_session, ctx)
    await sell(1, 2)
    await sell(4, 5)

    assert (none, only_cancelled) == (None, None)
    assert await get_posted_days(db_session, ctx) == window(1, 5)


async def test_another_company_is_not_read(read, db_session, ctx, sell, company_b, admin_b, make_recipe):
    """Case 13."""
    theirs = await make_recipe("Pizza", company=company_b)
    await sell(0, 6, (theirs, "9", cost("10.00")), company=company_b, created_by=admin_b[0].id)

    assert (await read()).dishes is None  # their posting does not cover the days of A
    assert await get_posted_days(db_session, ctx) is None


async def test_the_queries_do_not_grow_with_the_windows(db_session, ctx, sell, pizza, declare, statements):  # noqa: F811
    """Case 14: at most four; without a window, or with empty ones only, none."""
    first = await sell(0, 6, (pizza, "2", cost("10.00")))
    await declare(first, await sell(0, 6, (pizza, "2", cost("10.00"))))

    statements.clear()
    one = await get_dish_sales(db_session, ctx, {0: WEEK})
    single = len(statements)
    statements.clear()
    many = await get_dish_sales(db_session, ctx, {n: WEEK if n % 2 else window(n % 7, 6) for n in range(30)})
    thirty = len(statements)
    statements.clear()
    assert await get_dish_sales(db_session, ctx, {}) == {}
    assert (await get_dish_sales(db_session, ctx, {0: window(3, 2)}))[0].dishes is None

    assert (single, thirty, len(statements)) == (4, 4, 0)
    assert one[0].dishes[0].sold == many[1].dishes[0].sold == 4
