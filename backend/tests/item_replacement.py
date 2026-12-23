"""The change of the unit of an item without its route (Inventory 62): what the tests of each module use to
check their own part."""

import re
import uuid
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import event, update
from sqlalchemy.engine import Engine

from src.modules.auth.database.model import User
from src.modules.auth.security.password import hash_password
from src.modules.inventory.conversion import UnitConversion
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem
from src.modules.inventory.schemas.items import BaseUnit, Unit
from src.modules.inventory.services.references import claim_item_references
from src.modules.inventory.services.replacement import (
    NewItem,
    ReplacementChoices,
    ReplacementPlan,
    describe_item,
    replacement_handlers,
    stage_replacement,
)
from src.modules.inventory.units import base_unit_of
from tests.modules.inventory.conftest import ADMIN_PASSWORD, ITEMS_URL


@dataclass(frozen=True, slots=True)
class Replaced:
    old_id: uuid.UUID
    new: NewItem
    conversion: UnitConversion


def conversion_of(item: InventoryItem, unit: str, old: str | int, new: str | int) -> UnitConversion:
    """`old` base units of the item are worth `new` base units of `unit`."""
    return UnitConversion(BaseUnit(item.base_unit), base_unit_of(Unit(unit)), Decimal(str(old)), Decimal(str(new)))


async def plan_of(session, ctx, handler, item: InventoryItem, conversion: UnitConversion) -> ReplacementPlan:
    return await handler.plan(session, ctx, await describe_item(session, item), conversion)


async def replace(
    session, ctx, item: InventoryItem, unit: str, old: str | int, new: str | int, *, handlers=None,
    recipe_quantities: Sequence[tuple[uuid.UUID, Decimal]] = (),
) -> Replaced:  # fmt: skip
    """The whole change, no commit: the inventory's part and the one of every module (or only `handlers`)."""
    await session.refresh(item)  # a rollback to a savepoint expires it
    conversion = conversion_of(item, unit, old, new)
    await claim_item_references(session, ctx)
    locked = await repository.get_item(session, company_id=ctx.company_id, item_id=item.id, for_update=True)
    before, created = await stage_replacement(
        session, ctx, locked, conversion, Unit(unit), from_balance=True, review_token=uuid.uuid4().hex
    )
    choices = ReplacementChoices(recipe_quantities=tuple(recipe_quantities))
    for handler in replacement_handlers() if handlers is None else handlers:
        await handler.apply(session, ctx, before, created, conversion, choices)
    return Replaced(old_id=item.id, new=created, conversion=conversion)


# --- through the routes (Inventory 63) ---------------------------------------------------------------


async def preview(client, headers, item_id, **body):
    """The answer of the preview: `unit` and `new_quantity`, or `equivalent`."""
    return await client.post(f"{ITEMS_URL}/{item_id}/unit-change/preview", json=body, headers=headers)


async def confirm(client, headers, item_id, token, *, recipes=(), password=ADMIN_PASSWORD, **body):
    payload = body | {"review_token": token, "recipes": list(recipes), "password": password}
    return await client.post(f"{ITEMS_URL}/{item_id}/unit-change", json=payload, headers=headers)


async def change(client, headers, item_id, **body):
    """What the person does: checks and confirms. The answer of the confirmation, or of a refused preview."""
    checked = await preview(client, headers, item_id, **body)
    if checked.status_code != 200 or checked.json()["data"]["review_token"] is None:
        return checked
    return await confirm(client, headers, item_id, checked.json()["data"]["review_token"], **body)


async def allow_password(company: dict) -> None:
    """A real Argon2 hash for the admin of a committed company: the confirmation asks for the password."""
    async with company["factory"]() as session:
        password_hash = await hash_password(ADMIN_PASSWORD)
        await session.execute(update(User).where(User.id == company["admin_id"]).values(password_hash=password_hash))
        await session.commit()


# --- the lock of the references comes first (Inventory 62 §6.2) ---------------------------------------

_SHARED = "pg_advisory_xact_lock_shared"
_ROW_LOCK = re.compile(r"\bFOR (UPDATE|NO KEY UPDATE|SHARE|KEY SHARE)\b|pg_advisory_xact_lock\(")
_READS_ITEMS = re.compile(r"\b(FROM|JOIN) inventory_items\b")


@contextmanager
def recorded_statements() -> Iterator[list[str]]:
    """The SQL of everything that runs inside the block, in order."""
    found: list[str] = []

    def record(connection, cursor, statement, parameters, context, executemany):
        found.append(statement)

    event.listen(Engine, "before_cursor_execute", record)
    try:
        yield found
    finally:
        event.remove(Engine, "before_cursor_execute", record)


def assert_references_first(statements: list[str]) -> None:
    """The shared lock comes before the first read of an item and before the first lock of a row."""
    shared = next((index for index, each in enumerate(statements) if _SHARED in each), None)
    assert shared is not None, "the use case never takes hold_item_references"
    early = [each for each in statements[:shared] if _ROW_LOCK.search(each) or _READS_ITEMS.search(each)]
    assert not early, f"before the lock of the references: {early[0]}"
