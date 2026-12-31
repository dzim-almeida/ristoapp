"""Helpers shared by the repository files: LIKE escaping, accent-free search, the CT counter and
the round and execution statuses the queries filter by."""

import uuid

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.stock_count.database.model import CounterKind, StockCountCounter


def escape_like(value: str) -> str:
    """Make % and _ literal in a LIKE pattern (escape character: backslash), as the other modules."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def contains(value: str) -> str:
    return f"%{escape_like(value)}%"


_ACCENTED = "áàâãäéèêëíìîïóòôõöúùûüç"
_PLAIN = "aaaaaeeeeiiiiooooouuuuc"


def plain(column):
    """A text column lowercased and without accents, to match a normalized search (as the sales
    history does for copied names without a normalized column)."""
    return func.translate(func.lower(func.coalesce(column, "")), _ACCENTED, _PLAIN)


async def next_code_number(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Upsert with RETURNING, as the production counter: a rolled-back transaction gives the
    number back (Stock-Count 01 §6.3)."""
    stmt = (
        insert(StockCountCounter)
        .values(company_id=company_id, kind=CounterKind.EXECUTION.value, last_number=1)
        .on_conflict_do_update(
            index_elements=[StockCountCounter.company_id, StockCountCounter.kind],
            set_={"last_number": StockCountCounter.last_number + 1},
        )
        .returning(StockCountCounter.last_number)
    )
    return (await session.execute(stmt)).scalar_one()

OVERLAP_STATUSES = ("draft", "in_progress", "awaiting_validation")
COOK_VISIBLE_STATUSES = ("in_progress", "awaiting_validation")  # the counts the cook reaches (Stock-Count 50 D1)

LIVE_ROUND_STATUSES = ("open", "submitted")
