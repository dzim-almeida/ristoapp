"""The lock of the rows that point to an item (Inventory 62 §6.2; unit agreement, decision 38).

Locking the documents is not enough: one written during the replacement of an item reads the old item
still active, waits on its foreign key and is stored pointing to it."""

from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.inventory import errors

_KEY = "hashtextextended('item-refs:' || :company, 0)"
_LOCK_NOT_AVAILABLE = "55P03"  # the lock_timeout ran out


async def hold_item_references(session: AsyncSession, ctx: TenantContext) -> None:
    """Shared, until the end of the transaction. Every use case that writes a row pointing to an item
    (or reads items to write them into a document) takes it FIRST: before any row lock and before
    reading the item. Writers never block each other; only the replacement of an item waits."""
    await session.execute(text(f"SELECT pg_advisory_xact_lock_shared({_KEY})"), {"company": str(ctx.company_id)})


async def claim_item_references(session: AsyncSession, ctx: TenantContext) -> None:
    """Exclusive. Only the replacement of an item (Inventory 63) and the deletion of a recipe
    (Tech-spec 33). It gives up after 5 s: while it waits, every new writer of the company waits behind it
    (D5)."""
    await session.execute(text("SET LOCAL lock_timeout = '5s'"))
    try:
        await session.execute(text(f"SELECT pg_advisory_xact_lock({_KEY})"), {"company": str(ctx.company_id)})
    except OperationalError as exc:
        if getattr(exc.orig, "sqlstate", None) == _LOCK_NOT_AVAILABLE:
            raise errors.unit_change_busy() from None
        raise
    await session.execute(text("SET LOCAL lock_timeout TO DEFAULT"))
