"""Models of the production module (Production 01 §6.4)."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.production.constants import (
    ACTOR_NAME_MAX_LENGTH,
    CATEGORY_NAME_MAX_LENGTH,
    CONSERVATION_MODE_NAME_MAX_LENGTH,
    JUSTIFICATION_MAX_LENGTH,
    RECIPE_CODE_MAX_LENGTH,
    RECIPE_NAME_MAX_LENGTH,
    TEMPERATURE_RANGE_MAX_LENGTH,
)

ORDER_UNIQUE_CODE_CONSTRAINT = "uq_production_orders_company_code"


class OrderStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CancelKind(StrEnum):
    UNUSED = "unused"  # "Insumos não usados" (decision 15)
    LOSS = "loss"  # "Houve perda" (decision 16)


class LossCategory(StrEnum):
    """The cause of a cancellation with a loss: the five of a declared loss (count decision 105,
    revision 6), and the four of before, kept for the history."""

    SPOILED = "spoiled"  # Estragou
    DROPPED = "dropped"  # Queda ou quebra
    CONTAMINATION = "contamination"  # Contaminação
    PREP_ERROR = "prep_error"  # Erro de preparo
    OTHER = "other"  # Outro
    BURN = "burn"  # Queima (before Production 20)
    WEIGHING_ERROR = "weighing_error"  # Erro de Pesagem (before Production 20)


def _values(enum: type[StrEnum]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


class ProductionOrder(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A production order of one sub-recipe (decision 2). Never edited after opening: only
    completion or cancellation fill the closing columns (Production 02)."""

    __tablename__ = "production_orders"
    __table_args__ = (
        UniqueConstraint("company_id", "code_year", "code_number", name=ORDER_UNIQUE_CODE_CONSTRAINT),
        CheckConstraint(f"status IN ({_values(OrderStatus)})", name="status_valid"),
        CheckConstraint("unit IN ('kg', 'l', 'un')", name="unit_valid"),
        CheckConstraint("planned_quantity > 0 AND planned_base > 0", name="planned_positive"),
        CheckConstraint("recipe_yield_quantity > 0 AND recipe_yield_base > 0", name="recipe_yield_positive"),
        CheckConstraint(f"cancel_kind IS NULL OR cancel_kind IN ({_values(CancelKind)})", name="cancel_kind_valid"),
        CheckConstraint(
            f"loss_category IS NULL OR loss_category IN ({_values(LossCategory)})", name="loss_category_valid"
        ),
        # Each status has its own columns (decisions 14 to 16)
        CheckConstraint(
            "(status = 'pending' AND closed_at IS NULL AND actual_base IS NULL AND cancel_kind IS NULL)"
            " OR (status = 'completed' AND closed_at IS NOT NULL AND actual_base > 0"
            " AND real_cost IS NOT NULL AND cancel_kind IS NULL)"
            " OR (status = 'cancelled' AND closed_at IS NOT NULL AND actual_base IS NULL"
            " AND cancel_kind IS NOT NULL AND justification IS NOT NULL)",
            name="status_columns_consistent",
        ),
        CheckConstraint(
            "(cancel_kind = 'loss' AND loss_category IS NOT NULL AND loss_cost IS NOT NULL)"
            " OR (cancel_kind IS DISTINCT FROM 'loss' AND loss_category IS NULL AND loss_cost IS NULL)",
            name="loss_columns_consistent",
        ),
        # Lot of the completion (Production 07 D3): only orders completed after the lots have one
        CheckConstraint("(portioning IS NULL) = (lot_id IS NULL)", name="lot_with_portioning"),
        CheckConstraint("portioning IS NULL OR status = 'completed'", name="lot_only_completed"),
        CheckConstraint("portioning IS NULL OR portioning IN ('whole', 'portions')", name="portioning_valid"),
        Index("ix_production_orders_company_status_created", "company_id", "status", "created_at"),
        Index("ix_production_orders_company_closed", "company_id", "closed_at"),
    )

    code_year: Mapped[int] = mapped_column(Integer, nullable=False)
    code_number: Mapped[int] = mapped_column(Integer, nullable=False)  # shown as OP-2026-084
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)  # decision 17
    # Copied from the recipe at opening: the order never changes (decision 12, D2)
    recipe_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("recipes.id", ondelete="RESTRICT"), nullable=False)
    recipe_code: Mapped[str] = mapped_column(String(RECIPE_CODE_MAX_LENGTH), nullable=False)
    recipe_name: Mapped[str] = mapped_column(String(RECIPE_NAME_MAX_LENGTH), nullable=False)
    recipe_normalized_name: Mapped[str] = mapped_column(String(RECIPE_NAME_MAX_LENGTH), nullable=False)  # search
    category_name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    output_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False
    )
    unit: Mapped[str] = mapped_column(String(2), nullable=False)  # unit of control of the recipe
    recipe_yield_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    recipe_yield_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    planned_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed
    planned_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'pending'"))
    # Completion (Production 02)
    actual_quantity: Mapped[Decimal | None] = mapped_column(Numeric(14, 3))
    actual_base: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    yield_variance_percent: Mapped[Decimal | None] = mapped_column(Numeric(9, 2))
    real_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    real_unit_cost_base: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    theoretical_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    theoretical_unit_cost_base: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))
    theoretical_missing_cost: Mapped[bool | None] = mapped_column(Boolean)
    # Some item of the recipe never had a cost: it counted as zero (count decision 84)
    real_missing_cost: Mapped[bool | None] = mapped_column(Boolean)
    # Cancellation (Production 02)
    cancel_kind: Mapped[str | None] = mapped_column(String(10))
    loss_category: Mapped[str | None] = mapped_column(String(20))
    justification: Mapped[str | None] = mapped_column(String(JUSTIFICATION_MAX_LENGTH))
    loss_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    # Both closings
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    closed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    # The operational device that opened and closed the order (decision 48); empty from the app.
    # No foreign key: production never depends on the operational module (Production 17)
    opened_device_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    closed_device_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    # Completion with a lot (Production 07): mode chosen, portioning and the lot created
    conservation_mode_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("conservation_modes.id", ondelete="RESTRICT")
    )
    portioning: Mapped[str | None] = mapped_column(String(10))
    portion_quantity_base: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    portion_count: Mapped[int | None] = mapped_column(Integer)
    lot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lots.id"))
    # The check "labels read" of a completion whose recipe has a semi-prepared item; a statement,
    # nothing was read (count decision 157). Null: no semi-prepared item, or not completed
    labels_read_confirmed: Mapped[bool | None] = mapped_column(Boolean)
    # Cancelled with a loss: the raw items the ledger did not have (ids, shown by name; decision 158)
    loss_short_item_ids: Mapped[list[str] | None] = mapped_column(JSONB)


class ProductionOrderItem(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Requirement of one item, copied at opening (decision 12); its estimated value at closing."""

    __tablename__ = "production_order_items"
    __table_args__ = (
        UniqueConstraint("order_id", "item_id", name="uq_production_order_items_order_item"),
        CheckConstraint("required_base > 0", name="required_positive"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # recipe line order
    required_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # decision 38
    posted_total_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))  # Production 02
    posted_unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # per base unit


class ProductionOrderCounter(Base):
    """Last code number of a company in a year (decision 13). Upserted inside the opening."""

    __tablename__ = "production_order_counters"

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("companies.id", ondelete="RESTRICT"), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    last_number: Mapped[int] = mapped_column(Integer, nullable=False)


class ProductionOrderShelfLife(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Shelf lives copied from the recipe at opening (decision 55), or at the completion of an
    order opened before the lots (decision 57, `copied_at_completion`)."""

    __tablename__ = "production_order_shelf_lives"
    __table_args__ = (
        UniqueConstraint("order_id", "position", name="uq_order_shelf_lives_position"),
        CheckConstraint("shelf_life_hours >= 1", name="hours_positive"),
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("production_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # the first is the default
    conservation_mode_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conservation_modes.id", ondelete="RESTRICT"), nullable=False
    )
    conservation_mode_name: Mapped[str] = mapped_column(String(CONSERVATION_MODE_NAME_MAX_LENGTH), nullable=False)
    temperature_range: Mapped[str] = mapped_column(String(TEMPERATURE_RANGE_MAX_LENGTH), nullable=False)
    shelf_life_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    copied_at_completion: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
