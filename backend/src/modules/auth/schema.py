import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict

from src.core.validators import CNPJ, BRPhone, NormalizedEmail, Password, PersonName, TradeName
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
