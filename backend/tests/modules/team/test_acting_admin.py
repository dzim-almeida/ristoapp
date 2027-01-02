"""Team 06: the database, not the token, says who is an admin when a team write arrives."""

import pytest
from sqlalchemy import func, select, update

from src.modules.auth.database.model import Company, CompanyMember, User
from tests.modules.team.conftest import bearer, create_session_token, error, snapshot

pytestmark = pytest.mark.anyio

BASE = "/api/v1/team/members"
FORBIDDEN_ROLE = "Operação não autorizada para o seu perfil de acesso."

ACTIONS = [
    ("PATCH", "/role", {"role": "stockist"}),
    ("PATCH", "/status", {"is_active": False}),
    ("PATCH", "", {"name": "Nome Trocado", "phone": None}),
    ("POST", "/temporary-password", None),
    ("DELETE", "", None),
]


async def six_writes(client, headers, member_id) -> list:
    responses = [
        await client.post(
            BASE,
            headers=headers,
            json={"email": "novo@exemplo.com", "name": "Pessoa Nova", "phone": None, "role": "cook"},
        )
    ]
    for method, suffix, json in ACTIONS:
        url = f"{BASE}/{member_id}{suffix}"
        responses.append(await client.request(method, url, headers=headers, json=json))
    return responses


def outdated(statement):
    """The change of another request: the objects already loaded by the test keep the old values."""
    return statement.execution_options(synchronize_session=False)


def demoted(user, member, company):
    return update(CompanyMember).where(CompanyMember.id == member.id).values(role="cook")


def deactivated(user, member, company):
    return update(CompanyMember).where(CompanyMember.id == member.id).values(is_active=False)


def account_disabled(user, member, company):
    return update(User).where(User.id == user.id).values(is_active=False)


def password_pending(user, member, company):
    return (
        update(User)
        .where(User.id == user.id)
        .values(
            must_change_password=True,
            temporary_password_expires_at=func.now(),
            temporary_password_issued_at=func.now(),
        )
    )


def company_disabled(user, member, company):
    return update(Company).where(Company.id == company.id).values(is_active=False)


@pytest.mark.parametrize(
    "change",
    [
        pytest.param(demoted, id="case-22-demoted"),
        pytest.param(deactivated, id="case-23-deactivated"),
        pytest.param(account_disabled, id="case-24-account-disabled"),
        pytest.param(password_pending, id="case-25-temporary-password-pending"),
        pytest.param(company_disabled, id="case-26-company-disabled"),
    ],
)
async def test_an_old_admin_token_writes_nothing(
    client, db_session, make_member, company_a, admin_a, no_temporary_password, change
):
    """Team 06 · cases 22 to 26."""
    actor, link = await make_member(company_a, name="Admin B", role="admin")
    # Pending: every one of the six writes would accept this member
    target, target_link = await make_member(company_a, role="cook", pending=True)
    await create_session_token(db_session, target, company_a)
    await db_session.execute(outdated(change(actor, link, company_a)))
    before = await snapshot(db_session, target.id)
    users = await db_session.scalar(select(func.count()).select_from(User))

    responses = await six_writes(client, bearer(actor, company_a, "admin"), target_link.id)

    assert [r.status_code for r in responses] == [403] * 6
    assert {(error(r)["code"], error(r)["message"]) for r in responses} == {("FORBIDDEN_ROLE", FORBIDDEN_ROLE)}
    assert await snapshot(db_session, target.id) == before
    assert await db_session.scalar(select(func.count()).select_from(User)) == users


@pytest.mark.parametrize(("method", "suffix", "json"), ACTIONS)
async def test_the_owner_of_another_company_is_not_found(
    client, db_session, make_member, company_a, company_b, admin_a, no_temporary_password, method, suffix, json
):
    """Team 06 · case 27: the 404 comes before any owner rule."""
    actor, _ = await make_member(company_a, role="admin")
    owner, owner_link = await make_member(company_b, role="admin", is_owner=True)
    await create_session_token(db_session, owner, company_b)
    before = await snapshot(db_session, owner.id)

    response = await client.request(
        method, f"{BASE}/{owner_link.id}{suffix}", headers=bearer(actor, company_a, "admin"), json=json
    )

    assert response.status_code == 404
    assert error(response)["code"] == "MEMBER_NOT_FOUND"
    assert await snapshot(db_session, owner.id) == before
