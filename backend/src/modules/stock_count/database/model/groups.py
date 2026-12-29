"""Groups of items and their ordered items (decisions 15 and 16)."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.stock_count.constants import ACTOR_NAME_MAX_LENGTH, NAME_MAX_LENGTH, TEXT_MAX_LENGTH
from src.modules.stock_count.database.model.enums import GROUP_UNIQUE_NAME_CONSTRAINT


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
