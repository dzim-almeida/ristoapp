"""Tables, constraints and the VD counter of the sales module (Sales 01 §10, cases 01 to 12)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.model import InventoryItem
from src.modules.recipes.database.model import Recipe
from src.modules.sales.constants import format_code
from src.modules.sales.database import repository
from src.modules.sales.database.model import (
    SaleColumnProfile,
    SalePosting,
    SalePostingLine,
    SalePostingProduct,
    SaleShortfallResolution,
)

pytestmark = pytest.mark.anyio

HASH = "a" * 64


async def _fails(db_session, factory) -> str:
    """The constraint that refused the write, inside a savepoint so the test goes on."""
    with pytest.raises(IntegrityError) as exc_info:
        async with db_session.begin_nested():
            await factory()
    return exc_info.value.orig.diag.constraint_name


def test_format_code():
    """Case 01."""
    assert [format_code(2026, 1), format_code(2026, 84), format_code(2026, 1000)] == [
        "VD-2026-001",
        "VD-2026-084",
        "VD-2026-1000",
    ]


async def test_the_counter_is_per_company_and_year(db_session, company_a, company_b):
    """Case 02."""
    numbers = [await repository.next_code_number(db_session, company_id=company_a.id, year=2026) for _ in range(3)]
    other = await repository.next_code_number(db_session, company_id=company_b.id, year=2026)
    next_year = await repository.next_code_number(db_session, company_id=company_a.id, year=2027)

    assert (numbers, other, next_year) == ([1, 2, 3], 1, 1)


async def test_a_rolled_back_transaction_gives_the_number_back(db_session, company_a):
    """Case 03."""
    await repository.next_code_number(db_session, company_id=company_a.id, year=2026)
    savepoint = await db_session.begin_nested()
    assert await repository.next_code_number(db_session, company_id=company_a.id, year=2026) == 2
    await savepoint.rollback()

    assert await repository.next_code_number(db_session, company_id=company_a.id, year=2026) == 2


async def test_the_code_is_unique_per_company(db_session, make_posting, company_b, admin_b):
    """Case 04."""
    await make_posting(code_year=2026, code_number=7)

    constraint = await _fails(db_session, lambda: make_posting(code_year=2026, code_number=7))
    await make_posting(company_b, created_by=admin_b[0].id, code_year=2026, code_number=7)

    assert constraint == "uq_sale_postings_company_code"


@pytest.mark.parametrize(
    ("columns", "constraint"),
    [
        ({"source": "file", "file_name": "a.csv", "file_size": 10, "uploaded_at": datetime.now(UTC)}, "ck_sale_postings_source_columns_consistent"),
        ({"file_hash": HASH}, "ck_sale_postings_source_columns_consistent"),
        ({"period_start": datetime(2026, 11, 10).date(), "period_end": datetime(2026, 11, 9).date()}, "ck_sale_postings_period_ordered"),
        ({"status": "reversed", "reversed_at": datetime.now(UTC)}, "ck_sale_postings_status_columns_consistent"),
        ({"reversed_at": datetime.now(UTC)}, "ck_sale_postings_status_columns_consistent"),
        ({"source": "file", "file_name": "a.csv", "file_size": 10, "file_hash": "XYZ", "uploaded_at": datetime.now(UTC)}, "ck_sale_postings_file_hash_format"),
    ],
)
async def test_posting_checks(db_session, make_posting, columns, constraint):
    """Case 05."""
    assert await _fails(db_session, lambda: make_posting(**columns)) == constraint


async def test_a_file_posting_and_a_reversed_one_pass(db_session, make_posting, admin_a):
    """Case 05 (the consistent shapes)."""
    file = await make_posting(source="file", file_name="a.csv", file_size=10, file_hash=HASH, uploaded_at=datetime.now(UTC))
    reversed_ = await make_posting(
        status="reversed", reversed_at=datetime.now(UTC), reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado"
    )

    assert (file.status, reversed_.status) == ("confirmed", "reversed")


@pytest.mark.parametrize(
    "columns",
    [
        {"total_units": Decimal(10), "covered_units": Decimal(11)},
        {"total_units": Decimal(10), "covered_units": Decimal(-1)},
        {"total_units": Decimal(10), "covered_units": Decimal(5), "total_revenue": Decimal("100.00"), "covered_revenue": Decimal("100.01")},
        {"total_units": Decimal(10), "covered_units": Decimal(5), "total_revenue": Decimal("100.00")},
    ],
)
async def test_coverage_checks(db_session, make_posting, columns):
    """Case 06."""
    assert await _fails(db_session, lambda: make_posting(**columns)) == "ck_sale_postings_coverage_valid"


@pytest.fixture
def add_product(db_session, company_a):
    async def factory(posting, **columns) -> SalePostingProduct:
        values = {
            "company_id": company_a.id,
            "posting_id": posting.id,
            "position": 1,
            "product_code": "001577",
            "product_key": "1577",
            "product_name": "Pizza Grande",
            "quantity": Decimal(2),
            "target_kind": "ignore",
        }
        product = SalePostingProduct(**(values | columns))
        db_session.add(product)
        await db_session.flush()
        return product

    return factory


@pytest.mark.parametrize(
    ("columns", "constraint"),
    [
        ({"target_kind": "recipe"}, "ck_sale_posting_products_target_consistent"),
        ({"target_kind": "ignore", "item_id": "item"}, "ck_sale_posting_products_target_consistent"),
        ({"quantity": Decimal(0)}, "ck_sale_posting_products_quantity_positive"),
        ({"product_key": None}, "ck_sale_posting_products_product_key_with_code"),
    ],
)
async def test_product_checks(db_session, make_posting, make_item, add_product, columns, constraint):
    """Case 07."""
    posting = await make_posting()
    if columns.get("item_id") == "item":
        columns = columns | {"item_id": (await make_item(name="Cerveja")).id}

    assert await _fails(db_session, lambda: add_product(posting, **columns)) == constraint


async def test_a_manual_product_has_no_code(db_session, make_posting, add_product):
    """Case 07 (revision 1): a manual product has neither code nor key."""
    product = await add_product(await make_posting(), product_code=None, product_key=None)

    assert product.product_key is None


@pytest.fixture
def add_line(db_session, company_a):
    async def factory(posting, item, **columns) -> SalePostingLine:
        values = {
            "company_id": company_a.id,
            "posting_id": posting.id,
            "item_id": item.id,
            "item_name": item.name,
            "requested": Decimal(1000),
            "posted": Decimal(1000),
            "shortfall": Decimal(0),
            "balance_after": Decimal(4000),
            "total_value": Decimal("10.00"),
        }
        line = SalePostingLine(**(values | columns))
        db_session.add(line)
        await db_session.flush()
        return line

    return factory


@pytest.mark.parametrize(
    ("columns", "constraint"),
    [
        ({"posted": Decimal(800), "shortfall": Decimal(100), "shortfall_reason": "NO_STOCK"}, "ck_sale_posting_lines_shortfall_is_the_rest"),
        ({"posted": Decimal(800), "shortfall": Decimal(200), "shortfall_reason": "NO_STOCK", "resolved_quantity": Decimal(201)}, "ck_sale_posting_lines_resolved_within_shortfall"),
        ({"posted": Decimal(800), "shortfall": Decimal(200)}, "ck_sale_posting_lines_shortfall_with_reason"),
        ({"balance_after": Decimal(-1)}, "ck_sale_posting_lines_balance_after_not_negative"),
        ({"shortfall_reason": "OTHER", "posted": Decimal(800), "shortfall": Decimal(200)}, "ck_sale_posting_lines_shortfall_reason_valid"),
    ],
)
async def test_line_checks(db_session, make_posting, make_item, add_line, columns, constraint):
    """Case 08."""
    posting, item = await make_posting(), await make_item(name="Farinha")

    assert await _fails(db_session, lambda: add_line(posting, item, **columns)) == constraint


async def test_one_line_per_item_in_a_posting(db_session, make_posting, make_item, add_line):
    """Case 09."""
    posting, item = await make_posting(), await make_item(name="Farinha")
    await add_line(posting, item)

    assert await _fails(db_session, lambda: add_line(posting, item)) == "uq_sale_posting_lines_posting_item"


async def test_one_link_per_key_and_company(db_session, make_link, company_b, admin_b):
    """Case 10."""
    await make_link(key="1577")

    constraint = await _fails(db_session, lambda: make_link(key="1577"))
    other = await make_link(company_b, key="1577", created_by=admin_b[0].id)

    assert constraint == "uq_sale_product_links_company_key"
    assert other.product_key == "1577"


async def test_one_column_profile_per_company(db_session, company_a, admin_a):
    """Case 11."""

    async def add():
        db_session.add(
            SaleColumnProfile(
                company_id=company_a.id, created_by=admin_a[0].id, code_column="codigo", name_column="nome", quantity_column="quantidade"
            )
        )
        await db_session.flush()

    await add()

    assert await _fails(db_session, add) == "uq_sale_column_profiles_company"


async def test_cascades_and_restricts(db_session, make_posting, make_item, make_recipe, add_line, add_product, company_a, admin_a):
    """Case 12."""
    item = await make_item(name="Farinha")
    recipe = await make_recipe("Pizza Grande")
    posting = await make_posting()
    line = await add_line(posting, item)
    await add_product(posting, target_kind="recipe", recipe_id=recipe.id, recipe_code=f"REC-{recipe.code_number:03d}", recipe_name=recipe.name)
    db_session.add(
        SaleShortfallResolution(
            company_id=company_a.id, created_by=admin_a[0].id, posting_line_id=line.id, quantity=Decimal(1), total_value=Decimal("0.01"), resolved_by_name="Admin A"
        )
    )
    await db_session.flush()

    item_refused = await _fails(db_session, lambda: db_session.execute(delete(InventoryItem).where(InventoryItem.id == item.id)))
    recipe_refused = await _fails(db_session, lambda: db_session.execute(delete(Recipe).where(Recipe.id == recipe.id)))
    await db_session.execute(delete(SalePosting).where(SalePosting.id == posting.id))

    assert item_refused.startswith("fk_sale_posting_lines")
    assert recipe_refused.startswith("fk_sale_posting_products")
    for model in (SalePostingProduct, SalePostingLine, SaleShortfallResolution):
        assert await db_session.scalar(select(func.count()).select_from(model)) == 0


async def test_the_dates_are_plain_dates(db_session, make_posting):
    """D5: the period carries only dates."""
    posting = await make_posting(period_start=(datetime.now(UTC) - timedelta(days=6)).date())

    await db_session.refresh(posting)
    assert (posting.period_end - posting.period_start).days == 6
