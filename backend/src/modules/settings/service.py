"""Use cases of the settings module: theme preference and operational parameters (Settings 01)."""

import logging
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.errors import ConflictError
from src.core.schemas import PaginationParams
from src.modules.auth.public import SecurityContext
from src.modules.settings.constants import (
    DEFAULT_PARAMETERS,
    DEFAULT_THEME,
    PARAMETER_FIELDS,
    OperationalParameters,
    Theme,
)
from src.modules.settings.database import repository
from src.modules.settings.database.model import ParameterVersion
from src.modules.settings.errors import invalid_parameter_ranges
from src.modules.settings.schema import (
    ParameterChangeOut,
    ParameterHistoryItemOut,
    ParametersOut,
    PreferencesOut,
    UpdateParametersRequest,
    UpdatePreferencesRequest,
)

logger = logging.getLogger(__name__)

CENT = Decimal("0.01")


# --- preferences -----------------------------------------------------------------------------


async def get_preferences(session: AsyncSession, ctx: SecurityContext) -> PreferencesOut:
    theme = await repository.get_theme(session, ctx.user_id)
    return PreferencesOut(theme=Theme(theme) if theme else DEFAULT_THEME)


async def update_preferences(
    session: AsyncSession, ctx: SecurityContext, data: UpdatePreferencesRequest
) -> PreferencesOut:
    await repository.upsert_theme(session, ctx.user_id, data.theme.value)
    await session.commit()
    return PreferencesOut(theme=data.theme)


# --- operational parameters ------------------------------------------------------------------


def to_parameters(version: ParameterVersion | None) -> OperationalParameters:
    if version is None:
        return DEFAULT_PARAMETERS
    return OperationalParameters(
        **{name: getattr(version, name) for name in PARAMETER_FIELDS},
        effective_from=version.effective_from,
    )


def _values(parameters: OperationalParameters | UpdateParametersRequest) -> dict[str, object]:
    values = {}
    for name in PARAMETER_FIELDS:
        value = getattr(parameters, name)
        # Fixed point with two places, as the Numeric(5, 2) columns keep them
        values[name] = value.quantize(CENT) if isinstance(value, Decimal) else value
    return values


def _view(parameters: OperationalParameters) -> ParametersOut:
    return ParametersOut(
        confirmed=parameters.effective_from is not None,
        effective_from=parameters.effective_from,
        **_values(parameters),
    )


async def get_parameters_view(session: AsyncSession, ctx: SecurityContext) -> ParametersOut:
    return _view(to_parameters(await repository.get_version_at(session, ctx.company_id)))


def _check_ranges(data: UpdateParametersRequest) -> None:
    if data.cmv_profitable_below >= data.cmv_alert_above:
        raise invalid_parameter_ranges("cmv_alert_above")
    if data.margin_critical_below >= data.margin_target_above:
        raise invalid_parameter_ranges("margin_target_above")


def _changed_fields(before: dict[str, object], after: dict[str, object]) -> list[str]:
    return [name for name in PARAMETER_FIELDS if before[name] != after[name]]


async def update_parameters(
    session: AsyncSession, ctx: SecurityContext, data: UpdateParametersRequest
) -> ParametersOut:
    _check_ranges(data)
    current = to_parameters(await repository.get_version_at(session, ctx.company_id))
    new_values = _values(data)
    changed = _changed_fields(_values(current), new_values)
    # Already confirmed and nothing changed: no new version (the first save is the confirmation)
    if current.effective_from is not None and not changed:
        return _view(current)

    version = ParameterVersion(
        company_id=ctx.company_id,
        created_by=ctx.user_id,
        created_by_name=ctx.name,
        effective_from=datetime.now(UTC),
        reason=data.reason,
        **new_values,
    )
    try:
        async with session.begin_nested():
            await repository.add_version(session, version)
    except IntegrityError as exc:
        # Two saves at the very same instant (D4): the second one is refused
        raise ConflictError() from exc
    await session.commit()
    logger.info(
        "parameters_updated",
        extra={"company_id": str(ctx.company_id), "user_id": str(ctx.user_id), "fields": changed},
    )
    return _view(to_parameters(version))


def _format(value: object) -> str:
    return str(value.quantize(CENT)) if isinstance(value, Decimal) else str(value)


def _changes(previous: dict[str, object], current: dict[str, object]) -> list[ParameterChangeOut]:
    return [
        ParameterChangeOut(field=name, previous=_format(previous[name]), new=_format(current[name]))
        for name in _changed_fields(previous, current)
    ]


async def list_history(
    session: AsyncSession, ctx: SecurityContext, query: PaginationParams
) -> tuple[list[ParameterHistoryItemOut], int]:
    versions, total = await repository.list_versions(
        session, ctx.company_id, offset=query.offset, limit=query.page_size
    )
    if not versions:
        return [], total
    # Each version is compared with the one before it; the oldest of the page needs one more read
    before_page = await repository.get_version_before(session, ctx.company_id, versions[-1])
    chain = [*versions, before_page]
    items = []
    for version, previous in zip(versions, chain[1:], strict=True):
        items.append(
            ParameterHistoryItemOut(
                id=version.id,
                changed_at=version.effective_from,
                changed_by_name=version.created_by_name,
                reason=version.reason,
                changes=_changes(_values(to_parameters(previous)), _values(to_parameters(version))),
            )
        )
    return items, total
