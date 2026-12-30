"""Models of the recipes module (Tech-spec 01 §6.3, Tech-spec 02 §6.2)."""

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
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.recipes.constants import (
    CATEGORY_NAME_MAX_LENGTH,
    RECIPE_NAME_MAX_LENGTH,
    SERVING_CONTAINER_MAX_LENGTH,
)

CATEGORY_UNIQUE_NAME_CONSTRAINT = "uq_recipe_categories_company_normalized_name"
RECIPE_UNIQUE_NAME_CONSTRAINT = "uq_recipes_company_normalized_name"
RECIPE_ITEM_UNIQUE_CONSTRAINT = "uq_recipe_items_recipe_item"
RECIPE_CATEGORY_FK_CONSTRAINT = "fk_recipes_category_id_recipe_categories"


class RecipeType(StrEnum):
    FINAL_DISH = "final_dish"
    SUB_RECIPE = "sub_recipe"


class RecipeGroup(StrEnum):
    """The two fixed groups of the recipe categories (groups decision 9)."""

    DISH = "dish"  # "Pratos"
    PRODUCTION = "production"  # "Preparos"


GROUP_OF_TYPE = {RecipeType.FINAL_DISH: RecipeGroup.DISH, RecipeType.SUB_RECIPE: RecipeGroup.PRODUCTION}
TYPE_OF_GROUP = {group: recipe_type for recipe_type, group in GROUP_OF_TYPE.items()}
RECIPE_CATEGORY_GROUP_UNIQUE_CONSTRAINT = "uq_recipe_category_groups_category_group"


class RecipeCategory(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """Menu grouping of the recipes, separate from the item categories (PDF D8)."""

    __tablename__ = "recipe_categories"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=CATEGORY_UNIQUE_NAME_CONSTRAINT),
        CheckConstraint("name <> ''", name="name_not_blank"),
    )

    name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(CATEGORY_NAME_MAX_LENGTH), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class RecipeCategoryGroup(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """A recipe category in one of the two fixed groups (groups decision 9). The column is
    recipe_group: `group` is an SQL keyword (Tech-spec 20 D6)."""

    __tablename__ = "recipe_category_groups"
    __table_args__ = (
        UniqueConstraint("category_id", "recipe_group", name=RECIPE_CATEGORY_GROUP_UNIQUE_CONSTRAINT),
        CheckConstraint("recipe_group IN ('dish', 'production')", name="group_valid"),
        Index("ix_recipe_category_groups_company_group", "company_id", "recipe_group"),
    )

    category_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("recipe_categories.id", ondelete="CASCADE"), nullable=False)
    recipe_group: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Recipe(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A recipe card. No cost is stored: every cost is computed on read (decision 2)."""

    __tablename__ = "recipes"
    __table_args__ = (
        UniqueConstraint("company_id", "normalized_name", name=RECIPE_UNIQUE_NAME_CONSTRAINT),
        UniqueConstraint("company_id", "code_number", name="uq_recipes_company_code_number"),
        CheckConstraint("recipe_type IN ('final_dish', 'sub_recipe')", name="recipe_type_valid"),
        CheckConstraint("name <> ''", name="name_not_blank"),
        CheckConstraint("code_number > 0", name="code_number_positive"),
        CheckConstraint("yield_unit IN ('kg', 'g', 'l', 'ml', 'un')", name="yield_unit_valid"),
        CheckConstraint("yield_quantity > 0 AND yield_base > 0", name="yield_positive"),
        CheckConstraint("portions > 0", name="portions_positive"),
        CheckConstraint(
            "prep_time_minutes IS NULL OR prep_time_minutes BETWEEN 0 AND 5999", name="prep_time_valid"
        ),
        CheckConstraint("labor_cost >= 0", name="labor_cost_not_negative"),
        CheckConstraint(
            "COALESCE(additional_costs, 0) >= 0 AND COALESCE(other_fees, 0) >= 0"
            " AND COALESCE(losses_cost, 0) >= 0",
            name="extra_costs_not_negative",
        ),
        CheckConstraint("markup IS NULL OR markup > 0", name="markup_positive"),
        CheckConstraint("menu_price IS NULL OR menu_price > 0", name="menu_price_positive"),
        # Each type has its own fields (decisions 3, 7 and 22)
        CheckConstraint(
            "(recipe_type = 'final_dish' AND inventory_item_id IS NULL AND losses_cost IS NULL"
            " AND additional_costs IS NOT NULL AND other_fees IS NOT NULL"
            " AND markup IS NOT NULL AND menu_price IS NOT NULL)"
            " OR (recipe_type = 'sub_recipe' AND inventory_item_id IS NOT NULL AND losses_cost IS NOT NULL"
            " AND serving_container IS NULL AND additional_costs IS NULL AND other_fees IS NULL"
            " AND markup IS NULL AND menu_price IS NULL)",
            name="type_fields_consistent",
        ),
    )

    code_number: Mapped[int] = mapped_column(Integer, nullable=False)  # shown as REC-001
    recipe_type: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(RECIPE_NAME_MAX_LENGTH), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(RECIPE_NAME_MAX_LENGTH), nullable=False)
    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipe_categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    # The item of a sub-recipe (1:1). RESTRICT: the inventory answers 409 ITEM_IN_USE
    inventory_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"), unique=True
    )
    serving_container: Mapped[str | None] = mapped_column(String(SERVING_CONTAINER_MAX_LENGTH))
    description: Mapped[str | None] = mapped_column(Text)
    yield_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed
    yield_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    yield_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # g, ml or un
    portions: Mapped[int] = mapped_column(Integer, nullable=False)  # portions or doses
    prep_time_minutes: Mapped[int | None] = mapped_column(Integer)  # decision 39; no effect on cost
    labor_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, server_default=text("0"))
    additional_costs: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # final dish only
    other_fees: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # final dish only
    losses_cost: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # sub-recipe only
    markup: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))  # final dish only
    menu_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # final dish only
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))


class RecipeItem(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """A composition line: the parent recipe uses an item (always an item, decision 3)."""

    __tablename__ = "recipe_items"
    __table_args__ = (
        UniqueConstraint("recipe_id", "inventory_item_id", name=RECIPE_ITEM_UNIQUE_CONSTRAINT),
        CheckConstraint("input_unit IN ('kg', 'g', 'l', 'ml', 'un')", name="input_unit_valid"),
        CheckConstraint("gross_quantity > 0 AND net_quantity > 0", name="quantities_positive"),
        CheckConstraint("net_quantity <= gross_quantity", name="net_not_above_gross"),
        CheckConstraint("correction_factor >= 1", name="correction_factor_min"),
        CheckConstraint("gross_base > 0", name="gross_base_positive"),
        # Where-used reads go from the item up (PDF, "Modelagem BOM")
        Index("ix_recipe_items_company_item", "company_id", "inventory_item_id"),
    )

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # screen order, from 0
    input_unit: Mapped[str] = mapped_column(String(2), nullable=False)
    gross_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed
    net_quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)  # as typed or derived
    correction_factor: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)  # gross / net
    gross_base: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # cost and future write-off


class RecipeStep(UUIDPrimaryKeyMixin, TenantMixin, Base):
    __tablename__ = "recipe_steps"
    __table_args__ = (
        UniqueConstraint("recipe_id", "position", name="uq_recipe_steps_recipe_position"),
        CheckConstraint("text <> ''", name="text_not_blank"),
    )

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # Passo 1 = 0
    text: Mapped[str] = mapped_column(Text, nullable=False)


class RecipeCodeCounter(Base):
    """Last code number of a company (decision 14). Upserted inside the creating transaction."""

    __tablename__ = "recipe_code_counters"

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("companies.id", ondelete="RESTRICT"), primary_key=True)
    last_number: Mapped[int] = mapped_column(Integer, nullable=False)


class RecipeShelfLife(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """How long a sub-recipe lasts in one conservation mode (production decision 53).
    Period in hours; the first position is the default at completion."""

    __tablename__ = "recipe_shelf_lives"
    __table_args__ = (
        UniqueConstraint("recipe_id", "conservation_mode_id", name="uq_recipe_shelf_lives_mode"),
        UniqueConstraint("recipe_id", "position", name="uq_recipe_shelf_lives_position"),
        CheckConstraint("shelf_life_hours BETWEEN 1 AND 8760", name="hours_valid"),
    )

    recipe_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    conservation_mode_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conservation_modes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # from 0
    shelf_life_hours: Mapped[int] = mapped_column(Integer, nullable=False)


class RecipeAuditAction(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    DEACTIVATE = "deactivate"
    REACTIVATE = "reactivate"
    SINGLE_DISH = "single_dish"  # Tech-spec 28
    UNIT_CHANGE = "unit_change"  # Tech-spec 23
    DELETE = "delete"  # Tech-spec 33


class RecipeAuditLog(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Who changed what on a recipe card (Tech-spec 32). Append-only: triggers refuse any change
    or removal. No foreign key to the recipe: the record outlives its deletion."""

    __tablename__ = "recipe_audit_logs"
    # Nothing is read back: the entries of a flush go in one batch, however many (a unit change
    # writes one per recipe that uses the item)
    __mapper_args__ = {"eager_defaults": False}
    __table_args__ = (
        CheckConstraint(
            "action IN ('create', 'update', 'deactivate', 'reactivate', 'single_dish', 'unit_change', 'delete')",
            name="action_valid",
        ),
        Index("ix_recipe_audit_logs_recipe", "company_id", "recipe_id", "created_at"),
    )

    actor_name: Mapped[str] = mapped_column(String(150), nullable=False)  # name at the time
    recipe_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    recipe_name: Mapped[str] = mapped_column(String(RECIPE_NAME_MAX_LENGTH), nullable=False)  # name at the time
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    changes: Mapped[dict | None] = mapped_column(JSONB(none_as_null=True))
    # Not now(): entries of one transaction must still have an order
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.clock_timestamp(), nullable=False
    )
