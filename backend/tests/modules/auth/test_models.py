import uuid
from datetime import UTC, datetime, timedelta

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError, InvalidRequestError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.base import Base
from src.modules.auth.database.model import Company, CompanyMember, PasswordResetCode, RefreshToken, User

pytestmark = pytest.mark.anyio

PAST = datetime(2026, 1, 1, tzinfo=UTC)


def make_user(**overrides) -> User:
    values = {
        "name": "Carlos Almeida",
        "email": f"user-{uuid.uuid4().hex[:8]}@ristoapp.com",
        "password_hash": "hash",
    }
    return User(**{**values, **overrides})


def make_company(**overrides) -> Company:
    return Company(**{"trade_name": "RistoApp Matriz", **overrides})


def make_token(user: User, company: Company, **overrides) -> RefreshToken:
    values = {
        "user_id": user.id,
        "company_id": company.id,
        "token_hash": uuid.uuid4().hex,
        "expires_at": datetime.now(UTC) + timedelta(days=7),
    }
    return RefreshToken(**{**values, **overrides})


async def add(session: AsyncSession, *objects) -> None:
    session.add_all(objects)
    await session.flush()


async def assert_violates(session: AsyncSession, constraint: str, *objects) -> None:
    with pytest.raises(IntegrityError) as exc:
        await add(session, *objects)
    assert exc.value.orig.diag.constraint_name == constraint


async def count(session: AsyncSession, model, **filters) -> int:
    stmt = select(func.count()).select_from(model).filter_by(**filters)
    return (await session.execute(stmt)).scalar_one()


# --- users -----------------------------------------------------------------


async def test_user_id_is_generated(db_session):
    """Spec 02 · case 01."""
    user = make_user()
    await add(db_session, user)

    assert isinstance(user.id, uuid.UUID)


async def test_user_id_has_database_default(db_session):
    await db_session.execute(
        User.__table__.insert().values(name="SQL", email="sql@ristoapp.com", password_hash="h")
    )

    assert await count(db_session, User, email="sql@ristoapp.com") == 1


async def test_user_is_active_by_default(db_session):
    """Spec 02 · case 02."""
    user = make_user()
    await add(db_session, user)
    await db_session.refresh(user)

    assert user.is_active is True


async def test_duplicate_email_is_rejected(db_session):
    """Spec 02 · case 03."""
    await add(db_session, make_user(email="dup@ristoapp.com"))

    await assert_violates(db_session, "uq_users_email", make_user(email="dup@ristoapp.com"))


async def test_uppercase_email_is_rejected(db_session):
    """Spec 02 · case 04."""
    await assert_violates(db_session, "ck_users_email_lowercase", make_user(email="Carlos@X.com"))


@pytest.mark.parametrize("phone", ["(11) 98765-4321", "119876543", "119876543210"])
async def test_invalid_phone_is_rejected(db_session, phone):
    """Spec 02 · case 17."""
    await assert_violates(db_session, "ck_users_phone_digits", make_user(phone=phone))


@pytest.mark.parametrize("phone", ["11987654321", "1133334444"])
async def test_digits_only_phone_is_accepted(db_session, phone):
    """Spec 02 · case 18."""
    await add(db_session, make_user(phone=phone))


async def test_terms_date_without_version_is_rejected(db_session):
    """Spec 02 · case 19."""
    await assert_violates(
        db_session, "ck_users_terms_consistency", make_user(terms_accepted_at=datetime.now(UTC))
    )


async def test_terms_version_without_date_is_rejected(db_session):
    await assert_violates(
        db_session, "ck_users_terms_consistency", make_user(terms_version="2026-09")
    )


# --- users: temporary password (Spec 13) ------------------------------------


def pending(**overrides) -> dict:
    """Columns of a user waiting for the first access."""
    now = datetime.now(UTC)
    return {
        "must_change_password": True,
        "temporary_password_expires_at": now + timedelta(days=7),
        "temporary_password_issued_at": now,
        **overrides,
    }


async def test_new_user_has_no_pending_temporary_password(db_session):
    """Spec 13 · case 01."""
    user = make_user()
    await add(db_session, user)
    await db_session.refresh(user)

    assert user.must_change_password is False
    assert user.temporary_password_expires_at is None
    assert user.temporary_password_issued_at is None
    assert user.temporary_password_issued_by is None


async def test_pending_user_without_expiry_is_rejected(db_session):
    """Spec 13 · case 02."""
    await assert_violates(
        db_session,
        "ck_users_temporary_password_expiry",
        make_user(**pending(temporary_password_expires_at=None)),
    )


async def test_expiry_without_pending_password_is_rejected(db_session):
    """Spec 13 · case 03."""
    await assert_violates(
        db_session,
        "ck_users_temporary_password_expiry",
        make_user(temporary_password_expires_at=datetime.now(UTC)),
    )


async def test_pending_user_without_issue_date_is_rejected(db_session):
    """Spec 13 · case 04."""
    await assert_violates(
        db_session,
        "ck_users_temporary_password_issued",
        make_user(**pending(temporary_password_issued_at=None)),
    )


async def test_deleting_issuer_keeps_the_issued_user(db_session):
    """Spec 13 · case 06."""
    admin = make_user()
    await add(db_session, admin)
    employee = make_user(**pending(temporary_password_issued_by=admin.id))
    await add(db_session, employee)

    await db_session.execute(delete(User).where(User.id == admin.id))
    await db_session.refresh(employee)

    assert employee.temporary_password_issued_by is None


# --- companies -------------------------------------------------------------


async def test_many_companies_without_document_are_accepted(db_session):
    """Spec 02 · case 05."""
    await add(db_session, make_company(), make_company())

    assert await count(db_session, Company, document=None) >= 2


async def test_duplicate_document_is_rejected(db_session):
    """Spec 02 · case 06."""
    await add(db_session, make_company(document="12345678000195"))

    await assert_violates(
        db_session, "uq_companies_document", make_company(document="12345678000195")
    )


@pytest.mark.parametrize(
    "document",
    [
        "12.345.678/0001-90",  # case 07: punctuation
        "12abc34501de35",  # case 07b: lowercase
        "12ABC34501DEAB",  # case 07c: letter in check digits
    ],
)
async def test_malformed_document_is_rejected(db_session, document):
    """Spec 02 · cases 07, 07b, 07c."""
    await assert_violates(
        db_session, "ck_companies_document_format", make_company(document=document)
    )


@pytest.mark.parametrize("document", ["12345678000195", "12ABC34501DE35"])
async def test_numeric_and_alphanumeric_documents_are_accepted(db_session, document):
    """Spec 02 · case 07a."""
    await add(db_session, make_company(document=document))


# --- company_members -------------------------------------------------------


async def test_unknown_role_is_rejected(db_session):
    """Spec 02 · case 08."""
    user, company = make_user(), make_company()
    await add(db_session, user, company)

    await assert_violates(
        db_session,
        "ck_company_members_role_valid",
        CompanyMember(user_id=user.id, company_id=company.id, role="manager"),
    )


async def test_same_user_twice_in_same_company_is_rejected(db_session):
    """Spec 02 · case 09."""
    user, company = make_user(), make_company()
    await add(db_session, user, company)
    await add(db_session, CompanyMember(user_id=user.id, company_id=company.id, role="admin"))

    await assert_violates(
        db_session,
        "uq_company_members_user_company",
        CompanyMember(user_id=user.id, company_id=company.id, role="cook"),
    )


async def test_same_user_in_two_companies_is_rejected(db_session):
    """Spec 13 · case 05 (replaces Spec 02 · case 10: one company per employee, ADR-001)."""
    user, first, second = make_user(), make_company(), make_company()
    await add(db_session, user, first, second)
    await add(db_session, CompanyMember(user_id=user.id, company_id=first.id, role="admin"))

    await assert_violates(
        db_session,
        "uq_company_members_user_id",
        CompanyMember(user_id=user.id, company_id=second.id, role="cook"),
    )


# --- the owner of the company (Auth 22, ADR-002) ---------------------------


async def test_second_owner_in_the_same_company_is_rejected(db_session):
    """Auth 22 · case 01."""
    first, second, company = make_user(), make_user(), make_company()
    await add(db_session, first, second, company)
    await add(db_session, CompanyMember(user_id=first.id, company_id=company.id, role="admin", is_owner=True))

    await assert_violates(
        db_session,
        "uq_company_members_owner",
        CompanyMember(user_id=second.id, company_id=company.id, role="admin", is_owner=True),
    )


async def test_each_company_has_its_own_owner(db_session):
    """Auth 22 · case 02."""
    first, second, trattoria, bistro = make_user(), make_user(), make_company(), make_company()
    await add(db_session, first, second, trattoria, bistro)

    await add(
        db_session,
        CompanyMember(user_id=first.id, company_id=trattoria.id, role="admin", is_owner=True),
        CompanyMember(user_id=second.id, company_id=bistro.id, role="admin", is_owner=True),
    )

    assert await count(db_session, CompanyMember, company_id=trattoria.id, is_owner=True) == 1
    assert await count(db_session, CompanyMember, company_id=bistro.id, is_owner=True) == 1


@pytest.mark.parametrize(
    ("role", "is_active"),
    [
        ("cook", True),  # case 03
        ("stockist", True),  # case 03
        ("admin", False),  # case 04
    ],
)
async def test_owner_must_be_an_active_admin(db_session, role, is_active):
    """Auth 22 · cases 03 and 04."""
    user, company = make_user(), make_company()
    await add(db_session, user, company)

    await assert_violates(
        db_session,
        "ck_company_members_owner_is_active_admin",
        CompanyMember(user_id=user.id, company_id=company.id, role=role, is_active=is_active, is_owner=True),
    )


# --- refresh_tokens --------------------------------------------------------


async def test_duplicate_token_hash_is_rejected(db_session):
    """Spec 02 · case 11."""
    user, company = make_user(), make_company()
    await add(db_session, user, company)
    await add(db_session, make_token(user, company, token_hash="same"))

    await assert_violates(
        db_session, "uq_refresh_tokens_token_hash", make_token(user, company, token_hash="same")
    )


async def test_refresh_token_is_not_persistent_by_default(db_session):
    """Spec 02 · case 20."""
    user, company = make_user(), make_company()
    await add(db_session, user, company)
    token = make_token(user, company)
    await add(db_session, token)
    await db_session.refresh(token)

    assert token.is_persistent is False
    assert token.is_revoked is False


# --- cascades --------------------------------------------------------------


async def _user_with_membership_and_token(session: AsyncSession) -> tuple[User, Company]:
    user, company = make_user(), make_company()
    await add(session, user, company)
    await add(
        session,
        CompanyMember(user_id=user.id, company_id=company.id, role="admin"),
        make_token(user, company),
    )
    return user, company


async def test_deleting_user_removes_memberships_and_tokens(db_session):
    """Spec 02 · case 12."""
    user, _ = await _user_with_membership_and_token(db_session)

    await db_session.execute(delete(User).where(User.id == user.id))

    assert await count(db_session, CompanyMember, user_id=user.id) == 0
    assert await count(db_session, RefreshToken, user_id=user.id) == 0


async def test_deleting_company_removes_memberships_and_tokens(db_session):
    """Spec 02 · case 13."""
    _, company = await _user_with_membership_and_token(db_session)

    await db_session.execute(delete(Company).where(Company.id == company.id))

    assert await count(db_session, CompanyMember, company_id=company.id) == 0
    assert await count(db_session, RefreshToken, company_id=company.id) == 0


# --- timestamps ------------------------------------------------------------
# The whole test runs in one transaction, where now() is constant. Rows are
# therefore created with timestamps in the past, and the update must move
# updated_at forward.


async def test_updating_user_refreshes_updated_at(db_session):
    """Spec 02 · case 14."""
    user = make_user(created_at=PAST, updated_at=PAST)
    await add(db_session, user)

    user.name = "Novo Nome"
    await db_session.flush()
    await db_session.refresh(user)

    assert user.updated_at > PAST
    assert user.created_at == PAST


async def test_updating_membership_role_refreshes_updated_at(db_session):
    """Spec 02 · case 14a."""
    user, company = make_user(), make_company()
    await add(db_session, user, company)
    member = CompanyMember(
        user_id=user.id,
        company_id=company.id,
        role="cook",
        created_at=PAST,
        updated_at=PAST,
        joined_at=PAST,
    )
    await add(db_session, member)

    member.role = "stockist"
    await db_session.flush()
    await db_session.refresh(member)

    assert member.updated_at > PAST
    assert member.created_at == PAST
    assert member.joined_at == PAST


async def test_revoking_token_refreshes_updated_at(db_session):
    """Spec 02 · case 14b."""
    user, company = make_user(), make_company()
    await add(db_session, user, company)
    token = make_token(user, company, created_at=PAST, updated_at=PAST)
    await add(db_session, token)

    token.revoked_at = datetime.now(UTC)
    await db_session.flush()
    await db_session.refresh(token)

    assert token.updated_at > PAST
    assert token.created_at == PAST
    assert token.is_revoked is True


# --- ORM behaviour and schema sync ------------------------------------------


async def test_lazy_loading_memberships_raises(db_session):
    """Spec 02 · case 15."""
    user = make_user()
    await add(db_session, user)
    db_session.expunge_all()
    loaded = (await db_session.execute(select(User).where(User.id == user.id))).scalar_one()

    with pytest.raises(InvalidRequestError, match="lazy='raise'"):
        _ = loaded.memberships


async def test_models_and_migrated_schema_are_in_sync(db_session):
    """Spec 02 · case 16."""
    connection = await db_session.connection()

    diff = await connection.run_sync(
        lambda sync_conn: compare_metadata(
            MigrationContext.configure(sync_conn, opts={"compare_type": True}), Base.metadata
        )
    )

    assert diff == []


# --- password_reset_codes (Auth 19) ----------------------------------------


def make_reset_code(user: User, **overrides) -> PasswordResetCode:
    values = {
        "user_id": user.id,
        "code_hash": "0" * 64,
        "expires_at": datetime.now(UTC) + timedelta(minutes=15),
    }
    return PasswordResetCode(**{**values, **overrides})


async def test_reset_code_attempts_above_five_are_rejected(db_session):
    """Auth 19 · case 38."""
    user = make_user()
    await add(db_session, user)

    await assert_violates(
        db_session, "ck_password_reset_codes_failed_attempts_range", make_reset_code(user, failed_attempts=6)
    )


async def test_reset_code_used_without_being_verified_is_rejected(db_session):
    """Auth 19 · case 39."""
    user = make_user()
    await add(db_session, user)

    await assert_violates(
        db_session, "ck_password_reset_codes_used_after_verified", make_reset_code(user, used_at=PAST)
    )


async def test_reset_code_defaults_and_cascade_with_the_user(db_session):
    """Auth 19 §6.1: the counter starts at 0 and the rows go with the user."""
    user = make_user()
    await add(db_session, user)
    code = make_reset_code(user)
    await add(db_session, code)
    await db_session.refresh(code)

    assert code.failed_attempts == 0
    assert code.verified_at is None and code.used_at is None and code.revoked_at is None

    await db_session.delete(user)
    await db_session.flush()
    assert await count(db_session, PasswordResetCode, user_id=user.id) == 0
