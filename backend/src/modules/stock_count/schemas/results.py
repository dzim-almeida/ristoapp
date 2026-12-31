"""Bodies of the review, recount, validation and correction routes (Stock-Count 06 §5).

The stockist's result is another schema, without any money field (decision 13, D9): the server
omits the values, as the blind count omits the balance.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.core.schemas import PaginationParams
from src.core.validators.password import PASSWORD_MAX_LENGTH
from src.modules.stock_count.constants import (
    EXECUTION_ITEMS_MAX,
    DISCARD_CAUSE_MAX_LENGTH,
    FOUND_LABELS_MAX,
    REASON_MAX_LENGTH,
    REASON_MIN_LENGTH,
)
from src.modules.stock_count.database.model import CauseInput, Modality
from src.modules.stock_count.schemas.common import CodeRefOut, RefOut, SearchText
from src.modules.stock_count.schemas.executions import CountName, Instructions
from src.modules.stock_count.schemas.items import MeasurementOut


class RecountRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)]
    responsible_id: uuid.UUID | None = None  # reassigns the card of each item; default: keeps it


Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=REASON_MAX_LENGTH)]


class RecountItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    version: int = Field(ge=1)


class BatchRecountRequest(BaseModel):
    """Several items asked for a recount at once, with one reason (pending item 16)."""

    model_config = ConfigDict(extra="forbid")

    items: Annotated[list[RecountItemRequest], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)]
    reason: Reason
    responsible_id: uuid.UUID | None = None  # reassigns the card of each item; default: keeps it

    @model_validator(mode="after")
    def _unique_items(self) -> Self:
        ids = [row.item_id for row in self.items]
        if len(set(ids)) != len(ids):
            raise ValueError("The same item was sent twice.")
        return self


class CauseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID  # the count item
    cause: CauseInput  # without "Entrada não lançada" and "Erro de contagem" (write-off decision 53)


class DiscardIn(BaseModel):
    """A label or pot not found that the admin discards: a WASTE line of the count (decisions 171 and 172).
    `cause`: the label of the unified list; `reason`: the justification, at least 10 characters."""

    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID
    cause: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DISCARD_CAUSE_MAX_LENGTH)]
    reason: Reason


class UnreadLabelIn(BaseModel):
    """A label not found that leaves without a reading (Stock-Count 31, Q4C): "Saída sem leitura". The
    other classification, "Descartada", is `discards`; a label not found is in one of the two."""

    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID


class IrregularPotIn(BaseModel):
    """Count decision 153: accept the weight above the balance; a new label is suggested."""

    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID
    reason: Reason
    reissue_label: bool = True


class SurplusAcceptanceIn(BaseModel):
    """A surplus above the tolerance, accepted without an explanation (write-off decision 49)."""

    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID  # the count item
    reason: Reason


class FoundLabelIn(BaseModel):
    """A used label found in the count: put it back, or explain it (count decision 112)."""

    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID
    action: Literal["return", "justify"]
    reason: Reason | None = None

    @model_validator(mode="after")
    def _reason_to_justify(self) -> Self:
        if self.action == "justify" and self.reason is None:
            raise ValueError("A justification needs a reason")
        return self


class ValidateRequest(BaseModel):
    """Validate and write off (Stock-Count 16 §5)."""

    model_config = ConfigDict(extra="forbid")

    purchases_attested: bool = False  # write-off decision 51
    causes: Annotated[list[CauseIn], Field(max_length=EXECUTION_ITEMS_MAX)] = []
    accepted_surpluses: Annotated[list[SurplusAcceptanceIn], Field(max_length=EXECUTION_ITEMS_MAX)] = []
    # "Manter o estoque atual" (Revision 8 D3): the count items whose positive difference is not written;
    # no reason, no trail event (accepted risk 178/(a)). Body shape: Stock-Count 16, Revision 5.
    kept_surpluses: Annotated[list[uuid.UUID], Field(max_length=EXECUTION_ITEMS_MAX)] = []
    found_labels: Annotated[list[FoundLabelIn], Field(max_length=FOUND_LABELS_MAX)] = []
    # Labels not found that are discarded instead of leaving without a reading (Revision 8 D4, decision 172)
    discards: Annotated[list[DiscardIn], Field(max_length=FOUND_LABELS_MAX)] = []
    # Labels and pots not found that leave without a reading ("Saída sem leitura", Stock-Count 31, Q4C)
    unread_labels: Annotated[list[UnreadLabelIn], Field(max_length=FOUND_LABELS_MAX)] = []
    # Pots weighed more than the tolerance above their balance, accepted (decision 153)
    irregular_pots: Annotated[list[IrregularPotIn], Field(max_length=EXECUTION_ITEMS_MAX)] = []

    # Readings of used labels found in the count that the admin reverses, written with the validation
    # and confirmed by `password` (Revision 8 D5, decision 172); both come together
    read_reversals: Annotated[list[uuid.UUID], Field(max_length=FOUND_LABELS_MAX)] = []
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] | None = Field(
        default=None, repr=False  # as typed, never stripped
    )

    @model_validator(mode="after")
    def _one_discard_per_label(self) -> Self:
        if len({discard.portion_id for discard in self.discards}) != len(self.discards):
            raise ValueError("A label is discarded once")
        return self

    @model_validator(mode="after")
    def _one_classification_per_label(self) -> Self:
        unread = [label.portion_id for label in self.unread_labels]
        if len(set(unread)) != len(unread):
            raise ValueError("A label not found is classified once")
        if set(unread) & {discard.portion_id for discard in self.discards}:
            raise ValueError("A label not found is discarded or leaves without a reading, not both")
        pots = [pot.portion_id for pot in self.irregular_pots]
        if len(set(pots)) != len(pots):
            raise ValueError("A pot is accepted once")
        return self

    @model_validator(mode="after")
    def _reversals_with_password(self) -> Self:
        if bool(self.read_reversals) != (self.password is not None):
            raise ValueError("The reversal of a reading needs the password, and the password needs a reversal")
        if len(set(self.read_reversals)) != len(self.read_reversals):
            raise ValueError("A reading is reversed once")
        if set(self.read_reversals) & {found.portion_id for found in self.found_labels}:
            raise ValueError("A used label found is resolved by the reversal or by found_labels, not both")
        return self

    @model_validator(mode="after")
    def _one_choice_per_surplus(self) -> Self:
        if {accepted.item_id for accepted in self.accepted_surpluses} & set(self.kept_surpluses):
            raise ValueError("A surplus is either accepted or kept, not both")
        return self


class PendingLabelOut(BaseModel):
    portion_id: uuid.UUID
    lot_code: str
    label: str
    label_code: str


class PendingOut(BaseModel):
    """What stops the validation (count decision 113). Quantities in the display unit."""

    kind: Literal["recount", "surplus_above_tolerance", "used_label_found", "pot_irregular"]
    item: RefOut  # the count item
    label: PendingLabelOut | None
    quantity: Decimal | None  # the surplus, what the label is worth, or the weight above the balance of the pot
    tolerance: Decimal | None  # the 5% of the balance of the pot, for "pot_irregular"
    reason: Literal["other_count", "reversal", "unexplained_line", "unlotted_changed", "no_marker"] | None
    # "used_label_found" only: how the label left the stock, and the reading to reverse (Stock-Count 31, decision 155)
    exit: Literal["reading", "loss", "discard", "count"] | None = None
    use_id: uuid.UUID | None = None


class OrderRefOut(BaseModel):
    id: uuid.UUID
    code: str
    recipe_name: str


class WarningOut(BaseModel):
    """What the admin reads before validating; it never stops it (count decision 113)."""

    kind: Literal[
        "order_open_at_cut",
        "order_completed_while_measuring",
        "consumption_below_estimate",
        "purchase_after_marker",
    ]
    item: RefOut | None
    order: OrderRefOut | None
    real: Decimal | None  # display unit
    estimated: Decimal | None
    received_at: datetime | None


class UnreadLabelOut(BaseModel):
    """A label in stock at the marker, not read in the count and still in stock now (count decision 154).
    Shown as "etiqueta não encontrada": the validator classifies it, discarded or left without a reading."""

    item: RefOut  # the count item
    label: PendingLabelOut
    portioning: Literal["portions", "whole"]
    quantity: Decimal  # display unit: the portion, or what is left of the pot
    lot_expired: bool
    # A hint only, never applied (Q4C): a portion of an expired lot is suggested for discard. A pot is never discarded here.
    suggested: Literal["discarded", "left_without_reading"]


class PendingsOut(BaseModel):
    cut_at: datetime
    required: list[PendingOut]
    unread_labels: list[UnreadLabelOut]  # block the validation until each is classified (Q4C)
    warnings: list[WarningOut]
    completeness: Literal["complete", "partial"]
    missing_items: int
    missing_at_closing: list[RefOut]  # closing only: excluded items, never blocking (decision 145)
    closing: CodeRefOut | None  # late count only: the closing it completes


class PreviewDiscardIn(BaseModel):
    """A label of the draft of the validation that the admin discards: only the label matters here. The cause
    and the reason may not be written yet, and what is sent besides is not read."""

    model_config = ConfigDict(extra="ignore")

    portion_id: uuid.UUID


class PendingsPreviewRequest(BaseModel):
    """The discards chosen so far; nothing is written (Stock-Count 16, Revision 12)."""

    model_config = ConfigDict(extra="forbid")

    discards: Annotated[list[PreviewDiscardIn], Field(max_length=FOUND_LABELS_MAX)] = []

    @model_validator(mode="after")
    def _one_discard_per_label(self) -> Self:
        if len({discard.portion_id for discard in self.discards}) != len(self.discards):
            raise ValueError("A label is discarded once")
        return self


class PendingsPreviewOut(PendingsOut):
    """The pendencies as they would be with the discards of the request: `unread_labels` without the discarded
    ones, which are listed apart."""

    discarded_labels: list[UnreadLabelOut]


class ReversalRequest(BaseModel):
    """Reverse a validated count, as a whole (Stock-Count 17; write-off decision 56)."""

    model_config = ConfigDict(extra="forbid")

    # As typed (never stripped: it is the password); repr=False keeps it out of reprs and logs
    password: Annotated[str, StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH)] = Field(repr=False)
    reason: Reason


class CorrectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: CountName
    # Count items of the original; default: every one not excluded
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)] | None = None
    responsible_id: uuid.UUID | None = None
    modality: Modality | None = None
    instructions: Instructions = None
    start: bool = False


class LateCountRequest(BaseModel):
    """Same fields as CorrectionRequest, next to it (Stock-Count 29 §5)."""

    model_config = ConfigDict(extra="forbid")

    name: CountName
    # Count items of the closing that miss a measurement; default: every one of them
    item_ids: Annotated[list[uuid.UUID], Field(min_length=1, max_length=EXECUTION_ITEMS_MAX)] | None = None
    responsible_id: uuid.UUID | None = None
    modality: Modality | None = None
    instructions: Instructions = None
    start: bool = False


class ResultQuery(PaginationParams):
    """Order: the frozen position."""

    model_config = ConfigDict(extra="forbid")

    group_id: uuid.UUID | None = None
    divergence: Literal["all", "shortage", "surplus", "zero", "moved", "no_cost"] = "all"
    search: SearchText = None


class ResultItemInfoOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    category: str
    kind: str
    unit: str


class ResultItemReadOut(BaseModel):
    id: uuid.UUID
    position: int
    item: ResultItemInfoOut
    groups: list[RefOut]
    expected: Decimal  # display unit, 3 places
    physical: Decimal
    difference: Decimal  # signed
    percent: Decimal | None  # 2 places; None when nothing was expected
    moved_during_count: bool
    round_number: int
    recount_count: int
    cause: str | None
    written_quantity: Decimal | None  # display unit, signed: what the validation wrote (Stock-Count 16)


class ResultItemOut(ResultItemReadOut):
    estimated_value: Decimal | None  # R$, 2 places, signed; None without cost
    cost_missing: bool
    written_value: Decimal | None  # R$, signed
    surplus_status: str | None  # within_tolerance | accepted


class ResultSummaryReadOut(BaseModel):
    items_total: int
    items_counted: int
    items_excluded: int
    items_with_difference: int
    shortage_count: int
    surplus_count: int
    accuracy: Decimal | None  # %, 2 places; None without counted items
    moved_items: int
    labels_missing: int  # "sem leitura" (R14): expected and not read; once validated, what was written off
    items_without_difference: int


class ResultSummaryOut(ResultSummaryReadOut):
    shortage_value: Decimal  # R$, signed
    surplus_value: Decimal
    net_value: Decimal
    items_without_cost: int


class RoundOut(BaseModel):
    number: int
    kind: str
    status: str
    reference_balance: Decimal  # display unit, 3 places
    reference_taken_at: datetime
    moved_during_count: bool
    requested_by_name: str | None
    request_reason: str | None
    started_at: datetime
    submitted_at: datetime | None
    measurements: list[MeasurementOut]


class EventOut(BaseModel):
    id: uuid.UUID
    event_type: str
    item: RefOut | None
    actor_name: str
    reason: str | None
    details: dict | None
    created_at: datetime
