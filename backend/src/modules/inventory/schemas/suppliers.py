"""Request and response schemas of the supplier routes (Inventory 52 §5)."""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    StringConstraints,
    field_validator,
    model_validator,
)

from src.core.schemas import PaginationParams
from src.core.validators import BRPhone
from src.modules.inventory.constants import (
    ITEM_NAME_MAX_LENGTH,
    SUPPLIER_SAVE_ITEM_CHANGES_MAX,
    SUPPLIER_DESCRIPTION_MAX_LENGTH,
    SUPPLIER_NAME_MAX_LENGTH,
    VENDOR_NAME_MAX_LENGTH,
    VENDORS_PER_SUPPLIER_MAX,
)
from src.modules.inventory.normalization import clean_name
from src.modules.inventory.database.supplier_model import SupplierPriceSource
from src.modules.inventory.schemas.items import BaseUnit, Unit, UnitPrice, blank_to_none, field_error

# Cleaned before the length check, as the category names
SupplierName = Annotated[
    str, BeforeValidator(clean_name), StringConstraints(min_length=2, max_length=SUPPLIER_NAME_MAX_LENGTH)
]
# The constraints sit on the str branch only: an explicit null must reach the union as None
SupplierDescription = Annotated[
    Annotated[str, StringConstraints(max_length=SUPPLIER_DESCRIPTION_MAX_LENGTH)] | None,
    BeforeValidator(blank_to_none),  # an empty text means "not informed"
]
VendorName = Annotated[
    str, BeforeValidator(clean_name), StringConstraints(min_length=2, max_length=VENDOR_NAME_MAX_LENGTH)
]


class SupplierStatusFilter(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"


class ListSuppliersQuery(PaginationParams):
    """FastAPI takes a single query model, so it carries the page too."""

    model_config = ConfigDict(extra="forbid")

    # Supplier name or vendor name, without accents (D6); never the phone (api-contract §1.5)
    search: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=SUPPLIER_NAME_MAX_LENGTH)] = None
    status: SupplierStatusFilter | None = None  # None: every supplier

    @field_validator("search")
    @classmethod
    def blank_search_is_none(cls, value: str | None) -> str | None:
        return value or None


class VendorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: VendorName
    phone: BRPhone  # digits only after validation (DDD + number)
    is_primary: bool = False


class CreateSupplierRequest(BaseModel):
    # No company_id, created_by nor is_active: a new supplier is always active (original doc §3)
    model_config = ConfigDict(extra="forbid")

    name: SupplierName
    description: SupplierDescription = None
    vendors: Annotated[list[VendorRequest], Field(max_length=VENDORS_PER_SUPPLIER_MAX)] = []

    @model_validator(mode="after")
    def at_most_one_primary(self) -> Self:
        if sum(vendor.is_primary for vendor in self.vendors) > 1:
            raise field_error(type(self).__name__, ("vendors",), "Escolha um só vendedor principal.", None)
        return self


# --- links, prices and options (Inventory 53 §5) ----------------------------------------------


class ListSupplierItemsQuery(PaginationParams):
    # No search (Revision 1): the search of the edit form finds items to link, not linked ones
    model_config = ConfigDict(extra="forbid")


class LinkSupplierItemRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    price: UnitPrice | None = None  # R$ per display unit of the item (decision 9); None = no price yet


class SupplierPriceRequest(BaseModel):
    """The key is required: null clears the price on purpose."""

    model_config = ConfigDict(extra="forbid")

    price: UnitPrice | None


class SupplierItemPriceChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: uuid.UUID
    price: UnitPrice | None  # required key, as SupplierPriceRequest: null clears the price


class SupplierItemChanges(BaseModel):
    """The items block of the single save (Inventory 52 rev. 1): a diff, since the table is paginated."""

    model_config = ConfigDict(extra="forbid")

    link: list[LinkSupplierItemRequest] = []
    set_price: list[SupplierItemPriceChange] = []
    unlink: list[uuid.UUID] = []

    @model_validator(mode="after")
    def each_item_once(self) -> Self:
        ids = [change.item_id for change in self.link] + [change.item_id for change in self.set_price] + self.unlink
        # loc () inside the nested model: the error comes out with field "items"
        if len(ids) > SUPPLIER_SAVE_ITEM_CHANGES_MAX:
            raise field_error(type(self).__name__, (), "Salve até 100 alterações de insumos por vez.", None)
        if len(ids) != len(set(ids)):
            raise field_error(type(self).__name__, (), "Cada insumo pode aparecer uma vez só.", None)
        return self


class SupplierItemOptionsQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=ITEM_NAME_MAX_LENGTH)]


class SupplierItemRefOut(BaseModel):
    id: uuid.UUID
    name: str
    sku: str | None
    category_name: str  # the group name when there is no category, as MovementItemOut
    unit: Unit  # display unit: the unit of `price`
    base_unit: BaseUnit
    is_active: bool


class SupplierRefOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool


class SupplierPriceOut(BaseModel):
    price: Decimal | None  # R$ per display unit, 4 places; None without a price
    price_updated_at: datetime | None  # last change, None if it never had one
    price_source: SupplierPriceSource | None


class SupplierItemOut(SupplierPriceOut):
    """A row of the supplier screen."""

    item: SupplierItemRefOut
    linked_at: datetime


class ItemSupplierOut(SupplierPriceOut):
    """A row of the item detail."""

    supplier: SupplierRefOut
    primary_vendor_name: str | None  # who to call; the phone stays in the supplier detail
    unit: Unit  # display unit of the item: the unit of `price`
    linked_at: datetime


class SupplierItemOptionOut(BaseModel):
    """A search result of the edit form (Revision 1)."""

    item: SupplierItemRefOut
    is_linked: bool  # "Já vinculado"
    at_supplier_limit: bool  # the item already has 20 suppliers


class VendorUpsertRequest(VendorRequest):
    """A row of the vendor list of the edit form: with id it updates that vendor, without it creates one."""

    id: uuid.UUID | None = None


class UpdateSupplierRequest(BaseModel):
    """The single save of the edit form (Revision 1). Only the fields sent change (model_fields_set);
    description null clears it. All or nothing."""

    model_config = ConfigDict(extra="forbid")

    expected_updated_at: datetime  # optimistic concurrency token: the updated_at the form loaded (Q1)
    name: SupplierName | None = None
    description: SupplierDescription = None
    is_active: StrictBool | None = None
    # The whole list: rows with id update, rows without id create, missing vendors are removed
    vendors: Annotated[list[VendorUpsertRequest], Field(max_length=VENDORS_PER_SUPPLIER_MAX)] | None = None
    # The links as a diff (Inventory 53 §4.1): the table of the edit form is paginated
    items: SupplierItemChanges | None = None

    @model_validator(mode="after")
    def check_body(self) -> Self:
        title = type(self).__name__
        # An explicit null on these fields means nothing: the name is never erased and the others are required
        for field, message in (
            ("name", "Informe o nome."),
            ("is_active", "Informe a situação."),
            ("vendors", "Envie a lista de vendedores."),
            ("items", "Envie as alterações de insumos."),
        ):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise field_error(title, (field,), message, None)
        if self.vendors is None:
            return self
        if sum(vendor.is_primary for vendor in self.vendors) > 1:
            raise field_error(title, ("vendors",), "Escolha um só vendedor principal.", None)
        ids = [vendor.id for vendor in self.vendors if vendor.id is not None]
        if len(ids) != len(set(ids)):
            raise field_error(title, ("vendors",), "Vendedor repetido na lista.", None)
        return self


class VendorOut(BaseModel):
    id: uuid.UUID
    name: str
    phone: str  # digits only; the screen formats it
    is_primary: bool


class SupplierListOut(BaseModel):
    id: uuid.UUID
    name: str
    is_active: bool
    primary_vendor: VendorOut | None  # None without vendors
    vendor_count: int
    item_count: int  # linked items, active and inactive (Inventory 53)
    updated_at: datetime


class SupplierOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    is_active: bool
    vendors: list[VendorOut]  # primary first, then by name
    item_count: int
    created_at: datetime
    updated_at: datetime

