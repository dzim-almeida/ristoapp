"""Request and response bodies of the operational module (Operational 01 §5)."""

import uuid
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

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
    quantity: inventory.MovementQuantity | None = None  # whole lot only
    corrects_use_id: uuid.UUID | None = None  # "Ler a etiqueta certa" (count decision 125)


class LabelReturnOperation(_Request):
    kind: Literal["return"]
    use_id: uuid.UUID
    quantity: inventory.MovementQuantity | None = None  # whole lot only


class LabelLeftoverOperation(_Request):
    kind: Literal["leftover"]
    use_id: uuid.UUID | None = None  # a reading already saved
    use_index: Annotated[int, Field(ge=0)] | None = None  # a "use" earlier in this batch (Operational 11)
    quantity: inventory.MovementQuantity

    @model_validator(mode="after")
    def _one_reference(self) -> Self:
        if (self.use_id is None) == (self.use_index is None):
            raise ValueError("Send either use_id or use_index")
        return self


LabelOperation = Annotated[
    LabelUseOperation | LabelReturnOperation | LabelLeftoverOperation, Field(discriminator="kind")
]


class LabelBatchRequest(_Request):
    """The body without operator_id and pin, which the router splits off."""

    order_id: uuid.UUID | None = None  # the readings go into this order (D1)
    operations: Annotated[list[LabelOperation], Field(min_length=1, max_length=LABEL_BATCH_MAX_OPERATIONS)]

    @model_validator(mode="after")
    def _leftover_indexes(self) -> Self:
        """use_index points back to a "use" of this batch, at most once each (Operational 11 D3)."""
        taken: set[int] = set()
        problems: list[InitErrorDetails] = []
        for position, operation in enumerate(self.operations):
            if not isinstance(operation, LabelLeftoverOperation) or operation.use_index is None:
                continue
            index = operation.use_index
            if index >= position:
                message = "use_index must point to an earlier operation"
            elif not isinstance(self.operations[index], LabelUseOperation):
                message = "use_index must point to a use"
            elif index in taken:
                message = "A reading takes one leftover"
            else:
                taken.add(index)
                continue
            problems.append(
                InitErrorDetails(
                    type=PydanticCustomError("value_error", message), loc=("operations", position, "use_index"), input=index
                )
            )
        if problems:
            raise ValidationError.from_exception_data(type(self).__name__, problems)
        return self


class LabelBatchResultOut(BaseModel):
    kind: Literal["use", "return", "leftover"]
    use: inventory.LabelUseOut
    corrected_lot: inventory.LotRefOut | None = None  # a return of a completed order's reading (125)
    portion: inventory.LotPortionOut | None = None  # the new label of a leftover


class LabelBatchOut(BaseModel):
    results: list[LabelBatchResultOut]  # in the order of the operations


class DeviceMovementsQuery(PaginationParams):
    model_config = ConfigDict(extra="forbid")

    actor_name: Annotated[str | None, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)] = None
