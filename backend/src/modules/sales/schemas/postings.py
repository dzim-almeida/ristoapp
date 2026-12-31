"""Bodies of a sale posting: period and manual lines (Sales 04 §5)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from src.core.validators import DecimalText
from src.modules.inventory.public import ItemKind, Unit
from src.modules.sales.constants import (
    IMPORT_FILE_NAME_MAX_LENGTH,
    IMPORT_MAX_BYTES,
    MANUAL_LINES_MAX,
    MANUAL_QUANTITY_MAX,
    PERIOD_OVERLAPS_SHOWN,
    PRODUCTS_MAX,
)
from src.modules.sales.schemas.imports import PostingNoticeOut
from src.modules.sales.database.model import LinkTarget
from src.modules.sales.schemas.links import CoverageOut, ProductRowIn

ManualQuantity = Annotated[Decimal, DecimalText, Field(gt=0, le=MANUAL_QUANTITY_MAX, decimal_places=3)]
ManualRevenue = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("999999999999.99"), decimal_places=2)]
OverlapIds = Annotated[list[uuid.UUID], Field(max_length=PERIOD_OVERLAPS_SHOWN)]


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


# --- the posting body (Sales 05) ----------------------------------------------------------------


class FileInfoIn(BaseModel):
    """What the import returned about the file (ADR-002); uploaded_at is not verified (D6)."""

    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=IMPORT_FILE_NAME_MAX_LENGTH)]
    size: Annotated[int, Field(gt=0, le=IMPORT_MAX_BYTES)]
    sha256: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
    uploaded_at: AwareDatetime


class PostingRequest(BaseModel):
    """Preview and confirmation share it, for a file and for the manual entry (decision 10; D1)."""

    model_config = ConfigDict(extra="forbid")

    source: Literal["file", "manual"]
    period_start: date
    period_end: date
    file: FileInfoIn | None = None
    rows: list[ProductRowIn] = Field(default_factory=list, max_length=PRODUCTS_MAX)
    lines: list[ManualLineIn] = Field(default_factory=list, max_length=MANUAL_LINES_MAX)
    # The total sold in the period, manual entry only (decision 219). None = the posting has no value
    revenue: ManualRevenue | None = None
    # The postings of the review the admin declared to be other sales (decision 217); a pair he did not
    # see stays pending. The review takes the same body and ignores it
    overlap_confirmations: OverlapIds = Field(default_factory=list)
    # The revenue is right without the products that have no value, file only (decision 236). The review
    # takes the same body and ignores it
    value_confirmed: bool = False

    @model_validator(mode="after")
    def body_matches_the_source(self) -> Self:
        if self.source == "file" and (self.file is None or not self.rows or self.lines):
            raise ValueError("Um lançamento por arquivo leva o arquivo e as linhas lidas.")
        if self.source == "manual" and (self.file is not None or self.rows or not self.lines):
            raise ValueError("Um registro manual leva só os itens adicionados.")
        if self.source == "file" and self.revenue is not None:
            raise ValueError("O valor total é só do registro manual.")
        if self.source == "manual" and self.value_confirmed:
            raise ValueError("A confirmação do faturamento é só de arquivo.")
        return self

    @property
    def period(self) -> PostingPeriodIn:
        return PostingPeriodIn(period_start=self.period_start, period_end=self.period_end)


# --- the review (Sales 05 §5) -------------------------------------------------------------------


class PreviewPeriodOut(BaseModel):
    start: date
    end: date
    days: int  # both ends counted


class PreviewSummaryOut(BaseModel):
    products: int  # lines read (file) or added (manual)
    posted_products: int  # with a recipe or a resale item
    ignored_products: int
    items: int  # items that have a requirement
    consumption_value: Decimal  # 2 places: what the recipes expect, at the average cost of the moment


class PreviewItemOut(BaseModel):
    item_id: uuid.UUID
    name: str
    category: str  # the item's category name (revision 1)
    unit: Unit  # display unit; every quantity below is in it
    kind: ItemKind
    requested: Decimal  # expected by the recipes
    total_value: Decimal  # 2 places, at the average cost of the moment
    unit_cost: Decimal | None  # per display unit, 4 places


class PreviewWarningOut(BaseModel):
    code: Literal["RECIPE_INACTIVE", "ITEM_INACTIVE", "ITEM_NOT_RESALE"]
    name: str  # the recipe or the item


class MissingProductOut(BaseModel):
    code: str
    name: str
    quantity: Decimal
    unread: bool  # the file has something there, and it is not a number


class MissingValueOut(BaseModel):
    count: int  # without value and not accepted before; 0 = nothing to confirm
    accepted: int  # without value, accepted in an earlier posting: only information
    products: list[MissingProductOut]  # up to 20, the unread first, then the larger quantity


class PreviewOut(BaseModel):
    period: PreviewPeriodOut
    overlaps: list[OverlapOut]  # warning only (decision 24)
    overlaps_total: int  # `overlaps` shows up to PERIOD_OVERLAPS_SHOWN
    reversed_postings: list[PostingNoticeOut]  # same file, posted and reversed (decision 23)
    coverage: CoverageOut
    summary: PreviewSummaryOut
    warnings: list[PreviewWarningOut]  # decision 12: inactive recipes still count
    items: list[PreviewItemOut]  # by name
    closed_days: list[date]  # marked as without sales: the confirmation undoes them (decision 214)
    missing_value: MissingValueOut
    pending_products: int  # not linked yet: out of the expected consumption (decision 249). 0 without `partial`


# --- the confirmed posting (Sales 06 §5) -------------------------------------------------------


class PostingItemOut(BaseModel):
    item_id: uuid.UUID
    name: str  # the copy kept at the posting
    category: str
    kind: ItemKind
    is_resale: bool
    unit: Unit  # display unit of `requested`
    requested: Decimal  # expected by the recipes of the confirmation day
    total_value: Decimal  # 2 places, at the average cost of that moment


class PostingProductOut(BaseModel):
    position: int
    code: str | None
    name: str
    quantity: Decimal
    unit_price: Decimal | None
    revenue: Decimal | None
    target_kind: LinkTarget
    recipe_code: str | None
    recipe_name: str | None
    item_id: uuid.UUID | None


class PostingFileOut(BaseModel):
    name: str
    size: int
    sha256: str
    uploaded_at: datetime


class PostingOut(BaseModel):
    id: uuid.UUID
    code: str  # "VD-2026-004"
    status: Literal["confirmed", "reversed"]
    source: Literal["file", "manual"]
    period_start: date
    period_end: date
    file: PostingFileOut | None
    confirmed_at: datetime
    created_by_name: str
    coverage: CoverageOut  # stored at the posting
    consumption_value: Decimal  # 2 places, expected at the confirmation
    items: list[PostingItemOut]  # by name
    products: list[PostingProductOut]  # file order
