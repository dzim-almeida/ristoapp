"""Settings 01: operational parameters of the company, versioned (admin)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.modules.settings.database.model import ParameterVersion
from tests.modules.team.conftest import bearer, create_member

pytestmark = pytest.mark.anyio

URL = "/api/v1/settings/parameters"
HISTORY_URL = f"{URL}/history"

DEFAULT_BODY = {
    "cmv_profitable_below": "28.00",
    "cmv_alert_above": "35.00",
    "margin_critical_below": "20.00",
    "margin_target_above": "40.00",
    "default_markup": "2.80",
    "critical_stock_percent": 50,
    "expiring_soon_hours": 24,
}


def body(**overrides) -> dict:
    return {**DEFAULT_BODY, **overrides}


async def versions(session, company) -> int:
    stmt = select(func.count()).select_from(ParameterVersion).where(
        ParameterVersion.company_id == company.id
    )
    return await session.scalar(stmt)


def stored_version(company, admin, effective_from: datetime, **values) -> ParameterVersion:
    defaults = {
        "cmv_profitable_below": Decimal("28.00"),
        "cmv_alert_above": Decimal("35.00"),
        "margin_critical_below": Decimal("20.00"),
        "margin_target_above": Decimal("40.00"),
        "default_markup": Decimal("2.80"),
        "critical_stock_percent": 50,
        "expiring_soon_hours": 24,
    }
    return ParameterVersion(
        company_id=company.id,
        created_by=admin.id,
        created_by_name=admin.name,
        effective_from=effective_from,
        **{**defaults, **values},
    )


def error(response) -> dict:
    return response.json()["error"]


async def test_get_without_version_returns_defaults_not_confirmed(client, as_admin):
    """Settings 01 · case 7."""
    response = await client.get(URL, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"] == {"confirmed": False, "effective_from": None, **DEFAULT_BODY}
    assert response.headers["cache-control"] == "no-store"


async def test_first_patch_without_changes_confirms(client, db_session, as_admin, company_a):
    """Settings 01 · case 8."""
    response = await client.patch(URL, json=body(), headers=as_admin)

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["confirmed"] is True
    assert data["effective_from"] is not None
    assert await versions(db_session, company_a) == 1


async def test_patch_without_changes_after_confirming_creates_nothing(
    client, db_session, as_admin, company_a
):
    """Settings 01 · case 9."""
    await client.patch(URL, json=body(), headers=as_admin)

    response = await client.patch(URL, json=body(reason="Sem mudança"), headers=as_admin)

    assert response.status_code == 200
    assert await versions(db_session, company_a) == 1


async def test_patch_with_new_markup_creates_a_version(client, db_session, as_admin, company_a):
    """Settings 01 · case 10."""
    await client.patch(URL, json=body(), headers=as_admin)

    response = await client.patch(URL, json=body(default_markup="3.1"), headers=as_admin)

    assert response.json()["data"]["default_markup"] == "3.10"
    assert await versions(db_session, company_a) == 2
    assert (await client.get(URL, headers=as_admin)).json()["data"]["default_markup"] == "3.10"


async def test_decimals_are_text_and_json_numbers_are_refused(client, as_admin):
    """Settings 01 · case 11."""
    response = await client.patch(URL, json=body(default_markup=2.8), headers=as_admin)

    assert response.status_code == 422
    assert "default_markup" in [detail["field"] for detail in error(response)["details"]]


@pytest.mark.parametrize("alert", ["28.00", "20.00"])
async def test_cmv_alert_must_be_above_profitable(client, db_session, as_admin, company_a, alert):
    """Settings 01 · case 12."""
    response = await client.patch(URL, json=body(cmv_alert_above=alert), headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == (
        "INVALID_PARAMETER_RANGES",
        "cmv_alert_above",
    )
    assert error(response)["message"] == "O alerta de CMV precisa ser maior que o limite rentável."
    assert await versions(db_session, company_a) == 0


@pytest.mark.parametrize("target", ["20.00", "10.00"])
async def test_margin_target_must_be_above_critical(client, as_admin, target):
    """Settings 01 · case 13."""
    response = await client.patch(URL, json=body(margin_target_above=target), headers=as_admin)

    assert response.status_code == 422
    assert (error(response)["code"], error(response)["field"]) == (
        "INVALID_PARAMETER_RANGES",
        "margin_target_above",
    )
    assert error(response)["message"] == "A meta de margem precisa ser maior que o limite crítico."


PERCENT_MESSAGE = "Informe um percentual entre 0,01 e 99,99."


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("cmv_profitable_below", "0", PERCENT_MESSAGE),
        ("cmv_alert_above", "100", PERCENT_MESSAGE),
        ("margin_critical_below", "0.00", PERCENT_MESSAGE),
        ("margin_target_above", "100.00", PERCENT_MESSAGE),
        ("cmv_alert_above", "35.001", PERCENT_MESSAGE),
        ("default_markup", "0.99", "Informe um markup entre 1,00 e 20,00."),
        ("default_markup", "20.01", "Informe um markup entre 1,00 e 20,00."),
        ("critical_stock_percent", 0, "Informe um percentual inteiro entre 1 e 99."),
        ("critical_stock_percent", 100, "Informe um percentual inteiro entre 1 e 99."),
        ("expiring_soon_hours", 0, "Informe entre 1 e 720 horas."),
        ("expiring_soon_hours", 721, "Informe entre 1 e 720 horas."),
    ],
)
async def test_bounds_are_enforced_with_screen_messages(client, as_admin, field, value, message):
    """Settings 01 · case 14."""
    response = await client.patch(URL, json=body(**{field: value}), headers=as_admin)

    assert response.status_code == 422
    assert {"field": field, "message": message} in error(response)["details"]


async def test_reason_blank_becomes_null_and_long_is_refused(client, db_session, as_admin, company_a):
    """Settings 01 · case 15."""
    await client.patch(URL, json=body(reason="   "), headers=as_admin)
    version = await db_session.scalar(
        select(ParameterVersion).where(ParameterVersion.company_id == company_a.id)
    )
    assert version.reason is None

    response = await client.patch(URL, json=body(reason="x" * 301), headers=as_admin)
    assert response.status_code == 422


async def test_unknown_field_is_422(client, as_admin):
    """Settings 01 · case 16."""
    response = await client.patch(URL, json=body(company_id="x"), headers=as_admin)

    assert response.status_code == 422


@pytest.mark.parametrize("role", ["stockist", "cook"])
@pytest.mark.parametrize(
    ("method", "path"), [("GET", URL), ("PATCH", URL), ("GET", HISTORY_URL)]
)
async def test_non_admin_is_forbidden(client, db_session, company_a, role, method, path):
    """Settings 01 · case 17."""
    user, _ = await create_member(db_session, company_a, role=role)

    response = await client.request(
        method, path, json=body() if method == "PATCH" else None, headers=bearer(user, company_a, role)
    )

    assert response.status_code == 403
    assert error(response)["code"] == "FORBIDDEN_ROLE"


async def test_versions_are_isolated_by_company(client, db_session, as_admin, company_b):
    """Settings 01 · case 18."""
    await client.patch(URL, json=body(default_markup="4.00"), headers=as_admin)
    admin_b, _ = await create_member(db_session, company_b, role="admin")
    headers_b = bearer(admin_b, company_b, "admin")

    parameters = (await client.get(URL, headers=headers_b)).json()["data"]
    history = (await client.get(HISTORY_URL, headers=headers_b)).json()

    assert (parameters["confirmed"], parameters["default_markup"]) == (False, "2.80")
    assert history["data"] == []


async def test_history_lists_newest_first_with_changes_and_author(client, as_admin):
    """Settings 01 · case 19."""
    await client.patch(URL, json=body(), headers=as_admin)
    await client.patch(
        URL, json=body(default_markup="3.00", expiring_soon_hours=48, reason="Revisão"), headers=as_admin
    )

    response = await client.get(HISTORY_URL, headers=as_admin)

    assert response.status_code == 200
    newest, oldest = response.json()["data"]
    assert newest["changed_by_name"] == "Carlos André"
    assert newest["reason"] == "Revisão"
    assert newest["changes"] == [
        {"field": "default_markup", "previous": "2.80", "new": "3.00"},
        {"field": "expiring_soon_hours", "previous": "24", "new": "48"},
    ]
    assert oldest["changes"] == []


async def test_history_of_a_first_version_with_changes_compares_with_defaults(client, as_admin):
    """Settings 01 · case 20 (and a first version with a change)."""
    await client.patch(URL, json=body(critical_stock_percent=40), headers=as_admin)

    [item] = (await client.get(HISTORY_URL, headers=as_admin)).json()["data"]

    assert item["changes"] == [{"field": "critical_stock_percent", "previous": "50", "new": "40"}]


async def test_history_pages_compare_with_the_right_previous_version(
    client, db_session, as_admin, admin_a, company_a
):
    """Settings 01 · case 21."""
    start = datetime.now(UTC) - timedelta(days=30)
    db_session.add_all(
        stored_version(company_a, admin_a, start + timedelta(hours=i), expiring_soon_hours=i + 1)
        for i in range(25)
    )
    await db_session.flush()

    response = await client.get(HISTORY_URL, params={"page": 2, "page_size": 20}, headers=as_admin)

    body_ = response.json()
    assert len(body_["data"]) == 5
    assert body_["meta"]["total_items"] == 25
    first = body_["data"][0]  # the 5th version (expiring 5), after the 4th (expiring 4)
    assert first["changes"] == [{"field": "expiring_soon_hours", "previous": "4", "new": "5"}]
    last = body_["data"][-1]  # the 1st version, compared with the defaults (24 hours)
    assert last["changes"] == [{"field": "expiring_soon_hours", "previous": "24", "new": "1"}]

    page_1 = await client.get(HISTORY_URL, params={"page": 1, "page_size": 20}, headers=as_admin)
    edge = page_1.json()["data"][-1]  # the 6th version: its previous one is on page 2
    assert edge["changes"] == [{"field": "expiring_soon_hours", "previous": "5", "new": "6"}]


async def test_log_has_ids_and_field_names_only(client, as_admin, admin_a, company_a, settings_logs):
    """Settings 01 · case 22."""
    await client.patch(URL, json=body(default_markup="3.33", reason="Motivo secreto"), headers=as_admin)

    [record] = [r for r in settings_logs.records if r.getMessage() == "parameters_updated"]
    assert record.company_id == str(company_a.id)
    assert record.user_id == str(admin_a.id)
    assert record.fields == ["default_markup"]
    logged = " ".join(str(value) for value in vars(record).values())
    assert "3.33" not in logged
    assert "Motivo secreto" not in logged
