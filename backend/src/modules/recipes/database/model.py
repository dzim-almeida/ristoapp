"""Models of the recipes module (Tech-spec 01 §6.3)."""

from __future__ import annotations

from sqlalchemy import Boolean, CheckConstraint, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.recipes.constants import CATEGORY_NAME_MAX_LENGTH

CATEGORY_UNIQUE_NAME_CONSTRAINT = "uq_recipe_categories_company_normalized_name"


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
