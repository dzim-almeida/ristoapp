"""My account (Auth 20): the logged user reads and edits the own profile, any role."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.database import repository
from src.modules.auth.database.model import Company, CompanyMember, CompanyRole, User
from src.modules.auth.dependencies import SecurityContext
from src.modules.auth.errors import access_token_invalid
from src.modules.auth.schema import MyAccountOut, MyCompanyOut, MyTermsOut, UpdateMyProfileRequest

logger = logging.getLogger(__name__)


def _to_out(user: User, member: CompanyMember, company: Company) -> MyAccountOut:
    return MyAccountOut(
        id=user.id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        role=CompanyRole(member.role),
        joined_at=member.joined_at,
        company=MyCompanyOut(id=company.id, display_name=company.display_name),
        terms=MyTermsOut(version=user.terms_version, accepted_at=user.terms_accepted_at),
    )


async def get_my_account(session: AsyncSession, ctx: SecurityContext) -> MyAccountOut:
    row = await repository.get_account(session, ctx.user_id, ctx.company_id)
    if row is None:
        # Deactivated after the login: the frontend tries the refresh, fails and goes to login (D2)
        raise access_token_invalid()
    return _to_out(*row)


async def update_my_profile(
    session: AsyncSession, ctx: SecurityContext, data: UpdateMyProfileRequest
) -> MyAccountOut:
    row = await repository.get_account(session, ctx.user_id, ctx.company_id, for_update=True)
    if row is None:
        raise access_token_invalid()
    user, member, company = row
    if (user.name, user.phone) != (data.name, data.phone):
        user.name, user.phone = data.name, data.phone
        await session.flush()
        logger.info("profile_updated", extra={"user_id": str(user.id)})  # ids only (decision 35)
    await session.commit()
    return _to_out(user, member, company)
