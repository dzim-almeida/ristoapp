"""Models of the inventory module (Inventory 01 §6.4, Inventory 02 §6.5)."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.inventory.constants import (
    ACTOR_NAME_MAX_LENGTH,
    CATEGORY_NAME_MAX_LENGTH,
    ITEM_NAME_MAX_LENGTH,
    MOVEMENT_NOTES_MAX_LENGTH,
    MOVEMENT_REASON_MAX_LENGTH,
    PACKAGE_NAME_MAX_LENGTH,
    SKU_MAX_LENGTH,
)

CATEGORY_UNIQUE_NAME_CONSTRAINT = "uq_inventory_categories_company_normalized_name"
ITEM_UNIQUE_NAME_CONSTRAINT = "uq_inventory_items_company_normalized_name"
ITEM_UNIQUE_SKU_CONSTRAINT = "uq_inventory_items_company_normalized_sku"
ITEM_CATEGORY_FK_CONSTRAINT = "fk_inventory_items_category_id_inventory_categories"
PACKAGE_UNIQUE_NAME_CONSTRAINT = "uq_inventory_item_packages_item_normalized_name"


class AuditEntityType(StrEnum):
    CATEGORY = "category"
    ITEM = "item"
    PACKAGE = "package"


class AuditAction(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    DEACTIVATE = "deactivate"
    REACTIVATE = "reactivate"
    DELETE = "delete"


def _values(enum: type[StrEnum]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


class InventoryCategory(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "inventory_categories"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=CATEGORY_UNIQUE_NAME_CONSTRAINT),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class InventoryAuditLog(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Append-only: a trigger refuses UPDATE, DELETE and TRUNCATE (decision 3)."""

    __tablename__ = "inventory_audit_logs"
    __table_args__ = (
        CheckConstraint(f"entity_type IN ({_values(AuditEntityType)})", name="entity_type_valid"),
        CheckConstraint(f"action IN ({_values(AuditAction)})", name="action_valid"),
        # The only read: the history of an item (Inventory 04), packages included
        Index("ix_inventory_audit_logs_item", "company_id", "item_id", "created_at"),
    )

    actor_name: Mapped[str] = mapped_column(String(150), nullable=False)  # name at the time (decision 19)
    entity_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # No foreign keys: the record outlives the physical deletion of the entity
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    # The item itself, the item owning a package, or NULL for a category
    item_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    entity_name: Mapped[str] = mapped_column(String(120), nullable=False)  # name at the time
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    changes: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    device_id: Mapped[str | None] = mapped_column(String(100), nullable=True)  # decision 15: empty in phase 1
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class InventoryItem(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """Stock and value are never columns: they come from the ledger (plan §6)."""

    __tablename__ = "inventory_items"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=ITEM_UNIQUE_NAME_CONSTRAINT),
        UniqueConstraint("company_id", "normalized_sku", name=ITEM_UNIQUE_SKU_CONSTRAINT),
        CheckConstraint("base_unit IN ('g', 'ml', 'un')", name="base_unit_valid"),
        CheckConstraint(
            "(base_unit = 'g' AND unit IN ('kg', 'g')) OR (base_unit = 'ml' AND unit IN ('l', 'ml'))"
            " OR (base_unit = 'un' AND unit = 'un')",
            name="unit_matches_base",
        ),
        CheckConstraint("min_stock >= 0", name="min_stock_not_negative"),
        CheckConstraint("max_stock > min_stock", name="max_stock_above_min"),
        CheckConstraint("name <> ''", name="name_not_blank"),
        CheckConstraint("kind IN ('raw', 'semi_prepared')", name="kind_valid"),
        CheckConstraint("correction_factor >= 1", name="correction_factor_min"),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)
    sku: Mapped[str | None] = mapped_column(String(SKU_MAX_LENGTH))
    normalized_sku: Mapped[str | None] = mapped_column(String(SKU_MAX_LENGTH))  # casefold
    description: Mapped[str | None] = mapped_column(Text)
    base_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    unit: Mapped[str] = mapped_column(String(2), nullable=False)  # display unit (decision 9)
    min_stock: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # base unit
    max_stock: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # base unit
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    # Tech-spec decision 3: semi-prepared items are created and kept in sync by a recipe
    kind: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'raw'"))
    # Default FC (gross ÷ net) for recipe lines (tech-spec decision 35)
    correction_factor: Mapped[Decimal] = mapped_column(
        Numeric(4, 2), nullable=False, server_default=text("1.00")
    )

    category: Mapped[InventoryCategory] = relationship(lazy="raise")
    packages: Mapped[list[InventoryItemPackage]] = relationship(
        lazy="raise", order_by="InventoryItemPackage.normalized_name", passive_deletes=True
    )


class InventoryItemPackage(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "inventory_item_packages"
    __table_args__ = (
        UniqueConstraint("item_id", "normalized_name", name=PACKAGE_UNIQUE_NAME_CONSTRAINT),
        CheckConstraint("factor > 0", name="factor_positive"),
    )

    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(PACKAGE_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(PACKAGE_NAME_MAX_LENGTH), nullable=False)
    factor: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # base unit per package
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class MovementType(StrEnum):
    INITIAL_BALANCE = "initial_balance"
    REVERSAL = "reversal"
    PURCHASE = "purchase"
    PRODUCTION_USE = "production_use"
    WASTE = "waste"
    STOCK_ADJUSTMENT = "stock_adjustment"


class StockMovement(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Ledger line. Append-only: UPDATE, TRUNCATE and direct DELETE are refused by triggers;
    only the cascade from deleting a newly created item gets through (decision 3)."""

    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint(f"movement_type IN ({_values(MovementType)})", name="movement_type_valid"),
        CheckConstraint("quantity <> 0", name="quantity_not_zero"),
        CheckConstraint("applied_factor > 0", name="applied_factor_positive"),
        CheckConstraint("(input_unit IS NULL) <> (package_id IS NULL)", name="unit_or_package"),
        CheckConstraint(
            "input_unit IS NULL OR input_unit IN ('kg', 'g', 'l', 'ml', 'un')", name="input_unit_valid"
        ),
        Index("ix_stock_movements_item_entry", "item_id", "entry_number"),
        CheckConstraint("balance_after >= 0", name="balance_after_not_negative"),
        # One reversal per line, even under concurrency (Transactions decisions 6 and 11)
        Index(
            "uq_stock_movements_reversal_of_id",
            "reversal_of_id",
            unique=True,
            postgresql_where=text("reversal_of_id IS NOT NULL"),
        ),
        # History and cards by period (Transactions decisions 26 and 27)
        Index("ix_stock_movements_company_created", "company_id", "created_at"),
    )

    # Ledger order: created_at ties inside one transaction (now() is its start)
    entry_number: Mapped[int] = mapped_column(BigInteger, Identity(always=True), nullable=False, unique=True)
    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False
    )
    movement_type: Mapped[str] = mapped_column(String(30), nullable=False)
    reversal_of_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_movements.id"))
    input_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed, signed
    input_unit: Mapped[str | None] = mapped_column(String(2))
    # NO ACTION: a package used by the ledger cannot be deleted directly
    package_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("inventory_item_packages.id"))
    applied_factor: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # snapshot (plan §4)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit, signed
    total_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))  # signed like quantity
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # total_value / quantity
    average_cost_after: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # decision 4
    lot_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # transactional engine
    device_id: Mapped[str | None] = mapped_column(String(100))  # decision 15: empty in phase 1
    # Transactions 01: reason (or reversal justification), notes, author's name at the time
    # and the item balance after this line, in the base unit (decision 7)
    reason: Mapped[str | None] = mapped_column(String(MOVEMENT_REASON_MAX_LENGTH))
    notes: Mapped[str | None] = mapped_column(String(MOVEMENT_NOTES_MAX_LENGTH))
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
