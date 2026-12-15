"""Counted items, their groups, rounds, measurements and labels read."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.stock_count.constants import (
    ACTOR_NAME_MAX_LENGTH,
    CATEGORY_NAME_MAX_LENGTH,
    ITEM_NAME_MAX_LENGTH,
    ITEM_SKU_MAX_LENGTH,
    LABEL_TEXT_MAX_LENGTH,
    LOT_CODE_MAX_LENGTH,
    PACKAGE_NAME_MAX_LENGTH,
    REASON_MAX_LENGTH,
)
from src.modules.stock_count.database.model.enums import (
    CauseCode,
    ItemStatus,
    LabelOutcome,
    ROUND_LIVE_PER_ITEM_INDEX,
    RoundKind,
    RoundStatus,
    SurplusStatus,
    _values,
)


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
