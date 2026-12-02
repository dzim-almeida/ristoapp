"""Company profile functions of the auth public contract, used by the settings module (Auth 18)."""

import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database import repository
from src.modules.auth.database.model import Company


@dataclass(frozen=True, slots=True)
class CompanyAddress:
    zip_code: str
    street: str
    number: str
    complement: str | None
    district: str
    city: str
    state: str


@dataclass(frozen=True, slots=True)
class CompanyInfo:
    id: uuid.UUID
    corporate_name: str
    trade_name: str | None
    display_name: str
    document: str | None
    phone: str | None
    address: CompanyAddress | None


@dataclass(frozen=True, slots=True)
class CompanyChanges:
    """The whole editable form (decision 37): every field is replaced, None clears it."""

    corporate_name: str
    trade_name: str | None
    phone: str | None
    address: CompanyAddress | None


@dataclass(frozen=True, slots=True)
class CompanyUpdate:
    before: CompanyInfo
    after: CompanyInfo
    changed_fields: tuple[str, ...]  # e.g. ("trade_name", "address.city"), for the history


_ADDRESS_PARTS = ("zip_code", "street", "number", "complement", "district", "city", "state")


def _address_of(company: Company) -> CompanyAddress | None:
    # The address_complete constraint keeps the parts all set or all empty
    if company.address_zip_code is None:
        return None
    return CompanyAddress(**{part: getattr(company, f"address_{part}") for part in _ADDRESS_PARTS})


def _info_of(company: Company) -> CompanyInfo:
    return CompanyInfo(
        id=company.id,
        corporate_name=company.corporate_name,
        trade_name=company.trade_name,
        display_name=company.display_name,
        document=company.document,
        phone=company.phone,
        address=_address_of(company),
    )


def _columns_of(changes: CompanyChanges) -> dict[str, str | None]:
    columns: dict[str, str | None] = {
        "corporate_name": changes.corporate_name,
        "trade_name": changes.trade_name,
        "phone": changes.phone,
    }
    for part in _ADDRESS_PARTS:
        columns[f"address_{part}"] = (
            None if changes.address is None else getattr(changes.address, part)
        )
    return columns


def _field_name(column: str) -> str:
    """address_city -> address.city: the name the history and the API use."""
    return f"address.{column.removeprefix('address_')}" if column.startswith("address_") else column


async def get_company(session: AsyncSession, company_id: uuid.UUID) -> CompanyInfo | None:
    """Read the profile. An inactive company is still readable."""
    company = await repository.get_company(session, company_id)
    return None if company is None else _info_of(company)


async def update_company(
    session: AsyncSession, company_id: uuid.UUID, changes: CompanyChanges
) -> CompanyUpdate | None:
    """Locks the row (SELECT ... FOR UPDATE), applies the changes and flushes. No commit.

    None when the company does not exist or is inactive. Values arrive already
    validated by the caller's schema (core validators): no format check here.
    """
    company = await repository.get_company_for_update(session, company_id)
    if company is None:
        return None

    before = _info_of(company)
    target = _columns_of(changes)
    changed = [column for column, value in target.items() if getattr(company, column) != value]
    if not changed:
        return CompanyUpdate(before=before, after=before, changed_fields=())

    for column in changed:
        setattr(company, column, target[column])
    await session.flush()
    return CompanyUpdate(
        before=before,
        after=_info_of(company),
        changed_fields=tuple(_field_name(column) for column in changed),
    )
