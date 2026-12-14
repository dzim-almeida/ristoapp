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
from src.modules.recipes.constants import (
    CATEGORIES_PER_RECIPE_GROUP_MAX,
    CATEGORY_LIMIT_PER_COMPANY,
    SUGGESTED_CATEGORIES,
)
from src.modules.recipes.database import repository
from src.modules.recipes.database.model import (
    CATEGORY_UNIQUE_NAME_CONSTRAINT,
    RECIPE_CATEGORY_FK_CONSTRAINT,
    RECIPE_CATEGORY_GROUP_UNIQUE_CONSTRAINT,
    TYPE_OF_GROUP,
    RecipeCategory,
    RecipeGroup,
)
from src.modules.recipes.schemas.categories import (
    CreateRecipeCategoryRequest,
    LinkRecipeCategoryGroupRequest,
    ListRecipeCategoriesQuery,
    RecipeCategoryOptionOut,
    RecipeCategoryOptionsQuery,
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


def _to_out(category: RecipeCategory, recipe_count: int, groups: list[RecipeGroup]) -> RecipeCategoryOut:
    return RecipeCategoryOut(
        id=category.id,
        name=category.name,
        is_active=category.is_active,
        recipe_count=recipe_count,
        groups=groups,
        created_at=category.created_at,
        updated_at=category.updated_at,
    )


async def _outs(session: AsyncSession, ctx: SecurityContext, categories: list[RecipeCategory]) -> list[RecipeCategoryOut]:
    """Counts and groups in one query each per response, never one per row."""
    counts = await _recipe_counts(session, ctx, categories)
    groups = await repository.groups_of_categories(
        session, company_id=ctx.company_id, category_ids=[category.id for category in categories]
    )
    return [_to_out(category, counts.get(category.id, 0), groups.get(category.id, [])) for category in categories]


async def _recipe_counts(
    session: AsyncSession, ctx: SecurityContext, categories: list[RecipeCategory]
) -> dict[uuid.UUID, int]:
    """One query per response, never one per row."""
    return await repository.count_recipes_by_category(
        session, company_id=ctx.company_id, category_ids=[category.id for category in categories]
    )


async def _with_count(session: AsyncSession, ctx: SecurityContext, category: RecipeCategory) -> RecipeCategoryOut:
    (out,) = await _outs(session, ctx, [category])
    return out


async def _check_group_room(session: AsyncSession, ctx: SecurityContext, group: RecipeGroup, adding: int = 1) -> None:
    """The limit of 15 per group, counted under the group's lock (§6.1)."""
    count = await repository.count_group_links(session, company_id=ctx.company_id, group=group)
    if count + adding > CATEGORIES_PER_RECIPE_GROUP_MAX:
        raise errors.recipe_group_category_limit_reached()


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
        group=query.group,
    )
    return await _outs(session, ctx, rows), total


async def list_category_options(
    session: AsyncSession, ctx: TenantContext, query: RecipeCategoryOptionsQuery | None = None
) -> list[RecipeCategoryOptionOut]:
    """Active categories; with a group, only the ones linked to it. Without it, as before (the
    kitchen device, groups decision 23)."""
    group = query.group if query is not None else None
    rows = await repository.list_active_categories(session, company_id=ctx.company_id, group=group)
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
    await repository.lock_recipe_group(session, company_id=ctx.company_id, group=payload.group)
    await _check_group_room(session, ctx, payload.group)

    category = RecipeCategory(
        company_id=ctx.company_id, created_by=ctx.user_id, name=payload.name, normalized_name=normalized
    )
    await _flush_name(session, lambda: repository.add_category(session, category))
    await repository.add_group_links(
        session, company_id=ctx.company_id, created_by=ctx.user_id, links=[(category.id, payload.group)]
    )
    await session.commit()
    _log("recipes_category_created", ctx, category_id=str(category.id), group=payload.group.value)
    return _to_out(category, 0, [payload.group])


async def create_suggested_categories(session: AsyncSession, ctx: SecurityContext) -> SuggestedRecipeCategoriesOut:
    """Only the missing ones, already linked to their group (D5); all or nothing against the
    limit of 200 and the 15 of each group. The existing ones stay as they are."""
    group_of = dict(SUGGESTED_CATEGORIES)
    names = [name for name, _ in SUGGESTED_CATEGORIES]
    # Both groups locked in a fixed order: no deadlock with a concurrent creation (§6.5)
    for group in RecipeGroup:
        await repository.lock_recipe_group(session, company_id=ctx.company_id, group=group)
    existing = [
        name
        for name in names
        if await repository.find_category_by_normalized_name(
            session, company_id=ctx.company_id, normalized_name=normalize_name(name)
        )
        is not None
    ]
    missing = [name for name in names if name not in existing]
    total = await repository.count_categories(session, company_id=ctx.company_id)
    if missing and total + len(missing) > CATEGORY_LIMIT_PER_COMPANY:
        raise errors.category_limit_reached()
    for group in RecipeGroup:
        wanted = sum(1 for name in missing if group_of[name] == group)
        if wanted:
            await _check_group_room(session, ctx, group, adding=wanted)

    inserted = await repository.insert_categories_skipping_existing(
        session, company_id=ctx.company_id, created_by=ctx.user_id, names=missing
    )
    by_name = {category.name: category for category in inserted}
    created = [by_name[name] for name in names if name in by_name]
    await repository.add_group_links(
        session,
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        links=[(category.id, RecipeGroup(group_of[category.name])) for category in created],
    )
    await session.commit()
    if created:
        _log("recipes_suggested_categories_created", ctx, created_count=len(created))
    return SuggestedRecipeCategoriesOut(
        created=[_to_out(category, 0, [RecipeGroup(group_of[category.name])]) for category in created],
        skipped=[name for name in names if name not in by_name],
    )


async def link_category(
    session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID, payload: LinkRecipeCategoryGroupRequest
) -> RecipeCategoryOut:
    """Order of Tech-spec 20 §4.5; the limit counted under the group's lock."""
    category = await _get_locked(session, ctx, category_id)
    if not category.is_active:
        raise errors.category_inactive()
    groups = await repository.groups_of_categories(session, company_id=ctx.company_id, category_ids=[category.id])
    if payload.group in groups.get(category.id, []):
        raise errors.category_already_in_recipe_group()
    await repository.lock_recipe_group(session, company_id=ctx.company_id, group=payload.group)
    await _check_group_room(session, ctx, payload.group)
    try:
        async with session.begin_nested():
            await repository.add_group_links(
                session, company_id=ctx.company_id, created_by=ctx.user_id, links=[(category.id, payload.group)]
            )
    except IntegrityError as exc:
        if constraint_name(exc) == RECIPE_CATEGORY_GROUP_UNIQUE_CONSTRAINT:
            raise errors.category_already_in_recipe_group() from None
        raise
    await session.commit()
    _log("recipes_category_linked", ctx, category_id=str(category.id), group=payload.group.value)
    return await _with_count(session, ctx, category)


async def unlink_category(
    session: AsyncSession, ctx: SecurityContext, category_id: uuid.UUID, group: RecipeGroup
) -> None:
    """Delete the link, then count the recipes of the group's type in the category (§6.1): a
    recipe written meanwhile with the link read FOR SHARE has committed by then and is seen. No
    lock on the category: the recipe's foreign key check (FOR KEY SHARE) would deadlock with it."""
    category = await repository.get_category(session, company_id=ctx.company_id, category_id=category_id)
    if category is None:
        raise errors.category_not_found()
    # An error raised inside the savepoint rolls it back: the link is kept
    async with session.begin_nested():
        if not await repository.delete_group_link(session, company_id=ctx.company_id, category_id=category.id, group=group):
            raise errors.category_not_found()
        if await repository.count_recipes_of_type_in_category(
            session, company_id=ctx.company_id, category_id=category.id, recipe_type=TYPE_OF_GROUP[group]
        ):
            raise errors.category_in_use_in_recipe_group()
    await session.commit()
    _log("recipes_category_unlinked", ctx, category_id=str(category.id), group=group.value)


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
