import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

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


class AuthResponse(BaseModel):
    """Shared by register, login and refresh. Never carries password hash, phone or CNPJ."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: AuthUser
    company: AuthCompany
