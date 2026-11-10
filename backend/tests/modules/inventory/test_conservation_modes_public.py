"""Public contract of the conservation modes (Inventory 16 §6.6)."""

import uuid

import pytest

from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import ShelfLife, get_conservation_modes
from tests.modules.inventory.test_conservation_modes import BASE

pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("usage_checks")]


def ctx_of(member, company, role="admin") -> SecurityContext:
    user, _ = member
    return SecurityContext(user_id=user.id, company_id=company.id, role=role, name=user.name)


async def test_returns_only_the_modes_of_the_context_company(db_session, admin_a, company_a, company_b, make_conservation_mode):
    """Inventory 16 · case 23."""
    mine = await make_conservation_mode()
    theirs = await make_conservation_mode(company_b, name="Deles")

    modes = await get_conservation_modes(db_session, ctx_of(admin_a, company_a), [mine.id, theirs.id])

    assert set(modes) == {mine.id}
    assert modes[mine.id].name == "Refrigerado"
    assert modes[mine.id].temperature_range == "até 4 °C"
    assert modes[mine.id].is_active is True


async def test_unknown_ids_are_left_out(db_session, admin_a, company_a):
    """Inventory 16 · case 24."""
    assert await get_conservation_modes(db_session, ctx_of(admin_a, company_a), [uuid.uuid4()]) == {}


async def test_periods_in_hours_and_no_ceiling_is_none(db_session, admin_a, company_a, make_conservation_mode):
    """Inventory 16 · case 25."""
    cold = await make_conservation_mode(default_hours=72, max_hours=120)
    frozen = await make_conservation_mode(name="Congelado", default_hours=720, max_hours=None)

    modes = await get_conservation_modes(db_session, ctx_of(admin_a, company_a), [cold.id, frozen.id])

    assert modes[cold.id].default_shelf_life == ShelfLife(hours=72)
    assert modes[cold.id].max_shelf_life == ShelfLife(hours=120)
    assert modes[frozen.id].max_shelf_life is None


async def test_without_consumers_nothing_is_in_use(client, as_admin, make_conservation_mode):
    """Inventory 16 · case 26."""
    mode = await make_conservation_mode(default_hours=24, max_hours=None)

    listing = await client.get(BASE, headers=as_admin)
    lowered = await client.patch(
        f"{BASE}/{mode.id}", json={"max_shelf_life": {"value": 1, "unit": "days"}}, headers=as_admin
    )

    assert listing.json()["data"][0]["recipe_count"] == 0
    assert lowered.status_code == 200
