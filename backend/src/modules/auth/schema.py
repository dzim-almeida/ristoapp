import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from src.core.validators import (
    CNPJ,
    BRPhone,
    CorporateName,
    NormalizedEmail,
    Password,
    PersonName,
    StateCode,
    TradeName,
    ZipCode,
    blank_to_none,
)
from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.auth.database.model import CompanyRole


class CompanyAddressIn(BaseModel):
    """Structured company address: all parts but the complement are required (Auth 18 D2)."""

    model_config = ConfigDict(extra="forbid")

    zip_code: ZipCode
    street: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    number: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]
    complement: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    district: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    city: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    state: StateCode

    _blank_complement = field_validator("complement", mode="before")(blank_to_none)


class RegisterRequest(BaseModel):
    # Unknown fields are rejected, e.g. an attempt to send "role" or "is_active"
    model_config = ConfigDict(extra="forbid")

    name: PersonName
    email: NormalizedEmail
    phone: BRPhone
    password: Password
    corporate_name: CorporateName
    trade_name: TradeName | None = None
    cnpj: CNPJ
    # Sent when the CNPJ lookup found the address (settings decision 41)
    address: CompanyAddressIn | None = None
    accept_terms: Literal[True]

    _blank_trade_name = field_validator("trade_name", mode="before")(blank_to_none)



class LoginRequest(BaseModel):
    """Login only compares the password: the creation policy (minimum length,
    e-mail format) is not applied, so it neither leaks the rules nor locks out
    accounts created under an older policy. The 128 limit protects Argon2.
    """

    model_config = ConfigDict(extra="forbid")

    email: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=255)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)]
    remember_me: bool = False


class AuthUser(BaseModel):
    id: uuid.UUID
    name: str
    email: str


class AuthCompany(BaseModel):
    id: uuid.UUID
    # The display name: trade name, or the corporate name when there is none (Auth 18 D3)
    trade_name: str
    role: CompanyRole


class AuthResponse(BaseModel):
    """Shared by register, login and refresh. Never carries password hash, phone or CNPJ."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: AuthUser
    company: AuthCompany


# --- login step (Spec 14 §5) ------------------------------------------------------------------


class LoginSessionResponse(AuthResponse):
    """The AuthResponse plus `next_step`: a flat body keeps the current frontend working."""

    next_step: Literal["session"] = "session"


class LoginChallengeResponse(BaseModel):
    """Temporary password pending: no session, only the step token."""

    next_step: Literal["change_password"] = "change_password"
    challenge_token: str
    expires_in: int


LoginResponse = Annotated[
    LoginSessionResponse | LoginChallengeResponse,
    Field(discriminator="next_step"),
]


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    challenge_token: Annotated[str, StringConstraints(min_length=1, max_length=2048)]
    new_password: Password
    accept_terms: Literal[True]


# --- CNPJ lookup (Auth 19) -------------------------------------------------------------------


class CnpjLookupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cnpj: CNPJ


class CnpjLookupStatus(StrEnum):
    FOUND = "found"
    NOT_FOUND = "not_found"
    NOT_SUPPORTED = "not_supported"
    UNAVAILABLE = "unavailable"


class CnpjLookupAddressOut(BaseModel):
    """Same fields as CompanyAddressIn: the screen sends it back on the sign-up as is."""

    zip_code: str
    street: str
    number: str
    complement: str | None
    district: str
    city: str
    state: str


class CnpjLookupOut(BaseModel):
    status: CnpjLookupStatus
    corporate_name: str | None = None
    trade_name: str | None = None
    address: CnpjLookupAddressOut | None = None


# --- My account (Auth 20) --------------------------------------------------------------------


class MyCompanyOut(BaseModel):
    id: uuid.UUID
    display_name: str


class MyTermsOut(BaseModel):
    version: str | None
    accepted_at: datetime | None


class MyAccountOut(BaseModel):
    """No status field: whoever reaches this route is active (Auth 20 D2)."""

    id: uuid.UUID
    name: str
    email: str
    phone: str | None
    role: CompanyRole
    joined_at: datetime
    company: MyCompanyOut
    terms: MyTermsOut


class UpdateMyProfileRequest(BaseModel):
    """Both keys required: the screen sends the whole form, and phone null clears it."""

    model_config = ConfigDict(extra="forbid")

    name: PersonName
    phone: BRPhone | None

    _blank_phone = field_validator("phone", mode="before")(blank_to_none)


# --- password and sessions (Auth 21) ---------------------------------------------------------


class ChangeMyPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)]
    new_password: Password


class SessionOut(BaseModel):
    id: uuid.UUID
    device_label: str
    last_activity_at: datetime
    expires_at: datetime
    is_current: bool


class EndOthersOut(BaseModel):
    ended: int
