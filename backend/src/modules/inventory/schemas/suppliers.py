"""Request and response schemas of the supplier routes (Inventory 52 §5)."""

import uuid
from datetime import datetime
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
    SUPPLIER_DESCRIPTION_MAX_LENGTH,
    SUPPLIER_NAME_MAX_LENGTH,
    VENDOR_NAME_MAX_LENGTH,
    VENDORS_PER_SUPPLIER_MAX,
)
from src.modules.inventory.normalization import clean_name
from src.modules.inventory.schemas.items import blank_to_none, field_error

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
    # items: SupplierItemChanges | None = None  -> added by Inventory 53 (Revision 1)

    @model_validator(mode="after")
    def check_body(self) -> Self:
        title = type(self).__name__
        # An explicit null on these fields means nothing: the name is never erased and the others are required
        for field, message in (
            ("name", "Informe o nome."),
            ("is_active", "Informe a situação."),
            ("vendors", "Envie a lista de vendedores."),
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
