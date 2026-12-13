"""Use cases of the inventory categories (Inventory 01 §6.7). The company always comes
from the token; every effective write leaves one audit entry per category."""

import logging
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import CATEGORY_LIMIT_PER_COMPANY, SUGGESTED_CATEGORIES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    CATEGORY_UNIQUE_NAME_CONSTRAINT,
    ITEM_CATEGORY_FK_CONSTRAINT,
    AuditAction,
    AuditEntityType,
    InventoryCategory,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.categories import (
    CategoryOptionOut,
    CategoryOut,
    CategoryStatus,
    CreateCategoryRequest,
    ListCategoriesQuery,
    SuggestedCategoriesOut,
    UpdateCategoryRequest,
    UpdateCategoryStatusRequest,
)
from src.modules.inventory.services import audit

logger = logging.getLogger(__name__)

_STATUS_FILTER = {CategoryStatus.ACTIVE: True, CategoryStatus.INACTIVE: False}


def constraint_name(exc: IntegrityError) -> str | None:
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)


def _to_out(category: InventoryCategory, item_count: int) -> CategoryOut:
    return CategoryOut(
        id=category.id,
        name=category.name,
        is_active=category.is_active,
        item_count=item_count,
        created_at=category.created_at,
        updated_at=category.updated_at,
    )


async def _item_counts(
    session: AsyncSession, ctx: SecurityContext, categories: list[InventoryCategory]
) -> dict[uuid.UUID, int]:
    """One query per response, never one per row."""
    return await repository.count_items_by_category(
        session, company_id=ctx.company_id, category_ids=[category.id for category in categories]
    )


async def _with_count(session: AsyncSession, ctx: SecurityContext, category: InventoryCategory) -> CategoryOut:
    counts = await _item_counts(session, ctx, [category])
    return _to_out(category, counts.get(category.id, 0))


def category_snapshot(category: InventoryCategory) -> dict[str, object]:
    return {"name": category.name, "is_active": category.is_active}


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    # Ids and counts only, never names of people
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


async def audit_category(
    session: AsyncSession,
    ctx: SecurityContext,
    category: InventoryCategory,
    action: AuditAction,
    changes: audit.Changes,
) -> None:
    await audit.record(
        session,
        ctx,
        entity_type=AuditEntityType.CATEGORY,
        entity_id=category.id,
        item_id=None,
        entity_name=category.name,
        action=action,
        changes=changes,
    )


async def _get_locked(session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID) -> InventoryCategory:
    category = await repository.get_category(
        session, company_id=ctx.company_id, category_id=category_id, for_update=True
    )
    if category is None:
        raise errors.category_not_found()
    return category


async def _flush_name(session: AsyncSession, write) -> None:
    """Savepoint around a write that may hit the unique name: after a duplicate the session
    stays usable, and a lost race becomes the same 409 as the check made before."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        if constraint_name(exc) == CATEGORY_UNIQUE_NAME_CONSTRAINT:
            raise errors.category_already_exists(inactive=False) from None
        raise


async def list_categories(
    session: AsyncSession, ctx: SecurityContext, query: ListCategoriesQuery
) -> tuple[list[CategoryOut], int]:
    rows, total = await repository.list_categories(
        session,
        company_id=ctx.company_id,
        search=query.search,
        is_active=_STATUS_FILTER[query.status] if query.status else None,
        params=query,
    )
    counts = await _item_counts(session, ctx, rows)
    return [_to_out(row, counts.get(row.id, 0)) for row in rows], total


async def list_category_options(session: AsyncSession, ctx: TenantContext) -> list[CategoryOptionOut]:
    rows = await repository.list_active_categories(session, company_id=ctx.company_id)
    return [CategoryOptionOut.model_validate(row) for row in rows]


async def insert_category(session: AsyncSession, ctx: SecurityContext, name: str) -> InventoryCategory:
    """Checks, inserts and audits a new category, without committing: shared by the category
    route and "create and link" of a group (Inventory 46 §6.5.1)."""
    normalized = normalize_name(name)
    existing = await repository.find_category_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized
    )
    if existing is not None:
        raise errors.category_already_exists(inactive=not existing.is_active)
    if await repository.count_categories(session, company_id=ctx.company_id) >= CATEGORY_LIMIT_PER_COMPANY:
        raise errors.category_limit_reached()

    category = InventoryCategory(company_id=ctx.company_id, created_by=ctx.user_id, name=name, normalized_name=normalized)
    await _flush_name(session, lambda: repository.add_category(session, category))
    await audit_category(session, ctx, category, AuditAction.CREATE, audit.diff({}, category_snapshot(category)))
    return category


async def create_category(
    session: AsyncSession, ctx: SecurityContext, payload: CreateCategoryRequest
) -> CategoryOut:
    category = await insert_category(session, ctx, payload.name)
    await session.commit()
    _log("inventory_category_created", ctx, category_id=str(category.id))
    return _to_out(category, 0)


async def create_suggested_categories(session: AsyncSession, ctx: SecurityContext) -> SuggestedCategoriesOut:
    """Only the missing ones, all or nothing against the limit (decision 13)."""
    existing = [
        name
        for name in SUGGESTED_CATEGORIES
        if await repository.find_category_by_normalized_name(
            session, company_id=ctx.company_id, normalized_name=normalize_name(name)
        )
        is not None
    ]
    missing = [name for name in SUGGESTED_CATEGORIES if name not in existing]
    total = await repository.count_categories(session, company_id=ctx.company_id)
    if missing and total + len(missing) > CATEGORY_LIMIT_PER_COMPANY:
        raise errors.category_limit_reached()

    inserted = await repository.insert_categories_skipping_existing(
        session, company_id=ctx.company_id, created_by=ctx.user_id, names=missing
    )
    by_name = {category.name: category for category in inserted}
    created = [by_name[name] for name in SUGGESTED_CATEGORIES if name in by_name]
    for category in created:
        await audit_category(session, ctx, category, AuditAction.CREATE, audit.diff({}, category_snapshot(category)))
    await session.commit()
    if created:
        _log("inventory_suggested_categories_created", ctx, created_count=len(created))
    return SuggestedCategoriesOut(
        created=[_to_out(category, 0) for category in created],
        skipped=[name for name in SUGGESTED_CATEGORIES if name not in by_name],
    )


async def rename_category(
    session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID, payload: UpdateCategoryRequest
) -> CategoryOut:
    category = await _get_locked(session, ctx, category_id)
    if category.name == payload.name:
        return await _with_count(session, ctx, category)  # no change, no audit

    normalized = normalize_name(payload.name)
    other = await repository.find_category_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized
    )
    if other is not None and other.id != category.id:
        raise errors.category_already_exists(inactive=not other.is_active)

    before = category_snapshot(category)

    async def write() -> None:
        category.name = payload.name
        category.normalized_name = normalized
        await session.flush()

    await _flush_name(session, write)
    await audit_category(session, ctx, category, AuditAction.UPDATE, audit.diff(before, category_snapshot(category)))
    await session.commit()
    # onupdate leaves updated_at expired; reading it lazily would fail in async
    await session.refresh(category, ["updated_at"])
    _log("inventory_category_renamed", ctx, category_id=str(category.id))
    return await _with_count(session, ctx, category)


async def set_category_status(
    session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID, payload: UpdateCategoryStatusRequest
) -> CategoryOut:
    """Deactivating keeps the category on the items already using it (plan §2)."""
    category = await _get_locked(session, ctx, category_id)
    if category.is_active == payload.is_active:
        return await _with_count(session, ctx, category)

    before = category_snapshot(category)
    category.is_active = payload.is_active
    await session.flush()
    action = AuditAction.REACTIVATE if payload.is_active else AuditAction.DEACTIVATE
    await audit_category(session, ctx, category, action, audit.diff(before, category_snapshot(category)))
    await session.commit()
    await session.refresh(category, ["updated_at"])
    _log("inventory_category_status_changed", ctx, category_id=str(category.id), is_active=payload.is_active)
    return await _with_count(session, ctx, category)


async def delete_category(session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID) -> None:
    """Only without items (plan §2); with items, the screen offers to deactivate it."""
    category = await _get_locked(session, ctx, category_id)
    if (await _item_counts(session, ctx, [category])).get(category.id, 0) > 0:
        raise errors.category_in_use()
    try:
        # Savepoint: an item created meanwhile hits the RESTRICT foreign key, and the
        # audit entry goes away with the failed delete
        async with session.begin_nested():
            # Snapshot first: the entry outlives the row (no foreign key on entity_id)
            changes = audit.diff(category_snapshot(category), {})
            await audit_category(session, ctx, category, AuditAction.DELETE, changes)
            await repository.delete_category(session, category)
    except IntegrityError as exc:
        if constraint_name(exc) == ITEM_CATEGORY_FK_CONSTRAINT:
            raise errors.category_in_use() from None
        raise
    await session.commit()
    _log("inventory_category_deleted", ctx, category_id=str(category_id))
