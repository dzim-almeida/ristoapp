"""Executions (one count each), the items of a closing and the frozen groups of an execution."""

from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.stock_count.constants import (
    ACTOR_NAME_MAX_LENGTH,
    COUNT_NAME_MAX_LENGTH,
    DEFAULT_TIMEZONE,
    NAME_MAX_LENGTH,
    REASON_MAX_LENGTH,
    TEXT_MAX_LENGTH,
    TIMEZONE_MAX_LENGTH,
    format_code,
)
from src.modules.stock_count.database.model.enums import (
    Completeness,
    EXECUTION_CORRECTION_INDEX,
    EXECUTION_OPEN_CLOSING_INDEX,
    EXECUTION_OPEN_LATE_INDEX,
    EXECUTION_OPEN_PER_ROUTINE_INDEX,
    EXECUTION_ROUTINE_DATE_INDEX,
    ExecutionKind,
    ExecutionScope,
    ExecutionStatus,
    Modality,
    _values,
)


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
        CheckConstraint("name IS NULL OR btrim(name) <> ''", name="name_not_blank"),
        CheckConstraint("last_sales_day IS NULL OR kind = 'closing'", name="sales_day_only_closing"),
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
    # Required by the API on every new count (decision 188); null on older counts and routine occurrences
    name: Mapped[str | None] = mapped_column(String(COUNT_NAME_MAX_LENGTH))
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
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # the last finalization
    # The cut: the first finalization, never moved by a recount (decisions 119 and 204). Read through cut()
    cut_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The last day of sales already out of the stock when it was counted, confirmed by the admin (sales decision
    # 205). Null: not confirmed, no CMV % (209). Never deduced here: the suggestion is computed on read
    last_sales_day: Mapped[date | None] = mapped_column(Date)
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
    def display_name(self) -> str:
        """The name, else the code (ADR-004 §2.5): the one rule every response uses."""
        return self.name or self.code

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
    """A group frozen in an execution, with its name at the time: the card of the count (decision 189), with
    its responsible and its submission. The group itself is immutable once created. It comes from a
    count group (`group_id`) or, in a complete count, from an item group of the inventory
    (`inventory_group_id`, Stock-Count 38): exactly one of the two."""

    __tablename__ = "stock_count_execution_groups"
    __table_args__ = (
        UniqueConstraint("execution_id", "group_id", name="uq_stock_count_execution_groups_group"),
        UniqueConstraint(
            "execution_id", "inventory_group_id", name="uq_stock_count_execution_groups_inventory_group"
        ),
        CheckConstraint("(group_id IS NULL) <> (inventory_group_id IS NULL)", name="one_source"),
        UniqueConstraint("execution_id", "position", name="uq_stock_count_execution_groups_position"),
        CheckConstraint("position >= 0", name="position_not_negative"),
        CheckConstraint("(responsible_id IS NULL) = (responsible_name IS NULL)", name="responsible_pair"),
        CheckConstraint(
            "(submitted_at IS NULL) = (submitted_by IS NULL) AND (submitted_at IS NULL) = (submitted_by_name IS NULL)",
            name="submitted_triple",
        ),
        CheckConstraint("submitted_at IS NULL OR responsible_id IS NOT NULL", name="submitted_has_responsible"),
    )

    execution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="CASCADE"), nullable=False
    )
    group_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stock_count_groups.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    # No foreign key: the frozen group is a snapshot and outlives the item group (deleted when it has no items)
    inventory_group_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    group_name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    # The card's responsible (decision 189): only they measure it from Stock-Count 50 on.
    # Null on cards frozen before Stock-Count 49 that were closed by then (decision 201)
    responsible_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    responsible_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    # The card submission (decision 194), written from Stock-Count 50 on
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    submitted_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
