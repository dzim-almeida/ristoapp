"""Use cases of the item groups (Inventory 46 §6.5). The company always comes from the token;
every effective write leaves one audit entry per group (decision 25)."""

import itertools
import logging
import uuid
from collections.abc import Awaitable, Callable, Collection

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.context import TenantContext
from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import (
    CATEGORIES_PER_GROUP_MAX,
    GROUPS_PER_COMPANY_MAX,
    PRODUCTION_GROUP_NAME,
    RESERVED_GROUP_NAMES,
)
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    GROUP_CATEGORY_UNIQUE_CONSTRAINT,
    GROUP_UNIQUE_NAME_CONSTRAINT,
    ITEM_GROUP_FK_CONSTRAINT,
    AuditAction,
    AuditEntityType,
    InventoryCategory,
    InventoryGroup,
    InventoryGroupCategory,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.groups import (
    CreateGroupRequest,
    GroupCategoryOut,
    GroupCmvRequest,
    GroupDetailOut,
    GroupOptionOut,
    GroupOut,
    LinkGroupCategoryRequest,
    ListGroupsQuery,
    UpdateGroupRequest,
)
from src.modules.inventory.services import audit
from src.modules.inventory.services.categories import constraint_name, insert_category

logger = logging.getLogger(__name__)


def group_snapshot(group: InventoryGroup) -> dict[str, object]:
    return {"name": group.name}


def first_free_color_position(used: Collection[int]) -> int:
    """The smallest place of the palette, from 1, that no group of the company has (Inventory 66 D2)."""
    return next(position for position in itertools.count(1) if position not in used)


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    # Ids only, never names of people
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


async def audit_group(
    session: AsyncSession, ctx: SecurityContext, group: InventoryGroup, action: AuditAction, changes: audit.Changes
) -> None:
    await audit.record(
        session,
        ctx,
        entity_type=AuditEntityType.GROUP,
        entity_id=group.id,
        item_id=None,
        entity_name=group.name,
        action=action,
        changes=changes,
    )


def _is_reserved(normalized: str) -> bool:
    return normalized in {normalize_name(name) for name in RESERVED_GROUP_NAMES}


def _to_out(group: InventoryGroup, *, category_count: int, item_count: int) -> GroupOut:
    return GroupOut(
        id=group.id,
        name=group.name,
        is_system=group.is_system,
        counts_in_cmv=group.counts_in_cmv,
        category_count=category_count,
        item_count=item_count,
        created_at=group.created_at,
        updated_at=group.updated_at,
    )


async def _outs(session: AsyncSession, ctx: TenantContext, groups: list[InventoryGroup]) -> list[GroupOut]:
    """One query per count and response, never one per row."""
    ids = [group.id for group in groups]
    items = await repository.count_items_by_group(session, company_id=ctx.company_id, group_ids=ids)
    categories = await repository.count_categories_by_group(session, company_id=ctx.company_id, group_ids=ids)
    return [
        _to_out(group, category_count=categories.get(group.id, 0), item_count=items.get(group.id, 0))
        for group in groups
    ]


async def _detail(session: AsyncSession, ctx: TenantContext, group: InventoryGroup) -> GroupDetailOut:
    (out,) = await _outs(session, ctx, [group])
    rows = await repository.list_group_categories(session, company_id=ctx.company_id, group_id=group.id)
    categories = [
        GroupCategoryOut(id=category.id, name=category.name, is_active=category.is_active, item_count=count)
        for category, count in rows
    ]
    return GroupDetailOut(**out.model_dump(), categories=categories)


async def _get(
    session: AsyncSession, ctx: TenantContext, group_id: uuid.UUID, *, for_update: bool = False
) -> InventoryGroup:
    group = await repository.get_group(session, company_id=ctx.company_id, group_id=group_id, for_update=for_update)
    if group is None:
        raise errors.group_not_found()
    return group


async def _get_editable(session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID) -> InventoryGroup:
    """Locked until the commit; the system group refuses every write (decisions 10 and 11, D7)."""
    group = await _get(session, ctx, group_id, for_update=True)
    if group.is_system:
        raise errors.group_system_locked()
    return group


async def _check_name_free(
    session: AsyncSession, ctx: SecurityContext, normalized: str, *, own_id: uuid.UUID | None = None
) -> None:
    if _is_reserved(normalized):
        raise errors.group_name_already_exists(reserved=True)
    other = await repository.find_group_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized
    )
    if other is not None and other.id != own_id:
        raise errors.group_name_already_exists()


async def _flush_name(session: AsyncSession, write: Callable[[], Awaitable[object]]) -> None:
    """Savepoint around a write that may hit the unique name: a lost race becomes the same 409."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        if constraint_name(exc) == GROUP_UNIQUE_NAME_CONSTRAINT:
            raise errors.group_name_already_exists() from None
        raise


# --- system group of the produced items (Inventory 47 §6.6) ------------------------------------


async def production_group(session: AsyncSession, ctx: SecurityContext) -> InventoryGroup:
    """The system group "Preparos", created on demand once per company (decision 10): past the
    limit of 10, and safe under concurrency through the partial unique index. Never commits."""
    group = await repository.get_system_group(session, company_id=ctx.company_id)
    if group is not None:
        return group
    group = await repository.insert_system_group(
        session, company_id=ctx.company_id, created_by=ctx.user_id, name=PRODUCTION_GROUP_NAME
    )
    if group is None:  # created by a concurrent transaction meanwhile
        group = await repository.get_system_group(session, company_id=ctx.company_id)
        assert group is not None
        return group
    await audit_group(session, ctx, group, AuditAction.CREATE, audit.diff({}, group_snapshot(group)))
    _log("inventory_group_created", ctx, group_id=str(group.id), is_system=True)
    return group


async def ensure_system_link(
    session: AsyncSession, ctx: SecurityContext, group: InventoryGroup, category: InventoryCategory
) -> None:
    """Links a category to the system group, past the limit of 15 (Inventory 47 D4). Never commits."""
    inserted = await repository.insert_group_category_skipping_existing(
        session, company_id=ctx.company_id, created_by=ctx.user_id, group_id=group.id, category_id=category.id
    )
    if inserted:
        await audit_group(session, ctx, group, AuditAction.UPDATE, {"category": {"from": None, "to": category.name}})


# --- reads -----------------------------------------------------------------------------------


async def list_groups(session: AsyncSession, ctx: TenantContext, query: ListGroupsQuery) -> tuple[list[GroupOut], int]:
    rows, total = await repository.list_groups(
        session, company_id=ctx.company_id, search=query.search, counts_in_cmv=query.counts_in_cmv, params=query
    )
    return await _outs(session, ctx, rows), total


async def list_group_options(session: AsyncSession, ctx: TenantContext) -> list[GroupOptionOut]:
    rows = await repository.list_group_options(session, company_id=ctx.company_id)
    return [GroupOptionOut.model_validate(row) for row in rows]


async def get_group_detail(session: AsyncSession, ctx: TenantContext, group_id: uuid.UUID) -> GroupDetailOut:
    return await _detail(session, ctx, await _get(session, ctx, group_id))


# --- writes ----------------------------------------------------------------------------------


async def create_group(session: AsyncSession, ctx: SecurityContext, payload: CreateGroupRequest) -> GroupOut:
    normalized = normalize_name(payload.name)
    if _is_reserved(normalized):
        raise errors.group_name_already_exists(reserved=True)
    # Serializes the creations of the company: the name check and the count see each other (D10)
    await repository.lock_company_groups(session, company_id=ctx.company_id)
    await _check_name_free(session, ctx, normalized)
    if await repository.count_groups(session, company_id=ctx.company_id) >= GROUPS_PER_COMPANY_MAX:
        raise errors.group_limit_reached()

    used = await repository.group_color_positions(session, company_id=ctx.company_id)
    group = InventoryGroup(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        name=payload.name,
        normalized_name=normalized,
        color_position=first_free_color_position(used),
    )
    await _flush_name(session, lambda: repository.add_group(session, group))
    await audit_group(session, ctx, group, AuditAction.CREATE, audit.diff({}, group_snapshot(group)))
    await session.commit()
    _log("inventory_group_created", ctx, group_id=str(group.id))
    return _to_out(group, category_count=0, item_count=0)


async def rename_group(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, payload: UpdateGroupRequest
) -> GroupOut:
    group = await _get_editable(session, ctx, group_id)
    if group.name == payload.name:
        (out,) = await _outs(session, ctx, [group])
        return out  # no change, no audit

    normalized = normalize_name(payload.name)
    await _check_name_free(session, ctx, normalized, own_id=group.id)
    before = group_snapshot(group)

    async def write() -> None:
        group.name = payload.name
        group.normalized_name = normalized
        await session.flush()

    await _flush_name(session, write)
    await audit_group(session, ctx, group, AuditAction.UPDATE, audit.diff(before, group_snapshot(group)))
    await session.commit()
    # onupdate leaves updated_at expired; reading it lazily would fail in async
    await session.refresh(group, ["updated_at"])
    _log("inventory_group_renamed", ctx, group_id=str(group.id))
    (out,) = await _outs(session, ctx, [group])
    return out


async def set_counts_in_cmv(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, payload: GroupCmvRequest
) -> GroupOut:
    """The admin marks or unmarks the group, the system one included (D2). The same value changes
    nothing and writes no audit. Open counts and closed cycles are not touched (L5)."""
    group = await _get(session, ctx, group_id, for_update=True)
    if group.counts_in_cmv != payload.counts_in_cmv:
        before = group.counts_in_cmv
        group.counts_in_cmv = payload.counts_in_cmv
        await audit_group(
            session, ctx, group, AuditAction.UPDATE,
            audit.diff({"counts_in_cmv": before}, {"counts_in_cmv": payload.counts_in_cmv}),
        )  # fmt: skip
        await session.commit()
        # onupdate leaves updated_at expired; reading it lazily would fail in async
        await session.refresh(group, ["updated_at"])
        _log("inventory_group_cmv_changed", ctx, group_id=str(group.id), counts_in_cmv=payload.counts_in_cmv)
    (out,) = await _outs(session, ctx, [group])
    return out


async def _in_use_count(session: AsyncSession, ctx: SecurityContext, group: InventoryGroup) -> int:
    counts = await repository.count_items_by_group(session, company_id=ctx.company_id, group_ids=[group.id])
    return counts.get(group.id, 0)


async def delete_group(session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID) -> None:
    """Only without items (decision 11); the links go with the group (CASCADE), the categories stay."""
    group = await _get_editable(session, ctx, group_id)
    if (count := await _in_use_count(session, ctx, group)) > 0:
        raise errors.group_in_use(count)
    snapshot = group_snapshot(group) | {
        "categories": await repository.category_names_of_group(session, company_id=ctx.company_id, group_id=group.id)
    }
    try:
        # Savepoint: an item written into the group meanwhile hits the RESTRICT foreign key,
        # and the audit entry goes away with the failed delete
        async with session.begin_nested():
            # Snapshot first: the entry outlives the row (no foreign key on entity_id)
            await audit_group(session, ctx, group, AuditAction.DELETE, audit.diff(snapshot, {}))
            await repository.delete_group(session, group)
    except IntegrityError as exc:
        if constraint_name(exc) == ITEM_GROUP_FK_CONSTRAINT:
            raise errors.group_in_use(await _in_use_count(session, ctx, group)) from None
        raise
    await session.commit()
    _log("inventory_group_deleted", ctx, group_id=str(group_id))


async def _category_to_link(
    session: AsyncSession, ctx: SecurityContext, group: InventoryGroup, payload: LinkGroupCategoryRequest
) -> InventoryCategory:
    """The existing category (an inactive one too, Revision 1) or a new one, after the limit."""
    if payload.category_id is not None:
        category = await repository.get_category(
            session, company_id=ctx.company_id, category_id=payload.category_id, for_share=True
        )
        if category is None:
            raise errors.category_not_found_for_item()
        if await repository.is_category_linked(
            session, company_id=ctx.company_id, group_id=group.id, category_id=category.id
        ):
            raise errors.category_already_in_group()
    if await repository.count_group_categories(session, company_id=ctx.company_id, group_id=group.id) >= (
        CATEGORIES_PER_GROUP_MAX
    ):
        raise errors.group_category_limit_reached()
    if payload.category_id is not None:
        return category
    assert payload.name is not None  # exactly one of the two (LinkGroupCategoryRequest)
    return await insert_category(session, ctx, payload.name)


async def link_category(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, payload: LinkGroupCategoryRequest
) -> GroupDetailOut:
    group = await _get_editable(session, ctx, group_id)
    category = await _category_to_link(session, ctx, group, payload)
    link = InventoryGroupCategory(
        company_id=ctx.company_id, created_by=ctx.user_id, group_id=group.id, category_id=category.id
    )
    try:
        async with session.begin_nested():
            await repository.add_group_category(session, link)
    except IntegrityError as exc:
        if constraint_name(exc) == GROUP_CATEGORY_UNIQUE_CONSTRAINT:
            raise errors.category_already_in_group() from None
        raise
    await audit_group(session, ctx, group, AuditAction.UPDATE, {"category": {"from": None, "to": category.name}})
    await session.commit()
    _log(
        "inventory_group_category_linked",
        ctx,
        group_id=str(group.id),
        category_id=str(category.id),
        created_category=payload.name is not None,
    )
    return await _detail(session, ctx, group)


async def unlink_category(
    session: AsyncSession, ctx: SecurityContext, group_id: uuid.UUID, category_id: uuid.UUID
) -> None:
    group = await _get_editable(session, ctx, group_id)
    category = await repository.get_category(session, company_id=ctx.company_id, category_id=category_id)
    if category is None:
        raise errors.category_not_found()
    # An error raised inside the savepoint rolls it back: the link is kept
    async with session.begin_nested():
        if not await repository.delete_group_category(
            session, company_id=ctx.company_id, group_id=group.id, category_id=category.id
        ):
            raise errors.category_not_found()
        # Counted after the DELETE, in a new statement: an item written with the link meanwhile
        # (read FOR SHARE, Inventory 47) has committed by now and is seen (§6.6)
        if await repository.count_items_in_group_category(
            session, company_id=ctx.company_id, group_id=group.id, category_id=category.id
        ):
            raise errors.category_in_use_in_group()
    await audit_group(session, ctx, group, AuditAction.UPDATE, {"category": {"from": category.name, "to": None}})
    await session.commit()
    _log("inventory_group_category_unlinked", ctx, group_id=str(group.id), category_id=str(category.id))
