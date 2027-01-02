import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from src.core.validators import CNPJ, BRPhone, NormalizedEmail, Password, PersonName, TradeName
from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.auth.database.model import CompanyRole


class RegisterRequest(BaseModel):
    # Unknown fields are rejected, e.g. an attempt to send "role" or "is_active"
    model_config = ConfigDict(extra="forbid")

    name: PersonName
    email: NormalizedEmail
    phone: BRPhone
    password: Password
    trade_name: TradeName
    cnpj: CNPJ
    accept_terms: Literal[True]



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
    trade_name: str
    role: CompanyRole
    is_owner: bool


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


class ChangeOwnPasswordRequest(BaseModel):
    """The current password is only compared (like the login): no creation policy on it."""

    model_config = ConfigDict(extra="forbid")

    current_password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)]
    new_password: Password


# --- password reset (Auth 19) ------------------------------------------------------------------

LookupEmail = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=255)]


class PasswordResetRequest(BaseModel):
    """Lookup only, like the login: no e-mail format rule that could tell accounts apart."""

    model_config = ConfigDict(extra="forbid")

    email: LookupEmail


class PasswordResetVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: LookupEmail
    code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\d{6}$")]


class PasswordResetConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    challenge_token: Annotated[str, StringConstraints(min_length=1, max_length=2048)]
    new_password: Password


class PasswordResetRequestedOut(BaseModel):
    expires_in: int


class PasswordResetVerifiedOut(BaseModel):
    challenge_token: str
    expires_in: int


class PasswordResetCompletedOut(BaseModel):
    email: str
