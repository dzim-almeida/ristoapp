"""Company data read, edited and audited by the admin (Settings 02).

The data itself belongs to the auth module and is reached only through auth.public; this
module keeps the history of the edits (decision 35) in the same transaction (D2).
"""

import logging
from dataclasses import asdict
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.auth.public import (
    CompanyAddress,
    CompanyChanges,
    CompanyInfo,
    SecurityContext,
    get_active_member_by_user,
    get_company,
    update_company as auth_update_company,
)
from src.modules.settings.database import repository
from src.modules.settings.database.model import CompanyChange
from src.modules.settings.errors import company_not_found
from src.modules.settings.schema import (
    CompanyAddressOut,
    CompanyChangeOut,
    CompanyOut,
    FieldChangeOut,
    UpdateCompanyRequest,
)

logger = logging.getLogger(__name__)


def _to_out(info: CompanyInfo) -> CompanyOut:
    return CompanyOut(
        corporate_name=info.corporate_name,
        trade_name=info.trade_name,
        display_name=info.display_name,
        cnpj=info.document,
        phone=info.phone,
        address=None if info.address is None else CompanyAddressOut(**asdict(info.address)),
    )


def _value_of(info: CompanyInfo, field: str) -> str | None:
    """Value of a changed field as auth names it: 'phone' or 'address.city'."""
    if field.startswith("address."):
        return None if info.address is None else getattr(info.address, field.removeprefix("address."))
    return getattr(info, field)


async def _active_company(session: AsyncSession, ctx: SecurityContext) -> None:
    # An inactive company keeps the admin token valid for up to 15 min: refuse it here (404)
    if await get_active_member_by_user(session, company_id=ctx.company_id, user_id=ctx.user_id) is None:
        raise company_not_found()


async def get_company_view(session: AsyncSession, ctx: SecurityContext) -> CompanyOut:
    await _active_company(session, ctx)
    info = await get_company(session, ctx.company_id)
    if info is None:
        raise company_not_found()
    return _to_out(info)


async def update_company(
    session: AsyncSession, ctx: SecurityContext, data: UpdateCompanyRequest
) -> CompanyOut:
    address = None
    if data.address is not None:
        address = CompanyAddress(**data.address.model_dump())
    changes = CompanyChanges(
        corporate_name=data.corporate_name,
        trade_name=data.trade_name,
        phone=data.phone,
        address=address,
    )
    result = await auth_update_company(session, ctx.company_id, changes)
    if result is None:
        raise company_not_found()
    if not result.changed_fields:
        return _to_out(result.after)

    await repository.add_company_change(
        session,
        CompanyChange(
            company_id=ctx.company_id,
            created_by=ctx.user_id,
            changed_by_name=ctx.name,
            changed_at=datetime.now(UTC),
            reason=data.reason,
            changes=[
                {
                    "field": field,
                    "previous": _value_of(result.before, field),
                    "new": _value_of(result.after, field),
                }
                for field in result.changed_fields
            ],
        ),
    )
    # One commit for the data and its history (D2): auth.update_company never commits
    await session.commit()
    logger.info(
        "company_updated",
        extra={
            "company_id": str(ctx.company_id),
            "user_id": str(ctx.user_id),
            "fields": list(result.changed_fields),
        },
    )
    return _to_out(result.after)


async def list_company_history(
    session: AsyncSession, ctx: SecurityContext, query: PaginationParams
) -> tuple[list[CompanyChangeOut], int]:
    rows, total = await repository.list_company_changes(
        session, ctx.company_id, offset=query.offset, limit=query.page_size
    )
    items = [
        CompanyChangeOut(
            id=row.id,
            changed_at=row.changed_at,
            changed_by_name=row.changed_by_name,
            reason=row.reason,
            changes=[FieldChangeOut(**change) for change in row.changes],
        )
        for row in rows
    ]
    return items, total
