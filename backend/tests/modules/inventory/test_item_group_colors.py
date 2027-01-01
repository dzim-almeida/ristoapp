"""The place of the color of each item group (Inventory 66 §10, cases 01 to 10)."""

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.modules.inventory.database.model import InventoryGroup
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.public import ItemGroupRef, get_item_groups
from src.modules.inventory.services.groups import production_group, first_free_color_position
from tests.modules.inventory.test_item_groups_concurrency import _create, _race, slow_first_call

pytestmark = pytest.mark.anyio

URL = "/api/v1/inventory/groups"


async def create(client, headers, *names: str) -> dict[str, str]:
    """{name: id} of the groups created through the route, in order."""
    ids = {}
    for name in names:
        response = await client.post(URL, json={"name": name}, headers=headers)
        assert response.status_code == 201, response.text
        ids[name] = response.json()["data"]["id"]
    return ids


async def positions(session, company) -> dict[str, int | None]:
    rows = await session.execute(
        select(InventoryGroup.name, InventoryGroup.color_position).where(InventoryGroup.company_id == company.id)
    )
    return {name: position for name, position in rows}


@pytest.mark.parametrize(("used", "free"), [([], 1), ([1, 2, 3], 4), ([1, 3], 2), ([2], 1)])
def test_the_first_free_position(used, free):
    """Case 01."""
    assert first_free_color_position(used) == free


async def test_groups_take_the_positions_in_order(client, as_admin, db_session, company_a):
    """Case 02."""
    await create(client, as_admin, "Carnes", "Bebidas", "Secos")

    assert await positions(db_session, company_a) == {"Carnes": 1, "Bebidas": 2, "Secos": 3}


async def test_a_new_group_takes_the_place_of_a_deleted_one(client, as_admin, db_session, company_a):
    """Case 03."""
    ids = await create(client, as_admin, "Carnes", "Bebidas", "Secos")
    assert (await client.delete(f"{URL}/{ids['Bebidas']}", headers=as_admin)).status_code == 204

    await create(client, as_admin, "Limpeza")

    assert await positions(db_session, company_a) == {"Carnes": 1, "Limpeza": 2, "Secos": 3}


async def test_renaming_and_the_cmv_flag_keep_the_position(client, as_admin, db_session, company_a):
    """Case 04."""
    ids = await create(client, as_admin, "Carnes", "Bebidas")

    renamed = await client.patch(f"{URL}/{ids['Bebidas']}", json={"name": "Adega"}, headers=as_admin)
    flagged = await client.patch(f"{URL}/{ids['Carnes']}/cmv", json={"counts_in_cmv": False}, headers=as_admin)

    assert (renamed.status_code, flagged.status_code) == (200, 200)
    assert await positions(db_session, company_a) == {"Carnes": 1, "Adega": 2}


@pytest.mark.parametrize("system_first", [True, False])
async def test_the_system_group_takes_no_position(client, as_admin, db_session, count_ctx, company_a, system_first):
    """Case 05."""
    if system_first:
        await production_group(db_session, count_ctx)
    await create(client, as_admin, "Carnes")
    if not system_first:
        await production_group(db_session, count_ctx)
    await create(client, as_admin, "Bebidas")

    assert await positions(db_session, company_a) == {"Preparos": None, "Carnes": 1, "Bebidas": 2}


async def test_each_company_starts_at_one(client, as_admin, as_admin_b, db_session, company_a, company_b):
    """Case 06."""
    await create(client, as_admin, "Carnes", "Bebidas")
    await create(client, as_admin_b, "Peixes")

    assert await positions(db_session, company_a) == {"Carnes": 1, "Bebidas": 2}
    assert await positions(db_session, company_b) == {"Peixes": 1}


async def test_two_creations_at_once_take_different_positions(committed_company, monkeypatch):
    """Case 07 (the committed company already has its "Mercearia")."""
    slow_first_call(monkeypatch, "group_color_positions")
    admin = committed_company["admin"]

    responses = await _race(_create("Bebidas", admin), _create("Carnes", admin))

    assert [response.status_code for response in responses] == [201, 201]
    async with committed_company["factory"]() as session:
        found = await positions(session, committed_company["company"])
    assert sorted(found.values()) == [1, 2, 3]


async def test_the_group_of_an_item_brings_its_position(
    db_session, count_ctx, company_b, make_item_group, make_item, make_category
):
    """Case 08; Inventory 72 · case 01: and whether it counts in the CMV and is the system group."""
    await make_item_group(name="Carnes")
    drinks = await make_item_group(name="Bebidas")
    drinks.counts_in_cmv = False
    system = await make_item_group(name="Preparos", is_system=True)
    water = await make_item(name="Água", group=drinks)
    sauce = await make_item(name="Molho", kind="semi_prepared", group=system)
    other = await make_item(company_b, await make_category(company_b, name="Secos"), name="Arroz")

    refs = await get_item_groups(db_session, count_ctx, [water.id, sauce.id, other.id])

    assert refs == {
        water.id: ItemGroupRef(
            id=drinks.id, name="Bebidas", color_position=drinks.color_position, counts_in_cmv=False, is_system=False
        ),
        sauce.id: ItemGroupRef(id=system.id, name="Preparos", color_position=None, counts_in_cmv=True, is_system=True),
    }
    assert drinks.color_position is not None


async def _insert(db_session, company, user, name: str, **columns) -> None:
    async with db_session.begin_nested():
        db_session.add(
            InventoryGroup(company_id=company.id, created_by=user.id, name=name, normalized_name=normalize_name(name), **columns)
        )
        await db_session.flush()


@pytest.mark.parametrize("columns", [{}, {"color_position": 0}, {"is_system": True, "color_position": 1}])
async def test_only_the_system_group_has_no_position(db_session, company_a, admin_a, columns):
    """Case 09."""
    with pytest.raises(IntegrityError) as refused:
        await _insert(db_session, company_a, admin_a[0], "Carnes", **columns)

    assert refused.value.orig.diag.constraint_name == "ck_inventory_groups_color_position_valid"


async def test_a_position_belongs_to_one_group_of_the_company(db_session, company_a, company_b, admin_a, admin_b):
    """Case 10."""
    await _insert(db_session, company_a, admin_a[0], "Carnes", color_position=1)
    await _insert(db_session, company_b, admin_b[0], "Carnes", color_position=1)

    with pytest.raises(IntegrityError) as refused:
        await _insert(db_session, company_a, admin_a[0], "Bebidas", color_position=1)

    assert refused.value.orig.diag.constraint_name == "uq_inventory_groups_company_color_position"
