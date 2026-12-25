"""Reversals made before the compensation existed (Transactions 25 §6.5): find them and, on request, close them.

A reversal of a line older than a cost adjustment left the ledger different from the stock value. This
script lists those reversals. With --apply it writes the missing compensation lines of ONE company, dated
now, at the current average cost.

Usage (in backend/, with the DATABASE_URL of the target):

    uv run python -m scripts.reversal_compensation
    uv run python -m scripts.reversal_compensation --apply --company <uuid>

The report runs in a READ ONLY transaction. --apply prints the database host and asks for the company id
again. Running it twice writes nothing new: a reversal takes a single compensation.
"""

from __future__ import annotations

import argparse
import asyncio
import uuid
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from src.modules.auth.public import CompanyRole, SecurityContext
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import InventoryItem, MovementType, StockMovement
from src.modules.inventory.schemas.items import Unit
from src.modules.inventory.services import ledger
from src.modules.inventory.services.compensation import compensation_reason
from src.modules.inventory.units import factor_to_base
from src.modules.inventory.valuation import stock_value

ACTOR = "Sistema"


@dataclass(frozen=True, slots=True)
class Missing:
    company_id: uuid.UUID
    item_id: uuid.UUID
    item_name: str
    reversal_id: uuid.UUID
    reversed_by: uuid.UUID
    difference: Decimal


async def find_missing(session: AsyncSession, company_id: uuid.UUID | None = None) -> list[Missing]:
    """Reversals with a cost set by a person between the original and them, without compensation, whose
    lines do not add up to the change of the stock value."""
    reversal, original, adjustment, compensation, before = (aliased(StockMovement) for _ in range(5))
    previous = (
        select(before.balance_after, before.average_cost_after)
        .where(before.item_id == reversal.item_id, before.entry_number < reversal.entry_number)
        .order_by(before.entry_number.desc())
        .limit(1)
        .lateral("previous")
    )
    stmt = (
        select(reversal, InventoryItem.name, previous.c.balance_after, previous.c.average_cost_after)
        .join(original, original.id == reversal.reversal_of_id)
        .join(InventoryItem, InventoryItem.id == reversal.item_id)
        .join(previous, text("true"))
        .where(
            select(adjustment.id)
            .where(
                adjustment.item_id == reversal.item_id,
                adjustment.movement_type == MovementType.COST_ADJUSTMENT,
                adjustment.compensates_id.is_(None),
                adjustment.entry_number.between(original.entry_number, reversal.entry_number),
            )
            .exists(),
            ~select(compensation.id).where(compensation.compensates_id == reversal.id).exists(),
        )
        .order_by(reversal.company_id, reversal.entry_number)
    )
    if company_id is not None:
        stmt = stmt.where(reversal.company_id == company_id)
    found = []
    for line, name, balance, average in (await session.execute(stmt)).all():
        after = stock_value(line.balance_after, line.average_cost_after)
        difference = after - stock_value(balance, average) - (line.total_value or Decimal(0))
        if difference:
            found.append(Missing(line.company_id, line.item_id, name, line.id, line.created_by, difference))
    return found


async def apply_missing(session: AsyncSession, company_id: uuid.UUID) -> int:
    """Writes the compensations of the company, each with its item locked. The caller commits."""
    written = 0
    for item_id in sorted({missing.item_id for missing in await find_missing(session, company_id)}):
        item = await repository.get_item(session, company_id=company_id, item_id=item_id, for_update=True)
        assert item is not None  # its lines exist
        # Read again with the item locked: another run may have written them
        for missing in await find_missing(session, company_id):
            if missing.item_id != item_id:
                continue
            latest = await repository.latest_line(session, company_id=company_id, item_id=item_id)
            assert latest is not None
            unit = Unit(item.unit)
            ctx = SecurityContext(
                user_id=missing.reversed_by, company_id=company_id, role=CompanyRole.ADMIN, name=ACTOR
            )
            line = StockMovement(
                item_id=item_id,
                movement_type=MovementType.COST_ADJUSTMENT,
                compensates_id=missing.reversal_id,
                input_quantity=Decimal(0),
                input_unit=unit,
                applied_factor=factor_to_base(unit),
                quantity=Decimal(0),
                total_value=missing.difference,
                unit_cost=latest.average_cost_after,
                average_cost_after=latest.average_cost_after,
                reason=compensation_reason(missing.reversal_id),
            )
            await ledger.append(session, ctx, line)
            written += 1
    return written


def _print(found: list[Missing]) -> None:
    by_company: dict[uuid.UUID, list[Missing]] = defaultdict(list)
    for missing in found:
        by_company[missing.company_id].append(missing)
    for company_id, rows in by_company.items():
        print(f"\ncompany {company_id}")
        for row in rows:
            print(f"  {ledger.movement_code(row.reversal_id)}  {row.difference:>12}  {row.item_name}")
        print(f"  total         {sum(row.difference for row in rows):>12}  ({len(rows)} reversals)")
    if not found:
        print("No reversal is missing its compensation.")


async def run(*, apply: bool, company_id: uuid.UUID | None) -> None:
    from src.core.config import get_settings
    from src.core.database.session import AsyncSessionLocal, engine

    print(f"database host: {make_url(get_settings().DATABASE_URL).host}")
    try:
        async with AsyncSessionLocal() as session:
            if not apply:
                await session.execute(text("SET TRANSACTION READ ONLY"))
                _print(await find_missing(session, company_id))
                return
            assert company_id is not None
            _print(await find_missing(session, company_id))
            if input("\nType the company id again to write these lines: ").strip() != str(company_id):
                print("Nothing was written.")
                return
            written = await apply_missing(session, company_id)
            await session.commit()
            print(f"{written} compensations written.")
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Reversals without their cost compensation (Transactions 25).")
    parser.add_argument("--apply", action="store_true", help="write the missing lines of --company")
    parser.add_argument("--company", type=uuid.UUID)
    args = parser.parse_args()
    if args.apply and args.company is None:
        parser.error("--apply needs --company")
    asyncio.run(run(apply=args.apply, company_id=args.company))


if __name__ == "__main__":
    main()
