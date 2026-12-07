"""Models of the stock count module (Stock-Count 01 §5 and §6.1).

The module only observes the stock: none of these tables is read by another module, and nothing
here writes the ledger (decision 1). Names, SKU, category and actors are copies, so the history
never changes when the register does (D5, D8).
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, time
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.stock_count.constants import (
    ACTOR_NAME_MAX_LENGTH,
    CATEGORY_NAME_MAX_LENGTH,
    DEFAULT_TIMEZONE,
    ITEM_NAME_MAX_LENGTH,
    ITEM_SKU_MAX_LENGTH,
    LABEL_TEXT_MAX_LENGTH,
    LOT_CODE_MAX_LENGTH,
    NAME_MAX_LENGTH,
    PACKAGE_NAME_MAX_LENGTH,
    REASON_MAX_LENGTH,
    TEXT_MAX_LENGTH,
    TIMEZONE_MAX_LENGTH,
    format_code,
)

GROUP_UNIQUE_NAME_CONSTRAINT = "uq_stock_count_groups_company_name"
ROUTINE_UNIQUE_NAME_CONSTRAINT = "uq_stock_count_routines_company_name"
EXECUTION_ROUTINE_DATE_INDEX = "uq_stock_count_executions_routine_date"
EXECUTION_OPEN_PER_ROUTINE_INDEX = "uq_stock_count_executions_open_per_routine"
EXECUTION_CORRECTION_INDEX = "uq_stock_count_executions_correction"
EXECUTION_OPEN_CLOSING_INDEX = "uq_stock_count_executions_open_closing"
EXECUTION_OPEN_LATE_INDEX = "uq_stock_count_executions_open_late"
ROUND_LIVE_PER_ITEM_INDEX = "uq_stock_count_rounds_live_per_item"


class Modality(StrEnum):
    BLIND = "blind"  # the default (decision 17)
    OPEN = "open"


class Frequency(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    BIWEEKLY = "biweekly"
    MONTHLY = "monthly"


class RoutineStatus(StrEnum):
    ACTIVE = "active"
    PAUSED = "paused"


class ExecutionStatus(StrEnum):
    DRAFT = "draft"
    IN_PROGRESS = "in_progress"
    AWAITING_VALIDATION = "awaiting_validation"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


OPEN_STATUSES = (ExecutionStatus.IN_PROGRESS, ExecutionStatus.AWAITING_VALIDATION)


class ExecutionKind(StrEnum):
    CLOSING = "closing"  # every item, closes a cycle (count decisions 142 and 144)
    REGULAR = "regular"  # partial or corrective: updates the stock, never closes a cycle (143)
    LATE = "late"  # an item missed by a closing, dated at its cut (145)


class ExecutionScope(StrEnum):
    ROUTINE = "routine"
    ALL = "all"
    CATEGORIES = "categories"
    GROUPS = "groups"
    ITEMS = "items"


class ItemStatus(StrEnum):
    PENDING = "pending"
    COUNTED = "counted"
    EXCLUDED = "excluded"


class RoundKind(StrEnum):
    INITIAL = "initial"
    RECOUNT = "recount"


class RoundStatus(StrEnum):
    OPEN = "open"
    SUBMITTED = "submitted"
    SUPERSEDED = "superseded"


class EventType(StrEnum):
    STARTED = "started"
    SUBMITTED = "submitted"
    ASSIGNED = "assigned"
    ITEM_EXCLUDED = "item_excluded"
    CANCELLED = "cancelled"
    RECOUNT_REQUESTED = "recount_requested"
    VALIDATED = "validated"
    DAY_CANCELLED = "day_cancelled"
    REVERSED = "reversed"  # Stock-Count 17
    SURPLUS_ACCEPTED = "surplus_accepted"  # Stock-Count 28
    LABEL_RETURNED = "label_returned"  # Stock-Count 28
    POT_ACCEPTED = "pot_accepted"  # Stock-Count 31: a pot weighed above its balance, accepted (decision 153)


class CauseCode(StrEnum):
    """Closed list of divergence causes (decision 34); the label is the screen's."""

    BREAKAGE = "breakage"
    WASTE = "waste"
    UNLOGGED_CONSUMPTION = "unlogged_consumption"
    UNLOGGED_ENTRY = "unlogged_entry"
    COUNT_ERROR = "count_error"
    UNIDENTIFIED = "unidentified"


class CauseInput(StrEnum):
    """The causes the admin can still pick: "Entrada não lançada" and "Erro de contagem" became
    pendencies (write-off decision 53). The other codes stay in the history."""

    BREAKAGE = CauseCode.BREAKAGE.value
    WASTE = CauseCode.WASTE.value
    UNLOGGED_CONSUMPTION = CauseCode.UNLOGGED_CONSUMPTION.value
    UNIDENTIFIED = CauseCode.UNIDENTIFIED.value


class Completeness(StrEnum):
    COMPLETE = "complete"  # every countable item, none excluded (count decision 115)
    PARTIAL = "partial"


class SurplusStatus(StrEnum):
    WITHIN_TOLERANCE = "within_tolerance"  # write-off decision 50
    ACCEPTED = "accepted"  # above it, accepted with a reason (decision 49)


class LabelOutcome(StrEnum):
    """What the validation did with a label of the count (Stock-Count 16 §6.3)."""

    MISSING = "missing"  # in stock at the marker, not read: "saída sem leitura" (decision 111)
    FOUND_RETURNED = "found_returned"  # used, found and put back (decision 112)
    FOUND_JUSTIFIED = "found_justified"  # used, found and explained: nothing written
    POT = "pot"  # a pot of a whole lot: weighed, or expected and not read (decision 120)


class CounterKind(StrEnum):
    EXECUTION = "execution"


def _values(enum: type[StrEnum]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


class StockCountGroup(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """An ordered, reusable list of items (decisions 15 and 16). Never deleted: inactivated."""

    __tablename__ = "stock_count_groups"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=GROUP_UNIQUE_NAME_CONSTRAINT),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), nullable=False)
    description: Mapped[str | None] = mapped_column(String(TEXT_MAX_LENGTH))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    last_changed_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)


class StockCountGroupItem(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """The items of a group, in order. The order is (position, id): reordering swaps positions,
    so they are not unique (D4)."""

    __tablename__ = "stock_count_group_items"
    __table_args__ = (
        UniqueConstraint("group_id", "item_id", name="uq_stock_count_group_items_group_item"),
        CheckConstraint("position >= 0", name="position_not_negative"),
        Index("ix_stock_count_group_items_group_position", "group_id", "position"),
    )

    group_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_count_groups.id", ondelete="CASCADE"), nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)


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


_EXECUTION_STATUS_COLUMNS = (
    "(status = 'draft' AND started_at IS NULL AND submitted_at IS NULL AND validated_at IS NULL"
    " AND cancelled_at IS NULL)"
    " OR (status = 'in_progress' AND started_at IS NOT NULL AND validated_at IS NULL AND cancelled_at IS NULL)"
    " OR (status = 'awaiting_validation' AND started_at IS NOT NULL AND submitted_at IS NOT NULL"
    " AND validated_at IS NULL AND cancelled_at IS NULL)"
    " OR (status = 'completed' AND started_at IS NOT NULL AND submitted_at IS NOT NULL AND validated_at IS NOT NULL"
    " AND validated_by IS NOT NULL AND validated_by_name IS NOT NULL AND cancelled_at IS NULL)"
    " OR (status = 'cancelled' AND cancelled_at IS NOT NULL AND cancelled_by IS NOT NULL"
    " AND cancelled_by_name IS NOT NULL AND cancel_reason IS NOT NULL AND validated_at IS NULL)"
)


# A reversal is the whole of the four columns, and only a completed count has one (Stock-Count 17)
_REVERSAL_COLUMNS = (
    "(reversed_at IS NULL AND reversed_by IS NULL AND reversed_by_name IS NULL AND reversal_reason IS NULL)"
    " OR (reversed_at IS NOT NULL AND reversed_by IS NOT NULL AND reversed_by_name IS NOT NULL"
    " AND reversal_reason IS NOT NULL AND status = 'completed')"
)


class StockCountExecution(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """One count: ad hoc, or the occurrence of a routine (decisions 2 and 10 to 12). A routine's
    occurrence is written only when started or cancelled; `in_progress` accepts a filled
    `submitted_at` because a recount brings a submitted execution back."""

    __tablename__ = "stock_count_executions"
    __table_args__ = (
        UniqueConstraint("company_id", "code_number", name="uq_stock_count_executions_company_code"),
        CheckConstraint(f"status IN ({_values(ExecutionStatus)})", name="status_valid"),
        CheckConstraint(f"scope IN ({_values(ExecutionScope)})", name="scope_valid"),
        CheckConstraint(f"modality IN ({_values(Modality)})", name="modality_valid"),
        CheckConstraint(f"kind IN ({_values(ExecutionKind)})", name="kind_valid"),
        CheckConstraint(
            "(kind = 'late') = (closing_execution_id IS NOT NULL) AND closing_execution_id IS DISTINCT FROM id",
            name="late_consistent",
        ),
        CheckConstraint(
            "(routine_id IS NULL) = (scheduled_for IS NULL) AND (routine_id IS NULL) = (routine_name IS NULL)"
            " AND (scope = 'routine') = (routine_id IS NOT NULL)",
            name="routine_consistent",
        ),
        CheckConstraint("status <> 'draft' OR routine_id IS NULL", name="draft_is_ad_hoc"),
        CheckConstraint(
            "corrects_execution_id IS NULL OR corrects_execution_id <> id", name="correction_not_self"
        ),
        CheckConstraint(_EXECUTION_STATUS_COLUMNS, name="status_columns_consistent"),
        CheckConstraint(f"completeness IS NULL OR completeness IN ({_values(Completeness)})", name="completeness_valid"),
        CheckConstraint("(completeness IS NULL) = (missing_items IS NULL) AND missing_items >= 0", name="missing_items_consistent"),
        CheckConstraint(_REVERSAL_COLUMNS, name="reversal_consistent"),
        # The day a count closes is declared on its first submission (dashboard decision 63)
        CheckConstraint("closing_day IS NULL OR cut_at IS NOT NULL", name="closing_day_after_cut"),
        # Decision 10: one execution per routine and expected date, so a resend never duplicates
        Index(
            EXECUTION_ROUTINE_DATE_INDEX,
            "routine_id",
            "scheduled_for",
            unique=True,
            postgresql_where=text("routine_id IS NOT NULL"),
        ),
        # Decision 11: a new occurrence starts only after the previous one is closed
        Index(
            EXECUTION_OPEN_PER_ROUTINE_INDEX,
            "routine_id",
            unique=True,
            postgresql_where=text("status IN ('in_progress', 'awaiting_validation')"),
        ),
        # Decision 31: one active correction per count
        Index(
            EXECUTION_CORRECTION_INDEX,
            "corrects_execution_id",
            unique=True,
            postgresql_where=text("corrects_execution_id IS NOT NULL AND status <> 'cancelled'"),
        ),
        # Stock-Count 29 D4: one closing open per company, one late count open per closing
        Index(
            EXECUTION_OPEN_CLOSING_INDEX,
            "company_id",
            unique=True,
            postgresql_where=text("kind = 'closing' AND status IN ('in_progress', 'awaiting_validation')"),
        ),
        Index(
            EXECUTION_OPEN_LATE_INDEX,
            "closing_execution_id",
            unique=True,
            postgresql_where=text(
                "closing_execution_id IS NOT NULL AND status IN ('draft', 'in_progress', 'awaiting_validation')"
            ),
        ),
        Index("ix_stock_count_executions_company_status", "company_id", "status"),
        Index("ix_stock_count_executions_company_scheduled", "company_id", "scheduled_for"),
        Index(
            "ix_stock_count_executions_company_validated",
            "company_id",
            "validated_at",
            postgresql_where=text("validated_at IS NOT NULL"),
        ),
    )

    code_number: Mapped[int] = mapped_column(Integer, nullable=False)  # shown as CT-0042
    scope: Mapped[str] = mapped_column(String(12), nullable=False)
    routine_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_count_routines.id", ondelete="RESTRICT"))
    routine_name: Mapped[str | None] = mapped_column(String(NAME_MAX_LENGTH))  # copy (D5)
    scheduled_for: Mapped[date | None] = mapped_column(Date)  # local date of the routine (decision 9)
    timezone: Mapped[str] = mapped_column(
        String(TIMEZONE_MAX_LENGTH), nullable=False, server_default=text(f"'{DEFAULT_TIMEZONE}'")
    )
    modality: Mapped[str] = mapped_column(String(10), nullable=False)
    instructions: Mapped[str | None] = mapped_column(String(TEXT_MAX_LENGTH))  # frozen
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    # Set when the count starts (Stock-Count 29 D1); `late` only through the late-count route
    kind: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default=text(f"'{ExecutionKind.REGULAR.value}'")
    )
    closing_execution_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="RESTRICT")
    )  # the closing a late count completes
    default_responsible_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    responsible_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    responsible_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    corrects_execution_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="RESTRICT")
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # the last submission
    # The cut: the first submission, never moved by a recount (count decision 119). Read through cut()
    cut_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The last day the count stands for: the operational day of the cut or the one before, declared
    # on the first submission and changeable on validation (Stock-Count 31). Read through closing_day_of
    closing_day: Mapped[date | None] = mapped_column(Date)
    completeness: Mapped[str | None] = mapped_column(String(10))  # written by the validation
    missing_items: Mapped[int | None] = mapped_column(Integer)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    validated_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    validated_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    cancelled_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    cancel_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    # The count stays completed and immutable; its ledger lines were reversed (write-off decision 56)
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reversed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reversed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    reversal_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))

    @property
    def code(self) -> str:
        return format_code(self.code_number)

    @property
    def cut(self) -> datetime | None:
        """The cut; a count submitted before the column existed was filled by its migration."""
        return self.cut_at or self.submitted_at


class StockCountClosingItem(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """An item a closing required and who measured it (Stock-Count 29 §6.1; ADR-003 §8 (4)). No
    measuring execution = the item is still missing from the cycle."""

    __tablename__ = "stock_count_closing_items"
    __table_args__ = (
        UniqueConstraint("closing_execution_id", "item_id", name="uq_stock_count_closing_items_closing_item"),
        Index("ix_stock_count_closing_items_company_item", "company_id", "item_id"),
    )

    closing_execution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="RESTRICT"), nullable=False
    )
    count_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_items.id", ondelete="RESTRICT"), nullable=False
    )
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    measured_by_execution_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="RESTRICT")
    )


class StockCountExecutionGroup(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """A group frozen in an execution, with its name at the time. Immutable once created."""

    __tablename__ = "stock_count_execution_groups"
    __table_args__ = (
        UniqueConstraint("execution_id", "group_id", name="uq_stock_count_execution_groups_group"),
        UniqueConstraint("execution_id", "position", name="uq_stock_count_execution_groups_position"),
        CheckConstraint("position >= 0", name="position_not_negative"),
    )

    execution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="CASCADE"), nullable=False
    )
    group_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_groups.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    group_name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class StockCountItem(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, Base):
    """The single result of an item in an execution (decisions 16, 23, 24 and 26), with the
    copies taken when the composition froze."""

    __tablename__ = "stock_count_items"
    __table_args__ = (
        UniqueConstraint("execution_id", "item_id", name="uq_stock_count_items_execution_item"),
        UniqueConstraint("execution_id", "position", name="uq_stock_count_items_execution_position"),
        CheckConstraint(f"status IN ({_values(ItemStatus)})", name="status_valid"),
        CheckConstraint("version >= 1", name="version_positive"),
        CheckConstraint("kind IN ('raw', 'semi_prepared')", name="kind_valid"),
        CheckConstraint("position >= 0", name="position_not_negative"),
        CheckConstraint(
            "(status = 'excluded') = (excluded_at IS NOT NULL AND excluded_by IS NOT NULL"
            " AND excluded_by_name IS NOT NULL AND excluded_reason IS NOT NULL)",
            name="exclusion_consistent",
        ),
        CheckConstraint(f"cause IS NULL OR cause IN ({_values(CauseCode)})", name="cause_valid"),
        CheckConstraint(
            f"surplus_status IS NULL OR surplus_status IN ({_values(SurplusStatus)})", name="surplus_status_valid"
        ),
        CheckConstraint(
            "(surplus_status = 'accepted') = (surplus_reason IS NOT NULL)", name="surplus_reason_consistent"
        ),
        CheckConstraint("(written_quantity IS NULL) = (written_value IS NULL)", name="written_consistent"),
        CheckConstraint("tolerance >= 0", name="tolerance_not_negative"),
    )

    execution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    item_name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)
    item_sku: Mapped[str | None] = mapped_column(String(ITEM_SKU_MAX_LENGTH))
    category_name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    unit: Mapped[str] = mapped_column(String(2), nullable=False)  # display unit
    base_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'pending'"))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    cause: Mapped[str | None] = mapped_column(String(30))
    # Written by the validation (Stock-Count 16): base unit; R$ signed as the quantity
    tolerance: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    surplus_status: Mapped[str | None] = mapped_column(String(20))
    surplus_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    written_quantity: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    written_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    excluded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    excluded_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    excluded_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    excluded_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))


class StockCountExecutionGroupItem(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Which items each frozen group brings (an item in two groups is one count item)."""

    __tablename__ = "stock_count_execution_group_items"
    __table_args__ = (
        UniqueConstraint(
            "execution_group_id", "count_item_id", name="uq_stock_count_execution_group_items_group_item"
        ),
        UniqueConstraint("execution_group_id", "position", name="uq_stock_count_execution_group_items_position"),
        CheckConstraint("position >= 0", name="position_not_negative"),
    )

    execution_group_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_execution_groups.id", ondelete="CASCADE"), nullable=False
    )
    count_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)


class StockCountRound(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """One attempt at counting an item (decisions 6 and 30), with the stock reference and the
    ledger marker taken when it opened. A single live round (open or submitted) per item (D7)."""

    __tablename__ = "stock_count_rounds"
    __table_args__ = (
        UniqueConstraint("count_item_id", "number", name="uq_stock_count_rounds_item_number"),
        CheckConstraint("number >= 1", name="number_positive"),
        CheckConstraint(f"kind IN ({_values(RoundKind)})", name="kind_valid"),
        CheckConstraint(f"status IN ({_values(RoundStatus)})", name="status_valid"),
        CheckConstraint("reference_balance >= 0 AND ledger_marker_start >= 0", name="reference_not_negative"),
        CheckConstraint(
            "(marked_at IS NULL) = (marker_balance IS NULL) AND (marked_at IS NULL) = (marker_entry IS NULL)"
            " AND (marked_at IS NOT NULL OR (marker_average_cost IS NULL AND marker_unlotted IS NULL))",
            name="marker_consistent",
        ),
        CheckConstraint(
            "(kind = 'recount') = (request_reason IS NOT NULL AND requested_by IS NOT NULL"
            " AND requested_by_name IS NOT NULL)",
            name="recount_has_request",
        ),
        CheckConstraint("(status = 'open') = (submitted_at IS NULL)", name="submitted_consistent"),
        Index(
            ROUND_LIVE_PER_ITEM_INDEX,
            "count_item_id",
            unique=True,
            postgresql_where=text("status IN ('open', 'submitted')"),
        ),
    )

    count_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_items.id", ondelete="CASCADE"), nullable=False
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, server_default=text("'open'"))
    # Reference of the stock when the round opened (base unit; cost per base unit)
    reference_balance: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    reference_average_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    ledger_marker_start: Mapped[int] = mapped_column(BigInteger, nullable=False)
    ledger_marker_end: Mapped[int | None] = mapped_column(BigInteger)
    moved_during_count: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    reference_taken_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    # The marker of the item: the stock at its first save (decision 108, Stock-Count 15 §6.1). What
    # the result compares; the reference above is only history for the rounds that have one.
    marker_balance: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    marker_average_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    marker_unlotted: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))  # semi-prepared only
    marker_entry: Mapped[int | None] = mapped_column(BigInteger)
    marked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    requested_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    requested_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    request_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class StockCountMeasurement(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """A physical part measured in a round (decisions 5 and 28): a unit or a package, with the
    factor applied at the time and the quantity in the base unit. Zero is a valid measurement."""

    __tablename__ = "stock_count_measurements"
    __table_args__ = (
        UniqueConstraint("round_id", "position", name="uq_stock_count_measurements_round_position"),
        CheckConstraint("position >= 0", name="position_not_negative"),
        CheckConstraint("input_quantity >= 0 AND base_quantity >= 0", name="quantity_not_negative"),
        CheckConstraint("applied_factor > 0", name="factor_positive"),
        CheckConstraint("(input_unit IS NULL) <> (package_id IS NULL)", name="unit_or_package"),
        CheckConstraint(
            "input_unit IS NULL OR input_unit IN ('kg', 'g', 'l', 'ml', 'un')", name="input_unit_valid"
        ),
        CheckConstraint("(package_id IS NULL) = (package_name IS NULL)", name="package_name_match"),
    )

    round_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_rounds.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    input_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    input_unit: Mapped[str | None] = mapped_column(String(2))
    # NO ACTION: a package used in a count is never deleted (D6)
    package_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("inventory_item_packages.id"), index=True)
    package_name: Mapped[str | None] = mapped_column(String(PACKAGE_NAME_MAX_LENGTH))
    applied_factor: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    base_quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class StockCountLabel(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """A label of a semi-prepared item in a round (decisions 110 and 111): in stock at the marker
    (`expected`), read in the count, or both. A label has no quantity of its own (F25): a pot of a
    whole lot is weighed and compared with the balance of its lot when weighed (decision 120)."""

    __tablename__ = "stock_count_labels"
    __table_args__ = (
        UniqueConstraint("round_id", "portion_id", name="uq_stock_count_labels_round_portion"),
        CheckConstraint("portioning IN ('whole', 'portions')", name="portioning_valid"),
        CheckConstraint("quantity >= 0", name="quantity_not_negative"),
        CheckConstraint("expected OR read_at IS NOT NULL", name="expected_or_read"),
        CheckConstraint(
            "(read_at IS NULL) = (read_by IS NULL) AND (read_at IS NULL) = (read_by_name IS NULL)", name="reading_consistent"
        ),
        CheckConstraint(
            "(weight IS NULL) = (pot_reference IS NULL)"
            " AND (weight IS NOT NULL) = (portioning = 'whole' AND read_at IS NOT NULL)",
            name="weight_consistent",
        ),
        CheckConstraint("weight >= 0", name="weight_not_negative"),
        CheckConstraint("NOT was_used OR read_at IS NOT NULL", name="was_used_read"),
        CheckConstraint(f"outcome IS NULL OR outcome IN ({_values(LabelOutcome)})", name="outcome_valid"),
        CheckConstraint(
            "(outcome IS NULL) = (outcome_quantity IS NULL)"
            " AND (outcome <> 'found_justified' OR outcome_reason IS NOT NULL)"
            " AND (outcome_reason IS NULL OR outcome IN ('found_justified', 'pot'))",
            name="outcome_consistent",
        ),
    )

    round_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_count_rounds.id", ondelete="CASCADE"), nullable=False)
    portion_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_lot_portions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_lots.id", ondelete="CASCADE"), nullable=False, index=True)
    lot_code: Mapped[str] = mapped_column(String(LOT_CODE_MAX_LENGTH), nullable=False)
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(LABEL_TEXT_MAX_LENGTH), nullable=False)
    label_code: Mapped[str] = mapped_column(String(LABEL_TEXT_MAX_LENGTH), nullable=False)
    portioning: Mapped[str] = mapped_column(String(10), nullable=False)
    # Base unit: what the label is worth, or the balance of the lot of a pot, when first seen
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    expected: Mapped[bool] = mapped_column(Boolean, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    read_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    read_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    was_used: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    weight: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    pot_reference: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    # What the validation did with it (Stock-Count 16 §6.3): base unit, signed; zero when nothing left
    outcome: Mapped[str | None] = mapped_column(String(20))
    outcome_quantity: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    outcome_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    # A pot accepted above its balance that gets a new label, waiting for the print (decision 153)
    label_reissued: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    returned_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))  # decision 128


class StockCountEvent(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Insert-only trail of an execution (decision 33). Only services/events.record_event writes
    here; there is no database trigger (D3)."""

    __tablename__ = "stock_count_events"
    __table_args__ = (
        CheckConstraint(f"event_type IN ({_values(EventType)})", name="event_type_valid"),
        Index("ix_stock_count_events_execution_created", "execution_id", "created_at"),
    )

    execution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="CASCADE"), nullable=False
    )
    count_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stock_count_items.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    details: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class StockCountCounter(Base):
    """Last code number of a company (decision 18): only the execution has one (D1)."""

    __tablename__ = "stock_count_counters"
    __table_args__ = (CheckConstraint(f"kind IN ({_values(CounterKind)})", name="kind_valid"),)

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("companies.id", ondelete="RESTRICT"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), primary_key=True)
    last_number: Mapped[int] = mapped_column(Integer, nullable=False)
