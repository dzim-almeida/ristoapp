"""Use cases of the recipe categories (Tech-spec 01 §6.5). Same flow as the inventory
categories, without audit (tech-spec decision 33). The company always comes from the token."""

import logging
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory.public import normalize_name
from src.modules.recipes import errors
from src.modules.recipes.constants import CATEGORY_LIMIT_PER_COMPANY, SUGGESTED_CATEGORIES
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import (
    CATEGORY_UNIQUE_NAME_CONSTRAINT,
    RECIPE_CATEGORY_FK_CONSTRAINT,
    RecipeCategory,
)
from src.modules.recipes.schemas.categories import (
    CreateRecipeCategoryRequest,
    ListRecipeCategoriesQuery,
    RecipeCategoryOptionOut,
    RecipeCategoryOut,
    RecipeCategoryStatus,
    SuggestedRecipeCategoriesOut,
    UpdateRecipeCategoryRequest,
    UpdateRecipeCategoryStatusRequest,
)

logger = logging.getLogger(__name__)

_STATUS_FILTER = {RecipeCategoryStatus.ACTIVE: True, RecipeCategoryStatus.INACTIVE: False}


def constraint_name(exc: IntegrityError) -> str | None:
    return getattr(getattr(exc.orig, "diag", None), "constraint_name", None)


def _to_out(category: RecipeCategory, recipe_count: int) -> RecipeCategoryOut:
    return RecipeCategoryOut(
        id=category.id,
        name=category.name,
        is_active=category.is_active,
        recipe_count=recipe_count,
        created_at=category.created_at,
        updated_at=category.updated_at,
    )


async def _recipe_counts(
    session: AsyncSession, ctx: SecurityContext, categories: list[RecipeCategory]
) -> dict[uuid.UUID, int]:
    """One query per response, never one per row."""
    return await repository.count_recipes_by_category(
        session, company_id=ctx.company_id, category_ids=[category.id for category in categories]
    )


async def _with_count(session: AsyncSession, ctx: SecurityContext, category: RecipeCategory) -> RecipeCategoryOut:
    counts = await _recipe_counts(session, ctx, [category])
    return _to_out(category, counts.get(category.id, 0))


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    # Ids and counts only
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


async def _get_locked(session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID) -> RecipeCategory:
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
    session: AsyncSession, ctx: SecurityContext, query: ListRecipeCategoriesQuery
) -> tuple[list[RecipeCategoryOut], int]:
    rows, total = await repository.list_categories(
        session,
        company_id=ctx.company_id,
        search=query.search,
        is_active=_STATUS_FILTER[query.status] if query.status else None,
        params=query,
    )
    counts = await _recipe_counts(session, ctx, rows)
    return [_to_out(row, counts.get(row.id, 0)) for row in rows], total


async def list_category_options(session: AsyncSession, ctx: TenantContext) -> list[RecipeCategoryOptionOut]:
    rows = await repository.list_active_categories(session, company_id=ctx.company_id)
    return [RecipeCategoryOptionOut.model_validate(row) for row in rows]


async def create_category(
    session: AsyncSession, ctx: SecurityContext, payload: CreateRecipeCategoryRequest
) -> RecipeCategoryOut:
    normalized = normalize_name(payload.name)
    existing = await repository.find_category_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized
    )
    if existing is not None:
        raise errors.category_already_exists(inactive=not existing.is_active)
    if await repository.count_categories(session, company_id=ctx.company_id) >= CATEGORY_LIMIT_PER_COMPANY:
        raise errors.category_limit_reached()

    category = RecipeCategory(
        company_id=ctx.company_id, created_by=ctx.user_id, name=payload.name, normalized_name=normalized
    )
    await _flush_name(session, lambda: repository.add_category(session, category))
    await session.commit()
    _log("recipes_category_created", ctx, category_id=str(category.id))
    return _to_out(category, 0)


async def create_suggested_categories(session: AsyncSession, ctx: SecurityContext) -> SuggestedRecipeCategoriesOut:
    """Only the missing ones, all or nothing against the limit (as Inventory 01)."""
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
    await session.commit()
    if created:
        _log("recipes_suggested_categories_created", ctx, created_count=len(created))
    return SuggestedRecipeCategoriesOut(
        created=[_to_out(category, 0) for category in created],
        skipped=[name for name in SUGGESTED_CATEGORIES if name not in by_name],
    )


async def rename_category(
    session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID, payload: UpdateRecipeCategoryRequest
) -> RecipeCategoryOut:
    category = await _get_locked(session, ctx, category_id)
    if category.name == payload.name:
        return await _with_count(session, ctx, category)  # no change

    normalized = normalize_name(payload.name)
    other = await repository.find_category_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized
    )
    if other is not None and other.id != category.id:
        raise errors.category_already_exists(inactive=not other.is_active)

    async def write() -> None:
        category.name = payload.name
        category.normalized_name = normalized
        await session.flush()

    await _flush_name(session, write)
    await session.commit()
    # onupdate leaves updated_at expired; reading it lazily would fail in async
    await session.refresh(category, ["updated_at"])
    _log("recipes_category_renamed", ctx, category_id=str(category.id))
    return await _with_count(session, ctx, category)


async def set_category_status(
    session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID, payload: UpdateRecipeCategoryStatusRequest
) -> RecipeCategoryOut:
    """Deactivating keeps the category on the recipes already using it."""
    category = await _get_locked(session, ctx, category_id)
    if category.is_active == payload.is_active:
        return await _with_count(session, ctx, category)

    category.is_active = payload.is_active
    await session.flush()
    await session.commit()
    await session.refresh(category, ["updated_at"])
    _log("recipes_category_status_changed", ctx, category_id=str(category.id), is_active=payload.is_active)
    return await _with_count(session, ctx, category)


async def delete_category(session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID) -> None:
    """Only without recipes (Tech-spec 02 §6.8); with recipes, the screen offers to deactivate it."""
    category = await _get_locked(session, ctx, category_id)
    if (await _recipe_counts(session, ctx, [category])).get(category.id, 0) > 0:
        raise errors.category_in_use()
    try:
        # Savepoint: a recipe created meanwhile hits the RESTRICT foreign key
        async with session.begin_nested():
            await repository.delete_category(session, category)
    except IntegrityError as exc:
        if constraint_name(exc) == RECIPE_CATEGORY_FK_CONSTRAINT:
            raise errors.category_in_use() from None
        raise
    await session.commit()
    _log("recipes_category_deleted", ctx, category_id=str(category_id))
