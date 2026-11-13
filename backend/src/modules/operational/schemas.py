"""Request and response bodies of the operational module (Operational 01 §5)."""

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, StringConstraints

from src.modules.operational.constants import DEVICE_NAME_MAX_LENGTH, PAIRING_CODE_INPUT_MAX_LENGTH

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
