"""Trail of events (insert only) and the per-company code counter."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, UUIDPrimaryKeyMixin
from src.modules.stock_count.constants import ACTOR_NAME_MAX_LENGTH, REASON_MAX_LENGTH
from src.modules.stock_count.database.model.enums import CounterKind, EventType, _values


class StockCountEvent(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """Insert-only trail of an execution (decision 33). Only services/events.record_event writes
    here; there is no database trigger (D3)."""

    __tablename__ = "stock_count_events"
    __table_args__ = (
        CheckConstraint(f"event_type IN ({_values(EventType)})", name="event_type_valid"),
        Index("ix_stock_count_events_execution_created", "execution_id", "created_at"),
    )

    execution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_count_executions.id", ondelete="CASCADE"), nullable=False
    )
    count_item_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("stock_count_items.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_name: Mapped[str] = mapped_column(String(ACTOR_NAME_MAX_LENGTH), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(REASON_MAX_LENGTH))
    details: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class StockCountCounter(Base):
    """Last code number of a company (decision 18): only the execution has one (D1)."""

    __tablename__ = "stock_count_counters"
    __table_args__ = (CheckConstraint(f"kind IN ({_values(CounterKind)})", name="kind_valid"),)

    company_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("companies.id", ondelete="RESTRICT"), primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), primary_key=True)
    last_number: Mapped[int] = mapped_column(Integer, nullable=False)
