"""Request and response bodies of the operational module (Operational 01 §5)."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from src.core.schemas import PaginationParams
from src.modules.inventory import public as inventory
from src.modules.operational.constants import (
    DEVICE_NAME_MAX_LENGTH,
    LABEL_BATCH_MAX_OPERATIONS,
    PAIRING_CODE_INPUT_MAX_LENGTH,
)
from src.modules.production import public as production

DeviceStatusOut = Literal["pending", "active", "revoked"]


class _Request(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DeviceCreateRequest(_Request):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DEVICE_NAME_MAX_LENGTH)]


class PairRequest(_Request):
    code: Annotated[str, StringConstraints(max_length=PAIRING_CODE_INPUT_MAX_LENGTH)]


class DeviceOut(BaseModel):
    id: uuid.UUID
    name: str
    status: DeviceStatusOut
    paired_at: datetime | None
    last_seen_at: datetime | None
    revoked_at: datetime | None


class PairingCodeOut(BaseModel):
    code: str
    expires_at: datetime


class DeviceCreatedOut(BaseModel):
    device: DeviceOut
    pairing_code: PairingCodeOut


class PairedDeviceRefOut(BaseModel):
    id: uuid.UUID
    name: str


class PairedDeviceOut(BaseModel):
    device: PairedDeviceRefOut


class CurrentDeviceOut(BaseModel):
    id: uuid.UUID
    name: str
    status: DeviceStatusOut


# --- PIN (Operational 02 §5) ---------------------------------------------------------------------

PinText = Annotated[str, StringConstraints(pattern=r"^\d{4}$")]


class PinSetRequest(_Request):
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]
    pin: PinText


class PinSetOut(BaseModel):
    pin_set_at: datetime
    unlocked: bool


class SecurityAlertOut(BaseModel):
    type: Literal["device_blocked", "operator_blocked"]
    device_name: str
    operator_name: str | None
    locked_until: datetime
    created_at: datetime


# --- reads of the device (Operational 03) --------------------------------------------------------


class OperatorOut(BaseModel):
    id: uuid.UUID
    name: str


# --- declared writes (Operational 04): the body of the app route plus the declared cook -----------
# Subclasses keep the app's fields, validators and extra="forbid": company_id or device_id in
# the body is refused.


class DeclaredOrderSelectionRequest(production.OrderSelectionRequest):
    operator_id: uuid.UUID


class DeclaredLabelPrintRequest(inventory.LabelPrintRequest):
    operator_id: uuid.UUID


# --- protected actions (Operational 05): the body of the app route plus operator_id and pin -----


class ProtectedOperator(_Request):
    """Who confirms a protected action, read from the body next to the app's fields."""

    operator_id: uuid.UUID
    pin: PinText


# --- device batch of labels (Operational 09): PIN at the end, all or nothing ---------------------


class LabelUseOperation(_Request):
    kind: Literal["use"]
    lot_id: uuid.UUID
    portion_number: inventory.PortionNumber


class LabelBatchRequest(_Request):
    """The body without operator_id and pin, which the router splits off. The batch holds readings
    only: returns and leftovers are gone (Inventory 38; count decision 151), and no reading is made
    inside an order (Production 22; count decision 157)."""

    operations: Annotated[list[LabelUseOperation], Field(min_length=1, max_length=LABEL_BATCH_MAX_OPERATIONS)]


class LabelBatchResultOut(BaseModel):
    kind: Literal["use"]
    use: inventory.LabelUseOut


class LabelBatchOut(BaseModel):
    results: list[LabelBatchResultOut]  # in the order of the operations


class DeviceMovementsQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    actor_name: Annotated[str | None, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)] = None
