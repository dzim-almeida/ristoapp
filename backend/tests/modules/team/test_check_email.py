"""Team 02: POST /api/v1/team/members/check-email."""

import pytest

from tests.modules.team.conftest import bearer, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/team/members/check-email"


async def check(client, headers, email):
    return await client.post(URL, headers=headers, json={"email": email})


async def test_check_email_requires_a_token(client):
    """Team 02 · case 01."""
    response = await client.post(URL, json={"email": "a@ristoapp.com.br"})

    assert response.status_code == 401
    assert error(response)["code"] == "ACCESS_TOKEN_INVALID"


async def test_check_email_requires_an_admin(client, make_member, company_a):
    """Team 02 · case 02."""
    user, _ = await make_member(company_a, role="stockist")

    response = await check(client, bearer(user, company_a, "stockist"), "a@ristoapp.com.br")

    assert response.status_code == 403
    assert error(response)["code"] == "FORBIDDEN_ROLE"


async def test_unknown_email_is_available(client, as_admin):
    """Team 02 · case 03."""
    response = await check(client, as_admin, "ninguem@ristoapp.com.br")

    assert response.status_code == 200
    assert response.json()["data"] == {"status": "available"}


@pytest.mark.parametrize(
    "state",
    [
        pytest.param({}, id="case-04-active"),
        pytest.param({"is_active": False}, id="case-05-inactive"),
        pytest.param({"pending": True}, id="case-05-pending"),
    ],
)
async def test_email_of_this_team_is_already_member(client, as_admin, make_member, company_a, state):
    """Team 02 · cases 04 and 05."""
    user, _ = await make_member(company_a, **state)

    response = await check(client, as_admin, user.email)

    assert response.json()["data"] == {"status": "already_member"}


async def test_own_email_is_already_member(client, as_admin, admin_a):
    """Team 02 · case 06."""
    response = await check(client, as_admin, admin_a[0].email)

    assert response.json()["data"] == {"status": "already_member"}


async def test_email_of_another_restaurant_is_in_use_and_reveals_nothing(
    client, as_admin, make_member, company_b
):
    """Team 02 · cases 07 and 09."""
    user, _ = await make_member(company_b, name="Pessoa de Fora")

    response = await check(client, as_admin, user.email)

    assert response.json() == {"success": True, "data": {"status": "email_in_use"}}


async def test_email_is_normalized_before_the_check(client, as_admin, make_member, company_a):
    """Team 02 · case 08."""
    await make_member(company_a, email="fernanda@exemplo.com")

    response = await check(client, as_admin, "  Fernanda@Exemplo.COM ")

    assert response.status_code == 200
    assert response.json()["data"] == {"status": "already_member"}


async def test_malformed_email_is_a_validation_error(client, as_admin):
    """Team 02 · case 10."""
    response = await check(client, as_admin, "sem-arroba")

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert [d["field"] for d in error(response)["details"]] == ["email"]


async def test_extra_field_is_a_validation_error(client, as_admin, company_b):
    """Team 02 · case 11."""
    response = await client.post(
        URL, headers=as_admin, json={"email": "a@ristoapp.com.br", "company_id": str(company_b.id)}
    )

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
