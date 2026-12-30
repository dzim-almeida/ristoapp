"""The data migration that renames the system group to "Preparos" (Inventory 70 §6.1 and §10).

The revision only updates data, so its statements run here over rows seeded in the test
transaction, which is rolled back: the upgrade as `alembic upgrade head` runs it, and the
downgrade without ever downgrading a database.
"""

import importlib.util
import uuid
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select, text

from src.modules.inventory.database.model import InventoryGroup
from src.modules.inventory.public import SemiPreparedRequest, Unit, create_semi_prepared

pytestmark = pytest.mark.anyio


def _revision():
    """The revision read from its file (the versions folder is not a package)."""
    [path] = (Path(__file__).resolve().parents[3] / "alembic" / "versions").glob("*_inventory_rename_system_group.py")
    spec = importlib.util.spec_from_file_location("rename_system_group", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def _run(session, steps: tuple[str, ...]) -> None:
    for step in steps:
        await session.execute(text(step))


async def _upgrade(session) -> None:
    await _run(session, _revision().UPGRADE_STEPS)


async def _names(session, *groups) -> list[tuple[str, str]]:
    rows = []
    for group in groups:
        await session.refresh(group)
        rows.append((group.name, group.normalized_name))
    return rows


async def test_the_system_group_is_renamed(
    db_session, make_item_group, make_item, make_category, link_group_category
):
    """Inventory 70 · case 01: id, items, links and the CMV flag stay."""
    system = await make_item_group(name="Produção", is_system=True)
    category = await make_category(name="Molhos")
    await link_group_category(system, category)
    item = await make_item(name="Molho", category=category, group=system, kind="semi_prepared")
    before = (system.id, system.counts_in_cmv)

    await _upgrade(db_session)

    assert await _names(db_session, system) == [("Preparos", "preparos")]
    assert (system.id, system.counts_in_cmv) == before
    await db_session.refresh(item)
    assert (item.group_id, item.category_id) == (system.id, category.id)
    links = await db_session.scalar(
        text("SELECT count(*) FROM inventory_group_categories WHERE group_id = :id"), {"id": system.id}
    )
    assert links == 1


async def test_a_common_group_with_the_new_name_moves_aside(db_session, make_item_group):
    """Inventory 70 · case 02."""
    system = await make_item_group(name="Produção", is_system=True)
    common = await make_item_group(name="PREPAROS")

    await _upgrade(db_session)

    assert await _names(db_session, system, common) == [
        ("Preparos", "preparos"),
        ("PREPAROS (comprados)", "preparos (comprados)"),
    ]


async def test_the_next_free_suffix(db_session, make_item_group):
    """Inventory 70 · case 03."""
    common = await make_item_group(name="Preparos")
    first = await make_item_group(name="Preparos (comprados)")
    second = await make_item_group(name="Preparos (comprados 2)")

    await _upgrade(db_session)

    assert [name for name, _ in await _names(db_session, common, first, second)] == [
        "Preparos (comprados 3)",
        "Preparos (comprados)",
        "Preparos (comprados 2)",
    ]


async def test_a_company_without_a_system_group(db_session, make_item_group, ctx_a):
    """Inventory 70 · case 04: the first preparation creates it, without a clash."""
    common = await make_item_group(name="Preparos")

    await _upgrade(db_session)

    assert await _names(db_session, common) == [("Preparos (comprados)", "preparos (comprados)")]
    info = await create_semi_prepared(
        db_session,
        ctx_a,
        SemiPreparedRequest(
            name="Molho",
            unit=Unit.KG,
            min_stock=Decimal(1),
            max_stock=Decimal(10),
            initial_quantity=Decimal(0),
            unit_cost=None,
            category_name="Molhos",
        ),
    )
    system = await db_session.scalar(
        select(InventoryGroup).where(InventoryGroup.company_id == ctx_a.company_id, InventoryGroup.is_system)
    )
    assert info.name == "Molho"
    assert (system.name, system.normalized_name) == ("Preparos", "preparos")


async def test_the_suffix_of_the_older_migration_stays(db_session, make_item_group):
    """Inventory 70 · case 05."""
    older = await make_item_group(name="Produção (comprados)")

    await _upgrade(db_session)

    assert [name for name, _ in await _names(db_session, older)] == ["Produção (comprados)"]


async def test_each_company_on_its_own(db_session, make_item_group, company_b):
    """Inventory 70 · case 06."""
    system_a = await make_item_group(name="Produção", is_system=True)
    common_a = await make_item_group(name="Preparos")
    system_b = await make_item_group(company_b, name="Produção", is_system=True)

    await _upgrade(db_session)
    await _upgrade(db_session)  # running it twice changes nothing

    assert [name for name, _ in await _names(db_session, system_a, common_a, system_b)] == [
        "Preparos",
        "Preparos (comprados)",
        "Preparos",
    ]


async def test_the_downgrade_gives_the_system_group_its_old_name_back(db_session, make_item_group):
    """Inventory 70 · case 07: the renamed common group stays as it is."""
    system = await make_item_group(name="Produção", is_system=True)
    common = await make_item_group(name="Preparos")

    await _upgrade(db_session)
    await _run(db_session, _revision().DOWNGRADE_STEPS)

    assert await _names(db_session, system, common) == [
        ("Produção", "producao"),
        ("Preparos (comprados)", "preparos (comprados)"),
    ]


@pytest.fixture
def ctx_a(admin_a, company_a):
    from src.modules.auth.public import CompanyRole, SecurityContext

    user = admin_a[0]
    return SecurityContext(user_id=user.id, company_id=company_a.id, role=CompanyRole.ADMIN, name=user.name)
