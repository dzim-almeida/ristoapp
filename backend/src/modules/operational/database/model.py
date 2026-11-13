"""Models of the operational module (Operational 01 §6)."""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database.base import AuditMixin, Base, TenantMixin, TimestampMixin, UUIDPrimaryKeyMixin
from src.modules.operational.constants import DEVICE_NAME_MAX_LENGTH, EVENT_TYPE_MAX_LENGTH, IP_MAX_LENGTH


class DeviceStatus(StrEnum):
    PENDING = "pending"  # registered, never paired or waiting for a new code (decision 54)
    ACTIVE = "active"
    REVOKED = "revoked"


class DeviceEventType(StrEnum):
    DEVICE_CREATED = "device_created"
    PAIRING_CODE_ISSUED = "pairing_code_issued"
    DEVICE_PAIRED = "device_paired"
    DEVICE_REVOKED = "device_revoked"
    # PIN (Operational 02)
    PIN_INVALID = "pin_invalid"
    OPERATOR_BLOCKED = "operator_blocked"
    DEVICE_BLOCKED = "device_blocked"
    PIN_CHANGED = "pin_changed"  # in the personal account: no device
    # Writes of the device (Operational 04 and 05)
    DECLARED_ACTION = "declared_action"  # opening, separation, return, label prints: no PIN
    PROTECTED_ACTION = "protected_action"  # completion, cancellation, discard, expired loss: PIN


def _values(enum: type[StrEnum]) -> str:
    return ", ".join(f"'{member.value}'" for member in enum)


def _user_fk() -> ForeignKey:
    return ForeignKey("users.id", ondelete="RESTRICT")


class OperationalDevice(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A shared device of the kitchen (decision 2): never a user, never an author."""

    __tablename__ = "operational_devices"
    __table_args__ = (
        CheckConstraint(f"status IN ({_values(DeviceStatus)})", name="status_valid"),
        CheckConstraint("status <> 'pending' OR token_hash IS NULL", name="pending_without_token"),
        CheckConstraint("status <> 'active' OR token_hash IS NOT NULL", name="active_with_token"),
        CheckConstraint("status <> 'revoked' OR revoked_at IS NOT NULL", name="revoked_with_date"),
        # A name is taken among the devices not revoked (Operational 01 §6)
        Index(
            "uq_operational_devices_company_name",
            "company_id",
            func.lower(text("name")),
            unique=True,
            postgresql_where=text("status <> 'revoked'"),
        ),
    )

    name: Mapped[str] = mapped_column(String(DEVICE_NAME_MAX_LENGTH), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'pending'"))
    # SHA-256 of the device token (decision 5); kept after a revocation so the old device gets
    # DEVICE_REVOKED, cleared by a new code
    token_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    paired_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), _user_fk())  # issuer of the code used
    paired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), _user_fk())
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # PIN actions of the device blocked after 20 wrong PINs in 10 minutes (decision 25)
    actions_locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class OperationalPairingCode(UUIDPrimaryKeyMixin, TimestampMixin, TenantMixin, AuditMixin, Base):
    """A single-use pairing code (decision 4), stored as HMAC-SHA256 only."""

    __tablename__ = "operational_pairing_codes"
    __table_args__ = (Index("ix_operational_pairing_codes_device", "device_id"),)

    device_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("operational_devices.id", ondelete="CASCADE"), nullable=False
    )
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invalidated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class OperationalPairingAttempt(UUIDPrimaryKeyMixin, Base):
    """A wrong code on the public pairing route, by IP (decision 4). No company: the route has none."""

    __tablename__ = "operational_pairing_attempts"
    __table_args__ = (
        Index("ix_operational_pairing_attempts_ip_failed", "ip", "failed_at"),
        Index("ix_operational_pairing_attempts_failed_at", "failed_at"),
    )

    ip: Mapped[str] = mapped_column(String(IP_MAX_LENGTH), nullable=False)
    failed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class OperationalDeviceEvent(UUIDPrimaryKeyMixin, TenantMixin, Base):
    """Append-only history of a device (decision 31): the repository has no update nor delete."""

    __tablename__ = "operational_device_events"
    __table_args__ = (Index("ix_operational_device_events_company_type", "company_id", "type", "created_at"),)

    # NULL only for what happens outside a device (the PIN change in the personal account)
    device_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("operational_devices.id", ondelete="RESTRICT"), index=True
    )
    operator_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), _user_fk())
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), _user_fk())
    type: Mapped[str] = mapped_column(String(EVENT_TYPE_MAX_LENGTH), nullable=False)
    details: Mapped[dict | None] = mapped_column(JSONB)  # never a secret (code, token, PIN)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


# --- PIN (Operational 02) ---------------------------------------------------------------------------


class OperatorPin(TenantMixin, Base):
    """The 4-digit PIN of a cook (decisions 16 to 18), as an Argon2id hash only."""

    __tablename__ = "operator_pins"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True
    )
    pin_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    pin_set_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class OperatorLockout(TenantMixin, Base):
    """Wrong PINs in a row of a cook and the progressive block (decision 24)."""

    __tablename__ = "operator_lockouts"
    __table_args__ = (
        CheckConstraint("failed_count >= 0", name="failed_count_not_negative"),
        CheckConstraint("lock_level BETWEEN 0 AND 3", name="lock_level_valid"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True
    )
    failed_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    lock_level: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DevicePinFailure(UUIDPrimaryKeyMixin, Base):
    """A wrong PIN on a device, of any cook: 20 in 10 minutes block the device (decision 25)."""

    __tablename__ = "device_pin_failures"
    __table_args__ = (Index("ix_device_pin_failures_device_failed", "device_id", "failed_at"),)

    device_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("operational_devices.id", ondelete="CASCADE"), nullable=False
    )
    failed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


# --- LIFO order of the cooks, per device (Operational 03; decision 44) --------------------------------


class OperatorSelection(TenantMixin, Base):
    """The last time a cook was chosen on a device for a write (declared or with PIN)."""

    __tablename__ = "operator_selections"

    device_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("operational_devices.id", ondelete="CASCADE"), primary_key=True
    )
    operator_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True
    )
    selected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
