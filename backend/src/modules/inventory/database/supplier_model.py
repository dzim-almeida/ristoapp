"""Suppliers of the inventory module (Inventory 52, purchasing decision 7). Kept apart from model.py so
that a future extraction to a module of their own moves files, not lines."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database.base import (
    AuditMixin,
    Base,
    TenantMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)
from src.modules.inventory.constants import (
    ACTOR_NAME_MAX_LENGTH,
    SUPPLIER_DESCRIPTION_MAX_LENGTH,
    SUPPLIER_NAME_MAX_LENGTH,
    VENDOR_NAME_MAX_LENGTH,
)
from src.modules.inventory.database.model import _values

SUPPLIER_UNIQUE_NAME_CONSTRAINT = "uq_suppliers_company_normalized_name"
VENDOR_PRIMARY_INDEX = "uq_supplier_vendors_primary"
SUPPLIER_ITEM_UNIQUE_CONSTRAINT = "uq_supplier_items_supplier_item"


class SupplierPriceSource(StrEnum):
    MANUAL = "manual"
    ENTRY = "entry"  # an Entrada with this supplier (Inventory 54)
    REVERSAL = "reversal"  # the reversal of that Entrada brought the price back (Inventory 54, Q2)
    UNIT_CHANGE = "unit_change"  # brought from the item this one replaced, per new unit (Inventory 62)
    BASE_UNIT_CHANGE = "base_unit_change"  # the base unit of the item changed: the price lost its meaning (D7)


class Supplier(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """Never deleted: inactivated (purchasing decision 8)."""

    __tablename__ = "suppliers"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=SUPPLIER_UNIQUE_NAME_CONSTRAINT),
        # Target of the composite foreign keys that keep a vendor, a link and a price in one company (Q1)
        UniqueConstraint("company_id", "id", name="uq_suppliers_company_id"),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    name: Mapped[str] = mapped_column(String(SUPPLIER_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(SUPPLIER_NAME_MAX_LENGTH), nullable=False)
    description: Mapped[str | None] = mapped_column(String(SUPPLIER_DESCRIPTION_MAX_LENGTH))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))

    vendors: Mapped[list[SupplierVendor]] = relationship(lazy="raise", passive_deletes=True)


class SupplierVendor(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "supplier_vendors"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_supplier_vendors_supplier_suppliers", ondelete="RESTRICT",
        ),  # fmt: skip
        # One primary per supplier, even under concurrency (purchasing decision 8)
        Index(VENDOR_PRIMARY_INDEX, "supplier_id", unique=True, postgresql_where=text("is_primary")),
        CheckConstraint("phone ~ '^[0-9]{10,11}$'", name="phone_digits"),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(VENDOR_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(VENDOR_NAME_MAX_LENGTH), nullable=False)  # search (D6)
    phone: Mapped[str] = mapped_column(String(11), nullable=False)  # digits only, Brazilian
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))


class SupplierItem(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """An item a supplier sells, with its current price per base unit (purchasing decision 9). The only
    link of the supplier tables to the stock is item_id (decision 7)."""

    __tablename__ = "supplier_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_supplier_items_supplier_suppliers", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_supplier_items_item_inventory_items", ondelete="CASCADE",  # a newly created item is deleted (D6)
        ),
        UniqueConstraint("supplier_id", "item_id", name=SUPPLIER_ITEM_UNIQUE_CONSTRAINT),
        Index("ix_supplier_items_company_item", "company_id", "item_id"),
        CheckConstraint("price IS NULL OR price > 0", name="price_positive"),
        CheckConstraint("(price_source IS NULL) = (price_updated_at IS NULL)", name="price_change_consistent"),
        CheckConstraint(
            f"price_source IS NULL OR price_source IN ({_values(SupplierPriceSource)})", name="price_source_valid"
        ),
    )  # fmt: skip

    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # R$ per base unit, like unit_cost
    price_source: Mapped[str | None] = mapped_column(String(20))
    # The Entrada that set it (Inventory 54); opaque, no foreign key
    price_movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    price_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SupplierPriceHistory(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Every change of a price (I-05). Keyed by supplier and item, not by the link: it outlives an
    unlink and a new link of the same pair (D5). Written only by inserts."""

    __tablename__ = "supplier_price_history"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_supplier_price_history_supplier_suppliers", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_supplier_price_history_item_inventory_items", ondelete="CASCADE",
        ),
        Index("ix_supplier_price_history_pair", "company_id", "supplier_id", "item_id", "created_at"),
        CheckConstraint("price IS NULL OR price > 0", name="price_positive"),
        CheckConstraint(f"source IN ({_values(SupplierPriceSource)})", name="source_valid"),
    )  # fmt: skip

    supplier_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # None: cleared
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    # The Entrada or the reversal (Inventory 54)
    movement_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)  # name at the time
    # Filled by the application with datetime.now(UTC): now() ties inside one transaction
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
