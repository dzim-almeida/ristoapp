import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
    false,
    func,
    text,
    true,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


# ---------------------------------------------------------------------------
# Enum
# ---------------------------------------------------------------------------

class CompanyRole(str, enum.Enum):
    ADMIN = "admin"
    STOCKIST = "stockist"
    COOK = "cook"


ROLE_VALUES = ", ".join(f"'{r.value}'" for r in CompanyRole)


# ---------------------------------------------------------------------------
# users — global identity
# ---------------------------------------------------------------------------

class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        CheckConstraint("phone ~ '^[0-9]{10,11}$'", name="phone_digits"),
        CheckConstraint(
            "(terms_accepted_at IS NULL) = (terms_version IS NULL)",
            name="terms_consistency",
        ),
        # A pending temporary password always has an expiry, and the expiry
        # goes away when the user picks a password (Spec 13 §4.1)
        CheckConstraint(
            "must_change_password = (temporary_password_expires_at IS NOT NULL)",
            name="temporary_password_expiry",
        ),
        CheckConstraint(
            "NOT must_change_password OR temporary_password_issued_at IS NOT NULL",
            name="temporary_password_issued",
        ),
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terms_version: Mapped[str | None] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )
    # Temporary password issued by an admin (team module); the user must
    # replace it on the first access (Spec 13 §4.1)
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )
    temporary_password_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    # Last issue only, kept after the password change as history
    temporary_password_issued_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    temporary_password_issued_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )

    memberships: Mapped[list[CompanyMember]] = relationship(
        back_populates="user", lazy="raise", passive_deletes=True
    )


# ---------------------------------------------------------------------------
# companies — restaurants
# ---------------------------------------------------------------------------

class Company(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "companies"
    __table_args__ = (
        # Alphanumeric CNPJ (IN RFB 2.229/2024): 12 chars 0-9A-Z + 2 numeric check digits.
        # The check digits themselves are validated by the application (Spec 03).
        CheckConstraint("document ~ '^[0-9A-Z]{12}[0-9]{2}$'", name="document_format"),
    )

    trade_name: Mapped[str] = mapped_column(String(150), nullable=False)
    corporate_name: Mapped[str | None] = mapped_column(String(200))
    document: Mapped[str | None] = mapped_column(String(20), unique=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )

    members: Mapped[list[CompanyMember]] = relationship(
        back_populates="company", lazy="raise", passive_deletes=True
    )


# ---------------------------------------------------------------------------
# company_members — N:N link with role
# ---------------------------------------------------------------------------

class CompanyMember(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "company_members"
    __table_args__ = (
        # Explicit name: the convention would only use the first column
        UniqueConstraint("user_id", "company_id", name="uq_company_members_user_company"),
        # One company per employee (ADR-001). Removing it brings back the
        # multi-company model, still guarded by the composite constraint above
        UniqueConstraint("user_id", name="uq_company_members_user_id"),
        CheckConstraint(f"role IN ({ROLE_VALUES})", name="role_valid"),
        CheckConstraint(
            "NOT is_owner OR (role = 'admin' AND is_active)", name="owner_is_active_admin"
        ),
        # At most one owner per company (ADR-002)
        Index("uq_company_members_owner", "company_id", unique=True, postgresql_where=text("is_owner")),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )
    # The person the restaurant belongs to (ADR-002). Still an admin: a marker, not a role
    is_owner: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )
    # Hiring date (business data), distinct from created_at
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped[User] = relationship(back_populates="memberships", lazy="raise")
    company: Mapped[Company] = relationship(back_populates="members", lazy="raise")


# ---------------------------------------------------------------------------
# refresh_tokens — active sessions
# ---------------------------------------------------------------------------

class RefreshToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "refresh_tokens"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    device_info: Mapped[str | None] = mapped_column(String(255))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # "Remember me": the rotated token inherits it (Spec 06)
    is_persistent: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )
    # When the password was last asked. The rotated token inherits it: the base of the
    # absolute cap of the session (Auth 24)
    session_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None


# ---------------------------------------------------------------------------
# password_reset_codes — password reset by code, admins only (Auth 19)
# ---------------------------------------------------------------------------

class PasswordResetCode(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Password reset code of an admin (Auth 19). The code itself is never stored, only its HMAC."""

    __tablename__ = "password_reset_codes"
    __table_args__ = (
        CheckConstraint("failed_attempts BETWEEN 0 AND 5", name="failed_attempts_range"),
        CheckConstraint("used_at IS NULL OR verified_at IS NOT NULL", name="used_after_verified"),
        # The hourly limit counts by user and creation time (agreement 2.2)
        Index("ix_password_reset_codes_user_id_created_at", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    failed_attempts: Mapped[int] = mapped_column(
        SmallInteger, default=0, server_default=text("0"), nullable=False
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# ---------------------------------------------------------------------------
# login_throttles — attempt counters of the password checks (Auth 25)
# ---------------------------------------------------------------------------

class LoginThrottle(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One bucket of attempts. No e-mail, IP or password in clear: only HMACs.

    No company_id (it exists before any tenant) and no foreign key: the e-mail may not exist,
    and a FK to users would make the counter wait for the lock its own request holds.
    """

    __tablename__ = "login_throttles"
    __table_args__ = (
        CheckConstraint("attempts >= 0", name="attempts_not_negative"),
        CheckConstraint("lock_level >= 0", name="lock_level_not_negative"),
    )

    scope: Mapped[str] = mapped_column(String(20), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    # The account behind the bucket: a new password clears every bucket of it
    subject_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"), nullable=False)
    window_started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    lock_level: Mapped[int] = mapped_column(
        SmallInteger, default=0, server_default=text("0"), nullable=False
    )
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
