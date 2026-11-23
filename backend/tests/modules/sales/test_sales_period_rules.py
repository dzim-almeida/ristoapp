"""Period rules and overlaps (Sales 04 §10, cases 01 to 12). today is fixed on 2026-11-18."""

from datetime import UTC, date, datetime

import pytest

from src.core.errors import AppError
from src.modules.sales.schemas.postings import PostingPeriodIn
from src.modules.sales.services.periods import find_overlaps, validate_period
from tests.modules.sales.conftest import a_date

pytestmark = pytest.mark.anyio

TODAY = date(2026, 11, 18)


def period(start: date, end: date) -> PostingPeriodIn:
    return PostingPeriodIn(period_start=start, period_end=end)


@pytest.mark.parametrize(
    ("start", "end"),
    [(a_date(10), a_date(16)), (a_date(18), a_date(18)), (a_date(17), a_date(19)), (date(2026, 8, 19), a_date(18))],
)
def test_valid_periods(start, end):
    """Cases 01, 02, 03 and 07."""
    validate_period(period(start, end), today=TODAY)


@pytest.mark.parametrize(
    ("start", "end", "code", "field"),
    [
        (a_date(16), a_date(10), "PERIOD_INVALID", "period_end"),
        (a_date(10), a_date(20), "PERIOD_INVALID", "period_end"),
        (a_date(20), a_date(20), "PERIOD_INVALID", "period_start"),
        (date(2026, 8, 18), a_date(18), "PERIOD_TOO_LONG", "period_end"),
        (a_date(18), date(2026, 8, 1), "PERIOD_INVALID", "period_end"),
    ],
)
def test_invalid_periods(start, end, code, field):
    """Cases 04, 05, 06, 08 and 09 (the first rule answers)."""
    with pytest.raises(AppError) as raised:
        validate_period(period(start, end), today=TODAY)

    assert (raised.value.code, raised.value.field) == (code, field)


@pytest.fixture
async def three_postings(make_posting):
    """Confirmed postings of 01–07/11, 08–14/11 and 15–21/11, confirmed in that order."""
    return [
        await make_posting(period_start=a_date(start), period_end=a_date(end), confirmed_at=datetime(2026, 11, end, 12, tzinfo=UTC))
        for start, end in ((1, 7), (8, 14), (15, 21))
    ]


async def test_overlaps_newest_first(db_session, company_a, three_postings):
    """Case 10."""
    found = await find_overlaps(db_session, company_id=company_a.id, period=period(a_date(10), a_date(16)))

    assert [overlap.posting_id for overlap in found] == [three_postings[2].id, three_postings[1].id]


async def test_overlap_edges(db_session, company_a, three_postings):
    """Case 11."""
    none = await find_overlaps(db_session, company_id=company_a.id, period=period(a_date(22), a_date(25)))
    one_day = await find_overlaps(db_session, company_id=company_a.id, period=period(a_date(14), a_date(14)))

    assert none == []
    assert [overlap.posting_id for overlap in one_day] == [three_postings[1].id]


async def test_reversed_and_other_companies_never_overlap(db_session, company_a, make_posting, admin_a, company_b, admin_b):
    """Case 12."""
    await make_posting(
        period_start=a_date(10), period_end=a_date(16), status="reversed", reversed_at=datetime.now(UTC),
        reversed_by=admin_a[0].id, reversed_by_name="Admin A", reversal_reason="Arquivo errado",
    )  # fmt: skip
    await make_posting(company_b, created_by=admin_b[0].id, period_start=a_date(10), period_end=a_date(16))

    assert await find_overlaps(db_session, company_id=company_a.id, period=period(a_date(10), a_date(16))) == []
