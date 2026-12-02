"""In-app notifications of admins and stockists (Settings 03; decisions 23, 24 and 38).

Delivery (`notify`) runs in the caller's transaction. Reading the Central or the bell runs the
time-driven sweep of the registered sources, at most once per company every 15 minutes, and
removes the notices older than 90 days. Logs carry ids, kinds and source names, never texts.
"""

import logging
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.notifications import (
    MANDATORY_KINDS,
    NotificationEvent,
    NotificationKind,
    notification_sources,
)
from src.modules.auth.public import CompanyRole, SecurityContext, list_active_user_ids
from src.modules.settings.database import repository
from src.modules.settings.database.model import Notification
from src.modules.settings.errors import notification_mandatory, notification_not_found
from src.modules.settings.schema import (
    ListNotificationsQuery,
    NotificationEntityOut,
    NotificationOut,
    NotificationPreferenceOut,
    NotificationStatusFilter,
    NotificationSummaryOut,
    UpdateNotificationPreferencesRequest,
)

logger = logging.getLogger(__name__)

SWEEP_EVERY = timedelta(minutes=15)  # decision 23
RETENTION = timedelta(days=90)  # read and unread alike (decision 24)
RECIPIENT_ROLES = (CompanyRole.ADMIN, CompanyRole.STOCKIST)  # no cook in the MVP (decision 38)
# Order of the preferences screen: optional kinds first
PREFERENCE_ORDER = (
    NotificationKind.LOT_EXPIRING,
    NotificationKind.STOCK_LOW,
    NotificationKind.LOT_EXPIRED,
    NotificationKind.STOCK_CRITICAL,
)


def _now() -> datetime:
    # The application clock: inside a transaction now() is frozen at its start
    return datetime.now(UTC)


# --- delivery --------------------------------------------------------------------------------


async def notify(session: AsyncSession, company_id: uuid.UUID, events: Sequence[NotificationEvent]) -> int:
    """Delivers to the active admins and stockists of the company who did not turn the kind off.
    No commit: the caller's transaction (a stock movement) decides. Returns the rows inserted."""
    if not events:
        return 0
    recipients = await list_active_user_ids(session, company_id=company_id, roles=RECIPIENT_ROLES)
    if not recipients:
        return 0
    optional = {event.kind.value for event in events if event.kind not in MANDATORY_KINDS}
    turned_off = await repository.users_with_kind_off(session, recipients, optional) if optional else set()
    now = _now()
    rows = [
        {
            "company_id": company_id,
            "user_id": user_id,
            "kind": event.kind.value,
            "entity_type": event.entity_type,
            "entity_id": event.entity_id,
            "title": event.title,
            "detail": event.detail,
            "due_at": event.due_at,
            "created_at": now,
        }
        for event in events
        for user_id in recipients
        if (user_id, event.kind.value) not in turned_off
    ]
    if not rows:
        return 0
    return await repository.insert_notifications(session, rows)


# --- sweep -----------------------------------------------------------------------------------


async def _sweep_if_due(session: AsyncSession, company_id: uuid.UUID) -> None:
    now = _now()
    if not await repository.claim_sweep(session, company_id, now, SWEEP_EVERY):
        return
    for source in notification_sources():
        try:
            # A failing source is undone alone and never takes the Central down
            async with session.begin_nested():
                await notify(session, company_id, await source.sweep(session, company_id, now))
        except Exception:
            logger.exception(
                "notification_sweep_failed",
                extra={"company_id": str(company_id), "source": type(source).__name__},
            )
    await repository.delete_notifications_before(session, company_id, now - RETENTION)
    await session.commit()


# --- Central ---------------------------------------------------------------------------------


def _to_out(row: Notification) -> NotificationOut:
    return NotificationOut(
        id=row.id,
        kind=NotificationKind(row.kind),
        title=row.title,
        detail=row.detail,
        due_at=row.due_at,
        entity=NotificationEntityOut(type=row.entity_type, id=row.entity_id),
        created_at=row.created_at,
        read_at=row.read_at,
    )


_READ_FILTER = {
    NotificationStatusFilter.ALL: None,
    NotificationStatusFilter.UNREAD: False,
    NotificationStatusFilter.READ: True,
}


async def list_notifications(
    session: AsyncSession, ctx: SecurityContext, query: ListNotificationsQuery
) -> tuple[list[NotificationOut], int]:
    await _sweep_if_due(session, ctx.company_id)
    rows, total = await repository.list_notifications(
        session,
        user_id=ctx.user_id,
        company_id=ctx.company_id,
        read=_READ_FILTER[query.status],
        offset=query.offset,
        limit=query.page_size,
    )
    return [_to_out(row) for row in rows], total


async def get_summary(session: AsyncSession, ctx: SecurityContext) -> NotificationSummaryOut:
    await _sweep_if_due(session, ctx.company_id)
    total, unread = await repository.count_notifications(
        session, user_id=ctx.user_id, company_id=ctx.company_id
    )
    return NotificationSummaryOut(total=total, unread=unread, read=total - unread)


async def mark_read(session: AsyncSession, ctx: SecurityContext, notification_id: uuid.UUID) -> NotificationOut:
    await repository.mark_read(
        session, user_id=ctx.user_id, company_id=ctx.company_id, notification_id=notification_id, now=_now()
    )
    row = await repository.get_notification(
        session, user_id=ctx.user_id, company_id=ctx.company_id, notification_id=notification_id
    )
    if row is None:
        raise notification_not_found()
    await session.commit()
    return _to_out(row)


async def mark_all_read(session: AsyncSession, ctx: SecurityContext) -> int:
    updated = await repository.mark_read(
        session, user_id=ctx.user_id, company_id=ctx.company_id, notification_id=None, now=_now()
    )
    await session.commit()
    return updated


# --- preferences -----------------------------------------------------------------------------


async def get_preferences(session: AsyncSession, ctx: SecurityContext) -> list[NotificationPreferenceOut]:
    saved = await repository.get_preferences(session, ctx.user_id)
    return [
        NotificationPreferenceOut(
            kind=kind,
            enabled=True if kind in MANDATORY_KINDS else saved.get(kind.value, True),
            mandatory=kind in MANDATORY_KINDS,
        )
        for kind in PREFERENCE_ORDER
    ]


async def update_preferences(
    session: AsyncSession, ctx: SecurityContext, data: UpdateNotificationPreferencesRequest
) -> list[NotificationPreferenceOut]:
    for kind in PREFERENCE_ORDER:
        if kind in MANDATORY_KINDS and kind.value in data.model_fields_set:
            raise notification_mandatory(kind.value)
    for kind in PREFERENCE_ORDER:
        enabled = getattr(data, kind.value)
        if kind not in MANDATORY_KINDS and enabled is not None:
            await repository.upsert_preference(session, ctx.user_id, kind.value, enabled)
    await session.commit()
    return await get_preferences(session, ctx)
