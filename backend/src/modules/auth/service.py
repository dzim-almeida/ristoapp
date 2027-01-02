import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import AppError
from src.modules.auth import throttle
from src.modules.auth.constants import (
    CHALLENGE_TOKEN_TTL_MINUTES,
    PASSWORD_RESET_CODE_TTL_MINUTES,
    PASSWORD_RESET_MAX_CODES_PER_HOUR,
    PASSWORD_RESET_MAX_FAILED_ATTEMPTS,
    REFRESH_REUSE_GRACE_SECONDS,
    TERMS_VERSION,
)
from src.modules.auth.credentials import verify_user_password
from src.modules.auth.database import repository
from src.modules.auth.database.model import (
    Company,
    CompanyMember,
    CompanyRole,
    PasswordResetCode,
    RefreshToken,
    User,
)
from src.modules.auth.dependencies import SecurityContext
from src.modules.auth.errors import (
    account_disabled,
    cnpj_already_registered,
    email_already_registered,
    invalid_credentials,
    invalid_current_password,
    login_blocked,
    no_active_company,
    password_reused,
    password_same_as_current,
    refresh_race,
    reset_code_invalid,
    reset_step_invalid,
    session_invalid,
    step_token_invalid,
    temporary_password_expired,
)
from src.modules.auth.schema import (
    AuthCompany,
    AuthResponse,
    AuthUser,
    ChangeOwnPasswordRequest,
    ChangePasswordRequest,
    LoginChallengeResponse,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    PasswordResetVerifiedOut,
    PasswordResetVerifyRequest,
    RegisterRequest,
)
from src.modules.auth.security import throttle_keys
from src.modules.auth.security.password import (
    hash_password,
    verify_dummy_password,
    verify_password,
)
from src.modules.auth.security.reset_codes import (
    generate_reset_code,
    hash_reset_code,
    reset_codes_match,
)
from src.modules.auth.security.tokens import (
    ChallengePurpose,
    TokenError,
    create_access_token,
    create_challenge_token,
    create_reset_challenge_token,
    decode_challenge_token,
    decode_reset_challenge_token,
    generate_refresh_token,
    hash_refresh_token,
    refresh_token_expires_at,
    session_deadline,
)

logger = logging.getLogger(__name__)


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
    is_owner: bool,
    persistent: bool,
    device_info: str | None,
    started_at: datetime | None = None,
) -> IssuedSession:
    """Store a new refresh token and build the auth response. Does not commit.

    `started_at` is the start of the session being renewed; None starts a new one.
    """
    raw, token_hash = generate_refresh_token()
    session_started_at = started_at or datetime.now(UTC)
    expires_at = refresh_token_expires_at(
        persistent=persistent, session_started_at=session_started_at
    )

    await repository.add_refresh_token(
        session,
        RefreshToken(
            user_id=user.id,
            company_id=company.id,
            token_hash=token_hash,
            device_info=device_info,
            expires_at=expires_at,
            is_persistent=persistent,
            session_started_at=session_started_at,
        ),
    )

    auth = AuthResponse(
        access_token=create_access_token(
            user_id=user.id, company_id=company.id, role=role, name=user.name
        ),
        user=AuthUser(id=user.id, name=user.name, email=user.email),
        company=AuthCompany(id=company.id, trade_name=company.trade_name, role=role, is_owner=is_owner),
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
        # Who signs up the restaurant owns it (ADR-002)
        await repository.add_member(
            session,
            CompanyMember(
                user_id=user.id, company_id=company.id, role=CompanyRole.ADMIN.value, is_owner=True
            ),
        )
        # The registration screen has no "remember me": safest behavior
        issued = await start_session(
            session,
            user=user,
            company=company,
            role=CompanyRole.ADMIN,
            is_owner=True,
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


async def login(
    session: AsyncSession,
    data: LoginRequest,
    device_info: str | None,
    previous_refresh_token: str | None,
    client_ip: str | None,
) -> IssuedSession | LoginChallengeResponse:
    user = await repository.get_user_by_email(session, data.email)
    # Nothing was written: the connection goes back to the pool before the counter and Argon2
    await session.commit()

    # 1. The attempt is counted before the password is checked (Auth 25). The same steps for an
    #    unknown e-mail, up to the block.
    subject_hash = throttle_keys.email_subject(data.email)
    reservation = await throttle.reserve(
        throttle.LOGIN, key_hash=throttle_keys.login_key(data.email), subject_hash=subject_hash
    )
    attempt = {
        "user_id": str(user.id) if user else None,
        "account": subject_hash[:12],  # tells one account from another without the e-mail
        "attempts": reservation.attempts,
        "client_ip": client_ip,
    }
    if not reservation.allowed:
        logger.warning("login_blocked", extra=attempt)
        raise login_blocked(reservation.locked_until)

    # 2. Unknown e-mail: spend the time of a real verification, so response time does not
    #    reveal which e-mails are registered. Wrong password: same response.
    if user is None:
        await verify_dummy_password(data.password)
        ok, new_hash = False, None
    else:
        ok, new_hash = await verify_password(data.password, user.password_hash)
    if not ok:
        logger.info("login_failed", extra=attempt)
        if reservation.locked_until:  # this attempt started a block
            raise login_blocked(reservation.locked_until)
        raise invalid_credentials()

    # 3. Right password: the count starts over, and old counters leave the table.
    await throttle.release(reservation)
    await throttle.purge_stale()
    user, new_hash = await _lock_checked_user(
        session,
        user_id=user.id,
        password=data.password,
        checked_hash=user.password_hash,
        new_hash=new_hash,
    )

    # 4. Account state is revealed only after the right password. It is read after the lock: a
    #    deactivation either is already visible here or waits and ends this session.
    if not user.is_active:
        raise account_disabled()

    membership = await repository.get_first_active_membership(session, user.id)
    if membership is None:
        raise no_active_company()
    member, company = membership

    # 3b. Temporary password pending: no session, only the step token (Spec 14).
    #     No cookie is revoked either: no session is born on this path.
    if user.must_change_password:
        if user.temporary_password_expires_at <= datetime.now(UTC):
            raise temporary_password_expired()
        if new_hash:
            user.password_hash = new_hash
        await session.commit()
        return LoginChallengeResponse(
            challenge_token=create_challenge_token(
                user_id=user.id,
                purpose=ChallengePurpose.CHANGE_PASSWORD,
                remember_me=data.remember_me,
                temporary_password_issued_at=user.temporary_password_issued_at,
            ),
            expires_in=CHALLENGE_TOKEN_TTL_MINUTES * 60,
        )

    # 4. Transparent rehash when the Argon2 parameters changed.
    if new_hash:
        user.password_hash = new_hash

    # 5. Session maintenance: the browser's previous session is replaced.
    if previous_refresh_token:
        await repository.revoke_refresh_token_by_hash(
            session, hash_refresh_token(previous_refresh_token)
        )
    await repository.delete_expired_refresh_tokens(session, user.id)

    # 6. New session.
    issued = await start_session(
        session,
        user=user,
        company=company,
        role=CompanyRole(member.role),
        is_owner=member.is_owner,
        persistent=data.remember_me,
        device_info=device_info,
    )
    await session.commit()
    return issued


async def _lock_checked_user(
    session: AsyncSession,
    *,
    user_id: uuid.UUID,
    password: str,
    checked_hash: str,
    new_hash: str | None,
) -> tuple[User, str | None]:
    """The user, locked, with the password that was just checked still in force (Auth 25).

    Argon2 ran with no lock, so a password changed meanwhile must not open a session. A different
    hash is also what a rehash by another login of the same user leaves (new Argon2 parameters):
    only a new check tells the two apart, again with no lock nor connection held.
    """
    user = await repository.get_user_for_login(session, user_id)
    if user is not None and user.password_hash != checked_hash:
        checked_hash = user.password_hash
        await session.commit()
        ok, new_hash = await verify_password(password, checked_hash)
        if not ok:
            raise invalid_credentials()
        user = await repository.get_user_for_login(session, user_id)
    if user is None or user.password_hash != checked_hash:
        raise invalid_credentials()
    return user, new_hash


async def change_password(
    session: AsyncSession, data: ChangePasswordRequest, device_info: str | None
) -> IssuedSession:
    """End of the temporary password step: new password, terms, then a normal session."""
    # 1. Token first: no database access with an invalid token.
    try:
        claims = decode_challenge_token(data.challenge_token, purpose=ChallengePurpose.CHANGE_PASSWORD)
    except TokenError:
        raise step_token_invalid() from None

    # 2. Hash before any lock (Argon2 is slow).
    new_hash = await hash_password(data.new_password)

    # 3. Lock the user and check the step still matches its state: a deleted user,
    #    a finished step or a temporary password issued again all end here.
    user = await repository.get_user_for_update(session, claims.user_id)
    if (
        user is None
        or not user.must_change_password
        or user.temporary_password_issued_at is None
        # The JWT keeps whole seconds; the database keeps microseconds
        or int(user.temporary_password_issued_at.timestamp())
        != int(claims.temporary_password_issued_at.timestamp())
    ):
        raise step_token_invalid()
    if not user.is_active:
        raise account_disabled()
    if user.temporary_password_expires_at <= datetime.now(UTC):
        raise temporary_password_expired()

    membership = await repository.get_first_active_membership(session, user.id)
    if membership is None:
        raise no_active_company()
    member, company = membership

    # 4. The new password must not be the temporary one, which the admin knows.
    same, _ = await verify_password(data.new_password, user.password_hash)
    if same:
        raise password_reused()

    # 5. Password, pending flag and terms. issued_at and issued_by stay as history.
    now = datetime.now(UTC)
    user.password_hash = new_hash
    user.must_change_password = False
    user.temporary_password_expires_at = None
    user.terms_accepted_at = now
    user.terms_version = TERMS_VERSION
    await throttle.clear_account(session, user_id=user.id, email=user.email)

    # 6. Old sessions out, new session in.
    await repository.delete_user_tokens_except(session, user.id, None)
    issued = await start_session(
        session,
        user=user,
        company=company,
        role=CompanyRole(member.role),
        is_owner=member.is_owner,
        persistent=claims.remember_me,
        device_info=device_info,
    )
    await session.commit()
    logger.info("password_changed_first_access", extra={"user_id": str(user.id)})
    return issued


@dataclass(frozen=True, slots=True)
class OwnPasswordChanged:
    """What the router needs for the notice e-mail, sent after the commit (L10)."""

    user_id: uuid.UUID
    name: str
    email: str
    changed_at: datetime
    notify: bool


async def change_own_password(
    session: AsyncSession,
    ctx: SecurityContext,
    data: ChangeOwnPasswordRequest,
    raw_refresh_token: str | None,
) -> OwnPasswordChanged:
    """New password for the signed-in user. Keeps this session, ends the others (agreement 2.4)."""
    # 1. Hash before any lock (Argon2 is slow).
    new_hash = await hash_password(data.new_password)

    # 2. Lock the user: two changes at once run one after the other, and the second one
    #    then fails on the current password.
    user = await repository.get_user_for_update(session, ctx.user_id)

    # 3. Current password plus session validity, with the time of a real check (Auth 16).
    valid = user is not None and await verify_user_password(
        session, user_id=ctx.user_id, company_id=ctx.company_id, password=data.current_password
    )
    if user is None or not valid:
        raise invalid_current_password()

    # 4. Not the same password again.
    same, _ = await verify_password(data.new_password, user.password_hash)
    if same:
        raise password_same_as_current()

    # 5. Password, then every other session out (all of them without the cookie, L8).
    user.password_hash = new_hash
    await repository.revoke_open_reset_codes(session, user.id)  # L6 (Auth 19)
    keep = hash_refresh_token(raw_refresh_token) if raw_refresh_token else None
    await repository.delete_user_tokens_except(session, user.id, keep)
    await throttle.clear_account(session, user_id=user.id, email=user.email)

    await session.commit()
    logger.info("password_changed", extra={"user_id": str(user.id)})
    return OwnPasswordChanged(
        user_id=user.id,
        name=user.name,
        email=user.email,
        changed_at=datetime.now(UTC),
        notify=ctx.role == CompanyRole.ADMIN,
    )


@dataclass(frozen=True, slots=True)
class PasswordResetIssued:
    """A code to send by e-mail after the commit. Never logged, never returned by the API."""

    user_id: uuid.UUID
    name: str
    email: str
    code: str


@dataclass(frozen=True, slots=True)
class PasswordResetCompleted:
    user_id: uuid.UUID
    name: str
    email: str
    changed_at: datetime


async def request_password_reset(
    session: AsyncSession, data: PasswordResetRequest
) -> PasswordResetIssued | None:
    """A new code for an eligible admin within the hourly limit; None in every other case."""
    candidate = await repository.get_password_reset_candidate(session, data.email)
    if candidate is None:
        return None

    # Lock the user: two requests at once count the same window one after the other
    user = await repository.get_user_for_update(session, candidate.id)
    if user is None:
        return None
    now = datetime.now(UTC)
    issued = await repository.count_reset_codes_since(session, user.id, now - timedelta(hours=1))
    if issued >= PASSWORD_RESET_MAX_CODES_PER_HOUR:
        logger.info("password_reset_rate_limited", extra={"user_id": str(user.id)})
        return None

    await repository.revoke_open_reset_codes(session, user.id)
    code = generate_reset_code()
    await repository.add_reset_code(
        session,
        PasswordResetCode(
            user_id=user.id,
            code_hash=hash_reset_code(user.id, code),
            expires_at=now + timedelta(minutes=PASSWORD_RESET_CODE_TTL_MINUTES),
        ),
    )
    await session.commit()
    logger.info("password_reset_requested", extra={"user_id": str(user.id)})
    return PasswordResetIssued(user_id=user.id, name=user.name, email=user.email, code=code)


async def verify_password_reset(
    session: AsyncSession, data: PasswordResetVerifyRequest
) -> PasswordResetVerifiedOut:
    user = await repository.get_password_reset_candidate(session, data.email)
    if user is None:
        hash_reset_code(uuid.uuid4(), data.code)  # the same HMAC work as a real check
        raise reset_code_invalid()

    row = await repository.get_open_reset_code_for_update(session, user.id)
    if row is None:
        raise reset_code_invalid()

    if not reset_codes_match(row.code_hash, user.id, data.code):
        row.failed_attempts += 1
        if row.failed_attempts >= PASSWORD_RESET_MAX_FAILED_ATTEMPTS:
            row.revoked_at = datetime.now(UTC)
        await session.commit()  # the counter survives the error
        logger.info(
            "password_reset_code_failed",
            extra={"user_id": str(user.id), "attempts": row.failed_attempts},
        )
        raise reset_code_invalid()

    row.verified_at = datetime.now(UTC)
    await session.commit()
    return PasswordResetVerifiedOut(
        challenge_token=create_reset_challenge_token(user_id=user.id, reset_id=row.id),
        expires_in=CHALLENGE_TOKEN_TTL_MINUTES * 60,
    )


async def confirm_password_reset(
    session: AsyncSession, data: PasswordResetConfirmRequest
) -> PasswordResetCompleted:
    # 1. Token first: no database access with an invalid token.
    try:
        claims = decode_reset_challenge_token(data.challenge_token)
    except TokenError:
        raise reset_step_invalid() from None

    # 2. Hash before any lock.
    new_hash = await hash_password(data.new_password)

    # 3. Lock the user and the code row; both must still match the step.
    user = await repository.get_user_for_update(session, claims.user_id)
    row = await repository.get_reset_code_for_update(session, claims.reset_id)
    if (
        user is None
        or row is None
        or row.user_id != user.id
        or row.verified_at is None
        or row.used_at is not None
        or row.revoked_at is not None
        or await repository.get_password_reset_candidate(session, user.email) is None
    ):
        raise reset_step_invalid()

    # 4. Not the same password again (L4).
    same, _ = await verify_password(data.new_password, user.password_hash)
    if same:
        raise password_same_as_current()

    # 5. Password; a pending temporary password is over (L5). issued_at and issued_by stay as history.
    now = datetime.now(UTC)
    user.password_hash = new_hash
    if user.must_change_password:
        user.must_change_password = False
        user.temporary_password_expires_at = None
    row.used_at = now

    # 6. Other codes and every session out (L6, agreement 2.3).
    await repository.revoke_open_reset_codes(session, user.id)
    # Deleted, not revoked: see delete_user_tokens_except
    await repository.delete_user_tokens_except(session, user.id, None)
    await throttle.clear_account(session, user_id=user.id, email=user.email)
    await session.commit()
    logger.info("password_reset_completed", extra={"user_id": str(user.id)})
    return PasswordResetCompleted(user_id=user.id, name=user.name, email=user.email, changed_at=now)


async def refresh(
    session: AsyncSession,
    raw_token: str | None,
    device_info: str | None,
    client_ip: str | None,
) -> IssuedSession:
    """Rotate the refresh token (RTR) and return a full auth response."""
    if not raw_token:
        raise session_invalid()

    # The user is locked before the token, and every decision below reads the token again
    token_hash = hash_refresh_token(raw_token)
    user_id = await repository.get_refresh_token_owner(session, token_hash)
    if user_id is None:
        raise session_invalid()
    await repository.lock_user(session, user_id)
    token = await repository.get_refresh_token_for_update(session, token_hash)
    if token is None:  # ended while waiting for the lock: not a theft
        raise session_invalid()

    now = datetime.now(UTC)

    # Already revoked: another tab has just rotated it, or it was stolen
    if token.revoked_at is not None:
        # ...unless the access itself ended (member deactivated, account or company
        # disabled, new temporary password): then it is not a race nor a theft
        # (Spec 06 revisions 4 and 5)
        if await repository.get_session_context(session, token.user_id, token.company_id) is None:
            raise session_invalid()
        if now - token.revoked_at <= timedelta(seconds=REFRESH_REUSE_GRACE_SECONDS):
            raise refresh_race()
        await _handle_reuse(session, token, client_ip)
        raise session_invalid()

    # Absolute cap, checked before the expiry so the row goes too. It also ends tokens
    # issued before the cap existed or was lowered (Auth 24)
    if session_deadline(token.session_started_at) <= now:
        await session.delete(token)
        await session.commit()
        raise session_invalid()

    if token.expires_at <= now:
        raise session_invalid()

    # The session stays in the company stored in the token, re-validated now
    context = await repository.get_session_context(session, token.user_id, token.company_id)
    if context is None:
        # Deleted, not revoked: if the access comes back, this device is only signed out
        await session.delete(token)
        await session.commit()
        raise session_invalid()
    user, member, company = context

    # Rotation: revoke the current token and issue a new one with a full,
    # sliding validity that keeps the "remember me" choice
    token.revoked_at = now
    issued = await start_session(
        session,
        user=user,
        company=company,
        role=CompanyRole(member.role),
        is_owner=member.is_owner,
        persistent=token.is_persistent,
        device_info=device_info,
        started_at=token.session_started_at,
    )
    await session.commit()
    return issued


async def _handle_reuse(session: AsyncSession, token: RefreshToken, client_ip: str | None) -> None:
    """A revoked token came back: end every session of the user, everywhere."""
    # Deleted: another old device must not take down the next login (Auth 24)
    await repository.delete_user_tokens_except(session, token.user_id, None)
    # Commit before the error is raised, or the deletion is rolled back with it
    await session.commit()
    # The only signal of a possibly stolen token. Never log the token or its hash.
    logger.warning(
        "refresh_token_reuse_detected",
        extra={
            "user_id": str(token.user_id),
            "token_id": str(token.id),
            "device_info": token.device_info,
            "client_ip": client_ip,
        },
    )


async def logout(session: AsyncSession, raw_token: str | None) -> None:
    """Idempotent: no cookie, unknown, expired or already revoked token is not an error.

    It never triggers reuse detection: presenting a token here ends a session,
    it does not ask for access.
    """
    if not raw_token:
        return
    await repository.revoke_refresh_token_by_hash(session, hash_refresh_token(raw_token))
    await session.commit()
