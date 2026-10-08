"""Models of the inventory module (Inventory 01 §6.4)."""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.inventory.constants import CATEGORY_NAME_MAX_LENGTH

CATEGORY_UNIQUE_NAME_CONSTRAINT = "uq_inventory_categories_company_normalized_name"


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
