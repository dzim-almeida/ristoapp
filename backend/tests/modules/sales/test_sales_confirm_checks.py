"""The partial unique index of the posted file (Sales 06 §10, cases 23 to 25)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

pytestmark = pytest.mark.anyio

HASH = "c" * 64


def _file(**columns) -> dict:
    return {"source": "file", "file_name": "a.csv", "file_size": 10, "file_hash": HASH, "uploaded_at": datetime.now(UTC)} | columns


def _reversed(admin_a) -> dict:
    return {"status": "reversed", "reversed_at": datetime.now(UTC), "reversed_by": admin_a[0].id, "reversed_by_name": "Admin A", "reversal_reason": "Arquivo errado"}


async def test_two_confirmed_postings_of_the_same_file(db_session, make_posting):
    """Case 23."""
    await make_posting(**_file())

    with pytest.raises(IntegrityError) as raised:
        async with db_session.begin_nested():
            await make_posting(**_file())

    assert raised.value.orig.diag.constraint_name == "uq_sale_postings_company_file_hash"


async def test_what_the_index_allows(db_session, make_posting, admin_a, company_b, admin_b):
    """Case 24."""
    await make_posting(**_file(**_reversed(admin_a)))
    await make_posting(**_file())
    await make_posting()
    await make_posting()
    await make_posting(company_b, created_by=admin_b[0].id, **_file())


async def test_the_index_definition(db_session):
    """Case 25."""
    definition = await db_session.scalar(
        text("SELECT indexdef FROM pg_indexes WHERE indexname = 'uq_sale_postings_company_file_hash'")
    )

    assert "UNIQUE INDEX" in definition
    assert "WHERE" in definition and "'confirmed'" in definition and "file_hash IS NOT NULL" in definition
