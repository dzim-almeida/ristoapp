"""Settings 01: parameters in force, read by other modules through the public contract."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from src.modules.settings import public
from src.modules.settings.constants import DEFAULT_PARAMETERS
from src.modules.settings.database.model import ParameterVersion

pytestmark = pytest.mark.anyio

NOV_1 = datetime(2026, 11, 1, tzinfo=UTC)
DEC_1 = datetime(2026, 12, 1, tzinfo=UTC)


def version(company, admin, effective_from: datetime, markup: str) -> ParameterVersion:
    return ParameterVersion(
        company_id=company.id,
        created_by=admin.id,
        created_by_name=admin.name,
        effective_from=effective_from,
        cmv_profitable_below=Decimal("28.00"),
        cmv_alert_above=Decimal("35.00"),
        margin_critical_below=Decimal("20.00"),
        margin_target_above=Decimal("40.00"),
        default_markup=Decimal(markup),
        critical_stock_percent=50,
        expiring_soon_hours=24,
    )


async def test_get_parameters_without_version_returns_defaults(db_session, company_a):
    """Settings 01 · case 23."""
    parameters = await public.get_parameters(db_session, company_a.id)

    assert parameters == DEFAULT_PARAMETERS
    assert parameters.effective_from is None


async def test_get_parameters_returns_the_newest_version_in_force(db_session, company_a, admin_a):
    """Settings 01 · case 24."""
    db_session.add_all(
        [
            version(company_a, admin_a, NOV_1, "3.00"),
            version(company_a, admin_a, DEC_1, "3.50"),
            version(company_a, admin_a, datetime.now(UTC) + timedelta(days=1), "9.99"),  # future
        ]
    )
    await db_session.flush()

    parameters = await public.get_parameters(db_session, company_a.id)

    assert (parameters.default_markup, parameters.effective_from) == (Decimal("3.50"), DEC_1)


async def test_get_parameters_at_a_past_moment(db_session, company_a, admin_a):
    """Settings 01 · case 25."""
    db_session.add_all(
        [version(company_a, admin_a, NOV_1, "3.00"), version(company_a, admin_a, DEC_1, "3.50")]
    )
    await db_session.flush()

    mid_november = await public.get_parameters_at(db_session, company_a.id, datetime(2026, 11, 15, tzinfo=UTC))
    october = await public.get_parameters_at(db_session, company_a.id, datetime(2026, 10, 15, tzinfo=UTC))

    assert mid_november.default_markup == Decimal("3.00")
    assert october == DEFAULT_PARAMETERS


async def test_get_parameters_of_another_company_ignores_the_first(
    db_session, company_a, company_b, admin_a
):
    """Settings 01 · case 26."""
    db_session.add(version(company_a, admin_a, NOV_1, "3.00"))
    await db_session.flush()

    assert await public.get_parameters(db_session, company_b.id) == DEFAULT_PARAMETERS


def test_defaults_match_the_current_constants():
    """Settings 01 · case 27."""
    from src.modules.inventory.constants import CRITICAL_RATIO, EXPIRING_SOON_HOURS
    from src.modules.recipes.constants import (
        DEFAULT_MARKUP,
        HEALTH_ALERT_ABOVE,
        HEALTH_PROFITABLE_BELOW,
        MARGIN_CRITICAL_BELOW,
        MARGIN_TARGET_ABOVE,
    )

    assert DEFAULT_PARAMETERS.default_markup == DEFAULT_MARKUP
    assert DEFAULT_PARAMETERS.cmv_profitable_below == HEALTH_PROFITABLE_BELOW
    assert DEFAULT_PARAMETERS.cmv_alert_above == HEALTH_ALERT_ABOVE
    assert DEFAULT_PARAMETERS.margin_critical_below == MARGIN_CRITICAL_BELOW
    assert DEFAULT_PARAMETERS.margin_target_above == MARGIN_TARGET_ABOVE
    assert DEFAULT_PARAMETERS.critical_stock_percent == CRITICAL_RATIO * 100
    assert DEFAULT_PARAMETERS.expiring_soon_hours == EXPIRING_SOON_HOURS
