"""Conservation mode routes (Inventory 16 §4; production decisions 52 and 90)."""

import uuid

import pytest
from sqlalchemy import func, select

from src.modules.inventory.database.model import ConservationMode
from src.modules.inventory.public import ConservationModeUsage
from tests.modules.inventory.conftest import error

pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("usage_checks")]

BASE = "/api/v1/inventory/conservation-modes"


def body(**overrides) -> dict:
    return {
        "name": "Refrigerado",
        "temperature_range": "até 4 °C",
        "default_shelf_life": {"value": 3, "unit": "days"},
        "max_shelf_life": {"value": 5, "unit": "days"},
    } | overrides


async def _count(db_session, company) -> int:
    return await db_session.scalar(
        select(func.count()).select_from(ConservationMode).where(ConservationMode.company_id == company.id)
    )


def fake_usage(*, in_use=False, count=0, above=()):
    seen: list[tuple[uuid.UUID, int | None]] = []

    async def check(session, ctx, mode_id, proposed_max_hours):
        seen.append((mode_id, proposed_max_hours))
        listed = [(name, hours) for name, hours in above if proposed_max_hours is not None and hours > proposed_max_hours]
        return ConservationModeUsage(in_use=in_use, count=count, above=listed)

    check.seen = seen
    return check


async def test_admin_creates_a_mode_in_days_with_a_ceiling(client, as_admin):
    """Inventory 16 · case 01."""
    response = await client.post(BASE, json=body(), headers=as_admin)

    assert response.status_code == 201
    data = response.json()["data"]
    assert data["name"] == "Refrigerado"
    assert data["temperature_range"] == "até 4 °C"
    assert data["default_shelf_life"] == {"value": 3, "unit": "days", "hours": 72}
    assert data["max_shelf_life"] == {"value": 5, "unit": "days", "hours": 120}
    assert data["is_active"] is True
    assert data["recipe_count"] == 0


async def test_thirty_six_hours_come_back_as_hours(client, as_admin):
    """Inventory 16 · case 02 (D1)."""
    response = await client.post(
        BASE, json=body(default_shelf_life={"value": 36, "unit": "hours"}, max_shelf_life=None), headers=as_admin
    )

    assert response.json()["data"]["default_shelf_life"] == {"value": 36, "unit": "hours", "hours": 36}
    assert response.json()["data"]["max_shelf_life"] is None


async def test_forty_eight_hours_come_back_as_two_days(client, as_admin):
    """Inventory 16 · case 02 (D1)."""
    response = await client.post(
        BASE, json=body(default_shelf_life={"value": 48, "unit": "hours"}), headers=as_admin
    )

    assert response.json()["data"]["default_shelf_life"] == {"value": 2, "unit": "days", "hours": 48}


@pytest.mark.parametrize("role", ["stockist", "cook"])
async def test_writes_are_refused_for_stockist_and_cook(client, headers_of, make_conservation_mode, role):
    """Inventory 16 · case 03."""
    headers = headers_of[role]
    mode = await make_conservation_mode()
    calls = [
        client.post(BASE, json=body(name="Congelado"), headers=headers),
        client.post(f"{BASE}/suggested", headers=headers),
        client.patch(f"{BASE}/{mode.id}", json={"name": "Outro"}, headers=headers),
        client.patch(f"{BASE}/{mode.id}/status", json={"is_active": False}, headers=headers),
        client.delete(f"{BASE}/{mode.id}", headers=headers),
    ]

    for call in calls:
        response = await call
        assert response.status_code == 403
        assert error(response)["code"] == "FORBIDDEN_ROLE"


@pytest.mark.parametrize("role", ["admin", "stockist", "cook"])
async def test_every_role_reads_the_list_and_the_options(client, headers_of, make_conservation_mode, role):
    """Inventory 16 · case 04."""
    await make_conservation_mode()

    listing = await client.get(BASE, headers=headers_of[role])
    options = await client.get(f"{BASE}/options", headers=headers_of[role])

    assert listing.status_code == 200
    assert listing.json()["meta"]["total_items"] == 1
    assert options.status_code == 200
    assert [row["name"] for row in options.json()["data"]] == ["Refrigerado"]


async def test_name_taken_ignoring_accents_and_case_is_refused(client, as_admin, make_conservation_mode):
    """Inventory 16 · case 05."""
    await make_conservation_mode(name="Refrigerado Úmido")

    response = await client.post(BASE, json=body(name="refrigerado umido"), headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CONSERVATION_MODE_ALREADY_EXISTS"
    assert error(response)["field"] == "name"


async def test_default_above_the_ceiling_is_refused(client, as_admin):
    """Inventory 16 · case 06."""
    response = await client.post(
        BASE,
        json=body(default_shelf_life={"value": 6, "unit": "days"}, max_shelf_life={"value": 5, "unit": "days"}),
        headers=as_admin,
    )

    assert response.status_code == 422
    assert error(response)["code"] == "DEFAULT_SHELF_LIFE_ABOVE_MAX"
    assert error(response)["field"] == "default_shelf_life"


@pytest.mark.parametrize(
    "period", [{"value": 0, "unit": "hours"}, {"value": 366, "unit": "days"}, {"value": 8761, "unit": "hours"}]
)
async def test_period_outside_one_hour_to_365_days_is_refused(client, as_admin, period):
    """Inventory 16 · case 07."""
    response = await client.post(BASE, json=body(default_shelf_life=period, max_shelf_life=None), headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_suggested_inserts_the_three_modes_with_the_rdc_ceilings(client, as_admin):
    """Inventory 16 · case 08."""
    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    assert response.status_code == 200
    created = response.json()["data"]["created"]
    assert [(m["name"], m["temperature_range"], m["default_shelf_life"]["hours"]) for m in created] == [
        ("Refrigerado", "até 4 °C", 72),
        ("Congelado", "−18 °C ou menos", 720),
        ("Quente", "acima de 60 °C", 4),
    ]
    assert [m["max_shelf_life"] and m["max_shelf_life"]["hours"] for m in created] == [120, None, 6]
    assert response.json()["data"]["skipped"] == []


async def test_suggested_again_creates_nothing(client, as_admin, db_session, company_a):
    """Inventory 16 · case 09."""
    await client.post(f"{BASE}/suggested", headers=as_admin)

    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    assert response.json()["data"] == {"created": [], "skipped": ["Refrigerado", "Congelado", "Quente"]}
    assert await _count(db_session, company_a) == 3


async def test_suggested_with_nine_active_creates_nothing(client, as_admin, make_conservation_mode, db_session, company_a):
    """Inventory 16 · case 10."""
    for index in range(9):
        await make_conservation_mode(name=f"Modo {index}")

    response = await client.post(f"{BASE}/suggested", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CONSERVATION_MODE_LIMIT_REACHED"
    assert await _count(db_session, company_a) == 9


async def test_eleventh_active_mode_is_refused(client, as_admin, make_conservation_mode):
    """Inventory 16 · case 11."""
    for index in range(10):
        await make_conservation_mode(name=f"Modo {index}")

    response = await client.post(BASE, json=body(name="Outro"), headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CONSERVATION_MODE_LIMIT_REACHED"


async def test_reactivating_with_ten_active_is_refused_and_inactive_ones_do_not_count(
    client, as_admin, make_conservation_mode
):
    """Inventory 16 · case 12."""
    for index in range(9):
        await make_conservation_mode(name=f"Modo {index}")
    sleeping = await make_conservation_mode(name="Inativo", is_active=False)
    created = await client.post(BASE, json=body(name="Décimo"), headers=as_admin)  # 10 active, 1 inactive
    assert created.status_code == 201

    response = await client.patch(f"{BASE}/{sleeping.id}/status", json={"is_active": True}, headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CONSERVATION_MODE_LIMIT_REACHED"


async def test_edit_name_range_and_period_and_null_removes_the_ceiling(client, as_admin, make_conservation_mode):
    """Inventory 16 · case 13."""
    mode = await make_conservation_mode()

    response = await client.patch(
        f"{BASE}/{mode.id}",
        json={
            "name": "Geladeira",
            "temperature_range": "0 a 4 °C",
            "default_shelf_life": {"value": 2, "unit": "days"},
            "max_shelf_life": None,
        },
        headers=as_admin,
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["name"], data["temperature_range"], data["default_shelf_life"]["hours"]) == (
        "Geladeira",
        "0 a 4 °C",
        48,
    )
    assert data["max_shelf_life"] is None


async def test_edit_without_the_ceiling_keeps_it(client, as_admin, make_conservation_mode):
    """Inventory 16 · case 13."""
    mode = await make_conservation_mode(max_hours=120)

    response = await client.patch(f"{BASE}/{mode.id}", json={"name": "Geladeira"}, headers=as_admin)

    assert response.json()["data"]["max_shelf_life"]["hours"] == 120


async def test_edit_default_above_the_current_ceiling_is_refused(client, as_admin, make_conservation_mode):
    """Inventory 16 · case 06 (edit)."""
    mode = await make_conservation_mode(default_hours=72, max_hours=120)

    response = await client.patch(
        f"{BASE}/{mode.id}", json={"default_shelf_life": {"value": 6, "unit": "days"}}, headers=as_admin
    )

    assert response.status_code == 422
    assert error(response)["code"] == "DEFAULT_SHELF_LIFE_ABOVE_MAX"


async def test_null_name_is_refused(client, as_admin, make_conservation_mode):
    """Inventory 16 §5: only the ceiling takes null."""
    mode = await make_conservation_mode()

    response = await client.patch(f"{BASE}/{mode.id}", json={"name": None}, headers=as_admin)

    assert response.status_code == 422
    assert error(response)["code"] == "VALIDATION_ERROR"


async def test_deactivating_always_works_and_leaves_the_options(client, as_admin, make_conservation_mode, usage_checks):
    """Inventory 16 · case 14."""
    usage_checks(fake_usage(in_use=True, count=3))
    mode = await make_conservation_mode()

    response = await client.patch(f"{BASE}/{mode.id}/status", json={"is_active": False}, headers=as_admin)

    assert response.status_code == 200
    assert response.json()["data"]["is_active"] is False
    options = await client.get(f"{BASE}/options", headers=as_admin)
    assert options.json()["data"] == []
    listing = await client.get(BASE, headers=as_admin)
    assert [row["id"] for row in listing.json()["data"]] == [str(mode.id)]


async def test_list_search_without_accents_status_filter_and_pagination(client, as_admin, make_conservation_mode):
    """Inventory 16 · case 15."""
    await make_conservation_mode(name="Refrigerado")
    await make_conservation_mode(name="Congelado")
    await make_conservation_mode(name="Câmara fria", is_active=False)

    searched = await client.get(BASE, params={"search": "camara"}, headers=as_admin)
    active = await client.get(BASE, params={"status": "active"}, headers=as_admin)
    inactive = await client.get(BASE, params={"status": "inactive"}, headers=as_admin)
    page = await client.get(BASE, params={"page": 2, "page_size": 2}, headers=as_admin)

    assert [row["name"] for row in searched.json()["data"]] == ["Câmara fria"]
    assert [row["name"] for row in active.json()["data"]] == ["Congelado", "Refrigerado"]
    assert [row["name"] for row in inactive.json()["data"]] == ["Câmara fria"]
    assert [row["name"] for row in page.json()["data"]] == ["Câmara fria"]  # active first
    assert page.json()["meta"]["total_items"] == 3


async def test_options_by_name_only_active(client, as_admin, make_conservation_mode):
    """Inventory 16 · case 16."""
    await make_conservation_mode(name="Quente", default_hours=4, max_hours=6)
    await make_conservation_mode(name="Congelado", default_hours=720, max_hours=None)
    await make_conservation_mode(name="Ambiente", is_active=False)

    response = await client.get(f"{BASE}/options", headers=as_admin)

    data = response.json()["data"]
    assert [row["name"] for row in data] == ["Congelado", "Quente"]
    assert data[0]["max_shelf_life"] is None
    assert data[1]["default_shelf_life"] == {"value": 4, "unit": "hours", "hours": 4}


async def test_delete_unused_mode(client, as_admin, make_conservation_mode, db_session, company_a):
    """Inventory 16 · case 17."""
    mode = await make_conservation_mode()

    response = await client.delete(f"{BASE}/{mode.id}", headers=as_admin)

    assert response.status_code == 204
    assert await _count(db_session, company_a) == 0


async def test_delete_mode_used_by_a_consumer_is_refused(client, as_admin, make_conservation_mode, usage_checks):
    """Inventory 16 · case 18."""
    usage_checks(fake_usage(), fake_usage(in_use=True))
    mode = await make_conservation_mode()

    response = await client.delete(f"{BASE}/{mode.id}", headers=as_admin)

    assert response.status_code == 409
    assert error(response)["code"] == "CONSERVATION_MODE_IN_USE"


async def test_lowering_the_ceiling_below_recipes_is_refused(client, as_admin, make_conservation_mode, usage_checks):
    """Inventory 16 · case 19 (decision 90)."""
    check = fake_usage(in_use=True, count=2, above=[("Molho de tomate", 96), ("Caldo de frango", 72)])
    usage_checks(check)
    mode = await make_conservation_mode(default_hours=24, max_hours=120)

    response = await client.patch(
        f"{BASE}/{mode.id}", json={"max_shelf_life": {"value": 2, "unit": "days"}}, headers=as_admin
    )

    assert response.status_code == 409
    body_error = error(response)
    assert body_error["code"] == "SHELF_LIFE_CEILING_BELOW_RECIPES"
    assert body_error["field"] == "max_shelf_life"
    assert body_error["message"] == "2 fichas usam prazo acima deste teto. Ajuste-as antes."
    assert [detail["message"] for detail in body_error["details"]] == [
        "Molho de tomate: 4 dias",
        "Caldo de frango: 3 dias",
    ]
    assert (mode.id, 48) in check.seen


async def test_adding_a_ceiling_below_recipes_is_refused(client, as_admin, make_conservation_mode, usage_checks):
    """Inventory 16 · case 19: creating the ceiling counts as lowering it."""
    usage_checks(fake_usage(in_use=True, count=1, above=[("Molho", 96)]))
    mode = await make_conservation_mode(default_hours=24, max_hours=None)

    response = await client.patch(
        f"{BASE}/{mode.id}", json={"max_shelf_life": {"value": 3, "unit": "days"}}, headers=as_admin
    )

    assert response.status_code == 409
    assert error(response)["message"] == "1 ficha usa prazo acima deste teto. Ajuste-a antes."


async def test_raising_the_ceiling_does_not_ask_the_consumers(client, as_admin, make_conservation_mode, usage_checks):
    """Inventory 16 §4.2: only lowering (or creating) the ceiling is checked."""
    check = fake_usage(in_use=True, count=1, above=[("Molho", 96)])
    usage_checks(check)
    mode = await make_conservation_mode(default_hours=24, max_hours=120)

    response = await client.patch(
        f"{BASE}/{mode.id}", json={"max_shelf_life": {"value": 6, "unit": "days"}}, headers=as_admin
    )

    assert response.status_code == 200
    assert all(proposed is None for _, proposed in check.seen)


@pytest.mark.parametrize("method", ["get_list", "patch", "status", "delete"])
async def test_mode_of_another_company_is_not_found(client, as_admin, make_conservation_mode, company_b, method):
    """Inventory 16 · case 20."""
    other = await make_conservation_mode(company_b, name="Deles")
    url = f"{BASE}/{other.id}"
    calls = {
        "get_list": lambda: client.get(BASE, headers=as_admin),
        "patch": lambda: client.patch(url, json={"name": "Meu"}, headers=as_admin),
        "status": lambda: client.patch(f"{url}/status", json={"is_active": False}, headers=as_admin),
        "delete": lambda: client.delete(url, headers=as_admin),
    }

    response = await calls[method]()

    if method == "get_list":
        assert response.json()["data"] == []
    else:
        assert response.status_code == 404
        assert error(response)["code"] == "CONSERVATION_MODE_NOT_FOUND"


async def test_unknown_mode_is_not_found(client, as_admin):
    """Inventory 16 · case 20."""
    response = await client.patch(f"{BASE}/{uuid.uuid4()}", json={"name": "X"}, headers=as_admin)

    assert response.status_code == 404


async def test_recipe_count_comes_from_the_consumers(client, as_admin, make_conservation_mode, usage_checks):
    """Inventory 16 · case 21."""
    usage_checks(fake_usage(in_use=True, count=2), fake_usage(in_use=True, count=1))
    await make_conservation_mode()

    response = await client.get(BASE, headers=as_admin)

    assert response.json()["data"][0]["recipe_count"] == 3


async def test_every_write_is_audited(client, as_admin, make_conservation_mode, audit_rows, company_a):
    """Inventory 16 · case 22."""
    created = (await client.post(BASE, json=body(), headers=as_admin)).json()["data"]
    await client.patch(f"{BASE}/{created['id']}", json={"name": "Geladeira"}, headers=as_admin)
    await client.patch(f"{BASE}/{created['id']}/status", json={"is_active": False}, headers=as_admin)
    await client.patch(f"{BASE}/{created['id']}/status", json={"is_active": True}, headers=as_admin)
    await client.post(f"{BASE}/suggested", headers=as_admin)
    await client.delete(f"{BASE}/{created['id']}", headers=as_admin)

    rows = [row for row in await audit_rows(company_a) if row.entity_type == "conservation_mode"]

    # One outer transaction: created_at ties, so the order is not reliable (inventory learn 2026-10-08)
    assert sorted((row.entity_name, row.action) for row in rows) == sorted([
        ("Refrigerado", "create"),
        ("Geladeira", "update"),
        ("Geladeira", "deactivate"),
        ("Geladeira", "reactivate"),
        ("Refrigerado", "create"),
        ("Congelado", "create"),
        ("Quente", "create"),
        ("Geladeira", "delete"),
    ])
    update = next(row for row in rows if row.action == "update")
    assert update.changes == {"name": {"from": "Refrigerado", "to": "Geladeira"}}
    assert all(row.item_id is None for row in rows)
