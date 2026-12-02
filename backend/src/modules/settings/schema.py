import uuid
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, field_validator

from src.core.notifications import NotificationKind
from src.core.schemas import PaginationParams
from src.core.validators import BRPhone, CorporateName, DecimalText, TradeName, blank_to_none
from src.modules.auth.public import CompanyAddressIn
from src.modules.settings.constants import (
    CRITICAL_PERCENT_MAX,
    CRITICAL_PERCENT_MIN,
    EXPIRING_HOURS_MAX,
    EXPIRING_HOURS_MIN,
    MARKUP_MAX,
    MARKUP_MIN,
    PERCENT_MAX,
    PERCENT_MIN,
    REASON_MAX_LENGTH,
    Theme,
)

# --- preferences -----------------------------------------------------------------------------


class PreferencesOut(BaseModel):
    theme: Theme


class UpdatePreferencesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    theme: Theme


# --- operational parameters ------------------------------------------------------------------
# Bound messages are shown on the screen (422 error.details), hence PT-BR.


def _decimal_between(low: Decimal, high: Decimal, message: str) -> Callable[[Decimal], Decimal]:
    def check(value: Decimal) -> Decimal:
        # Two decimal places at most, within the bounds
        if not (low <= value <= high) or value.as_tuple().exponent < -2:
            raise ValueError(message)
        return value

    return check


def _int_between(low: int, high: int, message: str) -> Callable[[int], int]:
    def check(value: int) -> int:
        if not low <= value <= high:
            raise ValueError(message)
        return value

    return check


Percent = Annotated[
    Decimal,
    DecimalText,
    AfterValidator(
        _decimal_between(PERCENT_MIN, PERCENT_MAX, "Informe um percentual entre 0,01 e 99,99.")
    ),
]
Markup = Annotated[
    Decimal,
    DecimalText,
    AfterValidator(_decimal_between(MARKUP_MIN, MARKUP_MAX, "Informe um markup entre 1,00 e 20,00.")),
]
CriticalPercent = Annotated[
    int,
    AfterValidator(
        _int_between(
            CRITICAL_PERCENT_MIN, CRITICAL_PERCENT_MAX, "Informe um percentual inteiro entre 1 e 99."
        )
    ),
]
ExpiringHours = Annotated[
    int,
    AfterValidator(
        _int_between(EXPIRING_HOURS_MIN, EXPIRING_HOURS_MAX, "Informe entre 1 e 720 horas.")
    ),
]


class ParametersOut(BaseModel):
    confirmed: bool
    effective_from: datetime | None
    cmv_profitable_below: Decimal
    cmv_alert_above: Decimal
    margin_critical_below: Decimal
    margin_target_above: Decimal
    default_markup: Decimal
    critical_stock_percent: int
    expiring_soon_hours: int


class UpdateParametersRequest(BaseModel):
    """The whole form (decision 37); reason is optional (decision 29)."""

    model_config = ConfigDict(extra="forbid")

    cmv_profitable_below: Percent
    cmv_alert_above: Percent
    margin_critical_below: Percent
    margin_target_above: Percent
    default_markup: Markup
    critical_stock_percent: CriticalPercent
    expiring_soon_hours: ExpiringHours
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=REASON_MAX_LENGTH)] | None = None

    _blank_reason = field_validator("reason", mode="before")(blank_to_none)


# --- histories (parameters and company) ------------------------------------------------------


class FieldChangeOut(BaseModel):
    """One changed field. Null when the field was or became empty (company only)."""

    field: str
    previous: str | None
    new: str | None


class ParameterHistoryItemOut(BaseModel):
    id: uuid.UUID
    changed_at: datetime
    changed_by_name: str
    reason: str | None
    changes: list[FieldChangeOut]  # empty: a confirmation without change


# --- company data (Settings 02) --------------------------------------------------------------


class CompanyAddressOut(BaseModel):
    zip_code: str
    street: str
    number: str
    complement: str | None
    district: str
    city: str
    state: str


class CompanyOut(BaseModel):
    corporate_name: str
    trade_name: str | None
    display_name: str
    cnpj: str | None  # read only (decision 10)
    phone: str | None
    address: CompanyAddressOut | None


class UpdateCompanyRequest(BaseModel):
    """The whole form (decision 37): every key is required. No cnpj (decision 10, D3)."""

    model_config = ConfigDict(extra="forbid")

    corporate_name: CorporateName
    trade_name: TradeName | None
    phone: BRPhone | None
    address: CompanyAddressIn | None  # same rules as the sign-up (Auth 18)
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=REASON_MAX_LENGTH)] | None = None

    _blank = field_validator("trade_name", "phone", "reason", mode="before")(blank_to_none)


CompanyChangeOut = ParameterHistoryItemOut  # same shape: the screen reuses the history dialog


# --- notifications (Settings 03) -------------------------------------------------------------


class NotificationStatusFilter(StrEnum):
    ALL = "all"
    UNREAD = "unread"
    READ = "read"


class ListNotificationsQuery(PaginationParams):
    """Filters of GET /notifications. FastAPI takes a single query model, so it carries the page."""

    model_config = ConfigDict(extra="forbid")

    status: NotificationStatusFilter = NotificationStatusFilter.ALL


class NotificationEntityOut(BaseModel):
    type: Literal["item", "lot"]
    id: uuid.UUID


class NotificationOut(BaseModel):
    id: uuid.UUID
    kind: NotificationKind
    title: str
    detail: str
    due_at: datetime | None
    entity: NotificationEntityOut
    created_at: datetime
    read_at: datetime | None


class NotificationSummaryOut(BaseModel):
    total: int
    unread: int
    read: int


class ReadAllOut(BaseModel):
    updated: int


class NotificationPreferenceOut(BaseModel):
    kind: NotificationKind
    enabled: bool
    mandatory: bool


class UpdateNotificationPreferencesRequest(BaseModel):
    """Only the optional kinds change. The mandatory ones are accepted here only to be refused
    with NOTIFICATION_MANDATORY (not a generic unknown field); any other key is refused."""

    model_config = ConfigDict(extra="forbid")

    lot_expiring: bool | None = None
    stock_low: bool | None = None
    lot_expired: bool | None = None
    stock_critical: bool | None = None
