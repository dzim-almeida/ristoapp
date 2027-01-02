from contextlib import asynccontextmanager

import pytest
from sqlalchemy import select

from scripts import seed as seed_script
from scripts.seed import SeedInput, main, run, seed
from src.core.config import get_settings
from src.modules.auth.database.model import Company, CompanyMember, User
from src.modules.auth.security.password import verify_password

PASSWORD = "senha-super-secreta"
ARGV = [
    "--name", "Carlos Almeida",
    "--email", "Admin@RistoApp.com.br",
    "--company", "RistoApp Matriz",
    "--cnpj", "11.222.333/0001-81",
    "--password", PASSWORD,
]


def seed_input(**overrides) -> SeedInput:
    values = {
        "name": "Carlos Almeida",
        "email": "admin@ristoapp.com.br",
        "password": PASSWORD,
        "company": "RistoApp Matriz",
        "cnpj": "11.222.333/0001-81",
    }
    return SeedInput(**{**values, **overrides})


async def created_user(session) -> User | None:
    return await session.scalar(select(User).where(User.email == "admin@ristoapp.com.br"))


@pytest.fixture
def run_calls(monkeypatch) -> list:
    """Replace run() to prove main() stops before touching the database."""
    calls = []

    async def fake_run(data, *args, **kwargs):
        calls.append(data)

    monkeypatch.setattr(seed_script, "run", fake_run)
    return calls


@pytest.mark.anyio
async def test_seed_creates_company_user_and_admin_link(db_session):
    """Spec 03 · case 43."""
    assert await seed(db_session, seed_input()) is True

    user = await created_user(db_session)
    company = await db_session.scalar(select(Company).where(Company.document == "11222333000181"))
    member = await db_session.scalar(select(CompanyMember).where(CompanyMember.user_id == user.id))
    assert company.trade_name == "RistoApp Matriz"
    assert (member.company_id, member.role) == (company.id, "admin")
    assert user.terms_accepted_at is None and user.terms_version is None


@pytest.mark.anyio
async def test_seeded_admin_is_the_owner(db_session):
    """Auth 22 · case 15."""
    await seed(db_session, seed_input())

    user = await created_user(db_session)
    member = await db_session.scalar(select(CompanyMember).where(CompanyMember.user_id == user.id))
    assert member.is_owner is True


@pytest.mark.anyio
async def test_seed_is_idempotent_for_the_same_email(db_session):
    """Spec 03 · case 44."""
    await seed(db_session, seed_input())

    assert await seed(db_session, seed_input(company="Outra Empresa", cnpj=None)) is False

    companies = (await db_session.scalars(select(Company.trade_name))).all()
    assert "Outra Empresa" not in companies


def test_main_refuses_to_run_in_production(monkeypatch, run_calls):
    """Spec 03 · case 45."""
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("REFRESH_COOKIE_SECURE", "true")
    monkeypatch.setenv("OPERATIONAL_PAIRING_SECRET", "pairing-secret-with-at-least-32-characters")  # CORE-02
    monkeypatch.setenv("EMAIL_BACKEND", "resend")  # CORE-03: production refuses any other backend
    monkeypatch.setenv("RESEND_API_KEY", "re_test_key_not_real_0123456789")
    monkeypatch.setenv("EMAIL_FROM", "RistoApp <nao-responda@mail.exemplo.com.br>")
    get_settings.cache_clear()
    try:
        with pytest.raises(SystemExit, match="production"):
            main(ARGV)
    finally:
        get_settings.cache_clear()

    assert run_calls == []


def test_main_rejects_invalid_cnpj_without_echoing_the_password(capsys, run_calls):
    """Spec 03 · case 46."""
    argv = [*ARGV[:-4], "--cnpj", "11.222.333/0001-82", "--password", PASSWORD]

    with pytest.raises(SystemExit) as exc:
        main(argv)

    output = str(exc.value) + capsys.readouterr().out
    assert "cnpj" in output
    assert PASSWORD not in output
    assert run_calls == []


def test_main_validates_and_normalizes_before_running(run_calls):
    main(ARGV)

    assert run_calls == [seed_input()]


@pytest.mark.anyio
async def test_seeded_password_can_be_verified(db_session):
    """Spec 03 · case 47."""
    await seed(db_session, seed_input())

    user = await created_user(db_session)
    assert await verify_password(PASSWORD, user.password_hash) == (True, None)


@pytest.mark.anyio
async def test_run_output_never_contains_password_or_hash(db_session, capsys):
    @asynccontextmanager
    async def session_factory():
        yield db_session

    await run(seed_input(), session_factory)

    output = capsys.readouterr().out
    user = await created_user(db_session)
    assert "admin@ristoapp.com.br" in output
    assert PASSWORD not in output
    assert user.password_hash not in output
