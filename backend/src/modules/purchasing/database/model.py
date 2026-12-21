"""Models of the purchasing module (Purchasing 01 §6.3): the purchase, its lines, the deliveries of
the suppliers, the receipts of the lines and the code counter.

Foreign keys to tables of other modules go by name, as strings (backend-architecture.md §4.4): no
import of the inventory here. A Pedido (the lines of one supplier inside a purchase) has no table:
it is derived on read (Purchasing 02 Revision 1)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.purchasing.constants import (
    ACTOR_NAME_MAX_LENGTH,
    DEFAULT_TIMEZONE,
    ITEM_NAME_MAX_LENGTH,
    ITEM_SKU_MAX_LENGTH,
    MOVEMENT_CODE_MAX_LENGTH,
    PACKAGE_NAME_MAX_LENGTH,
    PURCHASE_DESCRIPTION_MAX_LENGTH,
    PURCHASE_NAME_MAX_LENGTH,
    REASON_MAX_LENGTH,
    SUPPLIER_NAME_MAX_LENGTH,
    TIMEZONE_MAX_LENGTH,
)

PURCHASE_UNIQUE_CODE_CONSTRAINT = "uq_purchases_company_code"
PURCHASE_LIST_UNIQUE_NAME_CONSTRAINT = "uq_purchase_lists_company_name"
RECEIPT_ACTIVE_INDEX = "uq_purchase_receipts_active_item"


class PurchaseStatus(StrEnum):
    """Decision 12. No "expired" in Onda 2 (decision 13 corrected: drafts have no deadline)."""

    DRAFT = "draft"  # Rascunho
    PLACED = "placed"  # Feito
    COMPLETED = "completed"  # Concluído
    CANCELLED = "cancelled"  # Cancelado


class PurchaseItemStatus(StrEnum):
    PENDING = "pending"
    RECEIVED = "received"
    CANCELLED = "cancelled"


class ReferenceSource(StrEnum):
    """Where the reference price came from (decision 11)."""

    SUPPLIER = "supplier"
    LAST_PURCHASE = "last_purchase"


class PurchaseListFrequency(StrEnum):
    """Purchasing 10 D2: the calendar of the routines of the Contagem, without time nor responsible."""

    DAILY = "daily"
    WEEKLY = "weekly"  # weekdays: ISO 1 (Monday) to 7, at least one
    BIWEEKLY = "biweekly"  # every 14 days from starts_on
    MONTHLY = "monthly"  # month_day 1 to 31; the last day when the month is shorter


class PurchaseListStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ReceiptStatus(StrEnum):
    ACTIVE = "active"  # its Entrada stands
    REVERSED = "reversed"  # its Entrada was reversed (cancel receipt or correction)


def _values(enum: type[StrEnum]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


def _filled(*columns: str) -> str:
    return " AND ".join(f"{column} IS NOT NULL" for column in columns)


def _empty(*columns: str) -> str:
    return " AND ".join(f"{column} IS NULL" for column in columns)


_PLACED = ("placed_at", "placed_by", "placed_by_name")
_CANCELLED = ("cancelled_at", "cancelled_by", "cancelled_by_name", "cancel_reason")
_PURCHASE_STATUS_COLUMNS = (
    f"(status = 'draft' AND {_empty(*_PLACED, 'completed_at', *_CANCELLED)})"
    f" OR (status = 'placed' AND {_filled(*_PLACED, 'estimated_total')} AND {_empty('completed_at', *_CANCELLED)})"
    f" OR (status = 'completed' AND {_filled(*_PLACED, 'completed_at')} AND {_empty(*_CANCELLED)})"
    f" OR (status = 'cancelled' AND {_filled(*_CANCELLED)})"
)
_RECEIPT_REVERSAL = (
    "reversed_at",
    "reversed_by",
    "reversed_by_name",
    "reversal_reason",
    "reversal_movement_id",
    "reversal_movement_code",
)


class PurchaseCounter(Base):
    """Last code number of a company (decision 10). Upserted inside the creation."""

    __tablename__ = "purchase_counters"

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("companies.id", ondelete="RESTRICT"), primary_key=True)
    last_number: Mapped[int] = mapped_column(Integer, nullable=False)


class PurchaseList(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A shopping list (Purchasing 10): a name, an indicative calendar and the items the team always buys.
    It generates nothing: "Fazer compra" opens the Nova compra from it (Purchasing 11). The next dates are
    computed on read (D5), never stored. Weekdays are ISO (1 = Monday)."""

    __tablename__ = "purchase_lists"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=PURCHASE_LIST_UNIQUE_NAME_CONSTRAINT),
        # Target of the composite foreign keys of the items and of the purchases it originates
        UniqueConstraint("company_id", "id", name="uq_purchase_lists_company_id"),
        CheckConstraint("name <> ''", name="name_not_blank"),
        CheckConstraint(f"frequency IN ({_values(PurchaseListFrequency)})", name="frequency_valid"),
        CheckConstraint(f"status IN ({_values(PurchaseListStatus)})", name="status_valid"),
        CheckConstraint(
            "(frequency = 'weekly') = (weekdays IS NOT NULL) AND (weekdays IS NULL OR"
            " (cardinality(weekdays) BETWEEN 1 AND 7 AND weekdays <@ ARRAY[1,2,3,4,5,6,7]::smallint[]))",
            name="weekdays_match",
        ),
        CheckConstraint(
            "(frequency = 'monthly') = (month_day IS NOT NULL) AND (month_day IS NULL OR month_day BETWEEN 1 AND 31)",
            name="month_day_match",
        ),
        Index("ix_purchase_lists_company_status", "company_id", "status"),
    )

    name: Mapped[str] = mapped_column(String(PURCHASE_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(PURCHASE_NAME_MAX_LENGTH), nullable=False)
    description: Mapped[str | None] = mapped_column(String(PURCHASE_DESCRIPTION_MAX_LENGTH))
    frequency: Mapped[str] = mapped_column(String(10), nullable=False)
    weekdays: Mapped[list[int] | None] = mapped_column(ARRAY(SmallInteger))
    month_day: Mapped[int | None] = mapped_column(SmallInteger)
    starts_on: Mapped[date] = mapped_column(Date, nullable=False)
    timezone: Mapped[str] = mapped_column(
        String(TIMEZONE_MAX_LENGTH), nullable=False, server_default=text(f"'{DEFAULT_TIMEZONE}'")
    )
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'active'"))
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    updated_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)


class PurchaseListItem(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """An item of a list, in order. Only the item: quantity, package and supplier come at purchase time
    (Purchasing 10 D1)."""

    __tablename__ = "purchase_list_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "list_id"], ["purchase_lists.company_id", "purchase_lists.id"],
            name="fk_purchase_list_items_list_purchase_lists", ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["company_id", "item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_purchase_list_items_item_inventory_items", ondelete="RESTRICT",
        ),
        UniqueConstraint("list_id", "position", name="uq_purchase_list_items_list_position"),
        UniqueConstraint("list_id", "item_id", name="uq_purchase_list_items_list_item"),
        CheckConstraint("position >= 0", name="position_not_negative"),
        Index("ix_purchase_list_items_company_item", "company_id", "item_id"),
    )  # fmt: skip

    list_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)


class Purchase(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A purchase: CP-NNNN. A draft until "Feito"; deleted when discarded (the lines go with it)."""

    __tablename__ = "purchases"
    __table_args__ = (
        UniqueConstraint("company_id", "code_number", name=PURCHASE_UNIQUE_CODE_CONSTRAINT),
        # Target of the composite foreign keys that keep lines, deliveries and receipts in one company
        UniqueConstraint("company_id", "id", name="uq_purchases_company_id"),
        CheckConstraint(f"status IN ({_values(PurchaseStatus)})", name="status_valid"),
        CheckConstraint(_PURCHASE_STATUS_COLUMNS, name="status_columns"),
        CheckConstraint("name <> ''", name="name_not_blank"),
        # The list that originated the purchase (Purchasing 10 §6.3); deleting the list clears the id first
        # and the name copy stays (D8)
        ForeignKeyConstraint(
            ["company_id", "source_list_id"], ["purchase_lists.company_id", "purchase_lists.id"],
            name="fk_purchases_source_list_purchase_lists", ondelete="RESTRICT",
        ),
        CheckConstraint("source_list_id IS NULL OR source_list_name IS NOT NULL", name="source_list_copy"),
        Index("ix_purchases_company_status_created", "company_id", "status", "created_at"),
        Index("ix_purchases_company_created", "company_id", "created_at"),
        Index(
            "ix_purchases_company_source_list", "company_id", "source_list_id",
            postgresql_where=text("source_list_id IS NOT NULL"),
        ),
        # The period of the Visão Geral (Purchasing 12 §6.2)
        Index("ix_purchases_company_placed", "company_id", "placed_at", postgresql_where=text("placed_at IS NOT NULL")),
    )  # fmt: skip

    code_number: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(PURCHASE_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(PURCHASE_NAME_MAX_LENGTH), nullable=False)
    description: Mapped[str | None] = mapped_column(String(PURCHASE_DESCRIPTION_MAX_LENGTH))
    status: Mapped[str] = mapped_column(String(12), nullable=False)
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    placed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    placed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    placed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    estimated_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))  # frozen on "Feito" (P-05)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    cancelled_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    cancel_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    source_list_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # opaque after the list is deleted
    source_list_name: Mapped[str | None] = mapped_column(String(PURCHASE_NAME_MAX_LENGTH))  # copy at creation


class PurchaseDelivery(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A delivery of one supplier (Revision 1): the receipts of one action share it. It has no status:
    it exists only once it recorded at least one Entrada (Purchasing 04)."""

    __tablename__ = "purchase_deliveries"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "purchase_id"], ["purchases.company_id", "purchases.id"],
            name="fk_purchase_deliveries_purchase_purchases", ondelete="RESTRICT",
        ),  # only a draft is discarded, and a draft has no delivery
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_purchase_deliveries_supplier_suppliers", ondelete="RESTRICT",
        ),
        UniqueConstraint("company_id", "id", name="uq_purchase_deliveries_company_id"),
        CheckConstraint("(supplier_id IS NULL) = (supplier_name IS NULL)", name="supplier_name"),
        Index("ix_purchase_deliveries_company_purchase", "company_id", "purchase_id"),
    )  # fmt: skip

    purchase_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # None = "Sem fornecedor"
    supplier_name: Mapped[str | None] = mapped_column(String(SUPPLIER_NAME_MAX_LENGTH))  # copy
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)


class PurchaseItem(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """A line of a purchase, with copies of the item, the package, the supplier and the reference price
    (decision 10 and T-02: the history does not change when the stock registry does)."""

    __tablename__ = "purchase_items"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "purchase_id"], ["purchases.company_id", "purchases.id"],
            name="fk_purchase_items_purchase_purchases", ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["company_id", "item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_purchase_items_item_inventory_items", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_purchase_items_supplier_suppliers", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "missed_delivery_id"], ["purchase_deliveries.company_id", "purchase_deliveries.id"],
            name="fk_purchase_items_missed_delivery_purchase_deliveries", ondelete="RESTRICT",
        ),
        UniqueConstraint("company_id", "id", name="uq_purchase_items_company_id"),
        UniqueConstraint("purchase_id", "position", name="uq_purchase_items_purchase_position"),
        UniqueConstraint("purchase_id", "item_id", name="uq_purchase_items_purchase_item"),
        Index("ix_purchase_items_company_item", "company_id", "item_id"),
        # The supplier filter of the Visão Geral (Purchasing 12 §6.2)
        Index(
            "ix_purchase_items_company_supplier", "company_id", "supplier_id",
            postgresql_where=text("supplier_id IS NOT NULL"),
        ),
        CheckConstraint(
            "(input_unit IS NULL) <> (package_id IS NULL)"
            " AND (package_id IS NULL) = (package_name IS NULL) AND (package_id IS NULL) = (package_factor IS NULL)",
            name="unit_or_package",
        ),
        CheckConstraint("quantity > 0 AND quantity_base > 0", name="quantity_positive"),
        CheckConstraint("(supplier_id IS NULL) = (supplier_name IS NULL)", name="supplier_name"),
        CheckConstraint(
            "(reference_price IS NULL) = (reference_source IS NULL) AND (reference_price IS NULL) = (estimated_total IS NULL)",
            name="reference",
        ),
        CheckConstraint(
            f"reference_source IS NULL OR reference_source IN ({_values(ReferenceSource)})", name="reference_source_valid"
        ),
        CheckConstraint(f"status IN ({_values(PurchaseItemStatus)})", name="status_valid"),
        CheckConstraint(
            f"(status = 'cancelled') = ({_filled(*_CANCELLED)}) AND (status = 'cancelled' OR {_empty(*_CANCELLED)})",
            name="cancel_columns",
        ),
        CheckConstraint("missed_delivery_id IS NULL OR status = 'pending'", name="missed_pending"),
    )  # fmt: skip

    purchase_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    item_name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)
    item_sku: Mapped[str | None] = mapped_column(String(ITEM_SKU_MAX_LENGTH))
    unit: Mapped[str] = mapped_column(String(2), nullable=False)  # display unit of the item, copy
    base_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)  # as typed
    input_unit: Mapped[str | None] = mapped_column(String(2))
    package_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))  # opaque: no foreign key (D6)
    package_name: Mapped[str | None] = mapped_column(String(PACKAGE_NAME_MAX_LENGTH))
    package_factor: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    quantity_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    supplier_name: Mapped[str | None] = mapped_column(String(SUPPLIER_NAME_MAX_LENGTH))
    reference_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # R$ per base unit (decision 11)
    reference_source: Mapped[str | None] = mapped_column(String(20))
    estimated_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'pending'"))
    missed_delivery_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    cancelled_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    cancel_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))


class PurchaseReceipt(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """The acceptance of a line in a delivery (decision 15) and its Entrada. A line may have several
    over the corrections, only one active (decision 17)."""

    __tablename__ = "purchase_receipts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "purchase_id"], ["purchases.company_id", "purchases.id"],
            name="fk_purchase_receipts_purchase_purchases", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "purchase_item_id"], ["purchase_items.company_id", "purchase_items.id"],
            name="fk_purchase_receipts_purchase_item_purchase_items", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "delivery_id"], ["purchase_deliveries.company_id", "purchase_deliveries.id"],
            name="fk_purchase_receipts_delivery_purchase_deliveries", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_purchase_receipts_supplier_suppliers", ondelete="RESTRICT",
        ),
        UniqueConstraint("movement_id", name="uq_purchase_receipts_movement_id"),
        UniqueConstraint("replaces_receipt_id", name="uq_purchase_receipts_replaces_receipt_id"),
        # One active receipt per line, even under concurrency (Purchasing 04 §6.4)
        Index(RECEIPT_ACTIVE_INDEX, "purchase_item_id", unique=True, postgresql_where=text("status = 'active'")),
        Index("ix_purchase_receipts_company_purchase", "company_id", "purchase_id"),
        Index("ix_purchase_receipts_company_delivery", "company_id", "delivery_id"),
        # "Valor comprado no mês" of the Visão Geral (Purchasing 12 §6.3)
        Index(
            "ix_purchase_receipts_company_active_received", "company_id", "received_at",
            postgresql_where=text("status = 'active'"),
        ),
        CheckConstraint(f"status IN ({_values(ReceiptStatus)})", name="status_valid"),
        CheckConstraint(
            f"(status = 'reversed') = ({_filled(*_RECEIPT_REVERSAL)})"
            f" AND (status = 'reversed' OR {_empty(*_RECEIPT_REVERSAL)})",
            name="reversal_columns",
        ),
        CheckConstraint(
            "(input_unit IS NULL) <> (package_id IS NULL)"
            " AND (package_id IS NULL) = (package_name IS NULL) AND (package_id IS NULL) = (package_factor IS NULL)",
            name="unit_or_package",
        ),
        CheckConstraint("replaces_receipt_id IS NULL OR replaces_receipt_id <> id", name="not_self"),
    )  # fmt: skip

    purchase_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    purchase_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    delivery_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    movement_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_movements.id", ondelete="RESTRICT"), nullable=False)
    movement_code: Mapped[str] = mapped_column(String(MOVEMENT_CODE_MAX_LENGTH), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)  # as typed at the receipt
    input_unit: Mapped[str | None] = mapped_column(String(2))
    package_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    package_name: Mapped[str | None] = mapped_column(String(PACKAGE_NAME_MAX_LENGTH))
    package_factor: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))
    quantity_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    total_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    unit_cost: Mapped[Decimal] = mapped_column(Numeric(20, 8), nullable=False)
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'active'"))
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reversed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reversed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    reversal_reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    reversal_movement_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_movements.id", ondelete="RESTRICT"))
    reversal_movement_code: Mapped[str | None] = mapped_column(String(MOVEMENT_CODE_MAX_LENGTH))
    replaces_receipt_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("purchase_receipts.id", ondelete="RESTRICT"))
