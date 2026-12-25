"""Routines and the groups they count."""

from __future__ import annotations

import uuid
from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.stock_count.constants import (
    ACTOR_NAME_MAX_LENGTH,
    DEFAULT_TIMEZONE,
    NAME_MAX_LENGTH,
    TEXT_MAX_LENGTH,
    TIMEZONE_MAX_LENGTH,
)
from src.modules.stock_count.database.model.enums import (
    Frequency,
    Modality,
    ROUTINE_UNIQUE_NAME_CONSTRAINT,
    RoutineStatus,
    _values,
)


class StockCountRoutine(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """The calendar rule of a recurring count (decisions 9 and 19). It has groups, or `all_items`
    (decision 136), whose composition is computed at each start. Occurrences are computed on
    read (decision 10); weekdays are ISO (1 = Monday, D9)."""

    __tablename__ = "stock_count_routines"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=ROUTINE_UNIQUE_NAME_CONSTRAINT),
        CheckConstraint("name <> ''", name="name_not_blank"),
        CheckConstraint(f"modality IN ({_values(Modality)})", name="modality_valid"),
        CheckConstraint(f"frequency IN ({_values(Frequency)})", name="frequency_valid"),
        CheckConstraint(f"status IN ({_values(RoutineStatus)})", name="status_valid"),
        CheckConstraint(
            "(frequency = 'weekly') = (weekdays IS NOT NULL) AND (weekdays IS NULL OR"
            " (cardinality(weekdays) BETWEEN 1 AND 7 AND weekdays <@ ARRAY[1,2,3,4,5,6,7]::smallint[]))",
            name="weekdays_match",
        ),
        CheckConstraint(
            "(frequency = 'monthly') = (month_day IS NOT NULL) AND (month_day IS NULL OR month_day BETWEEN 1 AND 31)",
            name="month_day_match",
        ),
    )

    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), nullable=False)
    instructions: Mapped[str | None] = mapped_column(String(TEXT_MAX_LENGTH))
    default_responsible_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    default_responsible_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    modality: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'blind'"))
    frequency: Mapped[str] = mapped_column(String(10), nullable=False)
    weekdays: Mapped[list[int] | None] = mapped_column(ARRAY(SmallInteger))
    month_day: Mapped[int | None] = mapped_column(SmallInteger)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    scheduled_time: Mapped[time] = mapped_column(Time, nullable=False)
    timezone: Mapped[str] = mapped_column(
        String(TIMEZONE_MAX_LENGTH), nullable=False, server_default=text(f"'{DEFAULT_TIMEZONE}'")
    )
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'active'"))
    all_items: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    last_changed_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    # Archived and forgotten (remodeling decision 184; ADR-004 §2.1): the status stays active or paused.
    # Read from Stock-Count 53 on; reverting is `archived_at = NULL`, with no planned restore
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class StockCountRoutineGroup(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """The groups of a routine, in order."""

    __tablename__ = "stock_count_routine_groups"
    __table_args__ = (
        UniqueConstraint("routine_id", "group_id", name="uq_stock_count_routine_groups_routine_group"),
        CheckConstraint("position >= 0", name="position_not_negative"),
    )

    routine_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_routines.id", ondelete="CASCADE"), nullable=False
    )
    group_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_groups.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
