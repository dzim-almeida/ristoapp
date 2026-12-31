"""The draft of the decisions of the review (Stock-Count 64 §4). Every extra field is refused, so a password or
a PIN can never be kept."""

import uuid
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.modules.stock_count.constants import DISCARD_CAUSE_MAX_LENGTH, EXECUTION_ITEMS_MAX, FOUND_LABELS_MAX
from src.modules.stock_count.schemas.results import Reason

Cause = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DISCARD_CAUSE_MAX_LENGTH)]


class DraftSurplus(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID  # the count item
    kind: Literal["entry", "kept"]
    reason: Reason | None = None

    @model_validator(mode="after")
    def _reason_of_an_entry(self) -> Self:
        if (self.kind == "entry") != (self.reason is not None):
            raise ValueError("Only an entry carries a reason, and it needs one")
        return self


class DraftLabel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID
    kind: Literal["justify", "reversal", "discard", "unread"]
    reason: Reason | None = None
    cause: Cause | None = None  # of a discard

    @model_validator(mode="after")
    def _fields_of_the_kind(self) -> Self:
        if (self.kind != "unread") != (self.reason is not None) or (self.kind == "discard") != (self.cause is not None):
            raise ValueError("The fields do not match the kind of the decision")
        return self


class DraftPot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portion_id: uuid.UUID
    reason: Reason
    reissue_label: bool


class ReviewDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    surpluses: Annotated[list[DraftSurplus], Field(max_length=EXECUTION_ITEMS_MAX)] = []
    labels: Annotated[list[DraftLabel], Field(max_length=FOUND_LABELS_MAX)] = []
    pots: Annotated[list[DraftPot], Field(max_length=FOUND_LABELS_MAX)] = []
    recounts: Annotated[list[uuid.UUID], Field(max_length=EXECUTION_ITEMS_MAX)] = []  # count items

    @model_validator(mode="after")
    def _once_each(self) -> Self:
        for ids in (
            [row.item_id for row in self.surpluses], [row.portion_id for row in self.labels],
            [row.portion_id for row in self.pots], self.recounts,
        ):  # fmt: skip
            if len(set(ids)) != len(ids):
                raise ValueError("The same id was sent twice.")
        return self


class ReviewDraftRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=0)  # the one read; 0 = there was none
    draft: ReviewDraft


class ReviewDraftOut(BaseModel):
    version: int
    draft: ReviewDraft
    updated_at: datetime | None
    updated_by_name: str | None
