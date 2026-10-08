"""Queries and writes of the inventory module. Every function filters by company_id
and none of them commits: the transaction belongs to the use case."""

import uuid

from sqlalchemy import case, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.schemas import PaginationParams
from src.modules.inventory.database.model import (
    CATEGORY_UNIQUE_NAME_CONSTRAINT,
    InventoryAuditLog,
    InventoryCategory,
)
from src.modules.inventory.normalization import normalize_name


def escape_like(value: str) -> str:
    """Make % and _ literal in an ILIKE pattern (escape character: backslash)."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# --- categories -------------------------------------------------------------------------------


async def count_categories(session: AsyncSession, *, company_id: uuid.UUID) -> int:
    """Active and inactive categories of the company."""
    stmt = select(func.count()).select_from(InventoryCategory).where(InventoryCategory.company_id == company_id)
    return await session.scalar(stmt) or 0


async def get_category(
    session: AsyncSession, *, company_id: uuid.UUID, category_id: uuid.UUID, for_update: bool = False
) -> InventoryCategory | None:
    stmt = select(InventoryCategory).where(
        InventoryCategory.id == category_id, InventoryCategory.company_id == company_id
    )
    if for_update:
        stmt = stmt.with_for_update()
    return await session.scalar(stmt)


async def find_category_by_normalized_name(
    session: AsyncSession, *, company_id: uuid.UUID, normalized_name: str
) -> InventoryCategory | None:
    stmt = select(InventoryCategory).where(
        InventoryCategory.company_id == company_id,
        InventoryCategory.normalized_name == normalized_name,
    )
    return await session.scalar(stmt)


async def list_categories(
    session: AsyncSession,
    *,
    company_id: uuid.UUID,
    search: str | None,
    is_active: bool | None,
    params: PaginationParams,
) -> tuple[list[InventoryCategory], int]:
    stmt = select(InventoryCategory).where(InventoryCategory.company_id == company_id)
    if search:
        pattern = f"%{escape_like(normalize_name(search))}%"
        stmt = stmt.where(InventoryCategory.normalized_name.ilike(pattern, escape="\\"))
    if is_active is not None:
        stmt = stmt.where(InventoryCategory.is_active.is_(is_active))

    total = await session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = stmt.order_by(
        case((InventoryCategory.is_active, 0), else_=1),  # active first
        InventoryCategory.normalized_name,
        InventoryCategory.id,
    )
    result = await session.scalars(page.limit(params.page_size).offset(params.offset))
    return list(result), total


async def list_active_categories(session: AsyncSession, *, company_id: uuid.UUID) -> list[InventoryCategory]:
    stmt = (
        select(InventoryCategory)
        .where(InventoryCategory.company_id == company_id, InventoryCategory.is_active.is_(True))
        .order_by(InventoryCategory.normalized_name, InventoryCategory.id)
    )
    return list(await session.scalars(stmt))


async def add_category(session: AsyncSession, category: InventoryCategory) -> InventoryCategory:
    session.add(category)
    await session.flush()
    return category


async def insert_categories_skipping_existing(
    session: AsyncSession, *, company_id: uuid.UUID, created_by: uuid.UUID, names: list[str]
) -> list[InventoryCategory]:
    """Safe under concurrency: a name inserted meanwhile is simply not returned."""
    if not names:
        return []
    stmt = (
        insert(InventoryCategory)
        .values(
            [
                {
                    "company_id": company_id,
                    "created_by": created_by,
                    "name": name,
                    "normalized_name": normalize_name(name),
                }
                for name in names
            ]
        )
        .on_conflict_do_nothing(constraint=CATEGORY_UNIQUE_NAME_CONSTRAINT)
        .returning(InventoryCategory)
    )
    result = await session.scalars(stmt, execution_options={"populate_existing": True})
    return list(result)


async def delete_category(session: AsyncSession, category: InventoryCategory) -> None:
    await session.delete(category)
    await session.flush()


# --- audit log --------------------------------------------------------------------------------


async def add_audit_log(session: AsyncSession, entry: InventoryAuditLog) -> None:
    session.add(entry)
    await session.flush()
