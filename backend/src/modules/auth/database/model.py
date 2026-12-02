import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    false,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.core.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from src.core.validators.address import BRAZIL_STATES


# ---------------------------------------------------------------------------
# Enum
# ---------------------------------------------------------------------------

class CompanyRole(str, enum.Enum):
    ADMIN = "admin"
    STOCKIST = "stockist"
    COOK = "cook"


ROLE_VALUES = ", ".join(f"'{r.value}'" for r in CompanyRole)


class RevokeReason(str, enum.Enum):
    """Why a refresh token was revoked (Auth 21 §6.1). Only ROTATED coming back means reuse."""

    ROTATED = "rotated"  # refresh (Spec 06): the only case where a return means reuse
    LOGOUT = "logout"  # Spec 07
    REPLACED_BY_LOGIN = "replaced_by_login"  # login revokes the previous cookie (Spec 05)
    INVALID_CONTEXT = "invalid_context"  # refresh found the access gone (Spec 06 rev. 4)
    REUSE = "reuse"  # _handle_reuse revoked every session
    MEMBER_ACCESS = "member_access"  # team: deactivated member (Team 03)
    TEMPORARY_PASSWORD = "temporary_password"  # team: new temporary password (Team 03)
    PASSWORD_CHANGED = "password_changed"  # Auth 14 and Auth 21
    ENDED_BY_USER = "ended_by_user"  # Auth 21


REVOKE_REASON_VALUES = ", ".join(f"'{r.value}'" for r in RevokeReason)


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

STATE_VALUES = ", ".join(f"'{state}'" for state in sorted(BRAZIL_STATES))

# Address columns that must be filled together; the complement is optional (Auth 18 D2)
_REQUIRED_ADDRESS_COLUMNS = (
    "address_zip_code",
    "address_street",
    "address_number",
    "address_district",
    "address_city",
    "address_state",
)
_ADDRESS_COMPLETE = "({}) OR ({})".format(
    " AND ".join(f"{column} IS NULL" for column in _REQUIRED_ADDRESS_COLUMNS),
    " AND ".join(f"{column} IS NOT NULL" for column in _REQUIRED_ADDRESS_COLUMNS),
)


class Company(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "companies"
    __table_args__ = (
        # Alphanumeric CNPJ (IN RFB 2.229/2024): 12 chars 0-9A-Z + 2 numeric check digits.
        # The check digits themselves are validated by the application (Spec 03).
        CheckConstraint("document ~ '^[0-9A-Z]{12}[0-9]{2}$'", name="document_format"),
        # Same format as users.phone: national digits, area code + number (decision 40)
        CheckConstraint("phone ~ '^[0-9]{10,11}$'", name="phone_digits"),
        CheckConstraint("address_zip_code ~ '^[0-9]{8}$'", name="address_zip_code_digits"),
        CheckConstraint(f"address_state IN ({STATE_VALUES})", name="address_state_valid"),
        # The address is all or nothing; only the complement is optional
        CheckConstraint(_ADDRESS_COMPLETE, name="address_complete"),
    )

    corporate_name: Mapped[str] = mapped_column(String(200), nullable=False)
    trade_name: Mapped[str | None] = mapped_column(String(150))
    document: Mapped[str | None] = mapped_column(String(20), unique=True)
    phone: Mapped[str | None] = mapped_column(String(20))
    address_zip_code: Mapped[str | None] = mapped_column(String(8))
    address_street: Mapped[str | None] = mapped_column(String(150))
    address_number: Mapped[str | None] = mapped_column(String(20))
    address_complement: Mapped[str | None] = mapped_column(String(100))
    address_district: Mapped[str | None] = mapped_column(String(100))
    address_city: Mapped[str | None] = mapped_column(String(100))
    address_state: Mapped[str | None] = mapped_column(String(2))
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )

    members: Mapped[list[CompanyMember]] = relationship(
        back_populates="company", lazy="raise", passive_deletes=True
    )

    @property
    def display_name(self) -> str:
        """Trade name, or the corporate name when there is none (decision 17)."""
        return self.trade_name or self.corporate_name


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
    __table_args__ = (
        CheckConstraint(f"revoke_reason IN ({REVOKE_REASON_VALUES})", name="revoke_reason_valid"),
    )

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
    # Null on tokens revoked before Auth 21: they keep the old reuse rule (Auth 21 D1)
    revoke_reason: Mapped[str | None] = mapped_column(String(30))
    # "Remember me": the rotated token inherits it (Spec 06)
    is_persistent: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None


# ---------------------------------------------------------------------------
# auth_cnpj_lookups — rate limit of the public CNPJ lookup
# ---------------------------------------------------------------------------

class CnpjLookup(UUIDPrimaryKeyMixin, Base):
    """A CNPJ lookup on the public sign-up route, by IP (Auth 19). No company: there is none yet.

    The CNPJ itself is never stored, so the table cannot tell who uses RistoApp (Auth 19 D4).
    """

    __tablename__ = "auth_cnpj_lookups"
    __table_args__ = (
        Index("ix_auth_cnpj_lookups_ip_requested", "ip", "requested_at"),
        Index("ix_auth_cnpj_lookups_requested_at", "requested_at"),
    )

    ip: Mapped[str] = mapped_column(String(64), nullable=False)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
