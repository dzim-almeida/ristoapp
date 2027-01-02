"""Team 01: GET /api/v1/team/members and GET /api/v1/team/members/summary."""

from datetime import UTC, datetime

import pytest

from tests.modules.team.conftest import bearer, error

pytestmark = pytest.mark.anyio

URL = "/api/v1/team/members"
SUMMARY = "/api/v1/team/members/summary"

D1 = datetime(2024, 2, 1, tzinfo=UTC)
D2 = datetime(2024, 3, 1, tzinfo=UTC)
D3 = datetime(2024, 4, 1, tzinfo=UTC)
D4 = datetime(2024, 5, 1, tzinfo=UTC)


async def names(client, headers, **params) -> list[str]:
    response = await client.get(URL, headers=headers, params=params)
    assert response.status_code == 200, response.text
    return [item["name"] for item in response.json()["data"]]


# --- access ----------------------------------------------------------------------------------


async def test_members_require_a_token(client):
    """Team 01 · case 01."""
    response = await client.get(URL)

    assert response.status_code == 401
    assert error(response)["code"] == "ACCESS_TOKEN_INVALID"


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_members_require_an_admin(client, make_member, company_a, role):
    """Team 01 · case 02."""
    user, _ = await make_member(company_a, role=role)

    response = await client.get(URL, headers=bearer(user, company_a, role))

    assert response.status_code == 403
    assert error(response)["code"] == "FORBIDDEN_ROLE"


async def test_summary_requires_an_admin(client, make_member, company_a):
    """Team 01 · case 03."""
    user, _ = await make_member(company_a, role="cook")

    response = await client.get(SUMMARY, headers=bearer(user, company_a, "cook"))

    assert response.status_code == 403
    assert error(response)["code"] == "FORBIDDEN_ROLE"


# --- list ------------------------------------------------------------------------------------


async def test_members_only_of_the_token_company(client, as_admin, make_member, company_a, company_b):
    """Team 01 · case 04."""
    await make_member(company_a, name="Daqui", joined_at=D1)
    await make_member(company_b, name="De Fora")

    assert await names(client, as_admin) == ["Admin A", "Daqui"]


async def test_member_item_fields(client, as_admin, make_member, company_a):
    """Team 01 · case 05."""
    user, member = await make_member(
        company_a, name="Beatriz Helena Lima", phone="11987654321", role="stockist", joined_at=D1
    )

    response = await client.get(URL, headers=as_admin, params={"search": "Beatriz"})

    [item] = response.json()["data"]
    assert item == {
        "id": str(member.id),
        "user_id": str(user.id),
        "name": "Beatriz Helena Lima",
        "email": user.email,
        "phone": "11987654321",
        "role": "stockist",
        "is_owner": False,
        "status": "active",
        "joined_at": "2024-02-01T00:00:00Z",
    }


async def test_members_say_who_the_owner_is(client, as_admin, make_member, company_a):
    """Team 06 · case 31."""
    await make_member(company_a, name="Outro Admin", role="admin")
    await make_member(company_a, name="Cozinheiro")

    response = await client.get(URL, headers=as_admin)

    owners = {item["name"]: item["is_owner"] for item in response.json()["data"]}
    assert owners == {"Admin A": True, "Outro Admin": False, "Cozinheiro": False}


async def test_member_status_is_derived(client, as_admin, make_member, company_a):
    """Team 01 · case 06."""
    await make_member(company_a, name="Verificado", joined_at=D1)
    await make_member(company_a, name="Pendente", pending=True, joined_at=D2)
    await make_member(company_a, name="Inativo", is_active=False, joined_at=D3)
    await make_member(company_a, name="Pendente Inativo", pending=True, is_active=False, joined_at=D4)

    response = await client.get(URL, headers=as_admin)

    statuses = {item["name"]: item["status"] for item in response.json()["data"]}
    assert statuses == {
        "Admin A": "active",
        "Verificado": "active",
        "Pendente": "pending",
        "Inativo": "inactive",
        "Pendente Inativo": "inactive",
    }


async def test_members_are_ordered_active_first_then_by_joined_at(
    client, as_admin, make_member, company_a
):
    """Team 01 · case 07."""
    await make_member(company_a, name="Inativo Antigo", is_active=False, joined_at=D1)
    await make_member(company_a, name="Ativo Novo", joined_at=D4)
    await make_member(company_a, name="Pendente", pending=True, joined_at=D2)
    await make_member(company_a, name="Inativo Novo", is_active=False, joined_at=D3)

    assert await names(client, as_admin) == [
        "Admin A",
        "Pendente",
        "Ativo Novo",
        "Inativo Antigo",
        "Inativo Novo",
    ]


async def test_filter_by_role(client, as_admin, make_member, company_a):
    """Team 01 · case 08."""
    await make_member(company_a, name="Cozinheiro", role="cook")
    await make_member(company_a, name="Estoquista", role="stockist")

    assert await names(client, as_admin, role="cook") == ["Cozinheiro"]


async def test_filter_pending(client, as_admin, make_member, company_a):
    """Team 01 · case 09."""
    await make_member(company_a, name="Pendente", pending=True)
    await make_member(company_a, name="Pendente Inativo", pending=True, is_active=False)

    assert await names(client, as_admin, status="pending") == ["Pendente"]


async def test_filter_inactive(client, as_admin, make_member, company_a):
    """Team 01 · case 10."""
    await make_member(company_a, name="Inativo", is_active=False, joined_at=D1)
    await make_member(company_a, name="Pendente Inativo", pending=True, is_active=False, joined_at=D2)
    await make_member(company_a, name="Ativo")

    assert await names(client, as_admin, status="inactive") == ["Inativo", "Pendente Inativo"]


async def test_search_by_name_ignores_case(client, as_admin, make_member, company_a):
    """Team 01 · case 11."""
    await make_member(company_a, name="Beatriz Helena Lima")

    assert await names(client, as_admin, search="BEATRIZ") == ["Beatriz Helena Lima"]


async def test_search_by_email(client, as_admin, make_member, company_a):
    """Team 01 · case 12."""
    await make_member(company_a, name="Marcos", email="marcos.silva@ristoapp.com.br")

    assert await names(client, as_admin, search="marcos.silva@") == ["Marcos"]


@pytest.mark.parametrize(("search", "expected"), [("%", ["Promo 50%"]), ("_", ["Conta a_b"])])
async def test_search_wildcards_are_literal(client, as_admin, make_member, company_a, search, expected):
    """Team 01 · case 13."""
    await make_member(company_a, name="Promo 50%", email="promo@ristoapp.com.br")
    await make_member(company_a, name="Conta a_b", email="conta@ristoapp.com.br")

    assert await names(client, as_admin, search=search) == expected


async def test_blank_search_is_no_search(client, as_admin, make_member, company_a):
    """Team 01 · case 14."""
    await make_member(company_a, name="Outro", joined_at=D1)

    assert await names(client, as_admin, search="   ") == await names(client, as_admin)


async def test_filters_combine(client, as_admin, make_member, company_a):
    """Team 01 · case 15."""
    await make_member(company_a, name="Mariana", role="cook")
    await make_member(company_a, name="Marta Pendente", role="cook", pending=True)
    await make_member(company_a, name="Mauro", role="stockist")
    await make_member(company_a, name="Joana", role="cook")

    assert await names(client, as_admin, role="cook", status="active", search="ma") == ["Mariana"]


async def test_pagination_meta(client, as_admin, make_member, company_a):
    """Team 01 · case 16."""
    for index in range(4):
        await make_member(company_a, name=f"Membro {index}", joined_at=datetime(2024, 6, index + 1, tzinfo=UTC))

    response = await client.get(URL, headers=as_admin, params={"page_size": 2})

    body = response.json()
    assert len(body["data"]) == 2
    assert body["meta"] == {"page": 1, "page_size": 2, "total_items": 5, "total_pages": 3}


async def test_page_past_the_end_is_empty(client, as_admin, make_member, company_a):
    """Team 01 · case 17."""
    for _ in range(4):
        await make_member(company_a)

    response = await client.get(URL, headers=as_admin, params={"page": 10})

    assert response.status_code == 200
    assert response.json()["data"] == []


@pytest.mark.parametrize(
    ("params", "field"),
    [
        pytest.param({"role": "manager"}, "role", id="case-18-role"),
        pytest.param({"status": "deleted"}, "status", id="case-19-status"),
        pytest.param({"search": "x" * 101}, "search", id="case-20-search"),
    ],
)
async def test_invalid_query_is_a_validation_error(client, as_admin, params, field):
    """Team 01 · cases 18, 19 and 20."""
    response = await client.get(URL, headers=as_admin, params=params)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"
    assert field in [detail["field"] for detail in error(response)["details"]]


async def test_unknown_query_parameter_is_refused(client, as_admin, company_b):
    """Team 01 · case 21."""
    response = await client.get(URL, headers=as_admin, params={"company_id": str(company_b.id)})

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


# --- summary ---------------------------------------------------------------------------------


async def test_summary_counts_active_members_by_role(client, as_admin, make_member, company_a):
    """Team 01 · case 22."""
    await make_member(company_a, role="admin")
    await make_member(company_a, role="stockist")
    await make_member(company_a, role="stockist")
    await make_member(company_a, role="stockist", pending=True)
    for _ in range(3):
        await make_member(company_a, role="cook")
    await make_member(company_a, role="cook", is_active=False)
    await make_member(company_a, role="admin", is_active=False)

    response = await client.get(SUMMARY, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"] == {"total": 8, "admin": 2, "stockist": 3, "cook": 3}


async def test_summary_with_only_the_admin(client, as_admin):
    """Team 01 · case 23."""
    response = await client.get(SUMMARY, headers=as_admin)

    assert response.json()["data"] == {"total": 1, "admin": 1, "stockist": 0, "cook": 0}


async def test_summary_ignores_other_companies(client, as_admin, make_member, company_b):
    """Team 01 · case 24."""
    await make_member(company_b, role="cook")
    await make_member(company_b, role="admin")

    response = await client.get(SUMMARY, headers=as_admin)

    assert response.json()["data"] == {"total": 1, "admin": 1, "stockist": 0, "cook": 0}


# --- headers ---------------------------------------------------------------------------------


async def test_team_responses_are_never_cached(client, as_admin, make_member, company_a):
    """Team 01 · case 25."""
    cook, _ = await make_member(company_a, role="cook")

    ok = await client.get(URL, headers=as_admin)
    forbidden = await client.get(URL, headers=bearer(cook, company_a, "cook"))

    assert (ok.status_code, forbidden.status_code) == (200, 403)
    assert ok.headers.get("cache-control") == "no-store"
    assert forbidden.headers.get("cache-control") == "no-store"


async def test_auth_responses_are_still_never_cached(client):
    """Team 01 · case 26."""
    response = await client.post("/api/v1/auth/login", json={"email": "x"})

    assert response.status_code == 422
    assert response.headers.get("cache-control") == "no-store"
