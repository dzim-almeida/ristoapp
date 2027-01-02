import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from src.core.schemas import PaginationParams
from src.core.validators import BRPhone, NormalizedEmail, PersonName
from src.modules.auth.public import CompanyRole


class MemberStatus(StrEnum):
    """Status shown on the team screen, derived from the membership and the first access."""

    ACTIVE = "active"
    PENDING = "pending"
    INACTIVE = "inactive"


class ListMembersQuery(PaginationParams):
    """Filters of GET /members. FastAPI takes a single query model, so it carries the page too."""

    model_config = ConfigDict(extra="forbid")

    role: CompanyRole | None = None
    status: MemberStatus | None = None
    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=100)] = None

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class TeamMemberOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    name: str
    email: str
    phone: str | None
    role: CompanyRole
    is_owner: bool
    status: MemberStatus
    joined_at: datetime


class TeamSummaryOut(BaseModel):
    total: int
    admin: int
    stockist: int
    cook: int


# --- registration (Team 02) -------------------------------------------------------------------


class EmailAvailability(StrEnum):
    AVAILABLE = "available"
    ALREADY_MEMBER = "already_member"  # someone of this team (active, inactive or pending)
    EMAIL_IN_USE = "email_in_use"  # someone of another restaurant


class CheckEmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail


class CheckEmailOut(BaseModel):
    # Only the status: never the name or the company of the e-mail owner (decision 6)
    status: EmailAvailability


def _blank_to_none(value: object) -> object:
    # An empty optional field of the form means "no phone", as in the sign-up (Spec 11)
    return None if isinstance(value, str) and not value.strip() else value


class CreateMemberRequest(BaseModel):
    # No company_id, is_active nor password: they come from the token and from auth
    model_config = ConfigDict(extra="forbid")

    email: NormalizedEmail
    name: PersonName
    phone: BRPhone | None = None
    role: CompanyRole

    _blank_phone = field_validator("phone", mode="before")(_blank_to_none)


class CreatedMemberOut(BaseModel):
    member: TeamMemberOut
    temporary_password: str


# --- member lifecycle (Team 03) ---------------------------------------------------------------


class UpdateRoleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: CompanyRole


class UpdateStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool


class UpdateProfileRequest(BaseModel):
    """Both keys required: the screen sends the whole form, and phone null clears it."""

    model_config = ConfigDict(extra="forbid")

    name: PersonName
    phone: BRPhone | None

    _blank_phone = field_validator("phone", mode="before")(_blank_to_none)


IssuedPasswordOut = CreatedMemberOut  # same shape as the Team 02 response
