"""Bodies of a sale posting: period and manual lines (Sales 04 §5)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.core.validators import DecimalText
from src.modules.sales.constants import MANUAL_QUANTITY_MAX

ManualQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=MANUAL_QUANTITY_MAX, decimal_places=3)]


class PostingPeriodIn(BaseModel):
    """Cross rules (start <= end, <= tomorrow, <= 92 days) are the service's: they carry a business code."""

    model_config = ConfigDict(extra="forbid")

    period_start: date
    period_end: date


class ManualLineIn(BaseModel):
    """A line of the manual entry; "Ignorar" does not exist there (D7). 6.5 dishes are allowed (decision 16)."""

    model_config = ConfigDict(extra="forbid")

    target_kind: Literal["recipe", "resale_item"]
    recipe_id: uuid.UUID | None = None
    item_id: uuid.UUID | None = None
    quantity: ManualQuantity

    @model_validator(mode="after")
    def ids_match_the_kind(self) -> Self:
        if self.target_kind == "recipe" and (self.recipe_id is None or self.item_id is not None):
            raise ValueError("Informe só a ficha.")
        if self.target_kind == "resale_item" and (self.item_id is None or self.recipe_id is not None):
            raise ValueError("Informe só o item de revenda.")
        return self


class OverlapOut(BaseModel):
    posting_id: uuid.UUID
    code: str  # "VD-2026-004"
    period_start: date
    period_end: date
    confirmed_at: datetime
    created_by_name: str


class PeriodCheckOut(BaseModel):
    overlaps: list[OverlapOut]  # confirmed, not reversed, up to 10 (decision 24)
