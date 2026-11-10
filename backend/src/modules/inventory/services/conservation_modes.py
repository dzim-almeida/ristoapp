"""Use cases of the conservation modes (Inventory 16 §6.5 and §6.6; production decisions 52 and 90).

The inventory does not import the modules that use a mode (decision 81). They register a
usage check at startup (`register_usage_check`): the recipes count their recipes and list
the ones above a proposed ceiling; the production reports the orders that copied the mode
(production decision 93 A). Without a registered check, nothing is in use.
"""

import logging
import uuid
from collections.abc import Awaitable, Callable, Collection
from dataclasses import dataclass, field

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.modules.auth.public import SecurityContext
from src.modules.inventory import errors
from src.modules.inventory.constants import CONSERVATION_MODES_ACTIVE_MAX, SUGGESTED_CONSERVATION_MODES
from src.modules.inventory.database import repository
from src.modules.inventory.database.model import (
    CONSERVATION_MODE_UNIQUE_NAME_CONSTRAINT,
    AuditAction,
    AuditEntityType,
    ConservationMode,
)
from src.modules.inventory.normalization import normalize_name
from src.modules.inventory.schemas.categories import CategoryStatus
from src.modules.inventory.schemas.conservation_modes import (
    ConservationModeOptionOut,
    ConservationModeOut,
    CreateConservationModeRequest,
    ListConservationModesQuery,
    SuggestedConservationModesOut,
    UpdateConservationModeRequest,
    UpdateConservationModeStatusRequest,
    describe_shelf_life,
    shelf_life_out,
)
from src.modules.inventory.services import audit
from src.modules.inventory.services.categories import constraint_name

logger = logging.getLogger(__name__)

_STATUS_FILTER = {CategoryStatus.ACTIVE: True, CategoryStatus.INACTIVE: False}
FOREIGN_KEY_VIOLATION = "23503"


# --- public contract (§6.6) -------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ShelfLife:
    hours: int


@dataclass(frozen=True, slots=True)
class ConservationModeInfo:
    id: uuid.UUID
    name: str
    temperature_range: str
    default_shelf_life: ShelfLife
    max_shelf_life: ShelfLife | None
    is_active: bool


@dataclass(frozen=True, slots=True)
class ConservationModeUsage:
    """What one consumer module reports about a mode."""

    in_use: bool
    count: int = 0  # recipes using it
    above: list[tuple[str, int]] = field(default_factory=list)  # (recipe name, hours) above a proposed ceiling


UsageCheck = Callable[[AsyncSession, SecurityContext, uuid.UUID, int | None], Awaitable[ConservationModeUsage]]

_usage_checks: list[UsageCheck] = []


def register_usage_check(check: UsageCheck) -> None:
    """Called by each consumer module at startup; registering twice keeps one."""
    if check not in _usage_checks:
        _usage_checks.append(check)


async def _usage(
    session: AsyncSession, ctx: SecurityContext, mode_id: uuid.UUID, proposed_max_hours: int | None = None
) -> ConservationModeUsage:
    reports = [await check(session, ctx, mode_id, proposed_max_hours) for check in list(_usage_checks)]
    return ConservationModeUsage(
        in_use=any(report.in_use for report in reports),
        count=sum(report.count for report in reports),
        above=[entry for report in reports for entry in report.above],
    )


def _info(mode: ConservationMode) -> ConservationModeInfo:
    return ConservationModeInfo(
        id=mode.id,
        name=mode.name,
        temperature_range=mode.temperature_range,
        default_shelf_life=ShelfLife(hours=mode.default_shelf_life_hours),
        max_shelf_life=ShelfLife(hours=mode.max_shelf_life_hours) if mode.max_shelf_life_hours else None,
        is_active=mode.is_active,
    )


async def get_conservation_modes(
    session: AsyncSession, ctx: SecurityContext, mode_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, ConservationModeInfo]:
    """Modes of the context's company by id; unknown ids and other companies' are left out."""
    rows = await repository.get_conservation_modes_by_ids(
        session, company_id=ctx.company_id, mode_ids=list(set(mode_ids))
    )
    return {row.id: _info(row) for row in rows}


# --- use cases ----------------------------------------------------------------------------------


def _to_out(mode: ConservationMode, recipe_count: int) -> ConservationModeOut:
    return ConservationModeOut(
        id=mode.id,
        name=mode.name,
        temperature_range=mode.temperature_range,
        default_shelf_life=shelf_life_out(mode.default_shelf_life_hours),
        max_shelf_life=shelf_life_out(mode.max_shelf_life_hours) if mode.max_shelf_life_hours else None,
        is_active=mode.is_active,
        recipe_count=recipe_count,
        created_at=mode.created_at,
        updated_at=mode.updated_at,
    )


async def _with_count(session: AsyncSession, ctx: SecurityContext, mode: ConservationMode) -> ConservationModeOut:
    return _to_out(mode, (await _usage(session, ctx, mode.id)).count)


def _snapshot(mode: ConservationMode) -> dict[str, object]:
    return {
        "name": mode.name,
        "temperature_range": mode.temperature_range,
        "default_shelf_life_hours": mode.default_shelf_life_hours,
        "max_shelf_life_hours": mode.max_shelf_life_hours,
        "is_active": mode.is_active,
    }


def _log(event: str, ctx: SecurityContext, **extra: object) -> None:
    # Ids and counts only, never typed texts
    logger.info(event, extra={"company_id": str(ctx.company_id), "actor_id": str(ctx.user_id), **extra})


async def _audit(
    session: AsyncSession, ctx: SecurityContext, mode: ConservationMode, action: AuditAction, changes: audit.Changes
) -> None:
    await audit.record(
        session,
        ctx,
        entity_type=AuditEntityType.CONSERVATION_MODE,
        entity_id=mode.id,
        item_id=None,
        entity_name=mode.name,
        action=action,
        changes=changes,
    )


async def _get_locked(session: AsyncSession, ctx: SecurityContext, mode_id: uuid.UUID) -> ConservationMode:
    mode = await repository.get_conservation_mode(session, company_id=ctx.company_id, mode_id=mode_id, for_update=True)
    if mode is None:
        raise errors.conservation_mode_not_found()
    return mode


async def _flush_name(session: AsyncSession, write) -> None:
    """A lost race on the unique name becomes the same 409 as the check made before."""
    try:
        async with session.begin_nested():
            await write()
    except IntegrityError as exc:
        if constraint_name(exc) == CONSERVATION_MODE_UNIQUE_NAME_CONSTRAINT:
            raise errors.conservation_mode_already_exists() from None
        raise


async def _ensure_name_free(
    session: AsyncSession, ctx: SecurityContext, normalized: str, own_id: uuid.UUID | None = None
) -> None:
    other = await repository.find_conservation_mode_by_normalized_name(
        session, company_id=ctx.company_id, normalized_name=normalized
    )
    if other is not None and other.id != own_id:
        raise errors.conservation_mode_already_exists()


async def _ensure_room_for(session: AsyncSession, ctx: SecurityContext, count: int) -> None:
    # Counted without a lock, as CATEGORY_LIMIT_REACHED (D3)
    active = await repository.count_active_conservation_modes(session, company_id=ctx.company_id)
    if active + count > CONSERVATION_MODES_ACTIVE_MAX:
        raise errors.conservation_mode_limit_reached()


async def list_conservation_modes(
    session: AsyncSession, ctx: SecurityContext, query: ListConservationModesQuery
) -> tuple[list[ConservationModeOut], int]:
    rows, total = await repository.list_conservation_modes(
        session,
        company_id=ctx.company_id,
        search=query.search,
        is_active=_STATUS_FILTER[query.status] if query.status else None,
        params=query,
    )
    return [await _with_count(session, ctx, row) for row in rows], total


async def list_conservation_mode_options(session: AsyncSession, ctx: SecurityContext) -> list[ConservationModeOptionOut]:
    rows = await repository.list_active_conservation_modes(session, company_id=ctx.company_id)
    return [
        ConservationModeOptionOut(
            id=row.id,
            name=row.name,
            temperature_range=row.temperature_range,
            default_shelf_life=shelf_life_out(row.default_shelf_life_hours),
            max_shelf_life=shelf_life_out(row.max_shelf_life_hours) if row.max_shelf_life_hours else None,
        )
        for row in rows
    ]


async def create_conservation_mode(
    session: AsyncSession, ctx: SecurityContext, payload: CreateConservationModeRequest
) -> ConservationModeOut:
    max_hours = payload.max_shelf_life.hours if payload.max_shelf_life else None
    if max_hours is not None and payload.default_shelf_life.hours > max_hours:
        raise errors.default_shelf_life_above_max()
    normalized = normalize_name(payload.name)
    await _ensure_name_free(session, ctx, normalized)
    await _ensure_room_for(session, ctx, 1)

    mode = ConservationMode(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        name=payload.name,
        normalized_name=normalized,
        temperature_range=payload.temperature_range,
        default_shelf_life_hours=payload.default_shelf_life.hours,
        max_shelf_life_hours=max_hours,
    )
    await _flush_name(session, lambda: repository.add_conservation_mode(session, mode))
    await _audit(session, ctx, mode, AuditAction.CREATE, audit.diff({}, _snapshot(mode)))
    await session.commit()
    _log("inventory_conservation_mode_created", ctx, conservation_mode_id=str(mode.id))
    return _to_out(mode, 0)


async def create_suggested_conservation_modes(
    session: AsyncSession, ctx: SecurityContext
) -> SuggestedConservationModesOut:
    """Only the missing ones, all or nothing against the limit (as the suggested categories)."""
    missing = [
        suggestion
        for suggestion in SUGGESTED_CONSERVATION_MODES
        if await repository.find_conservation_mode_by_normalized_name(
            session, company_id=ctx.company_id, normalized_name=normalize_name(suggestion[0])
        )
        is None
    ]
    if missing:
        await _ensure_room_for(session, ctx, len(missing))

    inserted = await repository.insert_conservation_modes_skipping_existing(
        session,
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        rows=[
            {
                "name": name,
                "normalized_name": normalize_name(name),
                "temperature_range": temperature_range,
                "default_shelf_life_hours": default_hours,
                "max_shelf_life_hours": max_hours,
            }
            for name, temperature_range, default_hours, max_hours in missing
        ],
    )
    by_name = {mode.name: mode for mode in inserted}
    created = [by_name[name] for name, *_ in SUGGESTED_CONSERVATION_MODES if name in by_name]
    for mode in created:
        await _audit(session, ctx, mode, AuditAction.CREATE, audit.diff({}, _snapshot(mode)))
    await session.commit()
    if created:
        _log("inventory_suggested_conservation_modes_created", ctx, created_count=len(created))
    return SuggestedConservationModesOut(
        created=[_to_out(mode, 0) for mode in created],
        skipped=[name for name, *_ in SUGGESTED_CONSERVATION_MODES if name not in by_name],
    )


async def update_conservation_mode(
    session: AsyncSession, ctx: SecurityContext, mode_id: uuid.UUID, payload: UpdateConservationModeRequest
) -> ConservationModeOut:
    mode = await _get_locked(session, ctx, mode_id)
    sent = payload.model_fields_set
    name = payload.name if payload.name is not None else mode.name
    temperature_range = payload.temperature_range if payload.temperature_range is not None else mode.temperature_range
    default_hours = payload.default_shelf_life.hours if payload.default_shelf_life else mode.default_shelf_life_hours
    if "max_shelf_life" in sent:
        max_hours = payload.max_shelf_life.hours if payload.max_shelf_life else None
    else:
        max_hours = mode.max_shelf_life_hours
    if max_hours is not None and default_hours > max_hours:
        raise errors.default_shelf_life_above_max()

    lowered = max_hours is not None and (mode.max_shelf_life_hours is None or max_hours < mode.max_shelf_life_hours)
    if lowered:
        above = (await _usage(session, ctx, mode.id, max_hours)).above
        if above:
            raise errors.shelf_life_ceiling_below_recipes(
                [(recipe, describe_shelf_life(hours)) for recipe, hours in above]
            )

    normalized = normalize_name(name)
    if normalized != mode.normalized_name:
        await _ensure_name_free(session, ctx, normalized, mode.id)

    before = _snapshot(mode)

    async def write() -> None:
        mode.name = name
        mode.normalized_name = normalized
        mode.temperature_range = temperature_range
        mode.default_shelf_life_hours = default_hours
        mode.max_shelf_life_hours = max_hours
        await session.flush()

    await _flush_name(session, write)
    changes = audit.diff(before, _snapshot(mode))
    if not changes:
        return await _with_count(session, ctx, mode)
    await _audit(session, ctx, mode, AuditAction.UPDATE, changes)
    await session.commit()
    await session.refresh(mode, ["updated_at"])
    _log("inventory_conservation_mode_updated", ctx, conservation_mode_id=str(mode.id))
    return await _with_count(session, ctx, mode)


async def set_conservation_mode_status(
    session: AsyncSession, ctx: SecurityContext, mode_id: uuid.UUID, payload: UpdateConservationModeStatusRequest
) -> ConservationModeOut:
    """Deactivating is never refused: recipes, orders and lots keep the mode (decision 52)."""
    mode = await _get_locked(session, ctx, mode_id)
    if mode.is_active == payload.is_active:
        return await _with_count(session, ctx, mode)
    if payload.is_active:
        await _ensure_room_for(session, ctx, 1)

    before = _snapshot(mode)
    mode.is_active = payload.is_active
    await session.flush()
    action = AuditAction.REACTIVATE if payload.is_active else AuditAction.DEACTIVATE
    await _audit(session, ctx, mode, action, audit.diff(before, _snapshot(mode)))
    await session.commit()
    await session.refresh(mode, ["updated_at"])
    _log("inventory_conservation_mode_status_changed", ctx, conservation_mode_id=str(mode.id), is_active=payload.is_active)
    return await _with_count(session, ctx, mode)


async def delete_conservation_mode(session: AsyncSession, ctx: SecurityContext, mode_id: uuid.UUID) -> None:
    """Only without use; with use, the screen offers to deactivate it."""
    mode = await _get_locked(session, ctx, mode_id)
    in_lots = await repository.mode_used_by_lots(session, company_id=ctx.company_id, mode_id=mode.id)
    if in_lots or (await _usage(session, ctx, mode.id)).in_use:
        raise errors.conservation_mode_in_use()
    try:
        # Savepoint: a row created meanwhile with the mode hits a RESTRICT foreign key
        # (production decision 93 A), and the audit entry goes away with the failed delete
        async with session.begin_nested():
            await _audit(session, ctx, mode, AuditAction.DELETE, audit.diff(_snapshot(mode), {}))
            await repository.delete_conservation_mode(session, mode)
    except IntegrityError as exc:
        if getattr(exc.orig, "sqlstate", None) == FOREIGN_KEY_VIOLATION:
            raise errors.conservation_mode_in_use() from None
        raise
    await session.commit()
    _log("inventory_conservation_mode_deleted", ctx, conservation_mode_id=str(mode_id))
