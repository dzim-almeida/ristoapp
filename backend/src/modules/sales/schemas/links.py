"""Bodies of the pairing routes (Sales 03 §5)."""

import uuid
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.core.validators import DecimalText
from src.modules.inventory.public import Unit
from src.modules.sales.constants import PRODUCT_CODE_MAX_LENGTH, PRODUCT_NAME_MAX_LENGTH, RESOLVE_MAX_ROWS
from src.modules.sales.database.model import LinkTarget

ProductCode = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=PRODUCT_CODE_MAX_LENGTH)]
ProductName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=PRODUCT_NAME_MAX_LENGTH)]
SoldQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("99999999999.999"), decimal_places=3)]
SaleMoney = Annotated[Decimal, DecimalText, Field(ge=0, le=Decimal("999999999999.99"), decimal_places=2)]


class ProductRowIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: ProductCode
    name: ProductName
    quantity: SoldQuantity
    unit_price: SaleMoney | None = None
    revenue: SaleMoney | None = None  # None = no value (decision 25)
    value_unread: bool = False  # the file has a value there that is not a number (Sales 31)


class ProductRowsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rows: list[ProductRowIn] = Field(min_length=1, max_length=RESOLVE_MAX_ROWS)


class LinkCodesIn(BaseModel):
    """The whole report (for the result) and the codes to change, all or nothing: ignore (Sales 16)
    or undo (Sales 18). A code that is not in the rows is skipped by the service."""

    model_config = ConfigDict(extra="forbid")

    rows: list[ProductRowIn] = Field(min_length=1, max_length=RESOLVE_MAX_ROWS)
    codes: list[ProductCode] = Field(min_length=1, max_length=RESOLVE_MAX_ROWS)



class LinkIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: ProductCode
    name: ProductName  # last seen, for the screen
    target_kind: LinkTarget
    recipe_id: uuid.UUID | None = None
    item_id: uuid.UUID | None = None
    mark_as_resale: bool = False  # only with resale_item (decision 28)

    @model_validator(mode="after")
    def ids_match_the_kind(self) -> Self:
        expected = {
            LinkTarget.RECIPE: (True, False),
            LinkTarget.RESALE_ITEM: (False, True),
            LinkTarget.IGNORE: (False, False),
        }[self.target_kind]
        if (self.recipe_id is not None, self.item_id is not None) != expected:
            raise ValueError("Informe só o destino do tipo escolhido.")
        if self.mark_as_resale and self.target_kind != LinkTarget.RESALE_ITEM:
            raise ValueError("Só um item de revenda pode ser marcado.")
        return self


class RecipeTargetOut(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    is_active: bool


class ItemTargetOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: Unit
    is_active: bool


LinkWarning = Literal["RECIPE_INACTIVE", "ITEM_INACTIVE", "ITEM_NOT_RESALE"]


class LinkOut(BaseModel):
    id: uuid.UUID
    code: str
    key: str
    name: str
    target_kind: LinkTarget
    recipe: RecipeTargetOut | None
    item: ItemTargetOut | None
    warning: LinkWarning | None  # the link keeps working (decision 12); the screen shows the warning


class SuggestionOut(BaseModel):
    kind: Literal["recipe", "resale_item", "ignore"]
    recipe: RecipeTargetOut | None  # only with "recipe"
    item: ItemTargetOut | None  # only with "resale_item"
    similarity: Decimal | None  # 3 places; None for "ignore"
    confidence: Literal["high", "review"]
    reason: Literal["SAME_NAME", "SIMILAR_NAME", "PLACEHOLDER_PRICE", "PLACEHOLDER_NAME"]


class ProductOut(BaseModel):
    code: str
    key: str
    name: str
    quantity: Decimal
    unit_price: Decimal | None
    revenue: Decimal | None
    no_value: bool  # no unit_price and no revenue: "sem valor de venda, pode ser brinde ou item de combo"
    status: Literal["linked", "ignored", "suggested", "pending"]
    link: LinkOut | None
    suggestion: SuggestionOut | None  # only when there is no link
    # An inactive dish with this name: why there is no better suggestion (decision 253)
    inactive_recipe: RecipeTargetOut | None = None


class CoverageShare(BaseModel):
    covered: Decimal
    total: Decimal
    percent: Decimal | None  # 1 place; None when total is 0


class CoverageOut(BaseModel):
    revenue: CoverageShare  # over the rows that have revenue
    units: CoverageShare


class ResolveCountsOut(BaseModel):
    total: int
    linked: int
    ignored: int
    suggested: int
    pending: int


class ResolveOut(BaseModel):
    products: list[ProductOut]  # the pairing order (§6.5)
    coverage: CoverageOut
    counts: ResolveCountsOut


class AcceptedOut(BaseModel):
    applied: int  # links created from high-confidence suggestions
    result: ResolveOut
