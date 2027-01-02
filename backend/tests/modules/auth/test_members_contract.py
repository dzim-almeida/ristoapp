"""Spec 13 §6: functions of the auth public contract used by the team module."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.core.schemas import PaginationParams
from src.modules.auth import public as auth
from src.modules.auth.database.model import Company, CompanyMember, RefreshToken, User
from src.modules.auth.security.password import hash_password, verify_password

pytestmark = pytest.mark.anyio

OLD = datetime(2025, 1, 1, tzinfo=UTC)
MID = datetime(2025, 6, 1, tzinfo=UTC)
NEW = datetime(2026, 1, 1, tzinfo=UTC)
PAGE = PaginationParams(page=1, page_size=100)


# --- factories --------------------------------------------------------------------------------


async def make_company(session: AsyncSession, name: str = "Trattoria") -> Company:
    company = Company(trade_name=name)
    session.add(company)
    await session.flush()
    return company


async def make_member(
    session: AsyncSession,
    company: Company,
    *,
    name: str = "Fulano de Tal",
    email: str | None = None,
    role: str = "cook",
    is_active: bool = True,
    pending: bool = False,
    joined_at: datetime | None = None,
    password_hash: str = "hash",
    phone: str | None = None,
    is_owner: bool = False,
) -> tuple[User, CompanyMember]:
    now = datetime.now(UTC)
    user = User(
        name=name,
        email=email or f"membro-{uuid.uuid4().hex[:8]}@ristoapp.com.br",
        password_hash=password_hash,
        phone=phone,
        must_change_password=pending,
        temporary_password_expires_at=now + timedelta(days=7) if pending else None,
        temporary_password_issued_at=now if pending else None,
    )
    session.add(user)
    await session.flush()
    member = CompanyMember(
        user_id=user.id, company_id=company.id, role=role, is_active=is_active, is_owner=is_owner
    )
    if joined_at:
        member.joined_at = joined_at
    session.add(member)
    await session.flush()
    return user, member


async def make_token(session: AsyncSession, user: User, company: Company) -> RefreshToken:
    token = RefreshToken(
        user_id=user.id,
        company_id=company.id,
        token_hash=uuid.uuid4().hex,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    session.add(token)
    await session.flush()
    return token


async def is_open(session: AsyncSession, token: RefreshToken) -> bool:
    """The row is still there and was not revoked: an ended session is deleted (Auth 24)."""
    stmt = select(RefreshToken.id).where(RefreshToken.id == token.id, RefreshToken.revoked_at.is_(None))
    return await session.scalar(stmt) is not None


async def exists_in_database(session: AsyncSession, token: RefreshToken) -> bool:
    stmt = select(RefreshToken.id).where(RefreshToken.id == token.id)
    return await session.scalar(stmt) is not None


async def user_row(session: AsyncSession, user_id: uuid.UUID) -> User | None:
    session.expunge_all()
    return await session.scalar(select(User).where(User.id == user_id))


@pytest.fixture
async def company(db_session) -> Company:
    return await make_company(db_session)


@pytest.fixture
async def other_company(db_session) -> Company:
    return await make_company(db_session, "Outro Restaurante")


@pytest.fixture
async def admin(db_session, company) -> tuple[User, CompanyMember]:
    return await make_member(db_session, company, name="Admin Principal", role="admin")


@pytest.fixture
async def committed_db(db_engine):
    """Independent sessions with real commits, for lock tests; removes what they created."""
    factory = async_sessionmaker(db_engine, expire_on_commit=False)
    users: list[uuid.UUID] = []
    companies: list[uuid.UUID] = []
    yield factory, users, companies
    async with factory() as session:
        if users:
            await session.execute(delete(User).where(User.id.in_(users)))
        if companies:
            await session.execute(delete(Company).where(Company.id.in_(companies)))
        await session.commit()


# --- get_email_status -------------------------------------------------------------------------


async def test_unknown_email_is_available(db_session, company):
    """Spec 13 · case 11."""
    status = await auth.get_email_status(
        db_session, email="ninguem@ristoapp.com.br", company_id=company.id
    )

    assert status is auth.EmailStatus.AVAILABLE


@pytest.mark.parametrize("is_active", [True, False])
async def test_email_of_this_company_is_same_company(db_session, company, is_active):
    """Spec 13 · case 12."""
    user, _ = await make_member(db_session, company, is_active=is_active)

    status = await auth.get_email_status(db_session, email=user.email, company_id=company.id)

    assert status is auth.EmailStatus.SAME_COMPANY


async def test_email_of_another_company_is_other_company(db_session, company, other_company):
    """Spec 13 · case 13."""
    user, _ = await make_member(db_session, other_company)

    status = await auth.get_email_status(db_session, email=user.email, company_id=company.id)

    assert status is auth.EmailStatus.OTHER_COMPANY


# --- create_member_user -----------------------------------------------------------------------


async def create(session: AsyncSession, company: Company, admin_user: User, **overrides):
    values = {
        "company_id": company.id,
        "name": "Fernanda Santos",
        "email": "fernanda.santos@ristoapp.com.br",
        "phone": "11984529011",
        "role": auth.CompanyRole.STOCKIST,
        "issued_by": admin_user.id,
    }
    return await auth.create_member_user(session, **{**values, **overrides})


async def test_create_member_user_stores_a_pending_employee(db_session, company, admin):
    """Spec 13 · case 14."""
    issued = await create(db_session, company, admin[0])

    user = await user_row(db_session, issued.member.user_id)
    member = await db_session.scalar(
        select(CompanyMember).where(CompanyMember.id == issued.member.member_id)
    )
    assert user.must_change_password is True
    assert user.temporary_password_expires_at == user.temporary_password_issued_at + timedelta(days=7)
    assert user.temporary_password_issued_by == admin[0].id
    assert user.terms_accepted_at is None and user.terms_version is None
    assert (user.name, user.email, user.phone) == (
        "Fernanda Santos",
        "fernanda.santos@ristoapp.com.br",
        "11984529011",
    )
    assert member.company_id == company.id
    assert member.role == "stockist"
    assert member.is_active is True
    assert issued.member.must_change_password is True
    assert issued.member.role is auth.CompanyRole.STOCKIST


async def test_created_password_matches_the_stored_hash(db_session, company, admin):
    """Spec 13 · case 15."""
    issued = await create(db_session, company, admin[0])

    user = await user_row(db_session, issued.member.user_id)
    ok, _ = await verify_password(issued.temporary_password, user.password_hash)
    assert ok is True


async def test_create_member_user_with_existing_email_keeps_the_session_usable(
    db_session, company, admin
):
    """Spec 13 · case 16."""
    with pytest.raises(auth.EmailAlreadyInUseError):
        await create(db_session, company, admin[0], email=admin[0].email)

    assert (await db_session.execute(text("SELECT 1"))).scalar_one() == 1


async def test_concurrent_creations_with_the_same_email_create_one_user(committed_db):
    """Spec 13 · case 17."""
    factory, users, companies = committed_db
    email = f"corrida-{uuid.uuid4().hex[:8]}@ristoapp.com.br"
    async with factory() as session:
        company = await make_company(session, "Corrida")
        admin_user, _ = await make_member(session, company, role="admin")
        await session.commit()
    companies.append(company.id)
    users.append(admin_user.id)

    async with factory() as first, factory() as second:
        winner = await create(first, company, admin_user, email=email)
        users.append(winner.member.user_id)
        # The second insert waits on the first transaction's unique key
        racing = asyncio.create_task(create(second, company, admin_user, email=email))
        await asyncio.sleep(0.3)
        assert not racing.done()
        await first.commit()
        with pytest.raises(auth.EmailAlreadyInUseError):
            await racing
        await second.rollback()

    async with factory() as session:
        total = await session.scalar(select(func.count()).select_from(User).where(User.email == email))
    assert total == 1


async def test_issued_password_is_not_in_the_repr(db_session, company, admin):
    """Spec 13 · case 18."""
    issued = await create(db_session, company, admin[0])

    assert issued.temporary_password not in repr(issued)


# --- get_member and list_members --------------------------------------------------------------


async def test_get_member_of_another_company_is_none(db_session, company, other_company):
    """Spec 13 · case 19."""
    _, member = await make_member(db_session, other_company)

    assert await auth.get_member(db_session, company_id=company.id, member_id=member.id) is None


async def test_get_member_returns_the_member_info(db_session, company):
    _, member = await make_member(db_session, company, name="Beatriz Lima", phone="11987654321")

    info = await auth.get_member(db_session, company_id=company.id, member_id=member.id)

    assert info.member_id == member.id
    assert info.name == "Beatriz Lima"
    assert info.phone == "11987654321"
    assert info.role is auth.CompanyRole.COOK
    assert info.is_active is True
    assert info.must_change_password is False


async def test_members_carry_the_owner_marker(db_session, company):
    """Auth 22 · case 14."""
    _, owner = await make_member(db_session, company, name="Dona", role="admin", is_owner=True, joined_at=OLD)
    await make_member(db_session, company, name="Outro Admin", role="admin", joined_at=NEW)

    info = await auth.get_member(db_session, company_id=company.id, member_id=owner.id)
    items, _ = await auth.list_members(
        db_session, company_id=company.id, filters=auth.MemberFilters(), params=PAGE
    )

    assert info.is_owner is True
    assert [(item.name, item.is_owner) for item in items] == [("Dona", True), ("Outro Admin", False)]


async def test_created_member_is_never_the_owner(db_session, company, admin):
    """Auth 22 · case 14."""
    issued = await create(db_session, company, admin[0], role=auth.CompanyRole.ADMIN)

    stored = await db_session.scalar(
        select(CompanyMember.is_owner).where(CompanyMember.id == issued.member.member_id)
    )
    assert issued.member.is_owner is False
    assert stored is False


async def names(session, company, **filters) -> list[str]:
    params = filters.pop("params", PAGE)
    items, _ = await auth.list_members(
        session, company_id=company.id, filters=auth.MemberFilters(**filters), params=params
    )
    return [item.name for item in items]


async def test_list_members_puts_active_first_then_oldest(db_session, company):
    """Spec 13 · case 20."""
    await make_member(db_session, company, name="Inativo Antigo", is_active=False, joined_at=OLD)
    await make_member(db_session, company, name="Ativo Novo", joined_at=NEW)
    await make_member(db_session, company, name="Pendente Meio", pending=True, joined_at=MID)
    await make_member(db_session, company, name="Inativo Novo", is_active=False, joined_at=NEW)

    assert await names(db_session, company) == [
        "Pendente Meio",
        "Ativo Novo",
        "Inativo Antigo",
        "Inativo Novo",
    ]


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (auth.MemberStatusFilter.ACTIVE, ["Ativo"]),
        (auth.MemberStatusFilter.PENDING, ["Pendente"]),
        (auth.MemberStatusFilter.INACTIVE, ["Inativo", "Pendente Inativo"]),
    ],
)
async def test_list_members_filters_by_status(db_session, company, status, expected):
    """Spec 13 · case 21."""
    await make_member(db_session, company, name="Ativo", joined_at=OLD)
    await make_member(db_session, company, name="Pendente", pending=True, joined_at=OLD)
    await make_member(db_session, company, name="Inativo", is_active=False, joined_at=OLD)
    await make_member(
        db_session, company, name="Pendente Inativo", pending=True, is_active=False, joined_at=NEW
    )

    assert await names(db_session, company, status=status) == expected


async def test_list_members_filters_by_role(db_session, company):
    await make_member(db_session, company, name="Cozinheiro", role="cook")
    await make_member(db_session, company, name="Estoquista", role="stockist")

    assert await names(db_session, company, role=auth.CompanyRole.STOCKIST) == ["Estoquista"]


@pytest.mark.parametrize(
    ("search", "expected"),
    [("50%", ["Promo 50%"]), ("a_b", ["Conta a_b"]), ("BEATRIZ", ["Beatriz Lima"])],
)
async def test_list_members_search_is_literal_and_case_insensitive(
    db_session, company, search, expected
):
    """Spec 13 · case 22."""
    await make_member(db_session, company, name="Promo 50%")
    await make_member(db_session, company, name="Promo 500")
    await make_member(db_session, company, name="Conta a_b")
    await make_member(db_session, company, name="Conta axb")
    await make_member(db_session, company, name="Beatriz Lima")

    assert await names(db_session, company, search=search) == expected


async def test_list_members_searches_the_email(db_session, company):
    await make_member(db_session, company, name="Sem Nome", email="busca.email@ristoapp.com.br")
    await make_member(db_session, company, name="Outro")

    assert await names(db_session, company, search="busca.email") == ["Sem Nome"]


async def test_list_members_paginates(db_session, company):
    """Spec 13 · case 23."""
    for index in range(5):
        await make_member(db_session, company, name=f"Membro {index}", joined_at=OLD + timedelta(days=index))

    items, total = await auth.list_members(
        db_session,
        company_id=company.id,
        filters=auth.MemberFilters(),
        params=PaginationParams(page=2, page_size=2),
    )

    assert [item.name for item in items] == ["Membro 2", "Membro 3"]
    assert total == 5


async def test_list_members_ignores_other_companies(db_session, company, other_company):
    """Spec 13 · case 24."""
    await make_member(db_session, company, name="Daqui")
    await make_member(db_session, other_company, name="De Fora")

    assert await names(db_session, company) == ["Daqui"]


async def test_count_active_members_by_role(db_session, company, other_company):
    """Spec 13 · case 25."""
    await make_member(db_session, company, role="admin")
    await make_member(db_session, company, role="stockist", pending=True)
    await make_member(db_session, company, role="stockist")
    await make_member(db_session, company, role="cook", is_active=False)
    await make_member(db_session, other_company, role="cook")

    counts = await auth.count_active_members_by_role(db_session, company_id=company.id)

    assert counts == {auth.CompanyRole.ADMIN: 1, auth.CompanyRole.STOCKIST: 2}


# --- lock_active_admins -----------------------------------------------------------------------


async def test_lock_active_admins_makes_a_second_transaction_wait(committed_db):
    """Spec 13 · case 26."""
    factory, users, companies = committed_db
    async with factory() as session:
        company = await make_company(session, "Travas")
        first_admin, first = await make_member(session, company, role="admin")
        second_admin, second = await make_member(session, company, role="admin")
        cook, _ = await make_member(session, company, role="cook")
        await session.commit()
    companies.append(company.id)
    users.extend([first_admin.id, second_admin.id, cook.id])

    async with factory() as one, factory() as two:
        locked = await auth.lock_active_admins(one, company_id=company.id)
        assert sorted(locked) == sorted([first.id, second.id])
        waiting = asyncio.create_task(auth.lock_active_admins(two, company_id=company.id))
        await asyncio.sleep(0.3)
        assert not waiting.done()
        await one.commit()
        assert sorted(await waiting) == sorted([first.id, second.id])
        await two.rollback()


async def test_lock_active_admins_returns_only_who_can_act(committed_db):
    """Team 06 · case 30: a pending admin and a disabled account are locked but not counted."""
    factory, users, companies = committed_db
    async with factory() as session:
        company = await make_company(session, "Travas")
        done_user, done = await make_member(session, company, role="admin")
        pending_user, pending = await make_member(session, company, role="admin", pending=True)
        disabled_user, disabled = await make_member(session, company, role="admin")
        disabled_user.is_active = False
        await session.commit()
    companies.append(company.id)
    users.extend([done_user.id, pending_user.id, disabled_user.id])

    async with factory() as one, factory() as two:
        assert await auth.lock_active_admins(one, company_id=company.id) == [done.id]
        free = select(CompanyMember.id).where(CompanyMember.company_id == company.id)
        skipped = await two.scalars(free.with_for_update(skip_locked=True))
        assert list(skipped) == []  # the three admin rows are held by the first transaction
        await one.rollback()
        await two.rollback()


# --- update_member_role, set_member_active, update_member_profile ----------------------------


async def test_update_member_role_keeps_sessions(db_session, company):
    """Spec 13 · case 27."""
    user, member = await make_member(db_session, company, role="cook")
    token = await make_token(db_session, user, company)

    info = await auth.update_member_role(
        db_session, company_id=company.id, member_id=member.id, role=auth.CompanyRole.STOCKIST
    )

    assert info.role is auth.CompanyRole.STOCKIST
    assert await is_open(db_session, token)


@pytest.mark.parametrize("ending", ["deactivation", "revoke_member_sessions"])
async def test_ending_deletes_only_this_users_sessions_of_this_company(
    db_session, company, other_company, ending
):
    """Spec 13 · case 28; Auth 24 · case 11."""
    user, member = await make_member(db_session, company)
    colleague, _ = await make_member(db_session, company)
    sessions = [await make_token(db_session, user, company) for _ in range(2)]
    sessions[0].revoked_at = datetime.now(UTC)  # a rotated one goes too
    await db_session.flush()
    elsewhere = await make_token(db_session, user, other_company)
    of_colleague = await make_token(db_session, colleague, company)

    if ending == "deactivation":
        info = await auth.set_member_active(
            db_session, company_id=company.id, member_id=member.id, is_active=False
        )
        assert info.is_active is False
    else:
        await auth.revoke_member_sessions(db_session, user_id=user.id, company_id=company.id)

    assert [await exists_in_database(db_session, t) for t in sessions] == [False, False]
    assert await is_open(db_session, elsewhere)
    assert await is_open(db_session, of_colleague)


async def test_reactivating_creates_no_session(db_session, company):
    """Spec 13 · case 29."""
    user, member = await make_member(db_session, company, is_active=False)

    info = await auth.set_member_active(
        db_session, company_id=company.id, member_id=member.id, is_active=True
    )

    assert info.is_active is True
    tokens = await db_session.scalar(
        select(func.count()).select_from(RefreshToken).where(RefreshToken.user_id == user.id)
    )
    assert tokens == 0


async def test_update_member_profile_changes_name_and_phone(db_session, company):
    """Spec 13 · case 30."""
    user, member = await make_member(db_session, company, phone="11987654321")

    info = await auth.update_member_profile(
        db_session, company_id=company.id, member_id=member.id, name="Nome Novo", phone=None
    )

    assert (info.name, info.phone, info.email) == ("Nome Novo", None, user.email)
    row = await user_row(db_session, user.id)
    assert (row.name, row.phone) == ("Nome Novo", None)


# --- reset_temporary_password -----------------------------------------------------------------


async def test_reset_temporary_password_of_a_verified_member(db_session, company, other_company, admin):
    """Spec 13 · cases 31 and 32; Auth 24 · case 12."""
    old_password = "SenhaAntiga123!"
    user, member = await make_member(
        db_session, company, password_hash=await hash_password(old_password)
    )
    sessions = [await make_token(db_session, user, company) for _ in range(2)]
    sessions.append(await make_token(db_session, user, other_company))  # everywhere
    of_admin = await make_token(db_session, admin[0], company)
    before = datetime.now(UTC)

    issued = await auth.reset_temporary_password(
        db_session, company_id=company.id, member_id=member.id, issued_by=admin[0].id
    )

    row = await user_row(db_session, user.id)
    assert issued.member.must_change_password is True
    assert row.must_change_password is True
    assert row.temporary_password_issued_by == admin[0].id
    assert row.temporary_password_issued_at >= before
    assert row.temporary_password_expires_at == row.temporary_password_issued_at + timedelta(days=7)
    assert (await verify_password(issued.temporary_password, row.password_hash))[0] is True
    assert (await verify_password(old_password, row.password_hash))[0] is False
    assert [await exists_in_database(db_session, t) for t in sessions] == [False, False, False]
    assert await is_open(db_session, of_admin)


# --- delete_pending_member --------------------------------------------------------------------


async def test_delete_pending_member_removes_user_link_and_sessions(db_session, company):
    """Spec 13 · case 33."""
    user, member = await make_member(db_session, company, pending=True)
    await make_token(db_session, user, company)

    deleted = await auth.delete_pending_member(db_session, company_id=company.id, member_id=member.id)

    assert deleted is True
    db_session.expunge_all()
    for model, column in ((User, User.id), (CompanyMember, CompanyMember.user_id), (RefreshToken, RefreshToken.user_id)):
        assert await db_session.scalar(select(func.count()).select_from(model).where(column == user.id)) == 0


async def test_delete_verified_member_raises_and_keeps_everything(db_session, company):
    """Spec 13 · case 34."""
    user, member = await make_member(db_session, company)

    with pytest.raises(auth.MemberAlreadyVerifiedError):
        await auth.delete_pending_member(db_session, company_id=company.id, member_id=member.id)

    assert await user_row(db_session, user.id) is not None


async def test_delete_sees_a_password_change_made_while_waiting_for_the_lock(committed_db):
    """Spec 13 · case 35."""
    factory, users, companies = committed_db
    async with factory() as session:
        company = await make_company(session, "Corrida Exclusao")
        user, member = await make_member(session, company, pending=True)
        await session.commit()
    companies.append(company.id)
    users.append(user.id)

    async with factory() as change, factory() as removal:
        # Simulates Spec 14: the user row is locked and the password changed
        await change.execute(select(User.id).where(User.id == user.id).with_for_update())
        await change.execute(
            update(User)
            .where(User.id == user.id)
            .values(must_change_password=False, temporary_password_expires_at=None)
        )
        deleting = asyncio.create_task(
            auth.delete_pending_member(removal, company_id=company.id, member_id=member.id)
        )
        await asyncio.sleep(0.3)
        assert not deleting.done()
        await change.commit()
        with pytest.raises(auth.MemberAlreadyVerifiedError):
            await deleting
        await removal.rollback()

    async with factory() as session:
        assert await session.scalar(select(func.count()).select_from(User).where(User.id == user.id)) == 1


# --- isolation, transactions and logs ---------------------------------------------------------


def calls(company_id, member_id, admin_id):
    return {
        "get_member": lambda s: auth.get_member(s, company_id=company_id, member_id=member_id, for_update=True),
        "update_member_role": lambda s: auth.update_member_role(
            s, company_id=company_id, member_id=member_id, role=auth.CompanyRole.ADMIN
        ),
        "set_member_active": lambda s: auth.set_member_active(
            s, company_id=company_id, member_id=member_id, is_active=False
        ),
        "update_member_profile": lambda s: auth.update_member_profile(
            s, company_id=company_id, member_id=member_id, name="Invasor", phone=None
        ),
        "reset_temporary_password": lambda s: auth.reset_temporary_password(
            s, company_id=company_id, member_id=member_id, issued_by=admin_id
        ),
        "delete_pending_member": lambda s: auth.delete_pending_member(
            s, company_id=company_id, member_id=member_id
        ),
    }


@pytest.mark.parametrize(
    "function",
    [
        "get_member",
        "update_member_role",
        "set_member_active",
        "update_member_profile",
        "reset_temporary_password",
        "delete_pending_member",
    ],
)
async def test_member_of_another_company_is_never_touched(
    db_session, company, other_company, admin, function
):
    """Spec 13 · case 36."""
    user, member = await make_member(db_session, other_company, name="Alheio", pending=True)
    token = await make_token(db_session, user, other_company)
    before = await user_row(db_session, user.id)
    snapshot = (before.name, before.password_hash, before.temporary_password_issued_at)

    result = await calls(company.id, member.id, admin[0].id)[function](db_session)

    assert result in (None, False)
    after = await user_row(db_session, user.id)
    assert (after.name, after.password_hash, after.temporary_password_issued_at) == snapshot
    row = await db_session.scalar(select(CompanyMember).where(CompanyMember.id == member.id))
    assert (row.role, row.is_active) == ("cook", True)
    assert await is_open(db_session, token)


async def test_no_contract_function_commits(db_session, company, admin, monkeypatch):
    """Spec 13 · case 37."""
    commits: list[str] = []

    async def no_commit() -> None:
        commits.append("commit")

    monkeypatch.setattr(db_session, "commit", no_commit)
    _, member = await make_member(db_session, company, pending=True)
    issued = await create(db_session, company, admin[0])

    await auth.get_email_status(db_session, email=admin[0].email, company_id=company.id)
    await auth.list_members(db_session, company_id=company.id, filters=auth.MemberFilters(), params=PAGE)
    await auth.count_active_members_by_role(db_session, company_id=company.id)
    await auth.lock_active_admins(db_session, company_id=company.id)
    await auth.revoke_member_sessions(db_session, user_id=issued.member.user_id, company_id=company.id)
    for function in calls(company.id, member.id, admin[0].id).values():
        await function(db_session)

    assert commits == []


async def test_temporary_password_never_reaches_the_logs(db_session, company, admin, caplog):
    """Spec 13 · case 38."""
    caplog.set_level(logging.DEBUG)
    # The auth loggers do not propagate to the root handler used by caplog
    auth_logger = logging.getLogger("src.modules.auth")
    auth_logger.addHandler(caplog.handler)
    try:
        issued = await create(db_session, company, admin[0])
        reset = await auth.reset_temporary_password(
            db_session, company_id=company.id, member_id=issued.member.member_id, issued_by=admin[0].id
        )
    finally:
        auth_logger.removeHandler(caplog.handler)

    assert issued.temporary_password not in caplog.text
    assert reset.temporary_password not in caplog.text
