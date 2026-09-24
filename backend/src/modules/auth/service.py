from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import AppError
from src.modules.auth.constants import TERMS_VERSION
from src.modules.auth.database import repository
from src.modules.auth.database.model import Company, CompanyMember, CompanyRole, RefreshToken, User
from src.modules.auth.errors import cnpj_already_registered, email_already_registered
from src.modules.auth.schema import AuthCompany, AuthResponse, AuthUser, RegisterRequest
from src.modules.auth.security.password import hash_password
from src.modules.auth.security.tokens import (
    create_access_token,
    generate_refresh_token,
    refresh_token_expires_at,
)


@dataclass(frozen=True, slots=True)
class IssuedSession:
    """Response body plus the refresh token the router must set as a cookie."""

    auth: AuthResponse
    refresh_token: str
    refresh_expires_at: datetime
    persistent: bool


async def start_session(
    session: AsyncSession,
    *,
    user: User,
    company: Company,
    role: CompanyRole,
    persistent: bool,
    device_info: str | None,
) -> IssuedSession:
    """Store a new refresh token and build the auth response. Does not commit."""
    raw, token_hash = generate_refresh_token()
    expires_at = refresh_token_expires_at(persistent=persistent)

    await repository.add_refresh_token(
        session,
        RefreshToken(
            user_id=user.id,
            company_id=company.id,
            token_hash=token_hash,
            device_info=device_info,
            expires_at=expires_at,
            is_persistent=persistent,
        ),
    )

    auth = AuthResponse(
        access_token=create_access_token(
            user_id=user.id, company_id=company.id, role=role, name=user.name
        ),
        user=AuthUser(id=user.id, name=user.name, email=user.email),
        company=AuthCompany(id=company.id, trade_name=company.trade_name, role=role),
    )
    return IssuedSession(
        auth=auth, refresh_token=raw, refresh_expires_at=expires_at, persistent=persistent
    )


async def register(
    session: AsyncSession, data: RegisterRequest, device_info: str | None
) -> IssuedSession:
    # Hash before touching the database: Argon2 is slow and must not hold a
    # connection or an open transaction.
    password_hash = await hash_password(data.password)

    # Pre-check to return the right error in the common case
    if await repository.email_exists(session, data.email):
        raise email_already_registered()
    if await repository.cnpj_exists(session, data.cnpj):
        raise cnpj_already_registered()

    try:
        user = await repository.add_user(
            session,
            User(
                name=data.name,
                email=data.email,
                phone=data.phone,
                password_hash=password_hash,
                terms_accepted_at=datetime.now(UTC),
                terms_version=TERMS_VERSION,
            ),
        )
        company = await repository.add_company(
            session, Company(trade_name=data.trade_name, document=data.cnpj)
        )
        await repository.add_member(
            session,
            CompanyMember(user_id=user.id, company_id=company.id, role=CompanyRole.ADMIN.value),
        )
        # The registration screen has no "remember me": safest behavior
        issued = await start_session(
            session,
            user=user,
            company=company,
            role=CompanyRole.ADMIN,
            persistent=False,
            device_info=device_info,
        )
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise _map_integrity_error(exc) from exc

    return issued


def _map_integrity_error(exc: IntegrityError) -> AppError:
    """Concurrent registrations pass the pre-check; the UNIQUE constraint decides."""
    constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
    match constraint:
        case "uq_users_email":
            return email_already_registered()
        case "uq_companies_document":
            return cnpj_already_registered()
    # Any other violation is a bug, not duplicated data: let it become a 500
    raise exc
