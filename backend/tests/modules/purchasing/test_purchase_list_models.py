"""Constraints of the purchase list tables and of the origin of the purchase (Purchasing 10 §10, cases 46 to 53)."""


import pytest
from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError

from src.modules.purchasing.database.model import PurchaseList, PurchaseListItem

pytestmark = pytest.mark.anyio


async def _fails(db_session, factory) -> str:
    """The constraint that refused the write, inside a savepoint so the test goes on."""
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            await factory()
    return exc_info.value.orig.diag.constraint_name


@pytest.fixture
async def flour(make_item):
    return await make_item(name="Farinha")


@pytest.mark.parametrize(
    ("columns", "constraint"),
    [
        ({"frequency": "weekly", "weekdays": None}, "ck_purchase_lists_weekdays_match"),
        ({"frequency": "daily", "weekdays": [1]}, "ck_purchase_lists_weekdays_match"),
        ({"frequency": "weekly", "weekdays": [8]}, "ck_purchase_lists_weekdays_match"),
        ({"frequency": "monthly", "weekdays": None, "month_day": 0}, "ck_purchase_lists_month_day_match"),
        ({"frequency": "monthly", "weekdays": None, "month_day": None}, "ck_purchase_lists_month_day_match"),
        ({"name": ""}, "ck_purchase_lists_name_not_blank"),
    ],
)
async def test_an_incoherent_calendar_is_refused(db_session, make_purchase_list, columns, constraint):
    """Case 46."""
    assert await _fails(db_session, lambda: make_purchase_list(**columns)) == constraint


@pytest.mark.parametrize(
    ("columns", "constraint"),
    [
        ({"status": "paused"}, "ck_purchase_lists_status_valid"),
        ({"frequency": "yearly", "weekdays": None}, "ck_purchase_lists_frequency_valid"),
    ],
)
async def test_status_and_frequency_outside_the_values_are_refused(db_session, make_purchase_list, columns, constraint):
    """Case 47."""
    assert await _fails(db_session, lambda: make_purchase_list(**columns)) == constraint


async def test_an_item_of_another_company_cannot_enter_a_list(db_session, make_purchase_list, make_item, company_b):
    """Case 48 (composite foreign key)."""
    purchase_list = await make_purchase_list()
    foreign = await make_item(company_b, name="Alheio")

    async def attach():
        db_session.add(
            PurchaseListItem(company_id=purchase_list.company_id, list_id=purchase_list.id, position=0, item_id=foreign.id)
        )
        await db_session.flush()

    assert await _fails(db_session, attach) == "fk_purchase_list_items_item_inventory_items"


async def test_the_same_item_or_position_twice_is_refused(db_session, make_purchase_list, flour, make_item):
    """Case 49."""
    other = await make_item(name="Tomate")
    purchase_list = await make_purchase_list(items=[flour])

    async def add(item, position):
        db_session.add(
            PurchaseListItem(company_id=purchase_list.company_id, list_id=purchase_list.id, position=position, item_id=item.id)
        )
        await db_session.flush()

    assert await _fails(db_session, lambda: add(flour, 1)) == "uq_purchase_list_items_list_item"
    assert await _fails(db_session, lambda: add(other, 0)) == "uq_purchase_list_items_list_position"


async def test_a_purchase_with_an_origin_needs_the_name_copy(db_session, make_purchase_list, make_purchase):
    """Case 50."""
    purchase_list = await make_purchase_list()

    assert await _fails(db_session, lambda: make_purchase(source_list_id=purchase_list.id)) == "ck_purchases_source_list_copy"


async def test_a_purchase_cannot_point_to_a_list_of_another_company(
    db_session, make_purchase_list, make_purchase, company_b, admin_b
):
    """Case 51 (composite foreign key)."""
    theirs = await make_purchase_list(company_b, user=admin_b, name="Dela")

    async def make():
        return await make_purchase(source_list_id=theirs.id, source_list_name="Dela")

    assert await _fails(db_session, make) == "fk_purchases_source_list_purchase_lists"


async def test_a_list_with_a_purchase_pointing_to_it_is_restricted(db_session, make_purchase_list, make_purchase):
    """Case 52: deleted only after the origin is cleared."""
    purchase_list = await make_purchase_list()
    purchase = await make_purchase(source_list_id=purchase_list.id, source_list_name=purchase_list.name)

    async def remove():
        await db_session.execute(delete(PurchaseList).where(PurchaseList.id == purchase_list.id))

    assert await _fails(db_session, remove) == "fk_purchases_source_list_purchase_lists"
    await db_session.execute(update(type(purchase)).where(type(purchase).id == purchase.id).values(source_list_id=None))
    await remove()


async def test_a_purchase_cannot_be_expired(db_session, make_purchase):
    """Case 53: the CHECK of the Purchasing 01 stays (its case 06 is unchanged)."""
    assert await _fails(db_session, lambda: make_purchase(status="expired")) in {"ck_purchases_status_valid", "ck_purchases_status_columns"}
