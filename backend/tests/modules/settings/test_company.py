"""Settings 02: company data read, edited and audited by the admin."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select

from src.modules.settings.database.model import CompanyChange
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio

URL = "/api/v1/settings/company"
HISTORY_URL = f"{URL}/history"

ADDRESS = {
    "zip_code": "63500-000",
    "street": "Rua Floriano Peixoto",
    "number": "120",
    "complement": "",
    "district": "Centro",
    "city": "Iguatu",
    "state": "ce",
}


@pytest.fixture
async def profiled(db_session, company_a):
    """Company A with the full profile of the Figma screen."""
    company_a.corporate_name = "La Piazza Restaurante Ltda."
    company_a.trade_name = "La Piazza"
    company_a.document = "11222333000181"
    company_a.phone = "8835812525"
    company_a.address_zip_code = "63500000"
    company_a.address_street = "Rua Floriano Peixoto"
    company_a.address_number = "120"
    company_a.address_district = "Centro"
    company_a.address_city = "Iguatu"
    company_a.address_state = "CE"
    await db_session.flush()
    return company_a


def form(**overrides) -> dict:
    values = {
        "corporate_name": "La Piazza Restaurante Ltda.",
        "trade_name": "La Piazza",
        "phone": "(88) 3581-2525",
        "address": ADDRESS,
    }
    return {**values, **overrides}


async def history_rows(session, company) -> int:
    stmt = select(func.count()).select_from(CompanyChange).where(CompanyChange.company_id == company.id)
    return await session.scalar(stmt)


def error(response) -> dict:
    return response.json()["error"]


async def test_get_returns_the_whole_profile(client, as_admin, profiled):
    """Settings 02 · case 1."""
    response = await client.get(URL, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"] == {
        "corporate_name": "La Piazza Restaurante Ltda.",
        "trade_name": "La Piazza",
        "display_name": "La Piazza",
        "cnpj": "11222333000181",
        "phone": "8835812525",
        "address": {
            "zip_code": "63500000",
            "street": "Rua Floriano Peixoto",
            "number": "120",
            "complement": None,
            "district": "Centro",
            "city": "Iguatu",
            "state": "CE",
        },
    }


async def test_get_without_address_returns_null(client, as_admin):
    """Settings 02 · case 2."""
    response = await client.get(URL, headers=as_admin)

    assert response.json()["data"]["address"] is None


@pytest.mark.parametrize("role", ["stockist", "cook"])
@pytest.mark.parametrize(("method", "path"), [("GET", URL), ("PATCH", URL), ("GET", HISTORY_URL)])
async def test_non_admin_is_forbidden(client, db_session, company_a, role, method, path):
    """Settings 02 · case 3."""
    user, _ = await create_member(db_session, company_a, role=role)

    response = await client.request(
        method, path, json=form() if method == "PATCH" else None, headers=bearer(user, company_a, role)
    )

    assert response.status_code == 403
    assert error(response)["code"] == "FORBIDDEN_ROLE"


async def test_patch_changes_the_city_and_records_history(client, db_session, as_admin, profiled):
    """Settings 02 · case 4."""
    response = await client.patch(
        URL,
        json=form(address={**ADDRESS, "city": "Juazeiro do Norte"}, reason="Mudança de endereço"),
        headers=as_admin,
    )

    assert response.status_code == 200
    assert response.json()["data"]["address"]["city"] == "Juazeiro do Norte"
    [item] = (await client.get(HISTORY_URL, headers=as_admin)).json()["data"]
    assert item["changed_by_name"] == "Carlos André"
    assert item["reason"] == "Mudança de endereço"
    assert item["changes"] == [
        {"field": "address.city", "previous": "Iguatu", "new": "Juazeiro do Norte"}
    ]


async def test_patch_without_changes_records_nothing(client, db_session, as_admin, profiled):
    """Settings 02 · case 5."""
    response = await client.patch(URL, json=form(reason="Nada mudou"), headers=as_admin)

    assert response.status_code == 200
    assert await history_rows(db_session, profiled) == 0


async def test_empty_trade_name_shows_the_corporate_name(client, db_session, as_admin, profiled):
    """Settings 02 · case 6."""
    response = await client.patch(URL, json=form(trade_name="  "), headers=as_admin)

    data = response.json()["data"]
    assert (data["trade_name"], data["display_name"]) == (None, "La Piazza Restaurante Ltda.")
    [item] = (await client.get(HISTORY_URL, headers=as_admin)).json()["data"]
    assert item["changes"] == [{"field": "trade_name", "previous": "La Piazza", "new": None}]


async def test_null_address_removes_it_and_records_each_part(client, db_session, as_admin, profiled):
    """Settings 02 · case 7."""
    response = await client.patch(URL, json=form(address=None), headers=as_admin)

    assert response.json()["data"]["address"] is None
    [item] = (await client.get(HISTORY_URL, headers=as_admin)).json()["data"]
    assert [change["field"] for change in item["changes"]] == [
        "address.zip_code",
        "address.street",
        "address.number",
        "address.district",
        "address.city",
        "address.state",
    ]
    assert all(change["new"] is None for change in item["changes"])


async def test_partial_address_is_422_without_saving(client, db_session, as_admin, profiled):
    """Settings 02 · case 8."""
    address = {key: value for key, value in ADDRESS.items() if key != "city"}

    response = await client.patch(URL, json=form(address=address), headers=as_admin)

    assert response.status_code == 422
    assert "address.city" in [detail["field"] for detail in error(response)["details"]]
    assert await history_rows(db_session, profiled) == 0


@pytest.mark.parametrize(
    ("override", "field", "message"),
    [
        ({"zip_code": "123"}, "address.zip_code", "CEP inválido."),
        ({"state": "XX"}, "address.state", "UF inválida."),
    ],
)
async def test_invalid_zip_code_or_state_is_422(client, as_admin, profiled, override, field, message):
    """Settings 02 · case 9."""
    response = await client.patch(URL, json=form(address={**ADDRESS, **override}), headers=as_admin)

    assert response.status_code == 422
    assert {"field": field, "message": message} in error(response)["details"]


async def test_cnpj_in_the_body_is_refused(client, db_session, as_admin, profiled):
    """Settings 02 · case 10."""
    response = await client.patch(URL, json=form(cnpj="12345678000195", trade_name="X Y"), headers=as_admin)

    assert response.status_code == 422
    await db_session.refresh(profiled)
    assert (profiled.document, profiled.trade_name) == ("11222333000181", "La Piazza")


@pytest.mark.parametrize("missing", ["phone", "address"])
async def test_the_whole_form_is_required(client, as_admin, profiled, missing):
    """Settings 02 · case 11."""
    body = {key: value for key, value in form().items() if key != missing}

    response = await client.patch(URL, json=body, headers=as_admin)

    assert response.status_code == 422


async def test_reason_blank_becomes_null_and_long_is_refused(client, db_session, as_admin, profiled):
    """Settings 02 · case 12."""
    await client.patch(URL, json=form(trade_name="Piazza", reason=" "), headers=as_admin)
    change = await db_session.scalar(select(CompanyChange).where(CompanyChange.company_id == profiled.id))
    assert change.reason is None

    response = await client.patch(URL, json=form(reason="x" * 301), headers=as_admin)
    assert response.status_code == 422


async def test_admin_only_changes_the_own_company(client, db_session, as_admin, profiled, company_b):
    """Settings 02 · case 13."""
    await client.patch(URL, json=form(trade_name="Piazza Nova"), headers=as_admin)
    admin_b, _ = await create_member(db_session, company_b, role="admin")
    headers_b = bearer(admin_b, company_b, "admin")

    await db_session.refresh(company_b)
    assert company_b.trade_name == "Bistro B"
    assert (await client.get(HISTORY_URL, headers=headers_b)).json()["data"] == []
    assert (await client.get(URL, headers=headers_b)).json()["data"]["display_name"] == "Bistro B"


async def test_history_is_paginated_newest_first(client, db_session, as_admin, admin_a, profiled):
    """Settings 02 · case 14."""
    start = datetime.now(UTC) - timedelta(days=3)
    db_session.add_all(
        CompanyChange(
            company_id=profiled.id,
            created_by=admin_a.id,
            changed_by_name=admin_a.name,
            changed_at=start + timedelta(hours=i),
            changes=[{"field": "phone", "previous": None, "new": f"88358100{i:02d}"}],
        )
        for i in range(3)
    )
    await db_session.flush()

    response = await client.get(HISTORY_URL, params={"page": 1, "page_size": 2}, headers=as_admin)

    body = response.json()
    assert body["meta"]["total_items"] == 3
    assert [item["changes"][0]["new"] for item in body["data"]] == ["8835810002", "8835810001"]


async def test_inactive_company_is_404(client, db_session, as_admin, profiled):
    """Settings 02 · case 15."""
    profiled.is_active = False
    await db_session.flush()

    for response in (
        await client.get(URL, headers=as_admin),
        await client.patch(URL, json=form(trade_name="Outro"), headers=as_admin),
    ):
        assert response.status_code == 404
        assert error(response)["code"] == "COMPANY_NOT_FOUND"


async def test_log_has_ids_and_field_names_only(client, as_admin, admin_a, profiled, settings_logs):
    """Settings 02 · case 16."""
    await client.patch(URL, json=form(phone="(88) 99999-1234", reason="Telefone novo"), headers=as_admin)

    [record] = [r for r in settings_logs.records if r.getMessage() == "company_updated"]
    assert (record.company_id, record.user_id, record.fields) == (
        str(profiled.id),
        str(admin_a.id),
        ["phone"],
    )
    logged = " ".join(str(value) for value in vars(record).values())
    assert "88999991234" not in logged
    assert "Telefone novo" not in logged
