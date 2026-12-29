"""DTOs of the inventory items (Inventory 02 §5). Validation messages are shown to the end
user (422 error.details), hence PT-BR."""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic_core import InitErrorDetails, PydanticCustomError

from src.core.schemas import PaginationParams
from src.core.validators import DecimalText
from src.modules.inventory.constants import (
    DESCRIPTION_MAX_LENGTH,
    GROUP_FILTER_MAX,
    ITEM_NAME_MAX_LENGTH,
    ITEM_SEARCH_MAX_LENGTH,
    MOVEMENT_REASON_MIN_LENGTH,
    MOVEMENT_REASON_TYPED_MAX_LENGTH,
    PACKAGE_NAME_MAX_LENGTH,
    PACKAGES_PER_ITEM_MAX,
    SKU_MAX_LENGTH,
    SKU_PATTERN,
    SUPPLIERS_PER_ITEM_MAX,
)
from src.modules.inventory.normalization import clean_name, normalize_name

Quantity = Annotated[Decimal, DecimalText, Field(ge=0, le=Decimal("999999.999"), decimal_places=3)]
PositiveFactor = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("99999.999"), decimal_places=3)]
Money = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("99999999.99"), decimal_places=2)]
UnitPrice = Annotated[Decimal, DecimalText, Field(gt=0, le=Decimal("99999.9999"), decimal_places=4)]
# The default FC of an item; a recipe line may override it (tech-spec decision 12)
CorrectionFactor = Annotated[Decimal, DecimalText, Field(ge=1, le=Decimal("99.99"), decimal_places=2)]
ItemName = Annotated[
    str, BeforeValidator(clean_name), StringConstraints(min_length=2, max_length=ITEM_NAME_MAX_LENGTH)
]
PackageName = Annotated[
    str, BeforeValidator(clean_name), StringConstraints(min_length=1, max_length=PACKAGE_NAME_MAX_LENGTH)
]


def blank_to_none(value: object) -> object:
    """Trim an optional text; an empty one means "not informed"."""
    if isinstance(value, str):
        return value.strip() or None
    return value


# The constraints sit on the str branch only: an explicit null must reach the union as None
SkuText = Annotated[
    Annotated[str, StringConstraints(max_length=SKU_MAX_LENGTH, pattern=SKU_PATTERN)] | None,
    BeforeValidator(blank_to_none),
]
DescriptionText = Annotated[
    Annotated[str, StringConstraints(max_length=DESCRIPTION_MAX_LENGTH)] | None,
    BeforeValidator(blank_to_none),
]


def field_error(title: str, loc: tuple[str | int, ...], message: str, value: object) -> ValidationError:
    """422 attached to a field of the body, for rules that compare two fields."""
    return ValidationError.from_exception_data(
        title,
        [InitErrorDetails(type=PydanticCustomError("value_error", message), loc=loc, input=value)],
    )


class Unit(StrEnum):
    KG = "kg"
    G = "g"
    L = "l"
    ML = "ml"
    UN = "un"


class BaseUnit(StrEnum):
    G = "g"
    ML = "ml"
    UN = "un"


class ItemKind(StrEnum):
    RAW = "raw"
    SEMI_PREPARED = "semi_prepared"  # created only through the public contract (Inventory 12)


class StockLevel(StrEnum):
    OUT_OF_STOCK = "out_of_stock"
    CRITICAL = "critical"
    LOW = "low"
    IDEAL = "ideal"
    EXCESS = "excess"
    PENDING_LIMITS = "pending_limits"


class UnitQuantity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: PositiveFactor
    unit: Unit


class PackageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PackageName
    factor: UnitQuantity


class InitialStockRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: Quantity
    unit: Unit | None = None
    package_index: Annotated[int, Field(ge=0)] | None = None

    @model_validator(mode="after")
    def exactly_one_unit(self) -> Self:
        if (self.unit is None) == (self.package_index is None):
            raise ValueError("Informe a unidade ou o fardo do estoque inicial.")
        return self


class InitialCostRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_value: Money | None = None
    unit_price: UnitPrice | None = None

    @model_validator(mode="after")
    def exactly_one_value(self) -> Self:
        if (self.total_value is None) == (self.unit_price is None):
            raise ValueError("Informe o valor total ou o preço por unidade.")
        return self


class UnitDependentRequest(BaseModel):
    """The part of a registration that depends on the unit of the item, with its cross-field rules."""

    model_config = ConfigDict(extra="forbid")

    unit: Unit
    min_stock: Quantity
    max_stock: Quantity
    packages: Annotated[list[PackageRequest], Field(max_length=PACKAGES_PER_ITEM_MAX)] = []
    initial_stock: InitialStockRequest
    initial_cost: InitialCostRequest | None = None

    @model_validator(mode="after")
    def cross_field_rules(self) -> Self:
        title = type(self).__name__
        if self.min_stock is not None and self.max_stock is not None and self.max_stock <= self.min_stock:
            raise field_error(
                title, ("max_stock",), "O estoque máximo deve ser maior que o mínimo.", str(self.max_stock)
            )
        names = [normalize_name(package.name) for package in self.packages]
        if len(names) != len(set(names)):
            raise field_error(title, ("packages",), "Há fardos com o mesmo nome.", None)
        index = self.initial_stock.package_index
        if index is not None and index >= len(self.packages):
            raise field_error(
                title, ("initial_stock", "package_index"), "Escolha um fardo da lista.", index
            )
        if self.initial_stock.quantity == 0 and self.initial_cost is not None:
            raise field_error(
                title, ("initial_cost",), "Sem estoque inicial, não informe o custo.", None
            )
        return self


class NewItemSupplierRequest(BaseModel):
    """A supplier to link to the item being registered (Inventory 58)."""

    model_config = ConfigDict(extra="forbid")

    supplier_id: uuid.UUID
    price: UnitPrice | None = None  # R$ per display unit of the item; None = no price yet


class CreateItemRequest(UnitDependentRequest):
    # No company_id, base_unit nor stock: they come from the token or are derived
    name: ItemName
    sku: SkuText = None
    group_id: uuid.UUID  # groups decision 5
    category_id: uuid.UUID | None = None  # optional; must be linked to the group (decision 7)
    description: DescriptionText = None
    correction_factor: CorrectionFactor = Decimal("1.00")
    is_resale: bool = False  # sold as it comes (sales decision 28)
    # Deprecated (ADR-001): accepted and ignored until Inventory 10 is in production, so an
    # open tab of the old screen can still register items. Removal: SUMMARY, pending items.
    valuation_method: Literal["moving_average", "last_purchase"] | None = None
    # Linked in the same transaction as the item (Inventory 58); an import never sends it
    suppliers: Annotated[list[NewItemSupplierRequest], Field(max_length=SUPPLIERS_PER_ITEM_MAX)] = []

    @model_validator(mode="after")
    def suppliers_once(self) -> Self:
        ids = [row.supplier_id for row in self.suppliers]
        if len(ids) != len(set(ids)):
            raise field_error(type(self).__name__, ("suppliers",), "Cada fornecedor pode aparecer uma vez só.", None)
        return self


class ImportItemRequest(CreateItemRequest):
    """A spreadsheet can defer one or both limits until after registration."""

    min_stock: Quantity | None
    max_stock: Annotated[Quantity, Field(gt=0)] | None

    @model_validator(mode="after")
    def whole_counts_for_import(self) -> Self:
        if self.unit is not Unit.UN:
            return self
        quantities = (
            (("min_stock",), self.min_stock),
            (("max_stock",), self.max_stock),
            (("initial_stock", "quantity"), self.initial_stock.quantity),
        )
        for field, quantity in quantities:
            if quantity is not None and quantity != quantity.to_integral_value():
                raise field_error(
                    type(self).__name__, field, "Informe uma quantidade inteira para a unidade un.", str(quantity)
                )
        return self


def _strip(value: object) -> object:
    return value.strip() if isinstance(value, str) else value


# The rule of RequiredReason (schemas/movements.py), repeated: movements.py imports this file (Inventory 60 §5)
AdjustmentReason = Annotated[
    str,
    BeforeValidator(_strip),
    StringConstraints(min_length=MOVEMENT_REASON_MIN_LENGTH, max_length=MOVEMENT_REASON_TYPED_MAX_LENGTH),
]


class CostAdjustmentRequest(BaseModel):
    """New average cost per `unit`; without it, per display unit of the item (Inventory 60)."""

    model_config = ConfigDict(extra="forbid")

    unit_cost: UnitPrice
    unit: Unit | None = None
    reason: AdjustmentReason


class UpdateItemRequest(BaseModel):
    """Partial: only the keys sent change. sku and description accept null to clear them."""

    model_config = ConfigDict(extra="forbid")

    name: ItemName | None = None
    sku: SkuText = None
    group_id: uuid.UUID | None = None
    category_id: uuid.UUID | None = None  # null clears it (groups decision 5)
    description: DescriptionText = None
    unit: Unit | None = None
    min_stock: Quantity | None = None
    max_stock: Quantity | None = None
    correction_factor: CorrectionFactor | None = None
    is_resale: bool | None = None

    @model_validator(mode="after")
    def partial_rules(self) -> Self:
        title = type(self).__name__
        sent = self.model_fields_set
        if not sent:
            raise ValueError("Informe ao menos um campo para alterar.")
        for field in ("name", "group_id", "correction_factor", "is_resale"):
            if field in sent and getattr(self, field) is None:
                raise field_error(title, (field,), "Este campo não pode ficar vazio.", None)
        # Always together: the schema checks the range without reading the database (D1)
        if (self.min_stock is None) != (self.max_stock is None):
            raise field_error(title, ("max_stock",), "Informe o estoque mínimo e o máximo juntos.", None)
        if self.min_stock is not None and self.max_stock is not None and self.max_stock <= self.min_stock:
            raise field_error(
                title, ("max_stock",), "O estoque máximo deve ser maior que o mínimo.", str(self.max_stock)
            )
        return self


class UpdateItemStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool


class CategoryRefOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool


class GroupRefOut(BaseModel):
    id: uuid.UUID
    name: str
    is_system: bool


# Any of the groups (groups decision 13); empty = every group
GroupFilter = Annotated[list[uuid.UUID], Field(max_length=GROUP_FILTER_MAX)]


class PackageOut(BaseModel):
    id: uuid.UUID
    name: str
    factor: Decimal  # base unit, 4 places
    factor_display: Decimal  # item display unit, 3 places
    is_active: bool
    in_use: bool


class ItemLinkOut(BaseModel):
    """The other side of a change of unit (Inventory 62 §4)."""

    id: uuid.UUID
    name: str
    unit: Unit


class ItemOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    description: str | None
    category: CategoryRefOut | None  # optional since Inventory 47
    group: GroupRefOut
    unit: Unit
    base_unit: BaseUnit
    min_stock: Decimal | None
    max_stock: Decimal | None
    stock: Decimal
    stock_level: StockLevel
    average_cost: Decimal | None  # per display unit; null for cooks (decision 16)
    last_purchase_cost: Decimal | None  # information only (ADR-001); null for cooks
    stock_value: Decimal | None  # balance × average cost
    is_active: bool
    is_newly_created: bool  # only initial balances and reversals: it may still be deleted
    kind: ItemKind
    correction_factor: Decimal  # 2 places
    is_resale: bool  # sold as it comes; raw items only (sales decision 28)
    packages: list[PackageOut]
    # Semi-prepared only, display unit; null on a raw item (Inventory 17)
    unlotted_quantity: Decimal | None  # "Sem lote": stock − sum of the lots (decision 45)
    expired_quantity: Decimal | None  # in expired lots (decision 70)
    last_counted_at: datetime | None  # when a validated count last measured it (write-off decision 55)
    replaced_by: ItemLinkOut | None  # its unit changed: it is locked for good, and this one took its place
    replaces: ItemLinkOut | None  # the item it took the place of
    # Active packages of the replaced item while this one has none: the person registers them again (decision 30)
    previous_packages: list[str]
    created_at: datetime
    updated_at: datetime


class SimilarItemsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[
        str, BeforeValidator(clean_name), StringConstraints(min_length=1, max_length=ITEM_NAME_MAX_LENGTH)
    ]
    exclude_item_id: uuid.UUID | None = None


class SimilarItemOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool
    is_exact: bool


# --- list and summary (Inventory 03) ----------------------------------------------------------


class ItemStatusFilter(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ALL = "all"


class StockLevelFilter(StrEnum):
    OUT_OF_STOCK = "out_of_stock"
    CRITICAL = "critical"
    LOW = "low"
    IDEAL = "ideal"
    EXCESS = "excess"
    PENDING_LIMITS = "pending_limits"
    BELOW_MINIMUM = "below_minimum"  # out_of_stock + critical + low


class ItemSort(StrEnum):
    NAME = "name"
    STOCK_LEVEL = "stock_level"  # most critical first


class ListItemsQuery(PaginationParams):
    """Filters of GET /items. FastAPI takes a single query model, so it carries the page too."""

    model_config = ConfigDict(extra="forbid")

    search: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=ITEM_SEARCH_MAX_LENGTH)
    ] = None
    category_id: uuid.UUID | None = None
    group_id: GroupFilter = []
    status: ItemStatusFilter = ItemStatusFilter.ACTIVE  # plan §3: active by default
    stock_level: StockLevelFilter | None = None
    kind: ItemKind | None = None
    is_resale: bool | None = None  # sales decision 28
    base_unit: BaseUnit | None = None  # the sales module lists only resale items in `un` (Inventory 24 rev. 2)
    sort: ItemSort = ItemSort.NAME

    @field_validator("search")
    @classmethod
    def blank_to_none(cls, value: str | None) -> str | None:
        return value or None


class ItemListOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    category: CategoryRefOut | None  # optional since Inventory 47
    group: GroupRefOut
    unit: Unit
    stock: Decimal
    min_stock: Decimal | None
    stock_level: StockLevel
    average_cost: Decimal | None  # per display unit; null for cooks (decision 16)
    stock_value: Decimal | None
    is_active: bool
    kind: ItemKind
    correction_factor: Decimal  # the recipe form pre-fills a line with it
    is_resale: bool  # sold as it comes; raw items only (sales decision 28)
    last_counted_at: datetime | None  # when a validated count last measured it (write-off decision 55)


class ItemsSummaryQuery(BaseModel):
    """GET /items/summary: the cards follow the chosen kind (tech-spec decision 37)."""

    model_config = ConfigDict(extra="forbid")

    kind: ItemKind | None = None
    group_id: GroupFilter = []


class ItemsSummaryOut(BaseModel):
    total_stock_value: Decimal | None  # null for cooks
    active_items: int
    below_minimum: int
    pending_limits: int
    active_categories: int


class ItemCookOut(BaseModel):
    """What a cook sees of an item: no stock, level nor R$ (count decision 122)."""

    id: uuid.UUID
    name: str
    unit: Unit
    kind: ItemKind
    category: CategoryRefOut | None  # optional since Inventory 47
    group: GroupRefOut
    is_active: bool
    is_resale: bool  # the device filters the sales by it
    correction_factor: Decimal  # 2 places; not a stock figure (Inventory 11)
