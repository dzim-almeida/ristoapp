"""Create a company, an admin user and the link between them (development only).

Usage:
    python -m scripts.seed --name "Carlos Almeida" --email admin@ristoapp.com.br \
        --company "RistoApp Matriz" [--cnpj 11.222.333/0001-81]

The password is prompted without echo when --password is omitted (a password on
the command line stays in the shell history).
"""
import argparse
import asyncio
import getpass
import sys
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager

from pydantic import BaseModel, ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.core.database.session import AsyncSessionLocal
from src.core.validators import CNPJ, NormalizedEmail, Password, PersonName, TradeName
from src.modules.auth.database.model import Company, CompanyMember, CompanyRole, User
from src.modules.auth.security.password import hash_password


class SeedInput(BaseModel):
    """Same types as the API, so the seed never stores what the API would reject."""

    name: PersonName
    email: NormalizedEmail
    password: Password
    company: TradeName
    cnpj: CNPJ | None = None


async def seed(session: AsyncSession, data: SeedInput) -> bool:
    """Create company, user and admin link in one transaction.

    Return False, creating nothing, when the e-mail is already registered.
    """
    exists = await session.scalar(select(User.id).where(User.email == data.email))
    if exists:
        return False

    company = Company(corporate_name=data.company, trade_name=data.company, document=data.cnpj)
    user = User(
        name=data.name,
        email=data.email,
        password_hash=await hash_password(data.password),
    )
    session.add_all([company, user])
    await session.flush()
    session.add(
        CompanyMember(user_id=user.id, company_id=company.id, role=CompanyRole.ADMIN.value)
    )
    await session.commit()
    return True


async def run(
    data: SeedInput,
    session_factory: Callable[[], AbstractAsyncContextManager[AsyncSession]] = AsyncSessionLocal,
) -> None:
    async with session_factory() as session:
        created = await seed(session, data)

    # Never print the password or its hash
    if created:
        print(f"Created: {data.email} as admin of '{data.company}'.")
    else:
        print(f"User {data.email} already exists. Nothing was created.")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create the first company and admin user.")
    parser.add_argument("--name", required=True, help="Admin name")
    parser.add_argument("--email", required=True, help="Admin e-mail")
    parser.add_argument("--company", required=True, help="Company corporate name (also used as trade name)")
    parser.add_argument("--cnpj", help="CNPJ, with or without punctuation")
    parser.add_argument("--password", help="Prompted without echo when omitted")
    return parser.parse_args(argv)


def _format_errors(exc: ValidationError) -> str:
    # include_input=False: the default message would echo the typed password
    lines = [
        f"- {'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
        for error in exc.errors(include_input=False, include_url=False)
    ]
    return "Invalid data:\n" + "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    if get_settings().is_production:
        sys.exit("The seed cannot run in production.")

    args = _parse_args(argv)
    password = args.password or getpass.getpass("Admin password: ")

    try:
        data = SeedInput(
            name=args.name,
            email=args.email,
            password=password,
            company=args.company,
            cnpj=args.cnpj,
        )
    except ValidationError as exc:
        sys.exit(_format_errors(exc))

    # psycopg async does not work on the Windows default ProactorEventLoop
    loop_factory = asyncio.SelectorEventLoop if sys.platform == "win32" else None
    asyncio.run(run(data), loop_factory=loop_factory)


if __name__ == "__main__":
    main()
