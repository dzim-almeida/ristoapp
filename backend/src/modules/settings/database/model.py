import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.core.notifications import MANDATORY_KINDS, NotificationKind
from src.modules.settings.constants import THEME_VALUES


class UserPreference(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Personal preferences. One row per user, created on the first change (D6)."""

    __tablename__ = "settings_user_preferences"
    __table_args__ = (CheckConstraint(f"theme IN ({THEME_VALUES})", name="theme_valid"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    theme: Mapped[str] = mapped_column(String(10), nullable=False, server_default=text("'light'"))


class ParameterVersion(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """A saved set of operational parameters, valid from effective_from (decision 27). Never updated."""

    __tablename__ = "settings_parameter_versions"
    __table_args__ = (
        UniqueConstraint(
            "company_id", "effective_from", name="uq_settings_parameter_versions_company_effective"
        ),
        CheckConstraint("cmv_profitable_below < cmv_alert_above", name="cmv_range"),
        CheckConstraint("margin_critical_below < margin_target_above", name="margin_range"),
        CheckConstraint("cmv_profitable_below > 0 AND cmv_alert_above < 100", name="cmv_bounds"),
        CheckConstraint(
            "margin_critical_below > 0 AND margin_target_above < 100", name="margin_bounds"
        ),
        CheckConstraint("default_markup BETWEEN 1 AND 20", name="markup_bounds"),
        CheckConstraint("critical_stock_percent BETWEEN 1 AND 99", name="critical_bounds"),
        CheckConstraint("expiring_soon_hours BETWEEN 1 AND 720", name="expiring_bounds"),
        # The version in force: the newest effective_from of the company
        Index(
            "ix_settings_parameter_versions_company_effective",
            "company_id",
            text("effective_from DESC"),
        ),
    )

    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cmv_profitable_below: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    cmv_alert_above: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    margin_critical_below: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    margin_target_above: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    default_markup: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    critical_stock_percent: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    expiring_soon_hours: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(300))
    # Name of whoever saved, at that moment (D3); created_by keeps the id for auditing
    created_by_name: Mapped[str] = mapped_column(String(150), nullable=False)


class CompanyChange(UUIDPrimaryKeyMixin, TenantMixin, AuditMixin, Base):
    """One saved edit of the company data (Settings 02; decision 35). Never updated."""

    __tablename__ = "settings_company_changes"
    __table_args__ = (
        Index("ix_settings_company_changes_company_changed", "company_id", "changed_at"),
    )

    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    changed_by_name: Mapped[str] = mapped_column(String(150), nullable=False)  # Settings 01 D3
    reason: Mapped[str | None] = mapped_column(String(300))
    # [{field, previous, new}], ready for the screen (D1)
    changes: Mapped[list[dict[str, str | None]]] = mapped_column(JSONB, nullable=False)


# --- notifications (Settings 03) -------------------------------------------------------------

KIND_VALUES = ", ".join(f"'{kind.value}'" for kind in NotificationKind)
OPTIONAL_KIND_VALUES = ", ".join(
    f"'{kind.value}'" for kind in NotificationKind if kind not in MANDATORY_KINDS
)


class Notification(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """One notice for one user (D3). The text is a snapshot made by whoever raised it (D2)."""

    __tablename__ = "settings_notifications"
    __table_args__ = (
        CheckConstraint(f"kind IN ({KIND_VALUES})", name="kind_valid"),
        CheckConstraint("entity_type IN ('item', 'lot')", name="entity_type_valid"),
        # A lot expires once: one notice per user, kind and lot (decision 23, D4)
        Index(
            "uq_settings_notifications_lot_once",
            "user_id",
            "kind",
            "entity_id",
            unique=True,
            postgresql_where=text("entity_type = 'lot'"),
        ),
        Index("ix_settings_notifications_user_created", "user_id", "created_at"),
        Index("ix_settings_notifications_company_created", "company_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(10), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    detail: Mapped[str] = mapped_column(String(300), nullable=False)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class NotificationPreference(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An optional kind turned on or off by a user. Without a row, the kind is on."""

    __tablename__ = "settings_notification_preferences"
    __table_args__ = (
        UniqueConstraint("user_id", "kind", name="uq_settings_notification_preferences_user_kind"),
        CheckConstraint(f"kind IN ({OPTIONAL_KIND_VALUES})", name="kind_optional"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False)


class NotificationSweep(Base):
    """When the time-driven sources last ran for a company (D5): one row per company."""

    __tablename__ = "settings_notification_sweeps"

    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), primary_key=True
    )
    swept_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
