"""Catalogs the import of recipes matches by name (Inventory 68 §6.2)."""

from decimal import Decimal

import pytest
from sqlalchemy import event

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.public import (
    BaseUnit,
    ItemCatalogEntry,
    ItemKind,
    ShelfLife,
    Unit,
    get_conservation_mode_catalog,
    get_item_catalog,
)

pytestmark = pytest.mark.anyio


@pytest.fixture
def ctx(admin_a, company_a) -> SecurityContext:
    return SecurityContext(user_id=admin_a[0].id, company_id=company_a.id, role=CompanyRole.ADMIN, name="Admin A")


async def test_item_catalog_brings_every_item_by_name(db_session, ctx, make_item):
    """Inventory 68 · case 06: common, produced and inactive, by normalized name."""
    sauce = await make_item(name="Molho Branco", kind="semi_prepared")
    oil = await make_item(name="Óleo", base_unit="ml", unit="l", is_active=False)
    garlic = await make_item(name="alho", unit="g", correction_factor=Decimal("1.18"))

    catalog = await get_item_catalog(db_session, ctx)

    assert [entry.id for entry in catalog] == [garlic.id, sauce.id, oil.id]
    assert catalog[0] == ItemCatalogEntry(
        id=garlic.id,
        name="alho",
        normalized_name="alho",
        kind=ItemKind.RAW,
        unit=Unit.G,
        base_unit=BaseUnit.G,
        correction_factor=Decimal("1.18"),
        is_active=True,
    )
    assert catalog[1].kind is ItemKind.SEMI_PREPARED
    assert (catalog[2].normalized_name, catalog[2].unit, catalog[2].base_unit, catalog[2].is_active) == (
        "oleo",
        Unit.L,
        BaseUnit.ML,
        False,
    )


async def test_item_catalog_is_of_one_company(db_session, ctx, company_b, make_item, make_category):
    """Inventory 68 · case 07."""
    mine = await make_item(name="Tomate")
    await make_item(company_b, await make_category(company_b, name="Secos B"), name="Cebola")

    assert [entry.id for entry in await get_item_catalog(db_session, ctx)] == [mine.id]


async def test_mode_catalog_brings_active_and_inactive(db_session, ctx, make_conservation_mode):
    """Inventory 68 · case 08."""
    hot = await make_conservation_mode(name="Quente", temperature_range="acima de 60 °C", default_hours=4, max_hours=None)
    chilled = await make_conservation_mode(name="Refrigerado", default_hours=72, max_hours=120)
    frozen = await make_conservation_mode(name="Congelado", default_hours=720, max_hours=2160, is_active=False)

    catalog = await get_conservation_mode_catalog(db_session, ctx)

    assert [mode.id for mode in catalog] == [frozen.id, hot.id, chilled.id]
    assert [(mode.default_shelf_life, mode.max_shelf_life, mode.is_active) for mode in catalog] == [
        (ShelfLife(720), ShelfLife(2160), False),
        (ShelfLife(4), None, True),
        (ShelfLife(72), ShelfLife(120), True),
    ]


async def test_mode_catalog_is_of_one_company(db_session, ctx, company_b, make_conservation_mode):
    """Inventory 68 · case 09."""
    mine = await make_conservation_mode()
    await make_conservation_mode(company_b, name="Congelado")

    assert [mode.id for mode in await get_conservation_mode_catalog(db_session, ctx)] == [mine.id]


async def test_each_catalog_is_one_query(db_session, db_engine, ctx, make_item, make_conservation_mode):
    """Inventory 68 · case 10."""
    for index in range(30):
        await make_item(name=f"Insumo {index:02}")
    await make_conservation_mode()
    statements: list[str] = []

    def count(_conn, _cursor, statement, *_args) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    event.listen(db_engine.sync_engine, "before_cursor_execute", count)
    try:
        assert len(await get_item_catalog(db_session, ctx)) == 30
        assert len(statements) == 1
        statements.clear()
        assert len(await get_conservation_mode_catalog(db_session, ctx)) == 1
        assert len(statements) == 1
    finally:
        event.remove(db_engine.sync_engine, "before_cursor_execute", count)
