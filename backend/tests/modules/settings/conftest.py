"""Fixtures of the settings module tests: companies, members and access tokens of the team tests."""

import logging

import pytest

from tests.modules.team.conftest import bearer, create_company, create_member

__all__ = ["bearer", "create_company", "create_member"]


@pytest.fixture
async def company_a(db_session):
    return await create_company(db_session, "Trattoria A")


@pytest.fixture
async def company_b(db_session):
    return await create_company(db_session, "Bistro B")


@pytest.fixture
async def admin_a(db_session, company_a):
    user, _ = await create_member(db_session, company_a, name="Carlos André", role="admin")
    return user


@pytest.fixture
def as_admin(admin_a, company_a) -> dict[str, str]:
    return bearer(admin_a, company_a, "admin")


@pytest.fixture
def settings_logs(caplog):
    """The settings logger does not propagate to the root handler used by caplog."""
    caplog.set_level(logging.INFO)
    logger = logging.getLogger("src.modules.settings")
    logger.addHandler(caplog.handler)
    yield caplog
    logger.removeHandler(caplog.handler)
