"""Suppliers of the inventory module (Inventory 52, purchasing decision 7). Kept apart from model.py so
that a future extraction to a module of their own moves files, not lines."""

from __future__ import annotations

import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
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
    SUPPLIER_DESCRIPTION_MAX_LENGTH,
    SUPPLIER_NAME_MAX_LENGTH,
    VENDOR_NAME_MAX_LENGTH,
)

SUPPLIER_UNIQUE_NAME_CONSTRAINT = "uq_suppliers_company_normalized_name"
VENDOR_PRIMARY_INDEX = "uq_supplier_vendors_primary"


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
