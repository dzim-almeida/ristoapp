import uuid
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from src.core.schemas import PaginationParams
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
    status: MemberStatus
    joined_at: datetime


class TeamSummaryOut(BaseModel):
    total: int
    admin: int
    stockist: int
    cook: int
