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
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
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
    CONSERVATION_MODE_NAME_MAX_LENGTH,
    DECLARED_LOSS_NOTES_MAX_LENGTH,
    GROUP_NAME_MAX_LENGTH,
    ITEM_NAME_MAX_LENGTH,
    MOVEMENT_NOTES_MAX_LENGTH,
    MOVEMENT_REASON_MAX_LENGTH,
    PACKAGE_NAME_MAX_LENGTH,
    REFERENCE_CODE_MAX_LENGTH,
    SHELF_LIFE_HOURS_MAX,
    SKU_MAX_LENGTH,
    TEMPERATURE_RANGE_MAX_LENGTH,
)

CATEGORY_UNIQUE_NAME_CONSTRAINT = "uq_inventory_categories_company_normalized_name"
ITEM_UNIQUE_NAME_CONSTRAINT = "uq_inventory_items_company_normalized_name"
ITEM_UNIQUE_SKU_CONSTRAINT = "uq_inventory_items_company_normalized_sku"
ITEM_CATEGORY_FK_CONSTRAINT = "fk_inventory_items_category_id_inventory_categories"
PACKAGE_UNIQUE_NAME_CONSTRAINT = "uq_inventory_item_packages_item_normalized_name"
CONSERVATION_MODE_UNIQUE_NAME_CONSTRAINT = "uq_conservation_modes_company_name"
GROUP_UNIQUE_NAME_CONSTRAINT = "uq_inventory_groups_company_normalized_name"
GROUP_SYSTEM_INDEX = "uq_inventory_groups_company_system"
GROUP_CATEGORY_UNIQUE_CONSTRAINT = "uq_inventory_group_categories_group_category"
ITEM_GROUP_FK_CONSTRAINT = "fk_inventory_items_group_id_inventory_groups"


class AuditEntityType(StrEnum):
    CATEGORY = "category"
    ITEM = "item"
    PACKAGE = "package"
    CONSERVATION_MODE = "conservation_mode"  # Inventory 16
    GROUP = "group"  # Inventory 46


class AuditAction(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    DEACTIVATE = "deactivate"
    REACTIVATE = "reactivate"
    DELETE = "delete"


def _values(enum: type[StrEnum]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


def _members(*members: StrEnum) -> str:
    """The same text as _values for a subset of an enum."""
    return ", ".join(f"'{member.value}'" for member in members)


class InventoryCategory(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    __tablename__ = "inventory_categories"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=CATEGORY_UNIQUE_NAME_CONSTRAINT),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class InventoryGroup(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A block of items above the categories (groups ADR-003). Renamed and deleted, never
    inactivated (decision 11); the system group "Produção" is locked (decision 10)."""

    __tablename__ = "inventory_groups"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=GROUP_UNIQUE_NAME_CONSTRAINT),
        UniqueConstraint("company_id", "color_position", name="uq_inventory_groups_company_color_position"),
        CheckConstraint("name <> ''", name="name_not_blank"),
        CheckConstraint(
            "(is_system AND color_position IS NULL)"
            " OR (NOT is_system AND color_position IS NOT NULL AND color_position >= 1)",
            name="color_position_valid",
        ),
        # One system group per company (decision 10)
        Index(GROUP_SYSTEM_INDEX, "company_id", unique=True, postgresql_where=text("is_system")),
    )

    name: Mapped[str] = mapped_column(String(GROUP_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(GROUP_NAME_MAX_LENGTH), nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    # Decision 179 of the CMV groups agreement; starts marked (L1, Revision 1)
    counts_in_cmv: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    # Place of the color in the palette of the screens, never the color. Null: the system group, which
    # has a color of its own (Inventory 66)
    color_position: Mapped[int | None] = mapped_column(Integer)


class InventoryGroupCategory(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """A category linked to a group (decision 7: N:N). Goes away with the group or the category."""

    __tablename__ = "inventory_group_categories"
    __table_args__ = (UniqueConstraint("group_id", "category_id", name=GROUP_CATEGORY_UNIQUE_CONSTRAINT),)

    group_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_groups.id", ondelete="CASCADE"), nullable=False)
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_categories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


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
    device_id: Mapped[str | None] = mapped_column(String(100), nullable=True)  # the operational device that wrote it (operational decision 30), empty from the app
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class InventoryItem(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """Stock and value are never columns: they come from the ledger (plan §6)."""

    __tablename__ = "inventory_items"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=ITEM_UNIQUE_NAME_CONSTRAINT),
        UniqueConstraint("company_id", "normalized_sku", name=ITEM_UNIQUE_SKU_CONSTRAINT),
        # Target of the composite foreign keys of the supplier tables (Inventory 53, Q1)
        UniqueConstraint("company_id", "id", name="uq_inventory_items_company_id"),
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
        CheckConstraint("kind = 'raw' OR is_resale = false", name="resale_only_raw"),
        CheckConstraint("correction_factor >= 1", name="correction_factor_min"),
        # An item whose unit changed gave way to another one: nothing brings it back (Inventory 62)
        CheckConstraint(
            "replaced_by_id IS NULL OR (NOT is_active AND sku IS NULL AND normalized_sku IS NULL AND kind = 'raw')",
            name="replaced_is_locked",
        ),
    )

    # Optional since Inventory 47; when set, linked to the group (checked by the service, decision 7)
    category_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("inventory_categories.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    # Required since Inventory 47 (groups decision 5)
    group_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_groups.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)
    sku: Mapped[str | None] = mapped_column(String(SKU_MAX_LENGTH))
    normalized_sku: Mapped[str | None] = mapped_column(String(SKU_MAX_LENGTH))  # casefold
    description: Mapped[str | None] = mapped_column(Text)
    base_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    unit: Mapped[str] = mapped_column(String(2), nullable=False)  # display unit (decision 9)
    min_stock: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)  # base unit
    max_stock: Mapped[Decimal | None] = mapped_column(Numeric(14, 4), nullable=True)  # base unit
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    # Tech-spec decision 3: semi-prepared items are created and kept in sync by a recipe
    kind: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'raw'"))
    # Sales decision 28: sold as it comes (drinks, ready desserts); never a semi-prepared item
    is_resale: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    # Default FC (gross ÷ net) for recipe lines (tech-spec decision 35)
    correction_factor: Mapped[Decimal] = mapped_column(
        Numeric(4, 2), nullable=False, server_default=text("1.00")
    )
    # When the item was last measured by a validated count (write-off decision 55)
    last_counted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The item that took its place when the unit changed (Inventory 62); null while it is in use
    replaced_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("inventory_items.id"))

    category: Mapped[InventoryCategory | None] = relationship(lazy="raise")
    group: Mapped[InventoryGroup] = relationship(lazy="raise")
    packages: Mapped[list[InventoryItemPackage]] = relationship(
        lazy="raise", order_by="InventoryItemPackage.normalized_name", passive_deletes=True
    )


class InventoryItemReplacement(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """A change of unit (Inventory 62): the old item, the new one and the exact ratio between them.
    Append-only: triggers refuse UPDATE and TRUNCATE."""

    __tablename__ = "inventory_item_replacements"
    __table_args__ = (
        ForeignKeyConstraint(
            ["company_id", "old_item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_item_replacements_old_item", ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["company_id", "new_item_id"], ["inventory_items.company_id", "inventory_items.id"],
            name="fk_item_replacements_new_item", ondelete="RESTRICT",
        ),
        # A chain, never a tree: one item gives way to one, and comes from one
        UniqueConstraint("old_item_id", name="uq_item_replacements_old_item"),
        UniqueConstraint("new_item_id", name="uq_item_replacements_new_item"),
        UniqueConstraint("company_id", "review_token", name="uq_item_replacements_company_token"),
        CheckConstraint("old_item_id <> new_item_id", name="two_items"),
        CheckConstraint(
            "old_base_unit IN ('g', 'ml', 'un') AND new_base_unit IN ('g', 'ml', 'un')"
            " AND old_base_unit <> new_base_unit",
            name="base_units_valid",
        ),
        CheckConstraint("old_quantity > 0 AND new_quantity > 0", name="quantities_positive"),
        CheckConstraint("transferred_value >= 0", name="value_not_negative"),
    )  # fmt: skip

    old_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    new_item_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    old_name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)  # before the change
    old_base_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    new_base_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    # In base units: `old_quantity` of the old item is worth `new_quantity` of the new one (decision 27)
    old_quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    new_quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    from_balance: Mapped[bool] = mapped_column(Boolean, nullable=False)  # the ratio came from the balance
    transferred_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)  # zero without balance
    # What the person confirmed (Inventory 63): the same confirmation sent twice finds its change here
    review_token: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)  # name at the time
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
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


class StockOrigin(StrEnum):
    """Who owns a ledger line written through the contract."""

    PRODUCTION = "production"
    SALES = "sales"  # sale postings (sales decision 5)
    STOCK_COUNT = "stock_count"  # validated counts (count decision 83)
    PURCHASING = "purchasing"  # receipts of purchase orders (purchasing decision 5)


# Lots are written only by production orders (sales decision 5)
_LOT_ORIGINS = _members(StockOrigin.PRODUCTION)


class MovementType(StrEnum):
    INITIAL_BALANCE = "initial_balance"
    REVERSAL = "reversal"
    PURCHASE = "purchase"
    PRODUCTION_USE = "production_use"
    WASTE = "waste"
    STOCK_ADJUSTMENT = "stock_adjustment"
    PRODUCTION_OUTPUT = "production_output"  # output of a production order (production decision 23)
    SALE_CONSUMPTION = "sale_consumption"  # history only: the sales no longer write (Sales 20)
    COUNT_CONSUMPTION = "count_consumption"  # what a validated count takes out; always negative (count decision 83)
    COUNT_SURPLUS = "count_surplus"  # what a validated count puts back; always positive
    LABEL_USE = "label_use"  # a label read; always negative (Inventory 30)
    LABEL_RETURN = "label_return"  # a label or a leftover put back; always positive (Inventory 30)
    COST_ADJUSTMENT = "cost_adjustment"  # a new average cost set by hand; quantity zero (Inventory 60)
    UNIT_CHANGE = "unit_change"  # the stock of an item passing to the one in the new unit (Inventory 62)


# What a cost adjustment line holds (Inventory 60 §6.1): the new cost per base unit and the difference
# of the stock value, no quantity, a reason and no document
COST_ADJUSTMENT_SHAPE = (  # only a compensation may be left without cost (Transactions 25 §5)
    "movement_type <> 'cost_adjustment' OR ("
    "quantity = 0 AND input_quantity = 0 AND total_value IS NOT NULL"
    " AND unit_cost IS NOT DISTINCT FROM average_cost_after"
    " AND (compensates_id IS NOT NULL OR unit_cost IS NOT NULL)"
    " AND reason IS NOT NULL AND origin IS NULL AND reversal_of_id IS NULL)"
)


# What a change of unit writes, one line in each item (Inventory 62 §5): always with its value, never with
# a document, a package nor a link to another line
UNIT_CHANGE_SHAPE = (
    "movement_type <> 'unit_change' OR ("
    "total_value IS NOT NULL AND unit_cost IS NOT NULL AND reason IS NOT NULL AND package_id IS NULL"
    " AND origin IS NULL AND reversal_of_id IS NULL AND compensates_id IS NULL)"
)


class StockMovement(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Ledger line. Append-only: UPDATE, TRUNCATE and direct DELETE are refused by triggers;
    only the cascade from deleting a newly created item gets through (decision 3). A trigger also
    refuses a line of a replaced item (Inventory 62 D4)."""

    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint(f"movement_type IN ({_values(MovementType)})", name="movement_type_valid"),
        # A cost adjustment is the only line without quantity (Inventory 60 §6.1)
        CheckConstraint("quantity <> 0 OR movement_type = 'cost_adjustment'", name="quantity_not_zero"),
        CheckConstraint(COST_ADJUSTMENT_SHAPE, name="cost_adjustment_shape"),
        CheckConstraint(UNIT_CHANGE_SHAPE, name="unit_change_shape"),
        CheckConstraint(
            "compensates_id IS NULL OR movement_type = 'cost_adjustment'", name="compensates_only_cost_adjustment"
        ),
        # One compensation per reversal, even under concurrency (Transactions 25)
        Index(
            "uq_stock_movements_compensates_id",
            "compensates_id",
            unique=True,
            postgresql_where=text("compensates_id IS NOT NULL"),
        ),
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
        # Lines written for another module's document (Transactions 11)
        CheckConstraint(f"origin IS NULL OR origin IN ({_values(StockOrigin)})", name="origin_valid"),
        CheckConstraint(
            "(origin IS NULL) = (reference_id IS NULL) AND (origin IS NULL) = (reference_code IS NULL)",
            name="origin_with_reference",
        ),
        # Only the contract writes this type, always with its order (production decision 24)
        CheckConstraint("movement_type <> 'production_output' OR origin IS NOT NULL", name="output_has_origin"),
        # Only the contract writes this type, always for a sale posting (sales decision 5)
        CheckConstraint(
            "movement_type <> 'sale_consumption' OR (origin IS NOT NULL AND origin = 'sales')", name="sale_consumption_has_sales_origin"
        ),
        # A sales line is a consumption or the reversal of one (sales decision 8)
        CheckConstraint(
            "origin IS DISTINCT FROM 'sales' OR movement_type IN ('sale_consumption', 'reversal')",
            name="sales_origin_types",
        ),
        # Only a validated count writes these types, always with its reference (count decision 83)
        CheckConstraint(
            "movement_type NOT IN ('count_consumption', 'count_surplus')"
            " OR (origin IS NOT NULL AND origin = 'stock_count')",
            name="count_types_have_count_origin",
        ),
        CheckConstraint(
            "origin IS DISTINCT FROM 'stock_count'"
            " OR movement_type IN ('count_consumption', 'count_surplus', 'waste', 'reversal')",  # waste: a discarded label
            name="count_origin_types",
        ),
        CheckConstraint(
            "(movement_type <> 'count_consumption' OR quantity < 0)"
            " AND (movement_type <> 'count_surplus' OR quantity > 0)",
            name="count_line_signs",
        ),
        CheckConstraint(
            "(movement_type <> 'label_use' OR quantity < 0) AND (movement_type <> 'label_return' OR quantity > 0)",
            name="label_line_signs",
        ),
        # The supplier of an Entrada (Inventory 54); the supplier tables are kept apart (purchasing decision 7)
        ForeignKeyConstraint(
            ["company_id", "supplier_id"], ["suppliers.company_id", "suppliers.id"],
            name="fk_stock_movements_supplier_suppliers", ondelete="RESTRICT",
        ),  # fmt: skip
        CheckConstraint("supplier_id IS NULL OR movement_type = 'purchase'", name="supplier_only_on_purchase"),
        # A purchasing line is the Entrada of a receipt or its reversal (purchasing decisions 5 and 17)
        CheckConstraint(
            "origin IS DISTINCT FROM 'purchasing' OR movement_type IN ('purchase', 'reversal')",
            name="purchasing_origin_types",
        ),
        # Cost of goods by the date of the fact (count decisions 130 and 131)
        Index("ix_stock_movements_company_effective", "company_id", "effective_at"),
        Index(
            "ix_stock_movements_company_reference",
            "company_id",
            "reference_id",
            postgresql_where=text("reference_id IS NOT NULL"),
        ),
    )

    # Ledger order: created_at ties inside one transaction (now() is its start)
    entry_number: Mapped[int] = mapped_column(BigInteger, Identity(always=True), nullable=False, unique=True)
    item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False
    )
    movement_type: Mapped[str] = mapped_column(String(30), nullable=False)
    reversal_of_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_movements.id"))
    # The reversal whose difference this cost adjustment closes (Transactions 25); null when a person set the cost
    compensates_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_movements.id"))
    input_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed, signed
    input_unit: Mapped[str | None] = mapped_column(String(2))
    # NO ACTION: a package used by the ledger cannot be deleted directly
    package_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("inventory_item_packages.id"))
    applied_factor: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)  # snapshot (plan §4)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit, signed
    total_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))  # signed like quantity
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # total_value / quantity
    # Only on a purchase (Inventory 54, D1); the foreign key is composite, declared in __table_args__
    supplier_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    average_cost_after: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # decision 4
    # Filled only on the Entrada de produção (decision 47). NO ACTION, not RESTRICT: the item
    # cascade removes lines and lots in the same statement
    lot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lots.id"))
    device_id: Mapped[str | None] = mapped_column(String(100))  # the operational device that wrote it (operational decision 30), empty from the app
    # Transactions 01: reason (or reversal justification), notes, author's name at the time
    # and the item balance after this line, in the base unit (decision 7)
    reason: Mapped[str | None] = mapped_column(String(MOVEMENT_REASON_MAX_LENGTH))
    notes: Mapped[str | None] = mapped_column(String(MOVEMENT_NOTES_MAX_LENGTH))
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)
    # Production decision 24: the inventory stores the reference, never reads the document
    origin: Mapped[str | None] = mapped_column(String(20))
    reference_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    reference_code: Mapped[str | None] = mapped_column(String(REFERENCE_CODE_MAX_LENGTH))
    # When the fact happened, never in the future (ledger.append checks). It does not change the
    # order of the ledger, the balance nor the average cost (count decision 130)
    effective_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ConservationMode(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """Where a preparation is kept (production decision 52). The label prints name and range.
    Periods in hours (Inventory 16 D1)."""

    __tablename__ = "conservation_modes"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=CONSERVATION_MODE_UNIQUE_NAME_CONSTRAINT),
        CheckConstraint("name <> '' AND temperature_range <> ''", name="texts_not_blank"),
        CheckConstraint(f"default_shelf_life_hours BETWEEN 1 AND {SHELF_LIFE_HOURS_MAX}", name="default_valid"),
        CheckConstraint(
            "max_shelf_life_hours IS NULL OR max_shelf_life_hours BETWEEN default_shelf_life_hours"
            f" AND {SHELF_LIFE_HOURS_MAX}",
            name="max_valid",
        ),
        Index("ix_conservation_modes_company_active", "company_id", "is_active"),
    )

    name: Mapped[str] = mapped_column(String(CONSERVATION_MODE_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(CONSERVATION_MODE_NAME_MAX_LENGTH), nullable=False)
    temperature_range: Mapped[str] = mapped_column(String(TEMPERATURE_RANGE_MAX_LENGTH), nullable=False)
    default_shelf_life_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    max_shelf_life_hours: Mapped[int | None] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


# --- lots, portions and allocations (Inventory 17) -------------------------------------------


class PortioningKind(StrEnum):
    WHOLE = "whole"  # "Lote inteiro": one label
    PORTIONS = "portions"


class LotPortionKind(StrEnum):
    WHOLE = "whole"
    PORTION = "portion"
    REMAINDER = "remainder"  # "Restante"
    LEFTOVER = "leftover"  # "Sobra da Porção 2" (Inventory 18)


class PortionStatus(StrEnum):
    STORED = "stored"  # "Guardada"
    USED = "used"
    REPLACED = "replaced"
    LABEL_PENDING = "label_pending"


class StockLot(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """One per completed production order (decision 43). Balance kept in the row (decision 44):
    always the sum of its allocations."""

    __tablename__ = "stock_lots"
    __table_args__ = (
        UniqueConstraint("company_id", "code", name="uq_stock_lots_company_code"),
        UniqueConstraint("company_id", "reference_id", name="uq_stock_lots_company_reference"),
        CheckConstraint("balance >= 0", name="balance_not_negative"),
        CheckConstraint("initial_quantity > 0", name="initial_positive"),
        CheckConstraint("expires_at > produced_at", name="expiry_after_production"),
        CheckConstraint(f"portioning IN ({_values(PortioningKind)})", name="portioning_valid"),
        CheckConstraint(f"origin IN ({_LOT_ORIGINS})", name="origin_valid"),
        # PVPS: the lots with balance of an item by expiry (decision 50, annex A)
        Index("ix_stock_lots_pvps", "company_id", "item_id", "expires_at", postgresql_where=text("balance > 0")),
        Index("ix_stock_lots_company_expires", "company_id", "expires_at"),
    )

    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(REFERENCE_CODE_MAX_LENGTH), nullable=False)  # the order code
    origin: Mapped[str] = mapped_column(String(20), nullable=False)
    # No FK: the inventory knows nothing of the other module's tables (production decision 1)
    reference_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    conservation_mode_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conservation_modes.id", ondelete="RESTRICT"), nullable=False
    )
    # Copies: the label keeps them even if the mode changes (decision 52)
    conservation_mode_name: Mapped[str] = mapped_column(String(CONSERVATION_MODE_NAME_MAX_LENGTH), nullable=False)
    temperature_range: Mapped[str] = mapped_column(String(TEMPERATURE_RANGE_MAX_LENGTH), nullable=False)
    shelf_life_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    produced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    limited_by_lot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lots.id", ondelete="SET NULL"))
    origin_unlotted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    # A label read in the order was returned after its completion (count decision 125)
    origin_corrected: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    initial_quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit
    balance: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit
    portioning: Mapped[str] = mapped_column(String(10), nullable=False)
    portion_quantity: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))  # base unit
    portion_count: Mapped[int | None] = mapped_column(Integer)
    remainder_quantity: Mapped[Decimal | None] = mapped_column(Numeric(20, 4))  # base unit
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)


class StockLotPortion(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, Base):
    """A label of the lot; no balance of its own (decisions 46 and 61)."""

    __tablename__ = "stock_lot_portions"
    __table_args__ = (
        UniqueConstraint("lot_id", "number", name="uq_stock_lot_portions_number"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint(f"kind IN ({_values(LotPortionKind)})", name="kind_valid"),
        CheckConstraint(f"status IN ({_values(PortionStatus)})", name="status_valid"),
    )

    lot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_lots.id", ondelete="CASCADE"), nullable=False, index=True)
    number: Mapped[int] = mapped_column(Integer, nullable=False)  # 1..N; remainder N+1; leftovers after
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit, as on the label
    status: Mapped[str] = mapped_column(String(15), nullable=False, server_default=text("'stored'"))
    # NO ACTION (checked at the end of the statement): the cascade from the lot removes both
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lot_portions.id"))


class StockLotAllocation(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """How much one ledger line took from or put into one lot; lot_id null = "Sem lote"
    (decisions 50 and 51). Insert only, as the ledger."""

    __tablename__ = "stock_lot_allocations"
    __table_args__ = (
        CheckConstraint("quantity <> 0", name="quantity_not_zero"),
        Index("ix_stock_lot_allocations_lot", "lot_id", "created_at", postgresql_where=text("lot_id IS NOT NULL")),
        Index("ix_stock_lot_allocations_movement", "movement_id"),
        Index("ix_stock_lot_allocations_portion", "portion_id", postgresql_where=text("portion_id IS NOT NULL")),
        CheckConstraint("portion_id IS NULL OR lot_id IS NOT NULL", name="portion_with_lot"),
    )

    movement_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_movements.id", ondelete="CASCADE"), nullable=False)
    lot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lots.id", ondelete="CASCADE"))
    # The label the line took out or put back, in a portioned lot (Inventory 28 D4)
    portion_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lot_portions.id", ondelete="CASCADE"))
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit, signed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


# --- label prints (Inventory 19) ---------------------------------------------------------------


class StockLotLabelPrint(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """One label sent to print (decision 77): who asked and when. The browser does not tell
    whether the printer printed it. Never updated: one row per request."""

    __tablename__ = "stock_lot_label_prints"
    __table_args__ = (Index("ix_stock_lot_label_prints_portion", "portion_id", "printed_at"),)

    lot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_lots.id", ondelete="CASCADE"), nullable=False, index=True)
    portion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_lot_portions.id", ondelete="CASCADE"), nullable=False)
    printed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    printed_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)


# --- label readings (Inventory 30) -------------------------------------------------------------


class LabelReturnKind(StrEnum):
    RETURN = "return"  # "Devolver"
    LEFTOVER = "leftover"  # "Etiquetar sobra"


class StockLabelUse(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """One reading of a label, with the ledger line it wrote (count decisions 83 and 94). Never
    edited: only the alert of a correction is marked as seen (decision 140)."""

    __tablename__ = "stock_label_uses"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("(reference_id IS NULL) = (reference_code IS NULL)", name="reference_consistent"),
        CheckConstraint(
            "(alert_seen_at IS NULL) = (alert_seen_by_name IS NULL) AND (alert_seen_at IS NULL OR expiry_alert)",
            name="alert_seen_consistent",
        ),
        UniqueConstraint("movement_id", name="uq_stock_label_uses_movement"),
        Index("ix_stock_label_uses_lot_created", "lot_id", "created_at"),
        Index("ix_stock_label_uses_portion_created", "portion_id", "created_at"),
        Index("ix_stock_label_uses_company_created", "company_id", "created_at"),
        Index(
            "ix_stock_label_uses_company_reference",
            "company_id",
            "reference_id",
            postgresql_where=text("reference_id IS NOT NULL"),
        ),
        Index(
            "ix_stock_label_uses_unseen_alert",
            "company_id",
            postgresql_where=text("expiry_alert AND alert_seen_at IS NULL"),
        ),
    )

    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False)
    lot_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_lots.id", ondelete="CASCADE"), nullable=False)
    portion_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_lot_portions.id", ondelete="CASCADE"), nullable=False)
    movement_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_movements.id", ondelete="CASCADE"), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    device_id: Mapped[str | None] = mapped_column(String(100))
    # The order it was read in; no FK: the inventory knows nothing of the other module's tables
    reference_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    reference_code: Mapped[str | None] = mapped_column(String(REFERENCE_CODE_MAX_LENGTH))
    corrects_use_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_label_uses.id", ondelete="SET NULL"))
    expiry_alert: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    alert_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    alert_seen_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("clock_timestamp()")
    )


class StockLabelReturn(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """What came back of a reading (count decisions 99 and 123), with its ledger line."""

    __tablename__ = "stock_label_returns"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint(f"kind IN ({_values(LabelReturnKind)})", name="kind_valid"),
        CheckConstraint("(kind = 'leftover') = (leftover_portion_id IS NOT NULL)", name="leftover_consistent"),
        UniqueConstraint("movement_id", name="uq_stock_label_returns_movement"),
        Index("ix_stock_label_returns_use", "use_id", "created_at"),
        Index("ix_stock_label_returns_company_created", "company_id", "created_at"),
        # One leftover per reading, also on a double click (decision 99)
        Index(
            "uq_stock_label_returns_leftover",
            "use_id",
            unique=True,
            postgresql_where=text("kind = 'leftover'"),
        ),
    )

    use_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_label_uses.id", ondelete="CASCADE"), nullable=False)
    movement_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("stock_movements.id", ondelete="CASCADE"), nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit
    leftover_portion_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lot_portions.id", ondelete="CASCADE"))
    justification: Mapped[str | None] = mapped_column(String(MOVEMENT_REASON_MAX_LENGTH))
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    device_id: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("clock_timestamp()")
    )


class LossCause(StrEnum):
    SPOILED = "spoiled"  # Estragou
    DROPPED = "dropped"  # Queda ou quebra
    CONTAMINATION = "contamination"  # Contaminação
    PREP_ERROR = "prep_error"  # Erro de preparo
    OTHER = "other"  # Outro


class StockDeclaredLoss(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """The cause and the justification of a loss (count decisions 105 and 160). Since Inventory 39 a
    new one is linked to the `waste` line it wrote (movement_id), of a raw item or of a lot (lot_id).
    The old ones, without a line, were only an explanation: both columns are null. Cancelled ones
    stay (Inventory 29 D3); a loss is now undone by reversing its line."""

    __tablename__ = "stock_declared_losses"
    __table_args__ = (
        CheckConstraint("quantity > 0 AND input_quantity > 0", name="quantity_positive"),
        CheckConstraint(
            f"cause IN ({_values(LossCause)})", name="cause_valid"
        ),
        CheckConstraint("(reference_id IS NULL) = (reference_code IS NULL)", name="reference_consistent"),
        CheckConstraint(
            "(cancelled_at IS NULL) = (cancelled_by IS NULL) AND (cancelled_at IS NULL) = (cancelled_by_name IS NULL)",
            name="cancelled_consistent",
        ),
        Index("ix_stock_declared_losses_company_occurred", "company_id", "occurred_at"),
        Index("ix_stock_declared_losses_company_item_occurred", "company_id", "item_id", "occurred_at"),
    )

    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # base unit
    input_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    input_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    cause: Mapped[str] = mapped_column(String(20), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(String(DECLARED_LOSS_NOTES_MAX_LENGTH))
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    device_id: Mapped[str | None] = mapped_column(String(100))
    reference_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    reference_code: Mapped[str | None] = mapped_column(String(REFERENCE_CODE_MAX_LENGTH))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    cancelled_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    movement_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stock_movements.id", ondelete="RESTRICT"), unique=True
    )
    lot_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("stock_lots.id", ondelete="RESTRICT"))
