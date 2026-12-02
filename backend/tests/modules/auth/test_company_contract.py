"""Auth 18: company profile in the auth public contract, used by the settings module."""

import dataclasses
import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth import public
from src.modules.auth.database.model import Company

pytestmark = pytest.mark.anyio

PAST = datetime(2026, 1, 1, tzinfo=UTC)

ADDRESS_COLUMNS = {
    "address_zip_code": "63500000",
    "address_street": "Rua Floriano Peixoto",
    "address_number": "120",
    "address_complement": "Sala 2",
    "address_district": "Centro",
    "address_city": "Iguatu",
    "address_state": "CE",
}

NEW_ADDRESS = public.CompanyAddress(
    zip_code="01310100",
    street="Avenida Paulista",
    number="1000",
    complement=None,
    district="Bela Vista",
    city="São Paulo",
    state="SP",
)


async def _company(session: AsyncSession, **overrides) -> Company:
    values = {
        "corporate_name": "La Piazza Restaurante Ltda.",
        "trade_name": "La Piazza",
        "document": "12345678000195",
        "phone": "8835811234",
        **ADDRESS_COLUMNS,
    }
    company = Company(**{**values, **overrides})
    session.add(company)
    await session.flush()
    return company


def _changes(**overrides) -> public.CompanyChanges:
    values = {
        "corporate_name": "La Piazza Restaurante Ltda.",
        "trade_name": "La Piazza",
        "phone": "8835811234",
        "address": public.CompanyAddress(
            zip_code="63500000",
            street="Rua Floriano Peixoto",
            number="120",
            complement="Sala 2",
            district="Centro",
            city="Iguatu",
            state="CE",
        ),
    }
    return public.CompanyChanges(**{**values, **overrides})


async def _forbid_commit(session: AsyncSession, monkeypatch) -> None:
    async def no_commit():
        raise AssertionError("the public contract must not commit")

    monkeypatch.setattr(session, "commit", no_commit)


async def test_get_company_returns_info_with_address(db_session):
    """Auth 18 · case 22."""
    company = await _company(db_session)

    info = await public.get_company(db_session, company.id)

    assert info == public.CompanyInfo(
        id=company.id,
        corporate_name="La Piazza Restaurante Ltda.",
        trade_name="La Piazza",
        display_name="La Piazza",
        document="12345678000195",
        phone="8835811234",
        address=public.CompanyAddress(
            zip_code="63500000",
            street="Rua Floriano Peixoto",
            number="120",
            complement="Sala 2",
            district="Centro",
            city="Iguatu",
            state="CE",
        ),
    )
    assert await public.get_company(db_session, uuid.uuid4()) is None


async def test_update_company_replaces_every_field_without_commit(db_session, monkeypatch):
    """Auth 18 · case 23."""
    company = await _company(db_session)
    await _forbid_commit(db_session, monkeypatch)

    result = await public.update_company(
        db_session,
        company.id,
        public.CompanyChanges(
            corporate_name="Piazza Alimentos S.A.",
            trade_name="Piazza Nova",
            phone="11987654321",
            address=NEW_ADDRESS,
        ),
    )

    assert result is not None
    assert result.before.trade_name == "La Piazza"
    assert result.after == public.CompanyInfo(
        id=company.id,
        corporate_name="Piazza Alimentos S.A.",
        trade_name="Piazza Nova",
        display_name="Piazza Nova",
        document="12345678000195",
        phone="11987654321",
        address=NEW_ADDRESS,
    )
    stored = await db_session.scalar(
        select(Company.address_city).where(Company.id == company.id)
    )
    assert stored == "São Paulo"  # flushed in the caller's transaction


async def test_update_company_lists_only_changed_fields(db_session):
    """Auth 18 · case 24."""
    company = await _company(db_session)

    result = await public.update_company(db_session, company.id, _changes(trade_name="Piazza"))

    assert result.changed_fields == ("trade_name",)

    moved = dataclasses.replace(_changes().address, city="Crato")
    result = await public.update_company(
        db_session, company.id, _changes(trade_name="Piazza", address=moved)
    )

    assert result.changed_fields == ("address.city",)


async def test_update_company_without_changes_does_not_write(db_session):
    """Auth 18 · case 24."""
    company = await _company(db_session, updated_at=PAST)

    result = await public.update_company(db_session, company.id, _changes())

    assert result.changed_fields == ()
    assert result.before == result.after
    await db_session.refresh(company)
    assert company.updated_at == PAST


async def test_update_company_clears_trade_name(db_session):
    """Auth 18 · case 25."""
    company = await _company(db_session)

    result = await public.update_company(db_session, company.id, _changes(trade_name=None))

    assert result.after.trade_name is None
    assert result.after.display_name == "La Piazza Restaurante Ltda."
    assert result.changed_fields == ("trade_name",)


async def test_update_company_clears_address(db_session):
    """Auth 18 · case 26."""
    company = await _company(db_session)

    result = await public.update_company(db_session, company.id, _changes(address=None))

    assert result.after.address is None
    await db_session.refresh(company)
    assert all(getattr(company, column) is None for column in ADDRESS_COLUMNS)


async def test_inactive_company_is_readable_but_not_updatable(db_session):
    """Auth 18 · case 27."""
    company = await _company(db_session, is_active=False)

    assert (await public.get_company(db_session, company.id)) is not None
    assert await public.update_company(db_session, company.id, _changes(trade_name="X")) is None
