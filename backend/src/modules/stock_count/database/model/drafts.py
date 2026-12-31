"""The draft of the decisions of the review (Stock-Count 64): what the admin resolved on the screen and has
not validated yet. It is never a decision: nothing reads it to write the stock."""

import uuid

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.stock_count.constants import ACTOR_NAME_MAX_LENGTH


class StockCountReviewDraft(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, Base):
    """One per count; `version` keeps one admin from writing over the work of another."""

    __tablename__ = "stock_count_review_drafts"
    __table_args__ = (CheckConstraint("version >= 1", name="version_positive"),)

    execution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    version: Mapped[int] = mapped_column(nullable=False)
    body: Mapped[dict] = mapped_column(JSONB, nullable=False)
    updated_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    updated_by_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
