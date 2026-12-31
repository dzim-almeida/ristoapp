"""Models of the sales module (Sales 01 §5 and §6.1)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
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
from src.modules.sales.constants import (
    ACTOR_NAME_MAX_LENGTH,
    COLUMN_NAME_MAX_LENGTH,
    FILE_HASH_LENGTH,
    FILE_NAME_MAX_LENGTH,
    ITEM_NAME_MAX_LENGTH,
    PRODUCT_CODE_MAX_LENGTH,
    PRODUCT_NAME_MAX_LENGTH,
    RECIPE_CODE_MAX_LENGTH,
    RECIPE_NAME_MAX_LENGTH,
    REVERSAL_REASON_MAX_LENGTH,
    format_code,
)

POSTING_UNIQUE_CODE_CONSTRAINT = "uq_sale_postings_company_code"
POSTING_UNIQUE_FILE_CONSTRAINT = "uq_sale_postings_company_file_hash"
LINK_UNIQUE_KEY_CONSTRAINT = "uq_sale_product_links_company_key"
CLOSED_DAY_UNIQUE_INDEX = "uq_sale_closed_days_company_day"
OVERLAP_UNIQUE_PAIR_CONSTRAINT = "uq_sale_overlap_confirmations_pair"


class PostingStatus(StrEnum):
    CONFIRMED = "confirmed"
    REVERSED = "reversed"


class PostingSource(StrEnum):
    FILE = "file"
    MANUAL = "manual"


class LinkTarget(StrEnum):
    RECIPE = "recipe"  # a final dish with an active recipe (decision 25)
    RESALE_ITEM = "resale_item"  # a resale item: 1 sold = 1 written off (decision 28)
    IGNORE = "ignore"  # combos, counters, placeholders


class Rhythm(StrEnum):
    """How often the company posts its sales (decision 30)."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


def _values(enum: type[StrEnum]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


# The destination of a product, in the links and in the products of a posting (decision 25)
_TARGET_CONSISTENT = (
    "(target_kind = 'recipe' AND recipe_id IS NOT NULL AND item_id IS NULL)"
    " OR (target_kind = 'resale_item' AND item_id IS NOT NULL AND recipe_id IS NULL)"
    " OR (target_kind = 'ignore' AND recipe_id IS NULL AND item_id IS NULL)"
)


class SalePosting(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A confirmed sale posting (decisions 7, 9, 10, 23 and 32). Never edited: only the reversal
    fills its own columns (Sales 08)."""

    __tablename__ = "sale_postings"
    __table_args__ = (
        UniqueConstraint("company_id", "code_year", "code_number", name=POSTING_UNIQUE_CODE_CONSTRAINT),
        CheckConstraint(f"status IN ({_values(PostingStatus)})", name="status_valid"),
        CheckConstraint(f"source IN ({_values(PostingSource)})", name="source_valid"),
        CheckConstraint("period_start <= period_end", name="period_ordered"),
        # The file is never stored: only its name, size and SHA-256 (ADR-002)
        CheckConstraint(
            "(source = 'file' AND file_hash IS NOT NULL AND file_name IS NOT NULL AND file_size > 0"
            " AND uploaded_at IS NOT NULL)"
            " OR (source = 'manual' AND file_hash IS NULL AND file_name IS NULL AND file_size IS NULL"
            " AND uploaded_at IS NULL)",
            name="source_columns_consistent",
        ),
        CheckConstraint(
            "(status = 'confirmed' AND reversed_at IS NULL AND reversed_by IS NULL AND reversal_reason IS NULL)"
            " OR (status = 'reversed' AND reversed_at IS NOT NULL AND reversed_by IS NOT NULL"
            " AND reversal_reason IS NOT NULL)",
            name="status_columns_consistent",
        ),
        # Revenue is absent without values (manual entry, or a file without price nor total)
        CheckConstraint(
            "covered_units >= 0 AND covered_units <= total_units"
            " AND ((total_revenue IS NULL AND covered_revenue IS NULL)"
            " OR (total_revenue IS NOT NULL AND covered_revenue IS NOT NULL"
            " AND covered_revenue >= 0 AND covered_revenue <= total_revenue))",
            name="coverage_valid",
        ),
        CheckConstraint("file_hash IS NULL OR file_hash ~ '^[0-9a-f]{64}$'", name="file_hash_format"),
        # Only a file with some value may have products without it (Sales 31; decision 234)
        CheckConstraint(
            "missing_value_products = 0 OR (missing_value_products > 0 AND source = 'file' AND total_revenue IS NOT NULL)",
            name="missing_value_valid",
        ),
        CheckConstraint(
            "(value_confirmed_at IS NULL AND value_confirmed_by IS NULL AND value_confirmed_by_name IS NULL)"
            " OR (value_confirmed_at IS NOT NULL AND value_confirmed_by IS NOT NULL"
            " AND value_confirmed_by_name IS NOT NULL AND missing_value_products > 0)",
            name="value_confirmation_consistent",
        ),
        Index("ix_sale_postings_company_confirmed", "company_id", text("confirmed_at DESC")),
        Index(
            "ix_sale_postings_company_hash",
            "company_id",
            "file_hash",
            postgresql_where=text("file_hash IS NOT NULL"),
        ),
        # The same file is posted once while not reversed, also on a double click (decision 23; Sales 06)
        Index(
            POSTING_UNIQUE_FILE_CONSTRAINT,
            "company_id",
            "file_hash",
            unique=True,
            postgresql_where=text("status = 'confirmed' AND file_hash IS NOT NULL"),
        ),
    )

    code_year: Mapped[int] = mapped_column(Integer, nullable=False)
    code_number: Mapped[int] = mapped_column(Integer, nullable=False)  # shown as VD-2026-001
    status: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'confirmed'"))
    source: Mapped[str] = mapped_column(String(10), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)  # dates only (D5)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    file_name: Mapped[str | None] = mapped_column(String(FILE_NAME_MAX_LENGTH))
    file_size: Mapped[int | None] = mapped_column(Integer)  # bytes
    file_hash: Mapped[str | None] = mapped_column(String(FILE_HASH_LENGTH))
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # decision 32
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    # Coverage (decisions 25 and 32)
    total_revenue: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    covered_revenue: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    total_units: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    covered_units: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    consumption_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, server_default=text("0"))
    # Products without value nobody had accepted when the posting was made (decision 236). 0 = the revenue is whole
    missing_value_products: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    value_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    value_confirmed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    value_confirmed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    # Reversal (Sales 08)
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reversed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reversed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))
    reversal_reason: Mapped[str | None] = mapped_column(String(REVERSAL_REASON_MAX_LENGTH))

    @property
    def code(self) -> str:
        return format_code(self.code_year, self.code_number)

    @property
    def value_pending(self) -> bool:
        """The revenue does not hold until confirmed (decision 234)."""
        return self.missing_value_products > 0 and self.value_confirmed_at is None


# Sales 23: all three null (not recorded, or "ignore"), or the cost with what its destination has
_COST_COLUMNS_CONSISTENT = (
    "(unit_cost IS NULL AND menu_price IS NULL AND missing_cost IS NULL)"
    " OR (unit_cost IS NOT NULL AND unit_cost >= 0 AND missing_cost IS NOT NULL"
    " AND ((target_kind = 'recipe' AND menu_price IS NOT NULL AND menu_price > 0)"
    " OR (target_kind = 'resale_item' AND menu_price IS NULL)))"
)


class SalePostingProduct(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """A product of the report and the destination it had (copies of the recipe: D3)."""

    __tablename__ = "sale_posting_products"
    __table_args__ = (
        UniqueConstraint("posting_id", "position", name="uq_sale_posting_products_posting_position"),
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("(product_code IS NULL) = (product_key IS NULL)", name="product_key_with_code"),
        CheckConstraint(f"target_kind IN ({_values(LinkTarget)})", name="target_kind_valid"),
        CheckConstraint(_TARGET_CONSISTENT, name="target_consistent"),
        CheckConstraint(_COST_COLUMNS_CONSISTENT, name="cost_columns_consistent"),
    )

    posting_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sale_postings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)  # order of the report
    product_code: Mapped[str | None] = mapped_column(String(PRODUCT_CODE_MAX_LENGTH))  # as in the file; null if manual
    product_key: Mapped[str | None] = mapped_column(String(PRODUCT_CODE_MAX_LENGTH))  # normalized (decision 20)
    product_name: Mapped[str] = mapped_column(String(PRODUCT_NAME_MAX_LENGTH), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3), nullable=False)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    revenue: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    target_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    recipe_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("recipes.id", ondelete="RESTRICT"))
    item_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"))
    recipe_code: Mapped[str | None] = mapped_column(String(RECIPE_CODE_MAX_LENGTH))
    recipe_name: Mapped[str | None] = mapped_column(String(RECIPE_NAME_MAX_LENGTH))
    # Copies of the confirmation moment (Sales 23). All null on "ignore" and on the postings before this column
    unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 8))  # R$ of one unit sold
    menu_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))  # recipes only
    missing_cost: Mapped[bool | None] = mapped_column(Boolean)  # some cost was unknown and counted as zero


class SalePostingLine(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """What the recipes of the confirmation day expect of one item in a posting (write-off decision
    60). Nothing here writes to the stock (Sales 20)."""

    __tablename__ = "sale_posting_lines"
    __table_args__ = (
        UniqueConstraint("posting_id", "item_id", name="uq_sale_posting_lines_posting_item"),
        CheckConstraint("requested > 0", name="requested_positive"),
        CheckConstraint("total_value >= 0", name="total_value_not_negative"),
    )

    posting_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sale_postings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"), nullable=False)
    item_name: Mapped[str] = mapped_column(String(ITEM_NAME_MAX_LENGTH), nullable=False)  # copy (D3)
    requested: Mapped[Decimal] = mapped_column(Numeric(20, 4), nullable=False)  # expected, base unit
    total_value: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)  # at the average cost of that moment


class SaleClosedDay(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A day the admin declared without sales (decision 212). Undone by hand or by a posting that covers it
    (214): the row stays, with who and when."""

    __tablename__ = "sale_closed_days"
    __table_args__ = (
        CheckConstraint(
            "(removed_at IS NULL) = (removed_by IS NULL) AND (removed_at IS NULL) = (removed_by_name IS NULL)",
            name="removed_triple",
        ),
        # One active marking per day; the undone ones do not count
        Index(CLOSED_DAY_UNIQUE_INDEX, "company_id", "day", unique=True, postgresql_where=text("removed_at IS NULL")),
    )

    day: Mapped[date] = mapped_column(Date, nullable=False)
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    removed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    removed_by_name: Mapped[str | None] = mapped_column(String(ACTOR_NAME_MAX_LENGTH))


class SaleOverlapConfirmation(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Two postings with days in common that the admin declared to be different sales (decision 217). Insert only."""

    __tablename__ = "sale_overlap_confirmations"
    __table_args__ = (
        UniqueConstraint("posting_a_id", "posting_b_id", name=OVERLAP_UNIQUE_PAIR_CONSTRAINT),
        CheckConstraint("posting_a_id < posting_b_id", name="pair_ordered"),
        Index("ix_sale_overlap_confirmations_posting_b", "posting_b_id"),
    )

    posting_a_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sale_postings.id", ondelete="CASCADE"), nullable=False)
    posting_b_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("sale_postings.id", ondelete="CASCADE"), nullable=False)
    created_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class SaleProductLink(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """What a cash register code means for the company, saved at once (decision 25)."""

    __tablename__ = "sale_product_links"
    __table_args__ = (
        UniqueConstraint("company_id", "product_key", name=LINK_UNIQUE_KEY_CONSTRAINT),
        CheckConstraint(f"target_kind IN ({_values(LinkTarget)})", name="target_kind_valid"),
        CheckConstraint(_TARGET_CONSISTENT, name="target_consistent"),
    )

    product_key: Mapped[str] = mapped_column(String(PRODUCT_CODE_MAX_LENGTH), nullable=False)  # decision 20
    product_code: Mapped[str] = mapped_column(String(PRODUCT_CODE_MAX_LENGTH), nullable=False)  # as last seen
    product_name: Mapped[str] = mapped_column(String(PRODUCT_NAME_MAX_LENGTH), nullable=False)
    target_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    recipe_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("recipes.id", ondelete="RESTRICT"), index=True)
    item_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("inventory_items.id", ondelete="RESTRICT"), index=True)
    # The admin said this product is sold without value (combo, giveaway): a blank value asks nothing (decision 236)
    sold_without_value: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))


class SaleColumnProfile(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """The header names chosen in the file, per company (decision 19)."""

    __tablename__ = "sale_column_profiles"
    __table_args__ = (UniqueConstraint("company_id", name="uq_sale_column_profiles_company"),)

    code_column: Mapped[str] = mapped_column(String(COLUMN_NAME_MAX_LENGTH), nullable=False)
    name_column: Mapped[str] = mapped_column(String(COLUMN_NAME_MAX_LENGTH), nullable=False)
    quantity_column: Mapped[str] = mapped_column(String(COLUMN_NAME_MAX_LENGTH), nullable=False)
    price_column: Mapped[str | None] = mapped_column(String(COLUMN_NAME_MAX_LENGTH))
    total_column: Mapped[str | None] = mapped_column(String(COLUMN_NAME_MAX_LENGTH))
    # The admin decided what the value columns are (Sales 30; decision 231)
    value_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))


class SalePostingCounter(Base):
    """Last code number of a company in a year (decision 5). Upserted inside the confirmation."""

    __tablename__ = "sale_posting_counters"

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("companies.id", ondelete="RESTRICT"), primary_key=True)
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    last_number: Mapped[int] = mapped_column(Integer, nullable=False)


class SaleSettings(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, Base):
    """The posting rhythm of the company (decision 30). Born on the first PATCH; without it the
    default (weekly) holds (Sales 09 D7)."""

    __tablename__ = "sales_settings"
    __table_args__ = (
        UniqueConstraint("company_id", name="uq_sales_settings_company"),
        CheckConstraint(f"rhythm IN ({_values(Rhythm)})", name="rhythm_valid"),
    )

    rhythm: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'weekly'"))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
